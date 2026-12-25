import secrets

from flask import (
    Blueprint,
    request,
    jsonify,
    send_file,
    current_app
)

from flask_login import (
    login_required,
    current_user
)

from extensions import db, limiter

from models import (
    Report,
    DetectionHistory,
    VerificationHistory
)

from session_security import admin_required
from report_service import generate_pdf


report_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/api"
)


def success(result, code=200):

    return jsonify({
        "status": "success",
        "result": result
    }), code


def error(message, code):

    return jsonify({
        "status": "error",
        "message": message
    }), code


# =====================================
# GENERATE REPORT
# =====================================

@report_bp.post("/reports/generate")
@login_required
@limiter.limit("10 per minute")
def create_report():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request", 400)

    report_type = data.get("report_type")
    source_id = data.get("source_id")

    if report_type not in (
        "detection", "verification"
    ):
        return error("Invalid report type", 400)

    if type(source_id) is not int or source_id <= 0:
        return error("Invalid source ID", 400)

    if report_type == "detection":

        source = DetectionHistory.query.filter_by(
            id=source_id,
            user_id=current_user.id
        ).first()

    else:

        source = VerificationHistory.query.filter_by(
            id=source_id,
            user_id=current_user.id
        ).first()

    if source is None:
        return error("History record not found", 404)

    report_number = (
        "DG-" + secrets.token_hex(12).upper()
    )

    report = Report(
        report_number=report_number,
        user_id=current_user.id,
        report_type=report_type,
        detection_id=(
            source_id
            if report_type == "detection"
            else None
        ),
        verification_id=(
            source_id
            if report_type == "verification"
            else None
        ),
        file_name=report_number + ".pdf"
    )

    try:

        db.session.add(report)
        db.session.flush()

        # Validate that the report can be generated
        pdf = generate_pdf(report)
        pdf.close()

        result = report.to_dict()

        db.session.commit()

        return success(result, 201)

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Report generation failed"
        )

        return error(
            "Unable to generate report", 500
        )


# =====================================
# REPORT LIST
# =====================================

def list_reports(user_id=None):

    page = max(
        1, request.args.get("page", 1, type=int)
    )

    per_page = max(
        1,
        min(
            request.args.get("per_page", 20, type=int),
            100
        )
    )

    query = Report.query

    if user_id is not None:
        query = query.filter_by(user_id=user_id)

    pagination = query.order_by(
        Report.created_at.desc(),
        Report.id.desc()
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
        "pages": pagination.pages
    })


@report_bp.get("/reports")
@login_required
@limiter.limit("60 per minute")
def user_reports():

    return list_reports(current_user.id)


# =====================================
# SECURE PDF DOWNLOAD
# =====================================

def download_report(report):

    if report is None:
        return error("Report not found", 404)

    try:

        pdf = generate_pdf(report)

        return send_file(
            pdf,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=report.file_name,
            max_age=0
        )

    except Exception:

        current_app.logger.exception(
            "Report download failed"
        )

        return error(
            "Unable to download report", 500
        )


@report_bp.get("/reports/<int:report_id>/download")
@login_required
@limiter.limit("20 per minute")
def user_download(report_id):

    report = Report.query.filter_by(
        id=report_id,
        user_id=current_user.id
    ).first()

    return download_report(report)


# =====================================
# ADMIN REPORT MANAGEMENT
# =====================================

@report_bp.get("/admin/reports")
@admin_required
@limiter.limit("60 per minute")
def admin_reports():

    user_id = request.args.get(
        "user_id", type=int
    )

    return list_reports(user_id)


@report_bp.get(
    "/admin/reports/<int:report_id>/download"
)
@admin_required
@limiter.limit("20 per minute")
def admin_download(report_id):

    report = db.session.get(
        Report,
        report_id
    )

    return download_report(report)