from datetime import datetime, timezone

from flask_login import UserMixin
from extensions import db


# ==========================================
# COMMON DATE AND TIME FUNCTIONS
# ==========================================

def utc_now():
    return datetime.now(timezone.utc)


def format_datetime(value):

    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.isoformat()


# ==========================================
# 1. USER MANAGEMENT
# ==========================================

class User(UserMixin, db.Model):

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(254),
        unique=True,
        nullable=False,
        index=True
    )

    mobile = db.Column(
        db.String(20),
        nullable=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="user",
        server_default="user"
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="active",
        server_default="active"
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=True
    )

    last_login = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    password_changed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    must_change_password = db.Column(
        db.Boolean,
        default=False,
        server_default=db.false(),
        nullable=False
    )

    @property
    def is_active(self):
        return self.status == "active"

    @property
    def is_admin(self):
        return (
            self.role == "admin"
            and self.status == "active"
        )

    def to_dict(self):

        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "mobile": self.mobile,
            "role": self.role,
            "status": self.status,
            "created_at": format_datetime(
                self.created_at
            ),
            "updated_at": format_datetime(
                self.updated_at
            ),
            "last_login": format_datetime(
                self.last_login
            ),
            "must_change_password":
                self.must_change_password
        }


# ==========================================
# 2. SECURE USER SESSIONS
# ==========================================

class UserSession(db.Model):

    __tablename__ = "user_sessions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    token_hash = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True
    )

    user_agent = db.Column(
        db.String(500),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        index=True
    )

    last_seen_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    revoked_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    user = db.relationship(
        "User",
        backref="login_sessions"
    )


# ==========================================
# 3. DETECTION HISTORY
# ==========================================

class DetectionHistory(db.Model):

    __tablename__ = "detection_history"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    detection_type = db.Column(
        db.String(50),
        nullable=False
    )

    file_name = db.Column(
        db.String(255),
        nullable=True
    )

    prediction = db.Column(
        db.String(50),
        nullable=False
    )

    confidence = db.Column(
        db.Float,
        nullable=True
    )

    analysis_result = db.Column(
        db.JSON,
        nullable=False
    )

    verification_session_id = db.Column(
        db.String(64),
        unique=True,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    user = db.relationship(
        "User",
        backref="detection_history"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "detection_type": self.detection_type,
            "file_name": self.file_name,
            "prediction": self.prediction,
            "confidence": self.confidence,
            "analysis_result": self.analysis_result,
            "created_at": format_datetime(
                self.created_at
            )
        }


# ==========================================
# 4. LIVE VERIFICATION HISTORY
# ==========================================

class VerificationHistory(db.Model):

    __tablename__ = "verification_history"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    session_id = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False
    )

    total_gestures = db.Column(
        db.Integer,
        default=7,
        nullable=False
    )

    gestures_completed = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    photo_status = db.Column(
        db.String(30),
        nullable=False
    )

    video_status = db.Column(
        db.String(30),
        nullable=False
    )

    live_score = db.Column(
        db.Float,
        nullable=True
    )

    spoof_score = db.Column(
        db.Float,
        nullable=True
    )

    result_details = db.Column(
        db.JSON,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    user = db.relationship(
        "User",
        backref="verification_history"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "status": self.status,
            "total_gestures": self.total_gestures,
            "gestures_completed":
                self.gestures_completed,
            "photo_status": self.photo_status,
            "video_status": self.video_status,
            "live_score": self.live_score,
            "spoof_score": self.spoof_score,
            "result_details": self.result_details,
            "created_at": format_datetime(
                self.created_at
            )
        }


# ==========================================
# 5. PDF REPORT MANAGEMENT
# ==========================================

class Report(db.Model):

    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)

    report_number = db.Column(
        db.String(64),
        unique=True,
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    detection_id = db.Column(
        db.Integer,
        db.ForeignKey("detection_history.id"),
        nullable=True
    )

    verification_id = db.Column(
        db.Integer,
        db.ForeignKey("verification_history.id"),
        nullable=True
    )

    report_type = db.Column(
        db.String(50),
        nullable=False
    )

    file_name = db.Column(
        db.String(255),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    __table_args__ = (
        db.CheckConstraint(
            "(detection_id IS NOT NULL "
            "AND verification_id IS NULL) OR "
            "(detection_id IS NULL "
            "AND verification_id IS NOT NULL)",
            name="ck_reports_single_source"
        ),
    )

    user = db.relationship(
        "User",
        backref="reports"
    )

    detection = db.relationship(
        "DetectionHistory"
    )

    verification = db.relationship(
        "VerificationHistory"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "report_number": self.report_number,
            "user_id": self.user_id,
            "detection_id": self.detection_id,
            "verification_id": self.verification_id,
            "report_type": self.report_type,
            "file_name": self.file_name,
            "created_at": format_datetime(
                self.created_at
            )
        }


# ==========================================
# 6. LOGIN ACTIVITY
# ==========================================

class LoginActivity(db.Model):

    __tablename__ = "login_activity"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    event_type = db.Column(
        db.String(50),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True
    )

    user_agent = db.Column(
        db.String(500),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    user = db.relationship(
        "User",
        backref="login_activity"
    )

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "event_type": self.event_type,
            "status": self.status,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "created_at": format_datetime(
                self.created_at
            )
        }


# ==========================================
# 7. ADMIN AUDIT LOGS
# ==========================================

class AuditLog(db.Model):

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    actor_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    target_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    entity_type = db.Column(
        db.String(50),
        nullable=False
    )

    entity_id = db.Column(
        db.String(100),
        nullable=True
    )

    old_values = db.Column(
        db.JSON,
        nullable=True
    )

    new_values = db.Column(
        db.JSON,
        nullable=True
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    actor = db.relationship(
        "User",
        foreign_keys=[actor_id]
    )

    target_user = db.relationship(
        "User",
        foreign_keys=[target_user_id]
    )

    def to_dict(self):

        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "target_user_id": self.target_user_id,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "old_values": self.old_values,
            "new_values": self.new_values,
            "ip_address": self.ip_address,
            "created_at": format_datetime(
                self.created_at
            )
        }


# ==========================================
# 8. SYSTEM SETTINGS
# ==========================================

class SystemSetting(db.Model):

    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)

    key = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    value = db.Column(
        db.JSON,
        nullable=False
    )

    description = db.Column(
        db.String(255),
        nullable=True
    )

    updated_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )