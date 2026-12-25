from flask import (
    Blueprint,
    request,
    jsonify,
    session
)

from flask_login import current_user, logout_user
from sqlalchemy import text

from extensions import db, limiter, password_hasher

from models import User, AuditLog, utc_now

from recovery_service import verify_recovery_key

from session_security import (
    revoke_all_user_sessions,
    record_login_activity
)


recovery_bp = Blueprint(
    "recovery",
    __name__,
    url_prefix="/api/auth"
)


def error(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


@recovery_bp.route(
    "/admin-recovery",
    methods=["POST"]
)
@limiter.limit("5 per minute; 10 per hour")
def reset_admin_password():

    if current_user.is_authenticated:

        return error(
            "Please sign out before using password recovery.",
            409
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    email = data.get("email", "")
    recovery_key = data.get("recovery_key", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")

    if not all(
        isinstance(value, str)
        for value in [
            email,
            recovery_key,
            new_password,
            confirm_password
        ]
    ):
        return error("Invalid input", 400)

    email = email.strip().lower()

    if not 1 <= len(email) <= 254:
        return error("Invalid email", 400)

    if len(recovery_key) != 43:
        return error(
            "Invalid or expired recovery credentials",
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

    try:

        db.session.rollback()

        # Prevent simultaneous use of the same recovery key.
        # This transaction strategy is specific to SQLite.

        db.session.execute(
            text("BEGIN IMMEDIATE")
        )

        user = User.query.filter_by(
            email=email,
            role="admin",
            status="active"
        ).first()

        setting = (
            verify_recovery_key(user, recovery_key)
            if user else None
        )

        if setting is None:

            db.session.rollback()

            return error(
                "Invalid or expired recovery credentials",
                403
            )

        user.password_hash = password_hasher.hash(
            new_password
        )

        user.password_changed_at = utc_now()
        user.updated_at = utc_now()
        user.must_change_password = False

        revoked = revoke_all_user_sessions(
            user.id
        )

        # Consume the recovery key.

        db.session.delete(setting)

        record_login_activity(
            user.id,
            "ADMIN_PASSWORD_RECOVERY",
            "SUCCESS"
        )

        audit = AuditLog(
            actor_id=user.id,
            target_user_id=user.id,
            action="ADMIN_PASSWORD_RECOVERED",
            entity_type="USER",
            entity_id=str(user.id),
            new_values={
                "revoked_sessions": revoked,
                "recovery_key_consumed": True
            },
            ip_address=request.remote_addr,
            created_at=utc_now()
        )

        db.session.add(audit)

        db.session.commit()

    except Exception:

        db.session.rollback()

        return error(
            "Password recovery failed",
            500
        )

    logout_user()
    session.clear()

    return jsonify({
        "status": "success",
        "message": (
            "Password reset successfully. "
            "Please sign in with your new password."
        )
    })