import hashlib
import secrets
import hmac

from datetime import datetime, timezone, timedelta

from extensions import db
from models import SystemSetting, utc_now


def hash_recovery_key(key):

    return hashlib.sha256(
        key.encode("utf-8")
    ).hexdigest()


def recovery_setting_name(user_id):

    return f"admin_recovery_{user_id}"


def generate_recovery_key(user):

    if not user.is_admin:
        raise ValueError("Active administrator required")

    key = secrets.token_urlsafe(32)

    setting = SystemSetting.query.filter_by(
        key=recovery_setting_name(user.id)
    ).first()

    if setting is None:

        setting = SystemSetting(
            key=recovery_setting_name(user.id)
        )

        db.session.add(setting)

    expires_at = utc_now() + timedelta(hours=24)

    setting.value = {
        "key_hash": hash_recovery_key(key),
        "expires_at": expires_at.isoformat(),
        "password_version": hash_recovery_key(
            user.password_hash
        )
    }

    setting.description = (
        "One-time administrator recovery credential"
    )

    setting.updated_by = user.id
    setting.updated_at = utc_now()

    return key, expires_at


def verify_recovery_key(user, key):

    if not isinstance(key, str):
        return None

    if len(key) != 43:
        return None

    setting = SystemSetting.query.filter_by(
        key=recovery_setting_name(user.id)
    ).first()

    if setting is None:
        return None

    data = setting.value

    try:

        expires_at = datetime.fromisoformat(
            data["expires_at"]
        )

        if expires_at <= datetime.now(timezone.utc):
            return None

        if not hmac.compare_digest(
            data["password_version"],
            hash_recovery_key(user.password_hash)
        ):
            return None

        if not hmac.compare_digest(
            data["key_hash"],
            hash_recovery_key(key)
        ):
            return None

    except (KeyError, ValueError, TypeError):
        return None

    return setting