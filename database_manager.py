import argparse
import json
import sqlite3
import secrets

from datetime import datetime, timezone

from backend.backup_service import (
    BASE_DIR,
    create_backup,
    list_backups,
    verify_backup,
    get_backup_path,
    verify_database
)


def display(result):

    print(json.dumps(
        result,
        indent=4
    ))


def prepare_recovery(filename):

    source_path = get_backup_path(filename)

    verification = verify_database(
        source_path
    )

    if not verification["valid"]:

        raise RuntimeError(
            "Backup is not valid"
        )

    recovery_dir = BASE_DIR / "backups" / "recovery"

    recovery_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S")

    destination = recovery_dir / (
        f"recovered_{timestamp}_"
        f"{secrets.token_hex(4)}.db"
    )

    source = sqlite3.connect(
        source_path.resolve().as_uri()
        + "?mode=ro",
        uri=True
    )

    target = None

    try:

        target = sqlite3.connect(
            str(destination)
        )

        source.backup(target)

        # Prevent old login sessions from being
        # reused if the recovery database is restored.

        target.execute(
            """
            UPDATE user_sessions
            SET revoked_at = ?
            WHERE revoked_at IS NULL
            """,
            (
                datetime.now(
                    timezone.utc
                ).isoformat(),
            )
        )

        target.commit()

    finally:

        source.close()

        if target is not None:
            target.close()

    result = verify_database(destination)

    if not result["valid"]:

        destination.unlink(missing_ok=True)

        raise RuntimeError(
            "Recovery database verification failed"
        )

    return {

        "status": "RECOVERY_COPY_READY",

        "source_backup": filename,

        "recovery_file": str(destination),

        "verification": result,

        "active_database_modified": False,

        "notice":
            "Recovery copy prepared. "
            "Active database has not been replaced."

    }


parser = argparse.ArgumentParser(
    description="DeepGuard AI Database Manager"
)

parser.add_argument(
    "action",
    choices=[
        "backup",
        "list",
        "verify",
        "recover"
    ]
)

parser.add_argument(
    "--file",
    help="Backup filename"
)

args = parser.parse_args()

try:

    if args.action == "backup":

        display(create_backup())

    elif args.action == "list":

        display(list_backups())

    elif args.action == "verify":

        if not args.file:
            parser.error("--file is required")

        display(
            verify_backup(args.file)
        )

    elif args.action == "recover":

        if not args.file:
            parser.error("--file is required")

        display(
            prepare_recovery(args.file)
        )

except Exception as exc:

    print("[ERROR]", str(exc))

    raise SystemExit(1)