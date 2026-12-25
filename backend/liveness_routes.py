import io
import warnings

import cv2
import numpy as np

from PIL import Image

from flask import (
    Blueprint,
    request,
    jsonify,
    session,
    current_app
)

from flask_login import (
    login_required,
    current_user
)

from extensions import limiter
from history_service import save_verification

from liveness.session_manager import (
    session_manager,
    SessionError
)


liveness_bp = Blueprint(
    "liveness",
    __name__,
    url_prefix="/api/liveness"
)


def get_identity():

    login_id = session.get("login_id")

    if not login_id:

        raise SessionError(
            "Please log in again",
            401
        )

    return str(current_user.id), login_id


def get_session_id(data):

    session_id = data.get("session_id")

    if (
        not isinstance(session_id, str)
        or len(session_id) != 64
        or any(
            char not in "0123456789abcdef"
            for char in session_id
        )
    ):

        raise SessionError(
            "Invalid session ID"
        )

    return session_id


def success(result, status_code=200):

    return jsonify({
        "status": "success",
        "result": result
    }), status_code


@liveness_bp.errorhandler(SessionError)
def handle_session_error(error):

    return jsonify({
        "status": "error",
        "message": str(error)
    }), error.status_code


@liveness_bp.errorhandler(Exception)
def handle_unexpected_error(error):

    from werkzeug.exceptions import HTTPException

    if isinstance(error, HTTPException):
        return error

    current_app.logger.exception(
        "Liveness API failed"
    )

    return jsonify({
        "status": "error",
        "message": "Verification service failed"
    }), 500


# ==============================
# START VERIFICATION
# ==============================

@liveness_bp.route("/start", methods=["POST"])
@login_required
@limiter.limit("5 per minute")
def start_verification():

    user_id, login_id = get_identity()

    result = session_manager.create_session(
        user_id,
        login_id
    )

    return success(result, 201)


# ==============================
# CAMERA FRAME ANALYSIS
# ==============================

@liveness_bp.route("/frame", methods=["POST"])
@login_required
@limiter.limit("1200 per minute")
def analyze_frame():

    user_id, login_id = get_identity()

    if (
        request.content_length is None
        or request.content_length > 1100000
    ):

        raise SessionError(
            "Camera request too large",
            413
        )

    session_id = get_session_id(
        request.form
    )

    frame_token = request.form.get(
        "frame_token", ""
    )

    if len(frame_token) != 64:

        raise SessionError(
            "Invalid frame token"
        )

    try:

        sequence = int(
            request.form.get("sequence", "")
        )

    except (ValueError, TypeError):

        raise SessionError(
            "Invalid frame sequence"
        )

    if "frame" not in request.files:

        raise SessionError(
            "Camera frame missing"
        )

    file = request.files["frame"]

    raw = file.read(1000001)

    if not raw or len(raw) > 1000000:

        raise SessionError(
            "Invalid camera frame size",
            413
        )

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(
                io.BytesIO(raw)
            ) as image:

                if image.format not in (
                    "JPEG", "PNG"
                ):

                    raise SessionError(
                        "Only JPEG and PNG frames allowed"
                    )

                width, height = image.size

                if (
                    width < 160
                    or height < 120
                    or width > 1280
                    or height > 720
                ):

                    raise SessionError(
                        "Invalid frame dimensions"
                    )

                if getattr(
                    image, "n_frames", 1
                ) != 1:

                    raise SessionError(
                        "Animated images not allowed"
                    )

                rgb = np.array(
                    image.convert("RGB")
                )

        frame = cv2.cvtColor(
            rgb,
            cv2.COLOR_RGB2BGR
        )

    except SessionError:

        raise

    except Exception:

        raise SessionError(
            "Invalid or damaged camera frame"
        )

    result = session_manager.submit_frame(
        user_id=user_id,
        login_id=login_id,
        session_id=session_id,
        sequence=sequence,
        frame_token=frame_token,
        frame=frame
    )

    if result.get("status") in ("VERIFIED", "REJECTED"):

        with session_manager.lock:

            result["history_id"] = save_verification(user_id, dict(result, session_id=session_id))

    return success(result)


