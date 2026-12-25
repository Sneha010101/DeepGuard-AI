from flask import Blueprint, request, jsonify

from flask_login import login_required, current_user

from extensions import limiter

from models import (
    DetectionHistory,
    VerificationHistory
)

from session_security import admin_required


history_bp = Blueprint(
    "history",
    __name__,
    url_prefix="/api"
)


def success(result):

    return jsonify({
        "status": "success",
        "result": result
    })


def error(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


def list_records(model, user_id=None):

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)

    page = max(1, page)
    per_page = max(1, min(per_page, 100))

    query = model.query

    if user_id is not None:

        query = query.filter_by(user_id=user_id)

    pagination = query.order_by(
        model.created_at.desc(),
        model.id.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return success({
        "items": [
            item.to_dict()
            for item in pagination.items
        ],
        "total": pagination.total,
        "page": pagination.page,
        "pages": pagination.pages,
        "per_page": pagination.per_page
    })


def get_record(model, record_id, user_id=None):

    query = model.query.filter_by(id=record_id)

    if user_id is not None:
        query = query.filter_by(user_id=user_id)

    record = query.first()

    if record is None:
        return error("History record not found", 404)

    return success(record.to_dict())


# =====================================
# USER DETECTION HISTORY
# =====================================

@history_bp.get("/history/detections")
@login_required
@limiter.limit("60 per minute")
def user_detections():

    return list_records(
        DetectionHistory,
        current_user.id
    )


@history_bp.get("/history/detections/<int:record_id>")
@login_required
@limiter.limit("60 per minute")
def user_detection_detail(record_id):

    return get_record(
        DetectionHistory,
        record_id,
        current_user.id
    )


# =====================================
# USER VERIFICATION HISTORY
# =====================================

@history_bp.get("/history/verifications")
@login_required
@limiter.limit("60 per minute")
def user_verifications():

    return list_records(
        VerificationHistory,
        current_user.id
    )


@history_bp.get("/history/verifications/<int:record_id>")
@login_required
@limiter.limit("60 per minute")
def user_verification_detail(record_id):

    return get_record(
        VerificationHistory,
        record_id,
        current_user.id
    )


# =====================================
# ADMIN DETECTION HISTORY
# =====================================

@history_bp.get("/admin/history/detections")
@admin_required
@limiter.limit("60 per minute")
def admin_detections():

    user_id = request.args.get("user_id", type=int)

    return list_records(
        DetectionHistory,
        user_id
    )


@history_bp.get("/admin/history/detections/<int:record_id>")
@admin_required
@limiter.limit("60 per minute")
def admin_detection_detail(record_id):

    return get_record(
        DetectionHistory,
        record_id
    )


# =====================================
# ADMIN VERIFICATION HISTORY
# =====================================

@history_bp.get("/admin/history/verifications")
@admin_required
@limiter.limit("60 per minute")
def admin_verifications():

    user_id = request.args.get("user_id", type=int)

    return list_records(
        VerificationHistory,
        user_id
    )


@history_bp.get("/admin/history/verifications/<int:record_id>")
@admin_required
@limiter.limit("60 per minute")
def admin_verification_detail(record_id):

    return get_record(
        VerificationHistory,
        record_id
    )