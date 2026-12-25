import requests
import getpass

from pathlib import Path

BASE = "http://127.0.0.1:5000/api"

ADMIN_EMAIL = "admin@deepguard.example"
USER_EMAIL = "test@deepguard.example"

admin = requests.Session()
user = requests.Session()
guest = requests.Session()

passed = 0
failed = 0

output_dir = Path("reports")
output_dir.mkdir(exist_ok=True)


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


def valid_pdf(response):

    return (
        response.status_code == 200
        and response.headers.get(
            "Content-Type", ""
        ).startswith("application/pdf")
        and response.content.startswith(b"%PDF-")
        and b"%%EOF" in response.content[-1024:]
    )


admin_password = getpass.getpass(
    "Enter admin password: "
)

user_password = getpass.getpass(
    "Enter test user password: "
)

print("\n===== PDF REPORT MANAGEMENT TEST =====\n")

try:

    # 1. Unauthenticated access

    response = guest.get(
        BASE + "/reports",
        timeout=30
    )

    check(
        "Unauthenticated report access blocked",
        response.status_code == 401
    )

    # 2. Admin login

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

    # 3. User login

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

    # 4. Existing detection records

    response = user.get(
        BASE + "/history/detections",
        timeout=30
    )

    response.raise_for_status()

    detections = response.json()["result"]["items"]

    image_record = next(
        (
            item for item in detections
            if item["detection_type"] == "image_both"
        ),
        None
    )

    video_record = next(
        (
            item for item in detections
            if item["detection_type"] == "video"
        ),
        None
    )

    if not check(
        "Existing image and video history available",
        image_record is not None
        and video_record is not None
    ):
        raise RuntimeError("Detection history missing")

    # 5. Existing verification records

    response = user.get(
        BASE + "/history/verifications",
        timeout=30
    )

    response.raise_for_status()

    verifications = response.json()["result"]["items"]

    if not check(
        "Existing verification history available",
        len(verifications) > 0
    ):
        raise RuntimeError("Verification history missing")

    verification_record = verifications[0]

    # 6. Existing report count

    response = user.get(
        BASE + "/reports",
        timeout=30
    )

    response.raise_for_status()

    before = response.json()["result"]["total"]

    check("User report list accessible", True)

    # 7. Invalid report type

    response = user.post(
        BASE + "/reports/generate",
        json={
            "report_type": "invalid",
            "source_id": 1
        },
        timeout=30
    )

    check(
        "Invalid report type rejected",
        response.status_code == 400
    )

    # 8. Invalid source ID

    response = user.post(
        BASE + "/reports/generate",
        json={
            "report_type": "detection",
            "source_id": -1
        },
        timeout=30
    )

    check(
        "Invalid source ID rejected",
        response.status_code == 400
    )

    # 9. Missing history record

    response = user.post(
        BASE + "/reports/generate",
        json={
            "report_type": "detection",
            "source_id": 999999999
        },
        timeout=30
    )

    check(
        "Nonexistent history record rejected",
        response.status_code == 404
    )

    # 10. Cross-account report generation

    response = admin.post(
        BASE + "/reports/generate",
        json={
            "report_type": "detection",
            "source_id": image_record["id"]
        },
        timeout=30
    )

    check(
        "Cross-account report generation blocked",
        response.status_code == 404
    )

    # Generate all three PDF reports

    sources = [
        (
            "Image",
            "detection",
            image_record["id"]
        ),
        (
            "Video",
            "detection",
            video_record["id"]
        ),
        (
            "Verification",
            "verification",
            verification_record["id"]
        )
    ]

    generated_reports = []

    for label, report_type, source_id in sources:

        response = user.post(
            BASE + "/reports/generate",
            json={
                "report_type": report_type,
                "source_id": source_id
            },
            timeout=60
        )

        if not check(
            f"{label} report generated",
            response.status_code == 201
        ):
            print(
                "HTTP status:",
                response.status_code
            )
            continue

        report = response.json()["result"]

        generated_reports.append(report)

        report_id = report["id"]

        response = user.get(
            BASE + f"/reports/{report_id}/download",
            timeout=60
        )

        if check(
            f"{label} PDF download successful",
            valid_pdf(response)
        ):

            file_path = (
                output_dir
                / f"{label.lower()}_report.pdf"
            )

            file_path.write_bytes(
                response.content
            )

            print("       Saved:", file_path)

            check(
                f"{label} PDF file saved locally",
                file_path.stat().st_size > 500
            )

    # Report count verification

    response = user.get(
        BASE + "/reports",
        timeout=30
    )

    response.raise_for_status()

    after = response.json()["result"]["total"]

    check(
        "All three report records saved in database",
        after == before + 3
        and len(generated_reports) == 3
    )

    check(
        "Unique report numbers generated",
        len({
            report["report_number"]
            for report in generated_reports
        }) == 3
    )

    # Admin permissions

    response = user.get(
        BASE + "/admin/reports",
        timeout=30
    )

    check(
        "Normal user admin report access blocked",
        response.status_code == 403
    )

    response = admin.get(
        BASE + "/admin/reports",
        timeout=30
    )

    check(
        "Administrator can view reports",
        response.status_code == 200
    )

    if generated_reports:

        report_id = generated_reports[0]["id"]

        response = guest.get(
            BASE + f"/reports/{report_id}/download",
            timeout=30
        )

        check(
            "Unauthenticated PDF download blocked",
            response.status_code == 401
        )

        response = admin.get(
            BASE + f"/reports/{report_id}/download",
            timeout=30
        )

        check(
            "Private report ownership enforced",
            response.status_code == 404
        )

        response = user.get(
            BASE
            + f"/admin/reports/{report_id}/download",
            timeout=30
        )

        check(
            "Normal user admin download blocked",
            response.status_code == 403
        )

        response = admin.get(
            BASE
            + f"/admin/reports/{report_id}/download",
            timeout=60
        )

        check(
            "Authorized administrator PDF download",
            valid_pdf(response)
        )

        check(
            "Sensitive PDF caching disabled",
            "no-store" in response.headers.get(
                "Cache-Control", ""
            )
        )

    response = user.get(
        BASE + "/reports/999999999/download",
        timeout=30
    )

    check(
        "Nonexistent report download rejected",
        response.status_code == 404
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

    print("\n===== FINAL TEST SUMMARY =====")
    print("Total tests:", passed + failed)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:
        print("ALL PDF REPORT TESTS PASSED")
    else:
        print("PDF REPORT REVIEW REQUIRED")