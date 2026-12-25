from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_login import current_user

from extensions import db, limiter

from models import AuditLog

from session_security import admin_required

from backup_service import (
    create_backup,
    list_backups,
    verify_backup
)


backup_bp = Blueprint(
    "backup",
    __name__,
    url_prefix="/api/admin/backups"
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
# CREATE DATABASE BACKUP
# =====================================

@backup_bp.post("/create")
@admin_required
@limiter.limit("3 per hour")
def create_database_backup():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return error(
            "Invalid request", 400
        )

    password = data.get("admin_password")

    if not isinstance(password, str):

        return error(
            "Administrator password required",
            400
        )

    if not password or len(password) > 128:

        return error(
            "Invalid password", 400
        )

    from extensions import password_hasher

    try:

        password_hasher.verify(
            current_user.password_hash,
            password
        )

    except Exception:

        return error(
            "Invalid administrator password",
            403
        )

    try:

        result = create_backup()

        audit = AuditLog(

            actor_id=current_user.id,

            action="DATABASE_BACKUP_CREATED",

            entity_type="database_backup",

            entity_id=result["filename"],

            new_values={
                "size_bytes": result["size_bytes"],
                "sha256": result["sha256"]
            },

            ip_address=request.remote_addr

        )

        db.session.add(audit)
        db.session.commit()

        return success(result, 201)

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Database backup failed"
        )

        return error(
            "Unable to create backup", 500
        )


# =====================================
# LIST DATABASE BACKUPS
# =====================================

@backup_bp.get("")
@admin_required
@limiter.limit("30 per minute")
def get_backups():

    items = list_backups()

    return success({

        "total": len(items),

        "items": items

    })


# =====================================
# VERIFY DATABASE BACKUP
# =====================================

@backup_bp.get("/<filename>/verify")
@admin_required
@limiter.limit("10 per minute")
def verify_database_backup(filename):

    try:

        result = verify_backup(filename)

        return success(result)

    except ValueError:

        return error(
            "Invalid backup filename", 400
        )

    except FileNotFoundError:

        return error(
            "Backup not found", 404
        )

    except Exception:

        current_app.logger.exception(
            "Backup verification failed"
        )

        return error(
            "Unable to verify backup", 500
        )