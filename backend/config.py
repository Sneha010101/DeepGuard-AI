import os

from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

secret_key = os.getenv("SECRET_KEY")

if not secret_key or len(secret_key) < 64:
    raise RuntimeError("Missing or invalid SECRET_KEY")


class Config:

    SECRET_KEY = secret_key

    DEBUG = False
    TESTING = False

    SQLALCHEMY_DATABASE_URI = (
    f"sqlite:///{(BASE_DIR / 'instance' / 'deepguard.db').as_posix()}"
)

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAX_CONTENT_LENGTH = 100 * 1024 * 1024

    SESSION_COOKIE_HTTPONLY = True

    SESSION_COOKIE_SAMESITE = "Lax"

    SESSION_COOKIE_SECURE = (
        os.getenv("APP_ENV") == "production"
    )

    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    REMEMBER_COOKIE_HTTPONLY = True

    REMEMBER_COOKIE_SAMESITE = "Lax"

    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE

    WTF_CSRF_ENABLED = True

    WTF_CSRF_TIME_LIMIT = 3600

    RATELIMIT_STORAGE_URI = "memory://"

    RATELIMIT_HEADERS_ENABLED = True