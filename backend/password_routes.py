import secrets

from flask import (
    Blueprint,
    request,
    jsonify,
    session
)

from flask_login import (
    current_user,
    login_required,
    logout_user
)

from argon2.exceptions import (
    VerificationError,
    InvalidHashError
)

from extensions import db, limiter, password_hasher

from models import User, AuditLog, utc_now

from session_security import (
    admin_required,
    revoke_all_user_sessions,
    record_login_activity
)

from liveness.session_manager import session_manager


password_bp = Blueprint(
    "password",
    __name__,
    url_prefix="/api"
)


def error(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


def verify_password(user, password):

    if not isinstance(password, str):
        return False

    if not 1 <= len(password) <= 128:
        return False

    try:

        return password_hasher.verify(
            user.password_hash,
            password
        )

    except (VerificationError, InvalidHashError):

        return False


# ==========================================
# COMPULSORY PASSWORD CHANGE PROTECTION
# ==========================================

@password_bp.before_app_request
def enforce_password_change():

    allowed_endpoints = {
        "home",
        "health",
        "auth.csrf_token",
        "auth.login",
        "auth.logout",
        "auth.get_current_user",
        "password.change_password"
    }

    if request.method == "OPTIONS":
        return None

    if request.endpoint in allowed_endpoints:
        return None

    if (
        current_user.is_authenticated
        and current_user.must_change_password
    ):

        return jsonify({
            "status": "error",
            "message": "Password change required",
            "code": "PASSWORD_CHANGE_REQUIRED"
        }), 403


# ==========================================
# 1. ADMIN PASSWORD RESET
# ==========================================

@password_bp.route(
    "/admin/users/<int:user_id>/reset-password",
    methods=["POST"]
)
@admin_required
@limiter.limit("5 per minute")
def reset_password(user_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    admin_password = data.get("admin_password")

    if not verify_password(
        current_user,
        admin_password
    ):

        return error(
            "Administrator password incorrect",
            403
        )

    user = db.session.get(User, user_id)

    if not user:
        return error("User not found", 404)

    if user.role != "user":
        return error(
            "Administrator password reset not allowed here",
            403
        )

    temporary_password = (
        secrets.token_urlsafe(24) + "Aa1!"
    )

    try:

        user.password_hash = password_hasher.hash(
            temporary_password
        )

        user.must_change_password = True

        user.password_changed_at = utc_now()
        user.updated_at = utc_now()

        revoked = revoke_all_user_sessions(
            user.id
        )

        audit = AuditLog(
            actor_id=current_user.id,
            target_user_id=user.id,
            action="PASSWORD_RESET",
            entity_type="USER",
            entity_id=str(user.id),
            new_values={
                "must_change_password": True,
                "revoked_sessions": revoked
            },
            ip_address=request.remote_addr,
            created_at=utc_now()
        )

        db.session.add(audit)
        db.session.commit()

    except Exception:

        db.session.rollback()

        return error(
            "Password reset failed",
            500
        )

    response = jsonify({
        "status": "success",
        "message": "Password reset successfully",
        "temporary_password": temporary_password,
        "must_change_password": True,
        "revoked_sessions": revoked
    })

    response.headers["Cache-Control"] = "no-store"

    return response


# ==========================================
# 2. USER PASSWORD CHANGE
# ==========================================

@password_bp.route(
    "/auth/change-password",
    methods=["POST"]
)
@login_required
@limiter.limit("5 per minute")
def change_password():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    old_password = data.get("old_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get(
        "confirm_password", ""
    )

    if not all(
        isinstance(value, str)
        for value in [
            old_password,
            new_password,
            confirm_password
        ]
    ):

        return error("Invalid input", 400)

    if not verify_password(
        current_user,
        old_password
    ):

        return error(
            "Current password incorrect",
            403
        )

    if not 12 <= len(new_password) <= 128:

        return error(
            "Password must contain 12-128 characters",
            400
        )

    if new_password != confirm_password:

        return error(
            "Passwords do not match",
            400
        )

    if new_password == old_password:

        return error(
            "New password must be different",
            400
        )

    user_id = current_user.id
    login_id = session.get("login_id")

    try:

        current_user.password_hash = (
            password_hasher.hash(new_password)
        )

        current_user.must_change_password = False

        current_user.password_changed_at = utc_now()
        current_user.updated_at = utc_now()

        revoked = revoke_all_user_sessions(
            user_id
        )

        record_login_activity(
            user_id,
            "PASSWORD_CHANGED",
            "SUCCESS"
        )

        audit = AuditLog(
            actor_id=user_id,
            target_user_id=user_id,
            action="PASSWORD_CHANGED",
            entity_type="USER",
            entity_id=str(user_id),
            new_values={
                "revoked_sessions": revoked
            },
            ip_address=request.remote_addr,
            created_at=utc_now()
        )

        db.session.add(audit)
        db.session.commit()

    except Exception:

        db.session.rollback()

        return error(
            "Password change failed",
            500
        )

    if login_id:

        session_manager.revoke_login(
            str(user_id),
            login_id
        )

    logout_user()
    session.clear()

    return jsonify({
        "status": "success",
        "message": (
            "Password changed successfully. "
            "Please login again."
        ),
        "login_required": True
    })


# === DEEPGUARD USER RECOVERY (separate from administrator recovery) ===
import hashlib as _recovery_hashlib
import hmac as _recovery_hmac
from datetime import datetime as _recovery_datetime, timedelta as _recovery_timedelta
from sqlalchemy import update as _recovery_update, delete as _recovery_delete
from sqlalchemy.dialects.sqlite import insert as _recovery_insert
from models import SystemSetting

_USER_RECOVERY_PREFIX = "user_recovery_v1:"
_USER_RECOVERY_DAYS = 90

def _recovery_digest(value):
    return _recovery_hashlib.sha256(value.encode("utf-8")).hexdigest()

def _recovery_key_name(user_id):
    return _USER_RECOVERY_PREFIX + str(user_id)

def _recovery_invalid():
    return error("Invalid or expired recovery key.", 400)

def _recovery_response(data):
    response = jsonify(data)
    response.headers["Cache-Control"] = "no-store"
    return response

@password_bp.route("/auth/user-recovery-key", methods=["POST"])
@login_required
@limiter.limit("3 per minute")
def generate_user_recovery_key():
    if current_user.role != "user" or current_user.status != "active" or current_user.must_change_password:
        return error("Active normal user account required", 403)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Invalid request", 400)
    if not verify_password(current_user, data.get("current_password")):
        return error("Current password incorrect", 403)

    raw_key = secrets.token_urlsafe(32)
    now = utc_now()
    expires = now + _recovery_timedelta(days=_USER_RECOVERY_DAYS)
    uid = current_user.id
    # Binding to the existing password hash invalidates earlier keys after
    # password changes, including administrator-initiated resets.
    details = {
        "digest": _recovery_digest(raw_key),
        "password_version": _recovery_digest(current_user.password_hash),
        "expires_at": expires.isoformat()
    }
    try:
        insert = _recovery_insert(SystemSetting).values(
            key=_recovery_key_name(uid), value=details,
            updated_by=uid, updated_at=now
        )
        db.session.execute(insert.on_conflict_do_update(
            index_elements=["key"],
            set_={"value": details, "updated_by": uid, "updated_at": now}
        ))
        db.session.add(AuditLog(
            actor_id=uid, target_user_id=uid,
            action="USER_RECOVERY_KEY_GENERATED", entity_type="USER",
            entity_id=str(uid), new_values={"expires_at": expires.isoformat()},
            ip_address=request.remote_addr, created_at=now
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        return error("Unable to generate recovery key", 500)
    return _recovery_response({
        "status": "success", "recovery_key": raw_key,
        "expires_at": expires.isoformat(),
        "message": "Save this key privately. It is displayed only once."
    })

@password_bp.route("/auth/user-forgot-password", methods=["POST"])
@limiter.limit("5 per minute; 25 per hour")
def reset_user_forgot_password():
    # Do not operate on a different account while already logged in.
    if current_user.is_authenticated:
        return error("Sign out before using password recovery", 403)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Invalid request", 400)
    email = data.get("email")
    key = data.get("recovery_key")
    password = data.get("new_password")
    confirm = data.get("confirm_password")
    if not all(isinstance(x, str) for x in (email, key, password, confirm)):
        return error("Invalid input", 400)
    email = email.strip().lower()
    key = key.strip()
    if not 1 <= len(email) <= 254 or len(key) != 43:
        return _recovery_invalid()
    if not 12 <= len(password) <= 128:
        return error("Password must contain 12-128 characters", 400)
    if password != confirm:
        return error("Passwords do not match", 400)

    # Generic error for nonexistent, disabled, admin, expired or wrong-key accounts.
    user = User.query.filter_by(email=email, role="user", status="active").first()
    if user is None or user.must_change_password:
        return _recovery_invalid()
    uid = user.id
    old_hash = user.password_hash
    record = SystemSetting.query.filter_by(key=_recovery_key_name(uid)).first()
    details = record.value if record is not None else None
    if not isinstance(details, dict):
        return _recovery_invalid()
    try:
        expires = _recovery_datetime.fromisoformat(details["expires_at"])
        valid = (
            expires.tzinfo is not None
            and expires > utc_now()
            and _recovery_hmac.compare_digest(details["digest"], _recovery_digest(key))
            and _recovery_hmac.compare_digest(details["password_version"], _recovery_digest(old_hash))
        )
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        return _recovery_invalid()
    if verify_password(user, password):
        return error("New password must be different", 400)

    # Conditional writes in a single transaction prevent replay and avoid
    # overwriting concurrent password changes, blocking or recovery-key rotation.
    try:
        new_hash = password_hasher.hash(password)
        now = utc_now()
        updated = db.session.execute(_recovery_update(User).where(
            User.id == uid, User.password_hash == old_hash,
            User.role == "user", User.status == "active",
            User.must_change_password == False
        ).values(
            password_hash=new_hash, password_changed_at=now,
            updated_at=now, must_change_password=False
        ).execution_options(synchronize_session=False))
        if updated.rowcount != 1:
            db.session.rollback()
            return _recovery_invalid()
        consumed = db.session.execute(_recovery_delete(SystemSetting).where(
            SystemSetting.id == record.id,
            SystemSetting.key == _recovery_key_name(uid),
            SystemSetting.value == details
        ).execution_options(synchronize_session=False))
        if consumed.rowcount != 1:
            db.session.rollback()
            return _recovery_invalid()
        revoked = revoke_all_user_sessions(uid)
        record_login_activity(uid, "PASSWORD_RECOVERED", "SUCCESS")
        db.session.add(AuditLog(
            actor_id=uid, target_user_id=uid, action="USER_PASSWORD_RECOVERED",
            entity_type="USER", entity_id=str(uid),
            new_values={"revoked_sessions": revoked},
            ip_address=request.remote_addr, created_at=now
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        return error("Unable to reset password. Please try again.", 500)

    logout_user()
    session.clear()
    return _recovery_response({
        "status": "success", "message": "Password reset successful. Please sign in again."
    })

# ==========================================
# EMAIL OTP PASSWORD RECOVERY
# ==========================================

import re
import hashlib
import hmac

from threading import Thread, BoundedSemaphore

from flask import current_app
from sqlalchemy import text

from models import SystemSetting

from email_service import send_reset_otp, send_email


OTP_EXPIRY_SECONDS = 300
OTP_RESEND_SECONDS = 60
OTP_MAX_ATTEMPTS = 5
OTP_MAX_SENDS_PER_HOUR = 3

_email_slots = BoundedSemaphore(4)


def otp_setting_key(user_id):

    return f"user_email_otp:{user_id}"


def otp_digest(user_id, nonce, otp):

    secret = current_app.secret_key

    if not secret:
        raise RuntimeError("Application secret is missing")

    if isinstance(secret, str):
        secret = secret.encode("utf-8")

    message = (
        f"password-reset:{user_id}:{nonce}:{otp}"
    ).encode("utf-8")

    return hmac.new(
        secret,
        message,
        hashlib.sha256
    ).hexdigest()


def otp_generic_response():

    return _recovery_response({
        "status": "success",
        "message": (
            "If your email is eligible, "
            "a verification code will be sent."
        )
    })


def otp_invalid():

    return error(
        "Invalid or expired OTP. Request a new code.",
        400
    )


def queue_email(function, *args):

    logger = current_app.logger

    if not _email_slots.acquire(blocking=False):
        logger.warning("Email service busy")
        return

    def worker():

        try:
            function(*args)

        except Exception:
            logger.warning("Email delivery failed")

        finally:
            _email_slots.release()

    try:

        Thread(
            target=worker,
            daemon=True
        ).start()

    except Exception:

        _email_slots.release()
        logger.warning("Unable to start email service")


# ==========================================
# SEND PASSWORD RESET OTP
# ==========================================

@password_bp.route(
    "/auth/send-reset-otp",
    methods=["POST"]
)
@limiter.limit("5 per minute; 20 per hour")
def send_password_reset_otp():

    if current_user.is_authenticated:

        return error(
            "Sign out before using password recovery",
            403
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    email = data.get("email", "")

    if not isinstance(email, str):
        return error("Invalid email", 400)

    email = email.strip().lower()

    if (
        len(email) > 254
        or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        )
    ):
        return error("Invalid email", 400)

    try:

        db.session.rollback()

        db.session.execute(
            text("BEGIN IMMEDIATE")
        )

        user = User.query.filter_by(
            email=email,
            role="user",
            status="active"
        ).first()

        if user is None or user.must_change_password:

            db.session.rollback()

            return otp_generic_response()

        now = utc_now()

        timestamp = int(now.timestamp())

        record = SystemSetting.query.filter_by(
            key=otp_setting_key(user.id)
        ).first()

        old = (
            record.value
            if record and isinstance(record.value, dict)
            else {}
        )

        sent_at = old.get("sent_at", 0)

        window_start = old.get(
            "window_start", timestamp
        )

        sent_count = old.get("sent_count", 0)

        if timestamp - window_start >= 3600:

            window_start = timestamp
            sent_count = 0

        if (
            timestamp - sent_at < OTP_RESEND_SECONDS
            or sent_count >= OTP_MAX_SENDS_PER_HOUR
        ):

            db.session.rollback()

            return otp_generic_response()

        otp = f"{secrets.randbelow(1000000):06d}"

        nonce = secrets.token_hex(16)

        details = {
            "digest": otp_digest(
                user.id, nonce, otp
            ),
            "nonce": nonce,
            "email": user.email,
            "password_version": _recovery_digest(
                user.password_hash
            ),
            "expires_at": (
                timestamp + OTP_EXPIRY_SECONDS
            ),
            "sent_at": timestamp,
            "window_start": window_start,
            "sent_count": sent_count + 1,
            "attempts": 0
        }

        if record:

            record.value = details
            record.updated_at = now

        else:

            record = SystemSetting(
                key=otp_setting_key(user.id),
                value=details,
                updated_by=user.id,
                updated_at=now
            )

            db.session.add(record)

        recipient = user.email

        db.session.commit()

        queue_email(
            send_reset_otp,
            recipient,
            otp
        )

        return otp_generic_response()

    except Exception:

        db.session.rollback()

        current_app.logger.warning(
            "OTP request failed"
        )

        return otp_generic_response()


# ==========================================
# VERIFY OTP AND RESET PASSWORD
# ==========================================

@password_bp.route(
    "/auth/reset-password-otp",
    methods=["POST"]
)
@limiter.limit("5 per minute; 25 per hour")
def reset_password_with_otp():

    if current_user.is_authenticated:

        return error(
            "Sign out before using password recovery",
            403
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    email = data.get("email")
    otp = data.get("otp")
    password = data.get("new_password")
    confirm = data.get("confirm_password")

    if not all(
        isinstance(value, str)
        for value in [
            email, otp, password, confirm
        ]
    ):
        return error("Invalid input", 400)

    email = email.strip().lower()
    otp = otp.strip()

    if not 1 <= len(email) <= 254:
        return otp_invalid()

    if not re.fullmatch(r"[0-9]{6}", otp):
        return otp_invalid()

    if not 12 <= len(password) <= 128:

        return error(
            "Password must contain 12-128 characters",
            400
        )

    if password != confirm:

        return error(
            "Passwords do not match",
            400
        )

    try:

        db.session.rollback()

        db.session.execute(
            text("BEGIN IMMEDIATE")
        )

        user = User.query.filter_by(
            email=email,
            role="user",
            status="active"
        ).first()

        if user is None or user.must_change_password:

            db.session.rollback()
            return otp_invalid()

        record = SystemSetting.query.filter_by(
            key=otp_setting_key(user.id)
        ).first()

        if not record or not isinstance(
            record.value, dict
        ):

            db.session.rollback()
            return otp_invalid()

        details = dict(record.value)

        now = utc_now()

        timestamp = int(now.timestamp())

        if (
            details.get("expires_at", 0) <= timestamp
            or details.get("attempts", 0) >= OTP_MAX_ATTEMPTS
            or not details.get("digest")
            or not details.get("nonce")
            or details.get("email") != user.email
            or details.get("password_version")
            != _recovery_digest(user.password_hash)
        ):

            db.session.rollback()
            return otp_invalid()

        actual_digest = otp_digest(
            user.id,
            details["nonce"],
            otp
        )

        if not hmac.compare_digest(
            details["digest"],
            actual_digest
        ):

            details["attempts"] = (
                details.get("attempts", 0) + 1
            )

            record.value = details
            record.updated_at = now

            db.session.commit()

            return otp_invalid()

        if verify_password(user, password):

            db.session.rollback()

            return error(
                "New password must be different",
                400
            )

        user_id = user.id

        recipient = user.email

        user.password_hash = password_hasher.hash(
            password
        )

        user.password_changed_at = now
        user.updated_at = now
        user.must_change_password = False

        revoked = revoke_all_user_sessions(
            user_id
        )

        # Consume OTP while retaining resend limits.

        record.value = {
            "sent_at": details.get("sent_at", timestamp),
            "window_start": details.get(
                "window_start", timestamp
            ),
            "sent_count": details.get("sent_count", 1)
        }

        record.updated_at = now

        # Invalidate previous recovery key.

        SystemSetting.query.filter_by(
            key=_recovery_key_name(user_id)
        ).delete(synchronize_session=False)

        record_login_activity(
            user_id,
            "PASSWORD_RESET_OTP",
            "SUCCESS"
        )

        db.session.add(AuditLog(
            actor_id=user_id,
            target_user_id=user_id,
            action="USER_PASSWORD_RESET_OTP",
            entity_type="USER",
            entity_id=str(user_id),
            new_values={
                "revoked_sessions": revoked
            },
            ip_address=request.remote_addr,
            created_at=now
        ))

        db.session.commit()

    except Exception:

        db.session.rollback()

        return error(
            "Password reset failed. Please try again.",
            500
        )

    logout_user()

    session.clear()

    queue_email(
        send_email,
        recipient,
        "DeepGuard AI - Password Changed",
        (
            "Your DeepGuard AI password was reset. "
            "If you did not perform this action, "
            "contact your administrator immediately."
        )
    )

    return _recovery_response({
        "status": "success",
        "message": (
            "Password reset successful. "
            "Please sign in again."
        )
    })
