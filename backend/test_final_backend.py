import requests
import getpass
import sqlite3
import io
import sys

from pathlib import Path
from contextlib import closing

BASE = "http://127.0.0.1:5000/api"

ROOT = Path(__file__).resolve().parent.parent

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


def get_result(client, endpoint):

    response = client.get(
        BASE + endpoint,
        timeout=30
    )

    response.raise_for_status()

    return response.json()["result"]


admin_password = getpass.getpass(
    "Enter admin password: "
)

user_password = getpass.getpass(
    "Enter test user password: "
)

print("\n===== DEEPGUARD AI FINAL BACKEND TEST =====")

try:

    # ==================================
    # 1. PROJECT FILES
    # ==================================

    print("\n--- Project Files ---\n")

    required_files = [

        "instance/deepguard.db",

        "model/improved_best_model.pth",

        "model/synthetic/synthetic_best_model.pth",

        "model/liveness/face_landmarker.task",

        "backend/app.py",

        "backend/auth.py",

        "backend/models.py",

        "backend/admin_routes.py",

        "backend/password_routes.py",

        "backend/history_service.py",

        "backend/history_routes.py",

        "backend/report_service.py",

        "backend/report_routes.py",

        "backend/analytics_routes.py",

        "backend/backup_service.py",

        "backend/backup_routes.py",

        "backend/liveness_routes.py",

        "requirements.txt",

        ".env"

    ]

    for filename in required_files:

        path = ROOT / filename

        check(
            f"Required file: {filename}",
            path.is_file()
            and path.stat().st_size > 0
        )

    # ==================================
    # 2. DATABASE INTEGRITY
    # ==================================

    print("\n--- Database Integrity ---\n")

    database = ROOT / "instance/deepguard.db"

    with closing(sqlite3.connect(
        database.resolve().as_uri() + "?mode=ro",
        uri=True
    )) as connection:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        check(
            "Database integrity valid",
            integrity == [("ok",)]
        )

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        check(
            "No foreign key violations",
            len(violations) == 0
        )

        tables = {
            row[0]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }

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

        check(
            "All database tables available",
            required_tables.issubset(tables)
        )

        revision = connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()

        check(
            "Database migration revision available",
            revision is not None
        )

        print("Migration revision:", revision)

        invalid_reports = connection.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE
                (detection_id IS NULL
                 AND verification_id IS NULL)
                OR
                (detection_id IS NOT NULL
                 AND verification_id IS NOT NULL)
            """
        ).fetchone()[0]

        check(
            "All reports have exactly one source",
            invalid_reports == 0
        )

        invalid_owners = connection.execute(
            """
            SELECT COUNT(*)
            FROM reports r
            LEFT JOIN detection_history d
                ON r.detection_id = d.id
            LEFT JOIN verification_history v
                ON r.verification_id = v.id
            WHERE
                (d.id IS NOT NULL
                 AND r.user_id != d.user_id)
                OR
                (v.id IS NOT NULL
                 AND r.user_id != v.user_id)
            """
        ).fetchone()[0]

        check(
            "Report ownership consistent",
            invalid_owners == 0
        )

    # ==================================
    # 3. SERVER AND SECURITY HEADERS
    # ==================================

    print("\n--- Server Security ---\n")

    response = guest.get(
        BASE + "/health",
        timeout=30
    )

    check(
        "Backend health API working",
        response.status_code == 200
    )

    headers = response.headers

    check(
        "Content type sniffing disabled",
        headers.get(
            "X-Content-Type-Options"
        ) == "nosniff"
    )

    check(
        "Clickjacking protection enabled",
        headers.get(
            "X-Frame-Options"
        ) == "DENY"
    )

    check(
        "Sensitive caching disabled",
        "no-store" in headers.get(
            "Cache-Control", ""
        )
    )

    check(
        "Content Security Policy available",
        bool(headers.get(
            "Content-Security-Policy"
        ))
    )

    check(
        "Referrer protection enabled",
        headers.get(
            "Referrer-Policy"
        ) == "no-referrer"
    )

    # ==================================
    # 4. CORS SECURITY
    # ==================================

    response = guest.get(
        BASE + "/health",
        headers={
            "Origin": "http://localhost:5173"
        },
        timeout=30
    )

    check(
        "React frontend origin allowed",
        response.headers.get(
            "Access-Control-Allow-Origin"
        ) == "http://localhost:5173"
    )

    response = guest.get(
        BASE + "/health",
        headers={
            "Origin": "https://untrusted.example"
        },
        timeout=30
    )

    check(
        "Untrusted origin not authorized",
        "Access-Control-Allow-Origin"
        not in response.headers
    )

    # ==================================
    # 5. AUTHENTICATION
    # ==================================

    print("\n--- Authentication ---\n")

    response = login(
        admin,
        ADMIN_EMAIL,
        admin_password
    )

    if not check(
        "Administrator authentication",
        response.status_code == 200
    ):
        raise RuntimeError("Admin login failed")

    response = login(
        user,
        USER_EMAIL,
        user_password
    )

    if not check(
        "Normal user authentication",
        response.status_code == 200
    ):
        raise RuntimeError("User login failed")

    # ==================================
    # 6. INVALID FILE UPLOADS
    # ==================================

    print("\n--- File Upload Security ---\n")

    response = user.post(
        BASE + "/detect/image",
        files={
            "image": (
                "invalid.exe",
                io.BytesIO(b"invalid file"),
                "application/octet-stream"
            )
        },
        data={"mode": "both"},
        timeout=30
    )

    check(
        "Unsupported image extension rejected",
        response.status_code in (400, 415)
    )

    response = user.post(
        BASE + "/detect/image",
        files={
            "image": (
                "damaged.jpg",
                io.BytesIO(b"not a valid image"),
                "image/jpeg"
            )
        },
        data={"mode": "both"},
        timeout=30
    )

    check(
        "Corrupted image rejected",
        response.status_code in (400, 415, 422)
    )

    response = user.post(
        BASE + "/detect/image",
        data={"mode": "both"},
        timeout=30
    )

    check(
        "Missing image rejected",
        response.status_code == 400
    )

    # ==================================
    # 7. INDIVIDUAL AI DETECTION MODES
    # ==================================

    print("\n--- Individual AI Detection ---\n")

    image_path = ROOT / "uploads/test.jpg"

    if not image_path.is_file():
        raise RuntimeError("Test image missing")

    before = get_result(
        user,
        "/history/detections"
    )["total"]

    created = 0

    for mode in ["deepfake", "synthetic"]:

        with image_path.open("rb") as file:

            response = user.post(
                BASE + "/detect/image",
                files={
                    "image": (
                        image_path.name,
                        file,
                        "image/jpeg"
                    )
                },
                data={"mode": mode},
                timeout=300
            )

        if not check(
            f"{mode} detection successful",
            response.status_code == 200
        ):

            print("HTTP status:", response.status_code)
            continue

        payload = response.json()

        result = payload.get("result", payload)

        history_id = result.get("history_id")

        if not check(
            f"{mode} history ID generated",
            type(history_id) is int
        ):
            continue

        created += 1

        record = get_result(
            user,
            f"/history/detections/{history_id}"
        )

        check(
            f"{mode} history category correct",
            record["detection_type"]
            == "image_" + mode
        )

        details = record["analysis_result"]

        model_result = details.get(mode)

        if not isinstance(model_result, dict):

            model_result = details.get(
                mode + "_detection"
            )

        if not isinstance(model_result, dict):
            model_result = details

        prediction = model_result.get(
            "prediction"
        )

        check(
            f"{mode} model prediction stored",
            prediction in (
                "REAL", "FAKE", "UNCERTAIN"
            )
        )

        check(
            f"{mode} history summary correct",
            record["prediction"] == prediction
            and prediction is not None
        )

        print(
            "       Model prediction:",
            prediction
        )

        print(
            "       Stored summary:",
            record["prediction"]
        )

        print(
            "       Stored confidence:",
            record["confidence"]
        )

    after = get_result(
        user,
        "/history/detections"
    )["total"]

    check(
        "Both individual detections saved",
        created == 2 and after == before + 2
    )

    # ==================================
    # 8. CROSS-MODULE CONSISTENCY
    # ==================================

    print("\n--- Cross-Module Integration ---\n")

    overview = get_result(
        admin,
        "/admin/analytics/overview"
    )

    detections = get_result(
        admin,
        "/admin/history/detections"
    )

    verifications = get_result(
        admin,
        "/admin/history/verifications"
    )

    reports = get_result(
        admin,
        "/admin/reports"
    )

    check(
        "Analytics and detection history match",
        overview["total_detections"]
        == detections["total"]
    )

    check(
        "Analytics and verification history match",
        overview["total_verifications"]
        == verifications["total"]
    )

    check(
        "Analytics and report database match",
        overview["total_reports"]
        == reports["total"]
    )

    backups = get_result(
        admin,
        "/admin/backups"
    )

    check(
        "Backup module remains accessible",
        backups["total"] >= 1
    )

    # ==================================
    # 9. SESSION REVOCATION
    # ==================================

    print("\n--- Session Security ---\n")

    old_session = requests.Session()

    old_session.cookies.update(user.cookies)

    response = user.post(
        BASE + "/auth/logout",
        timeout=30
    )

    check(
        "User logout successful",
        response.status_code == 200
    )

    response = old_session.get(
        BASE + "/history/detections",
        timeout=30
    )

    check(
        "Old session cannot access history",
        response.status_code == 401
    )

    response = old_session.get(
        BASE + "/reports",
        timeout=30
    )

    check(
        "Old session cannot access reports",
        response.status_code == 401
    )

    response = admin.get(
        BASE + "/admin/analytics/overview",
        timeout=30
    )

    check(
        "Administrator session remains independent",
        response.status_code == 200
    )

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

        client.close()

    guest.close()

    print("\n===== FINAL BACKEND TEST SUMMARY =====")

    print("Total tests:", passed + failed)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:

        print("ALL FINAL BACKEND TESTS PASSED")

    else:

        print("FINAL BACKEND REVIEW REQUIRED")

sys.exit(1 if failed else 0)