import re

from flask import Blueprint, request, jsonify
from flask_login import current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from extensions import db, limiter

from models import (
    User,
    UserSession,
    DetectionHistory,
    VerificationHistory,
    Report,
    LoginActivity,
    AuditLog,
    utc_now
)

from session_security import (
    admin_required,
    revoke_all_user_sessions
)


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)


# ==========================================
# COMMON FUNCTIONS
# ==========================================

def success(data):

    return jsonify({
        "status": "success",
        "result": data
    })


def error(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


def create_audit(
    user_id,
    action,
    old_values=None,
    new_values=None
):

    audit = AuditLog(
        actor_id=current_user.id,
        target_user_id=user_id,
        action=action,
        entity_type="USER",
        entity_id=str(user_id),
        old_values=old_values,
        new_values=new_values,
        ip_address=request.remote_addr,
        created_at=utc_now()
    )

    db.session.add(audit)


# ==========================================
# 1. ADMIN DASHBOARD
# ==========================================

@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
@limiter.limit("60 per minute")
def dashboard():

    return success({

        "total_users": User.query.filter_by(
            role="user"
        ).count(),

        "total_admins": User.query.filter_by(
            role="admin"
        ).count(),

        "active_users": User.query.filter_by(
            role="user",
            status="active"
        ).count(),

        "blocked_users": User.query.filter_by(
            role="user",
            status="blocked"
        ).count(),

        "deactivated_users": User.query.filter_by(
            role="user",
            status="deactivated"
        ).count(),

        "total_detections":
            DetectionHistory.query.count(),

        "total_verifications":
            VerificationHistory.query.count(),

        "total_reports":
            Report.query.count(),

        "active_sessions":
            UserSession.query.filter(
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > utc_now()
            ).count(),

        "total_audit_logs":
            AuditLog.query.count()

    })


# ==========================================
# 2. VIEW AND SEARCH USERS
# ==========================================

@admin_bp.route("/users", methods=["GET"])
@admin_required
@limiter.limit("60 per minute")
def get_users():

    search = request.args.get(
        "search", ""
    ).strip()[:100]

    status = request.args.get("status", "")

    page = max(
        request.args.get("page", 1, type=int),
        1
    )

    query = User.query

    if search:

        query = query.filter(
            or_(
                User.name.contains(
                    search, autoescape=True
                ),
                User.email.contains(
                    search, autoescape=True
                )
            )
        )

    if status:

        if status not in [
            "active",
            "blocked",
            "deactivated"
        ]:
            return error("Invalid status", 400)

        query = query.filter_by(status=status)

    pagination = query.order_by(
        User.id.desc()
    ).paginate(
        page=page,
        per_page=20,
        error_out=False
    )

    return success({
        "users": [
            user.to_dict()
            for user in pagination.items
        ],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages
    })


# ==========================================
# 3. INDIVIDUAL USER DETAILS
# ==========================================

@admin_bp.route(
    "/users/<int:user_id>",
    methods=["GET"]
)
@admin_required
def get_user(user_id):

    user = db.session.get(User, user_id)

    if not user:
        return error("User not found", 404)

    return success({

        "user": user.to_dict(),

        "total_detections":
            DetectionHistory.query.filter_by(
                user_id=user_id
            ).count(),

        "total_verifications":
            VerificationHistory.query.filter_by(
                user_id=user_id
            ).count(),

        "total_reports":
            Report.query.filter_by(
                user_id=user_id
            ).count()

    })


# ==========================================
# 4. EDIT USER DETAILS
# ==========================================

@admin_bp.route(
    "/users/<int:user_id>",
    methods=["PATCH"]
)
@admin_required
@limiter.limit("20 per minute")
def update_user(user_id):

    user = db.session.get(User, user_id)

    if not user:
        return error("User not found", 404)

    if user.role == "admin":
        return error(
            "Admin accounts cannot be edited here",
            403
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return error("Invalid request", 400)

    allowed_fields = {
        "name",
        "email",
        "mobile"
    }

    if set(data) - allowed_fields:
        return error(
            "Unsupported update fields",
            400
        )

    changes = {}

    for field, value in data.items():

        if not isinstance(value, str):
            return error("Invalid input", 400)

        value = value.strip()

        if field == "name":

            if not 2 <= len(value) <= 100:
                return error("Invalid name", 400)

        elif field == "email":

            value = value.lower()

            if len(value) > 254 or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                value
            ):
                return error("Invalid email", 400)

        elif field == "mobile":

            if value and not re.fullmatch(
                r"\+?[0-9]{7,15}",
                value
            ):
                return error(
                    "Invalid mobile number",
                    400
                )

            value = value or None

        if getattr(user, field) != value:
            changes[field] = value

    if not changes:
        return success(user.to_dict())

    old_values = {
        field: getattr(user, field)
        for field in changes
    }

    try:

        for field, value in changes.items():
            setattr(user, field, value)

        user.updated_at = utc_now()

        if "email" in changes:
            revoke_all_user_sessions(user.id)

        create_audit(
            user.id,
            "USER_UPDATED",
            old_values,
            changes
        )

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return error(
            "Unable to update user. Email may already exist.",
            409
        )

    return success(user.to_dict())


# ==========================================
# 5. BLOCK / UNBLOCK / DEACTIVATE
# ==========================================

@admin_bp.route(
    "/users/<int:user_id>/status",
    methods=["PATCH"]
)
@admin_required
@limiter.limit("20 per minute")
def update_user_status(user_id):

    user = db.session.get(User, user_id)

    if not user:
        return error("User not found", 404)

    if user.role == "admin":
        return error(
            "Admin accounts cannot be disabled here",
            403
        )

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    new_status = data.get("status")

    if new_status not in [
        "active",
        "blocked",
        "deactivated"
    ]:
        return error("Invalid account status", 400)

    old_status = user.status

    if old_status == new_status:
        return success(user.to_dict())

    user.status = new_status
    user.updated_at = utc_now()

    revoked = 0

    if new_status != "active":

        revoked = revoke_all_user_sessions(
            user.id
        )

    create_audit(
        user.id,
        "USER_STATUS_CHANGED",
        {"status": old_status},
        {
            "status": new_status,
            "revoked_sessions": revoked
        }
    )

    db.session.commit()

    return success({
        "user": user.to_dict(),
        "revoked_sessions": revoked
    })


# ==========================================
# 6. LOGIN ACTIVITY
# ==========================================

@admin_bp.route(
    "/login-activity",
    methods=["GET"]
)
@admin_required
def login_activity():

    page = max(
        request.args.get("page", 1, type=int),
        1
    )

    records = LoginActivity.query.order_by(
        LoginActivity.id.desc()
    ).paginate(
        page=page,
        per_page=50,
        error_out=False
    )

    return success({
        "activities": [
            record.to_dict()
            for record in records.items
        ],
        "total": records.total,
        "pages": records.pages,
        "page": records.page
    })


# ==========================================
# 7. ADMIN AUDIT LOGS
# ==========================================

@admin_bp.route(
    "/audit-logs",
    methods=["GET"]
)
@admin_required
def audit_logs():

    page = max(
        request.args.get("page", 1, type=int),
        1
    )

    records = AuditLog.query.order_by(
        AuditLog.id.desc()
    ).paginate(
        page=page,
        per_page=50,
        error_out=False
    )

    return success({
        "logs": [
            record.to_dict()
            for record in records.items
        ],
        "total": records.total,
        "pages": records.pages,
        "page": records.page
    })