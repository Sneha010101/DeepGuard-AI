from datetime import datetime, timezone, timedelta

from flask import Blueprint, request, jsonify
from sqlalchemy import func

from extensions import db, limiter

from models import (
    User,
    DetectionHistory,
    VerificationHistory,
    Report,
    LoginActivity,
    AuditLog
)

from session_security import admin_required


analytics_bp = Blueprint(
    "analytics",
    __name__,
    url_prefix="/api/admin/analytics"
)


def success(result):

    return jsonify({
        "status": "success",
        "result": result
    }), 200


def error(message, code=400):

    return jsonify({
        "status": "error",
        "message": message
    }), code


def grouped_counts(model, column):

    rows = db.session.query(
        column,
        func.count(model.id)
    ).group_by(column).all()

    return {
        str(key): int(count)
        for key, count in rows
    }


# =====================================
# ADMIN OVERVIEW
# =====================================

@analytics_bp.get("/overview")
@admin_required
@limiter.limit("60 per minute")
def overview():

    users = User.query.filter_by(role="user")

    return success({

        "users": {
            "total": users.count(),
            "active": users.filter_by(
                status="active"
            ).count(),
            "blocked": users.filter_by(
                status="blocked"
            ).count(),
            "deactivated": users.filter_by(
                status="deactivated"
            ).count()
        },

        "administrators": User.query.filter_by(
            role="admin"
        ).count(),

        "total_detections":
            DetectionHistory.query.count(),

        "total_verifications":
            VerificationHistory.query.count(),

        "total_reports":
            Report.query.count(),

        "total_login_events":
            LoginActivity.query.count(),

        "total_audit_events":
            AuditLog.query.count(),

        "generated_at":
            datetime.now(timezone.utc).isoformat()

    })


# =====================================
# DETECTION ANALYTICS
# =====================================

@analytics_bp.get("/detections")
@admin_required
@limiter.limit("60 per minute")
def detection_analytics():

    types = grouped_counts(
        DetectionHistory,
        DetectionHistory.detection_type
    )

    predictions = grouped_counts(
        DetectionHistory,
        DetectionHistory.prediction
    )

    model_predictions = {
        "deepfake": {},
        "synthetic": {}
    }

    # Count individual model results
    # without merging different models.

    query = DetectionHistory.query.with_entities(
        DetectionHistory.analysis_result
    ).yield_per(200)

    for row in query:

        details = row[0]

        if not isinstance(details, dict):
            continue

        for key, category in [
            ("deepfake_detection", "deepfake"),
            ("synthetic_detection", "synthetic"),
            ("deepfake", "deepfake"),
            ("synthetic", "synthetic")
        ]:

            result = details.get(key)

            if not isinstance(result, dict):
                continue

            prediction = result.get("prediction")

            if prediction not in (
                "REAL", "FAKE", "UNCERTAIN"
            ):
                continue

            counts = model_predictions[category]

            counts[prediction] = (
                counts.get(prediction, 0) + 1
            )

    return success({

        "total":
            DetectionHistory.query.count(),

        "by_type": types,

        "by_prediction": predictions,

        "individual_model_predictions":
            model_predictions,

        "notice":
            "Prediction counts do not represent "
            "measured model accuracy."

    })


# =====================================
# VERIFICATION ANALYTICS
# =====================================

@analytics_bp.get("/verifications")
@admin_required
@limiter.limit("60 per minute")
def verification_analytics():

    total = VerificationHistory.query.count()

    verified = VerificationHistory.query.filter_by(
        status="VERIFIED"
    ).count()

    rejected = VerificationHistory.query.filter_by(
        status="REJECTED"
    ).count()

    completed = verified + rejected

    verification_rate = (
        round(verified / completed * 100, 2)
        if completed else 0
    )

    return success({

        "total": total,

        "verified": verified,

        "rejected": rejected,

        "verification_pass_rate":
            verification_rate,

        "by_status": grouped_counts(
            VerificationHistory,
            VerificationHistory.status
        ),

        "photo_status": grouped_counts(
            VerificationHistory,
            VerificationHistory.photo_status
        ),

        "video_status": grouped_counts(
            VerificationHistory,
            VerificationHistory.video_status
        ),

        "notice":
            "Pass rate describes recorded outcomes, "
            "not anti-spoofing accuracy."

    })


