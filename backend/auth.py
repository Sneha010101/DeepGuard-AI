import re

from flask import (
    Blueprint,
    request,
    jsonify,
    session
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from flask_wtf.csrf import generate_csrf

from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError
)

from sqlalchemy.exc import IntegrityError

from extensions import db, limiter, password_hasher
from models import User, utc_now

from liveness.session_manager import session_manager

from session_security import (
    create_secure_session,
    revoke_secure_session,
    record_login_activity
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


DUMMY_HASH = password_hasher.hash(
    "dummy-password-not-used-for-login"
)


def error_response(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


# ==========================================
# CSRF TOKEN
# ==========================================

@auth_bp.route("/csrf", methods=["GET"])
def csrf_token():

    return jsonify({
        "status": "success",
        "csrf_token": generate_csrf()
    })


# ==========================================
# USER SIGNUP
# ==========================================

@auth_bp.route("/signup", methods=["POST"])
@limiter.limit("5 per minute")
def signup():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid request", 400)

    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    mobile = data.get("mobile", "")

    if not all(
        isinstance(value, str)
        for value in [name, email, password, mobile]
    ):
        return error_response("Invalid input", 400)

    name = name.strip()
    email = email.strip().lower()
    mobile = mobile.strip()

    if not 2 <= len(name) <= 100:
        return error_response(
            "Name must contain 2 to 100 characters",
            400
        )

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        return error_response(
            "Invalid email address",
            400
        )

    if not 12 <= len(password) <= 128:
        return error_response(
            "Password must contain 12 to 128 characters",
            400
        )

    if mobile and not re.fullmatch(
        r"\+?[0-9]{7,15}",
        mobile
    ):
        return error_response(
            "Invalid mobile number",
            400
        )

    user = User(
        name=name,
        email=email,
        mobile=mobile or None,
        password_hash=password_hasher.hash(password),
        role="user",
        status="active",
        created_at=utc_now(),
        updated_at=utc_now(),
        password_changed_at=utc_now(),
        must_change_password=False
    )

    try:

        db.session.add(user)
        db.session.flush()

        record_login_activity(
            user.id,
            "SIGNUP",
            "SUCCESS"
        )

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return error_response(
            "Unable to create account with these details",
            409
        )

    return jsonify({
        "status": "success",
        "message": "Account created successfully"
    }), 201


# ==========================================
# USER AND ADMIN LOGIN
# ==========================================

@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
@limiter.limit("20 per hour")
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Invalid request", 400)

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str):
        return error_response("Invalid input", 400)

    if not isinstance(password, str):
        return error_response("Invalid input", 400)

    email = email.strip().lower()

    if (
        not email
        or len(email) > 254
        or not 1 <= len(password) <= 128
    ):
        return error_response(
            "Invalid email or password",
            401
        )

    user = User.query.filter_by(
        email=email
    ).first()

    stored_hash = (
        user.password_hash
        if user
        else DUMMY_HASH
    )

    try:

        valid_password = password_hasher.verify(
            stored_hash,
            password
        )

    except (
        VerifyMismatchError,
        VerificationError,
        InvalidHashError
    ):

        valid_password = False

    if not user or not valid_password:

        record_login_activity(
            user.id if user else None,
            "LOGIN",
            "FAILED"
        )

        db.session.commit()

        return error_response(
            "Invalid email or password",
            401
        )

    if not user.is_active:

        record_login_activity(
            user.id,
            "LOGIN",
            "DENIED"
        )

        db.session.commit()

        return error_response(
            "Account access denied",
            403
        )

    try:

        old_login_id = session.get("login_id")
        old_user_id = session.get("_user_id")

        if old_login_id and old_user_id:

            revoke_secure_session(
                int(old_user_id),
                old_login_id
            )

            session_manager.revoke_login(
                str(old_user_id),
                old_login_id
            )

        if password_hasher.check_needs_rehash(
            user.password_hash
        ):

            user.password_hash = password_hasher.hash(
                password
            )

        login_id = create_secure_session(user)

        user.last_login = utc_now()

        record_login_activity(
            user.id,
            "LOGIN",
            "SUCCESS"
        )

        session.clear()

        if not login_user(user, remember=False):

            db.session.rollback()
            session.clear()

            return error_response(
                "Account access denied",
                403
            )

        session["login_id"] = login_id
        session.permanent = True

        db.session.commit()

    except Exception:

        db.session.rollback()

        logout_user()
        session.clear()

        return error_response(
            "Unable to complete login",
            500
        )

    return jsonify({
        "status": "success",
        "message": "Login successful",
        "csrf_token": generate_csrf(),
        "user": user.to_dict()
    })


# ==========================================
# CURRENT USER
# ==========================================

@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():

    return jsonify({
        "status": "success",
        "user": current_user.to_dict()
    })


# ==========================================
# SECURE LOGOUT
# ==========================================

@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    user_id = current_user.id
    login_id = session.get("login_id")

    revoke_secure_session(
        user_id,
        login_id
    )

    record_login_activity(
        user_id,
        "LOGOUT",
        "SUCCESS"
    )

    db.session.commit()

    if login_id:

        session_manager.revoke_login(
            str(user_id),
            login_id
        )

    logout_user()
    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logout successful"
    })