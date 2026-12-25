import requests
import getpass
import sqlite3
import hashlib
import subprocess
import sys
import json

from pathlib import Path

BASE = "http://127.0.0.1:5000/api"

ADMIN_EMAIL = "admin@deepguard.example"
USER_EMAIL = "test@deepguard.example"

admin = requests.Session()
user = requests.Session()
guest = requests.Session()

passed = 0
failed = 0


def check(name, condition):

    global passed, failed

    if condition:
        passed += 1
        print("[PASS]", name)
    else:
        failed += 1
        print("[FAIL]", name)

    return condition


def csrf(client):

    response = client.get(
        BASE + "/auth/csrf",
        timeout=30
    )

    response.raise_for_status()

    client.headers["X-CSRFToken"] = (
        response.json()["csrf_token"]
    )


def login(client, email, password):

    csrf(client)

    response = client.post(
        BASE + "/auth/login",
        json={
            "email": email,
            "password": password
        },
        timeout=30
    )

    if response.status_code == 200:
        csrf(client)

    return response


admin_password = getpass.getpass(
    "Enter admin password: "
)

user_password = getpass.getpass(
    "Enter test user password: "
)

print("\n===== DATABASE BACKUP SECURITY TEST =====\n")

try:

    # 1. Authentication

    response = login(
        admin,
        ADMIN_EMAIL,
        admin_password
    )

    if not check(
        "Administrator login",
        response.status_code == 200
    ):
        raise RuntimeError("Admin login failed")

    response = login(
        user,
        USER_EMAIL,
        user_password
    )

    if not check(
        "Normal user login",
        response.status_code == 200
    ):
        raise RuntimeError("User login failed")

    # 2. Access control

    response = guest.get(
        BASE + "/admin/backups",
        timeout=30
    )

    check(
        "Unauthenticated backup access blocked",
        response.status_code == 401
    )

    response = user.get(
        BASE + "/admin/backups",
        timeout=30
    )

    check(
        "Normal user backup access blocked",
        response.status_code == 403
    )

    # 3. Existing backup list

    response = admin.get(
        BASE + "/admin/backups",
        timeout=30
    )

    response.raise_for_status()

    existing = response.json()["result"]

    before = existing["total"]

    check(
        "Administrator backup list accessible",
        response.status_code == 200
    )

    check(
        "Existing database backup available",
        before >= 1
    )

    # 4. CSRF protection

    no_csrf = requests.Session()

    no_csrf.cookies.update(admin.cookies)

    response = no_csrf.post(
        BASE + "/admin/backups/create",
        json={
            "admin_password": admin_password
        },
        timeout=30
    )

    check(
        "Backup creation without CSRF blocked",
        response.status_code == 400
    )

    # 5. Incorrect administrator password

    response = admin.post(
        BASE + "/admin/backups/create",
        json={
            "admin_password":
                admin_password + "_incorrect"
        },
        timeout=30
    )

    check(
        "Incorrect admin password rejected",
        response.status_code == 403
    )

    # 6. Actual database backup creation

    response = admin.post(
        BASE + "/admin/backups/create",
        json={
            "admin_password": admin_password
        },
        timeout=60
    )

    if not check(
        "Authorized database backup created",
        response.status_code == 201
    ):

        print("HTTP status:", response.status_code)

        raise RuntimeError(
            "Backup creation failed"
        )

    result = response.json()["result"]

    filename = result["filename"]

    backup_path = (
        Path("backups/database") / filename
    )

    print("       Backup:", filename)

    check(
        "Backup file exists",
        backup_path.is_file()
    )

    check(
        "Backup file size correct",
        backup_path.stat().st_size
        == result["size_bytes"]
    )

    check(
        "Backup integrity verified",
        result["verification"]["valid"] is True
    )

    check(
        "No foreign key violations",
        result["verification"]
        ["foreign_key_violations"] == 0
    )

    check(
        "All required tables present",
        result["verification"]["missing_tables"]
        == []
    )

    # 7. SHA-256 checksum

    actual_checksum = hashlib.sha256(
        backup_path.read_bytes()
    ).hexdigest()

    check(
        "Backup SHA-256 checksum matches",
        actual_checksum == result["sha256"]
    )

    # 8. Backup list updated

    response = admin.get(
        BASE + "/admin/backups",
        timeout=30
    )

    response.raise_for_status()

    updated = response.json()["result"]

    check(
        "Backup list count increased",
        updated["total"] == before + 1
    )

    # 9. Verify backup API

    response = admin.get(
        BASE + f"/admin/backups/{filename}/verify",
        timeout=30
    )

    check(
        "Administrator backup verification successful",
        response.status_code == 200
        and response.json()["result"]
        ["verification"]["valid"] is True
    )

    response = user.get(
        BASE + f"/admin/backups/{filename}/verify",
        timeout=30
    )

    check(
        "Normal user backup verification blocked",
        response.status_code == 403
    )

    response = guest.get(
        BASE + f"/admin/backups/{filename}/verify",
        timeout=30
    )

    check(
        "Guest backup verification blocked",
        response.status_code == 401
    )

    # 10. Invalid filenames

    response = admin.get(
        BASE + "/admin/backups/invalid.txt/verify",
        timeout=30
    )

    check(
        "Invalid backup filename rejected",
        response.status_code == 400
    )

    response = admin.get(
        BASE
        + "/admin/backups/"
        + "deepguard_20000101_000000_00000000.db"
        + "/verify",
        timeout=30
    )

    check(
        "Nonexistent backup rejected",
        response.status_code == 404
    )

    # 11. Database audit logging

    database = Path("instance/deepguard.db")

    with sqlite3.connect(
        database.resolve().as_uri() + "?mode=ro",
        uri=True
    ) as connection:

        audit = connection.execute(
            """
            SELECT COUNT(*)
            FROM audit_logs
            WHERE action = ?
            AND entity_id = ?
            """,
            (
                "DATABASE_BACKUP_CREATED",
                filename
            )
        ).fetchone()[0]

    check(
        "Backup creation audit log recorded",
        audit == 1
    )

    # 12. Recovery copy testing

    recovery = subprocess.run(
        [
            sys.executable,
            "database_manager.py",
            "recover",
            "--file",
            filename
        ],
        capture_output=True,
        text=True,
        timeout=60
    )

    if not check(
        "Recovery utility executed successfully",
        recovery.returncode == 0
    ):

        print(recovery.stdout)
        print(recovery.stderr)

        raise RuntimeError(
            "Recovery utility failed"
        )

    recovered = json.loads(recovery.stdout)

    check(
        "Recovery copy successfully prepared",
        recovered["status"]
        == "RECOVERY_COPY_READY"
    )

    check(
        "Recovery database integrity valid",
        recovered["verification"]["valid"] is True
    )

    recovery_path = Path(
        recovered["recovery_file"]
    )

    check(
        "Recovery file exists separately",
        recovery_path.is_file()
        and recovery_path.resolve()
        != database.resolve()
    )

    # 13. Old login sessions revoked

    with sqlite3.connect(
        recovery_path.resolve().as_uri()
        + "?mode=ro",
        uri=True
    ) as connection:

        active_sessions = connection.execute(
            """
            SELECT COUNT(*)
            FROM user_sessions
            WHERE revoked_at IS NULL
            """
        ).fetchone()[0]

    check(
        "Recovered database old sessions revoked",
        active_sessions == 0
    )

    # 14. Original server remains operational

    response = admin.get(
        BASE + "/auth/me",
        timeout=30
    )

    check(
        "Original administrator session unaffected",
        response.status_code == 200
    )

    response = admin.get(
        BASE + "/admin/analytics/overview",
        timeout=30
    )

    check(
        "Original database remains operational",
        response.status_code == 200
    )

    print("\nBackup file:", backup_path)
    print("Recovery file:", recovery_path)

except Exception as exc:

    failed += 1

    print(
        "[ERROR]",
        type(exc).__name__,
        str(exc)
    )

finally:

    for client in [user, admin]:

        try:

            client.post(
                BASE + "/auth/logout",
                timeout=30
            )

        except Exception:
            pass

    print("\n===== FINAL TEST SUMMARY =====")

    print("Total tests:", passed + failed)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:
        print("ALL DATABASE BACKUP TESTS PASSED")
    else:
        print("DATABASE BACKUP REVIEW REQUIRED")