# =====================================
# REPORT ANALYTICS
# =====================================

@analytics_bp.get("/reports")
@admin_required
@limiter.limit("60 per minute")
def report_analytics():

    return success({

        "total": Report.query.count(),

        "by_type": grouped_counts(
            Report,
            Report.report_type
        ),

        "image_reports": Report.query.join(
            DetectionHistory,
            Report.detection_id == DetectionHistory.id
        ).filter(
            DetectionHistory.detection_type.like(
                "image%"
            )
        ).count(),

        "video_reports": Report.query.join(
            DetectionHistory,
            Report.detection_id == DetectionHistory.id
        ).filter(
            DetectionHistory.detection_type == "video"
        ).count(),

        "verification_reports":
            Report.query.filter_by(
                report_type="verification"
            ).count()

    })


# =====================================
# ACTIVITY TRENDS
# =====================================

def daily_counts(model, start, end):

    day = func.date(model.created_at)

    rows = db.session.query(
        day,
        func.count(model.id)
    ).filter(
        model.created_at >= start,
        model.created_at < end
    ).group_by(day).all()

    return {
        str(date): int(count)
        for date, count in rows
    }


@analytics_bp.get("/trends")
@admin_required
@limiter.limit("60 per minute")
def activity_trends():

    raw_days = request.args.get("days", "7")

    if raw_days not in ("7", "30", "90"):
        return error("Days must be 7, 30 or 90")

    days = int(raw_days)

    today = datetime.now(timezone.utc).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0
    )

    start = today - timedelta(days=days - 1)
    end = today + timedelta(days=1)

    users = daily_counts(User, start, end)

    detections = daily_counts(
        DetectionHistory, start, end
    )

    verifications = daily_counts(
        VerificationHistory, start, end
    )

    reports = daily_counts(
        Report, start, end
    )

    items = []

    for index in range(days):

        date = (
            start + timedelta(days=index)
        ).date().isoformat()

        items.append({

            "date": date,

            "users": users.get(date, 0),

            "detections":
                detections.get(date, 0),

            "verifications":
                verifications.get(date, 0),

            "reports":
                reports.get(date, 0)

        })

    return success({
        "days": days,
        "timezone": "UTC",
        "items": items
    })


# =====================================
# SECURITY ANALYTICS
# =====================================

@analytics_bp.get("/security")
@admin_required
@limiter.limit("60 per minute")
def security_analytics():

    return success({

        "total_login_events":
            LoginActivity.query.count(),

        "login_event_types": grouped_counts(
            LoginActivity,
            LoginActivity.event_type
        ),

        "login_event_status": grouped_counts(
            LoginActivity,
            LoginActivity.status
        ),

        "audit_actions": grouped_counts(
            AuditLog,
            AuditLog.action
        ),

        "total_audit_events":
            AuditLog.query.count(),

        "blocked_users":
            User.query.filter_by(
                role="user",
                status="blocked"
            ).count()

    })


# =====================================
# RECENT ACTIVITY
# =====================================

@analytics_bp.get("/recent")
@admin_required
@limiter.limit("60 per minute")
def recent_activity():

    detections = DetectionHistory.query.order_by(
        DetectionHistory.created_at.desc(),
        DetectionHistory.id.desc()
    ).limit(10).all()

    verifications = VerificationHistory.query.order_by(
        VerificationHistory.created_at.desc(),
        VerificationHistory.id.desc()
    ).limit(10).all()

    reports = Report.query.order_by(
        Report.created_at.desc(),
        Report.id.desc()
    ).limit(10).all()

    return success({

        "detections": [
            {
                "id": item.id,
                "user_id": item.user_id,
                "type": item.detection_type,
                "prediction": item.prediction,
                "created_at":
                    item.created_at.isoformat()
            }
            for item in detections
        ],

        "verifications": [
            {
                "id": item.id,
                "user_id": item.user_id,
                "status": item.status,
                "created_at":
                    item.created_at.isoformat()
            }
            for item in verifications
        ],

        "reports": [
            item.to_dict()
            for item in reports
        ]

    })