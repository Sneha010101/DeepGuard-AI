import hashlib
import secrets

from datetime import datetime, timezone, timedelta
from functools import wraps

from flask import request, session, jsonify
from flask_login import current_user

from extensions import db
from models import User, UserSession, LoginActivity, utc_now


SESSION_DURATION = timedelta(minutes=30)


def hash_token(token):
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def normalize_datetime(value):

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value


# ==========================================
# CREATE SECURE SESSION
# ==========================================

def create_secure_session(user):

    login_id = secrets.token_hex(32)

    now = utc_now()

    record = UserSession(
        user_id=user.id,
        token_hash=hash_token(login_id),
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500],
        created_at=now,
        expires_at=now + SESSION_DURATION,
        last_seen_at=now
    )

    db.session.add(record)

    return login_id


# ==========================================
# VALIDATE SESSION
# ==========================================

def validate_user_session(user_id):

    login_id = session.get("login_id")

    if not isinstance(login_id, str):
        return None

    if len(login_id) != 64:
        return None

    try:
        user = db.session.get(User, int(user_id))

    except (ValueError, TypeError):
        return None

    if not user or not user.is_active:
        return None

    record = UserSession.query.filter_by(
        user_id=user.id,
        token_hash=hash_token(login_id),
        revoked_at=None
    ).first()

    if record is None:
        return None

    if normalize_datetime(record.expires_at) <= utc_now():
        return None

    return user


# ==========================================
# REVOKE CURRENT SESSION
# ==========================================

def revoke_secure_session(user_id, login_id):

    if not isinstance(login_id, str):
        return

    record = UserSession.query.filter_by(
        user_id=user_id,
        token_hash=hash_token(login_id),
        revoked_at=None
    ).first()

    if record:
        record.revoked_at = utc_now()


# ==========================================
# REVOKE ALL USER SESSIONS
# ==========================================

def revoke_all_user_sessions(user_id):

    records = UserSession.query.filter_by(
        user_id=user_id,
        revoked_at=None
    ).all()

    now = utc_now()

    for record in records:
        record.revoked_at = now

    return len(records)


# ==========================================
# LOGIN ACTIVITY
# ==========================================

def record_login_activity(
    user_id,
    event_type,
    status
):

    activity = LoginActivity(
        user_id=user_id,
        event_type=event_type,
        status=status,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500],
        created_at=utc_now()
    )

    db.session.add(activity)


# ==========================================
# ADMIN PERMISSION DECORATOR
# ==========================================

def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not current_user.is_authenticated:
            return jsonify({
                "status": "error",
                "message": "Authentication required"
            }), 401

        if not current_user.is_admin:
            return jsonify({
                "status": "error",
                "message": "Administrator access required"
            }), 403

        if current_user.must_change_password:
            return jsonify({
                "status": "error",
                "message": "Password change required"
            }), 403

        return function(*args, **kwargs)

    return wrapper