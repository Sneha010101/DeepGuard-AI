import sqlite3
import secrets
import hashlib
import re

from pathlib import Path
from datetime import datetime, timezone
from threading import Lock


BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_PATH = BASE_DIR / "instance" / "deepguard.db"

BACKUP_DIR = BASE_DIR / "backups" / "database"

BACKUP_DIR.mkdir(parents=True, exist_ok=True)

backup_lock = Lock()

BACKUP_PATTERN = re.compile(
    r"deepguard_\d{8}_\d{6}_"
    r"[a-f0-9]{8}\.db"
)


def calculate_checksum(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_database(path):

    if not path.is_file():
        raise FileNotFoundError(
            "Database file not found"
        )

    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=30
    )

    try:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        foreign_keys = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
            """
        ).fetchall()

        table_names = [
            row[0] for row in tables
        ]

        required_tables = {

            "users",
            "user_sessions",
            "detection_history",
            "verification_history",
            "reports",
            "login_activity",
            "audit_logs",
            "system_settings",
            "alembic_version"

        }

        missing_tables = sorted(
            required_tables - set(table_names)
        )

        valid = (
            integrity == [("ok",)]
            and not foreign_keys
            and not missing_tables
        )

        return {

            "valid": valid,

            "integrity_check": (
                "ok"
                if integrity == [("ok",)]
                else "failed"
            ),

            "foreign_key_violations":
                len(foreign_keys),

            "tables": table_names,

            "missing_tables": missing_tables

        }

    finally:

        connection.close()


def get_backup_path(filename):

    if not isinstance(filename, str):

        raise ValueError(
            "Invalid backup filename"
        )

    if not BACKUP_PATTERN.fullmatch(filename):

        raise ValueError(
            "Invalid backup filename"
        )

    path = BACKUP_DIR / filename

    if path.is_symlink():

        raise ValueError(
            "Invalid backup path"
        )

    if path.resolve().parent != BACKUP_DIR.resolve():

        raise ValueError(
            "Invalid backup path"
        )

    if not path.is_file():

        raise FileNotFoundError(
            "Backup not found"
        )

    return path


def create_backup():

    with backup_lock:

        if not DATABASE_PATH.is_file():

            raise FileNotFoundError(
                "Main database not found"
            )

        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")

        filename = (
            f"deepguard_{timestamp}_"
            f"{secrets.token_hex(4)}.db"
        )

        destination = BACKUP_DIR / filename

        temporary = BACKUP_DIR / (
            filename + ".tmp"
        )

        source = None
        target = None

        try:

            source = sqlite3.connect(
                DATABASE_PATH.resolve().as_uri()
                + "?mode=ro",
                uri=True,
                timeout=30
            )

            target = sqlite3.connect(
                str(temporary),
                timeout=30
            )

            # SQLite consistent online backup
            source.backup(target)

            target.close()
            target = None

            source.close()
            source = None

            verification = verify_database(
                temporary
            )

            if not verification["valid"]:

                raise RuntimeError(
                    "Backup integrity check failed"
                )

            checksum = calculate_checksum(
                temporary
            )

            temporary.replace(destination)

            return {

                "filename": filename,

                "size_bytes":
                    destination.stat().st_size,

                "sha256": checksum,

                "created_at":
                    datetime.now(
                        timezone.utc
                    ).isoformat(),

                "verification": verification

            }

        finally:

            if source is not None:
                source.close()

            if target is not None:
                target.close()

            if temporary.exists():
                temporary.unlink()


def list_backups():

    items = []

    for path in BACKUP_DIR.glob("*.db"):

        if path.is_symlink():
            continue

        if not BACKUP_PATTERN.fullmatch(
            path.name
        ):
            continue

        if not path.is_file():
            continue

        stat = path.stat()

        items.append({

            "filename": path.name,

            "size_bytes": stat.st_size,

            "created_at": datetime.fromtimestamp(
                stat.st_mtime,
                timezone.utc
            ).isoformat()

        })

    items.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    return items


def verify_backup(filename):

    path = get_backup_path(filename)

    return {

        "filename": filename,

        "size_bytes": path.stat().st_size,

        "sha256": calculate_checksum(path),

        "verification": verify_database(path)

    }