# ==============================
# CURRENT VERIFICATION STATUS
# ==============================

@liveness_bp.route("/status", methods=["GET"])
@login_required
@limiter.limit("120 per minute")
def verification_status():

    user_id, login_id = get_identity()

    session_id = get_session_id(
        request.args
    )

    result = session_manager.get_status(
        user_id,
        login_id,
        session_id
    )

    if result.get("status") in ("VERIFIED", "REJECTED"):

        with session_manager.lock:

            result["history_id"] = save_verification(user_id, dict(result, session_id=session_id))

    return success(result)


# ==============================
# CANCEL VERIFICATION
# ==============================

@liveness_bp.route("/cancel", methods=["POST"])
@login_required
@limiter.limit("10 per minute")
def cancel_verification():

    user_id, login_id = get_identity()

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        raise SessionError(
            "Invalid request"
        )

    session_id = get_session_id(data)

    result = session_manager.cancel_session(
        user_id,
        login_id,
        session_id
    )

    return success(result)


# ==============================
# FINAL VERIFICATION RESULT
# ==============================

@liveness_bp.route("/complete", methods=["POST"])
@login_required
@limiter.limit("10 per minute")
def complete_verification():

    user_id, login_id = get_identity()

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        raise SessionError(
            "Invalid request"
        )

    session_id = get_session_id(data)

    result = session_manager.consume_result(
        user_id,
        login_id,
        session_id,
        save_callback=lambda result: save_verification(user_id, dict(result, session_id=session_id))
    )

    if current_user.role == "user":
        stamp = _deepguard_liveness_stamp()
        if not stamp:
            raise SessionError("Please log in again", 401)
        session["liveness_verified_login"] = stamp

    result["notice"] = (
        "Experimental liveness verification. "
        "Not guaranteed proof of physical presence."
    )

    return success(result)

# Mandatory liveness gate for normal user sessions.
def _deepguard_liveness_stamp():
    import hashlib
    login_id = session.get("login_id")
    if not isinstance(login_id, str) or len(login_id) != 64:
        return None
    value = f"{current_user.id}:{login_id}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _deepguard_liveness_verified():
    import hmac
    expected = _deepguard_liveness_stamp()
    actual = session.get("liveness_verified_login")
    return bool(expected and isinstance(actual, str) and
                hmac.compare_digest(expected, actual))


@liveness_bp.route("/access", methods=["GET"])
@login_required
def liveness_access():
    required = current_user.role == "user"
    response = jsonify({
        "status": "success",
        "result": {
            "required": required,
            "verified": _deepguard_liveness_verified() if required else True
        }
    })
    response.headers["Cache-Control"] = "no-store"
    return response


@liveness_bp.before_app_request
def enforce_user_liveness():
    if request.method == "OPTIONS" or not request.path.startswith("/api/"):
        return None
    if not current_user.is_authenticated or current_user.role != "user":
        return None
    allowed = {
        ("GET", "/api/health"),
        ("GET", "/api/auth/csrf"),
        ("GET", "/api/auth/me"),
        ("POST", "/api/auth/login"),
        ("POST", "/api/auth/logout"),
        ("POST", "/api/auth/change-password"),
        ("GET", "/api/liveness/access"),
        ("POST", "/api/liveness/start"),
        ("POST", "/api/liveness/frame"),
        ("GET", "/api/liveness/status"),
        ("POST", "/api/liveness/cancel"),
        ("POST", "/api/liveness/complete"),
    }
    if (request.method, request.path) in allowed or _deepguard_liveness_verified():
        return None
    response = jsonify({
        "status": "error",
        "code": "LIVENESS_REQUIRED",
        "message": "Complete live face verification before using this feature."
    })
    response.headers["Cache-Control"] = "no-store"
    return response, 403

