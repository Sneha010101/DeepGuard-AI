import requests
import getpass
import json

from datetime import date, timedelta

BASE = "http://127.0.0.1:5000/api"

ADMIN_EMAIL = "admin@deepguard.example"
USER_EMAIL = "test@deepguard.example"

admin = requests.Session()
user = requests.Session()
guest = requests.Session()

passed = 0
failed = 0

endpoints = [
    "overview",
    "detections",
    "verifications",
    "reports",
    "trends",
    "security",
    "recent"
]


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


def analytics(endpoint, params=None):

    return admin.get(
        BASE + "/admin/analytics/" + endpoint,
        params=params,
        timeout=30
    )


admin_password = getpass.getpass(
    "Enter admin password: "
)

user_password = getpass.getpass(
    "Enter test user password: "
)

print("\n===== ADMIN ANALYTICS TEST =====\n")

try:

    # =================================
    # 1. AUTHENTICATION
    # =================================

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

    # =================================
    # 2. SECURITY TESTING
    # =================================

    print("\n--- Access Control ---\n")

    for endpoint in endpoints:

        url = (
            BASE + "/admin/analytics/" + endpoint
        )

        response = guest.get(
            url,
            timeout=30
        )

        check(
            f"Guest blocked from {endpoint}",
            response.status_code == 401
        )

        response = user.get(
            url,
            timeout=30
        )

        check(
            f"Normal user blocked from {endpoint}",
            response.status_code == 403
        )

    # =================================
    # 3. ALL ANALYTICS ENDPOINTS
    # =================================

    print("\n--- Analytics API Testing ---\n")

    results = {}

    for endpoint in endpoints:

        response = analytics(endpoint)

        if check(
            f"Admin {endpoint} API accessible",
            response.status_code == 200
        ):

            results[endpoint] = (
                response.json()["result"]
            )

        else:

            print(
                "HTTP status:",
                response.status_code
            )

    if len(results) != len(endpoints):
        raise RuntimeError(
            "One or more analytics APIs failed"
        )

    # =================================
    # 4. OVERVIEW COUNTS
    # =================================

    overview = results["overview"]

    users = overview["users"]

    check(
        "User status counts consistent",
        users["total"] == (
            users["active"]
            + users["blocked"]
            + users["deactivated"]
        )
    )

    check(
        "Administrator account exists",
        overview["administrators"] >= 1
    )

    # =================================
    # 5. DETECTION ANALYTICS
    # =================================

    detections = results["detections"]

    check(
        "Detection total matches overview",
        detections["total"]
        == overview["total_detections"]
    )

    check(
        "Detection categories count consistent",
        sum(detections["by_type"].values())
        == detections["total"]
    )

    check(
        "Prediction counts consistent",
        sum(detections["by_prediction"].values())
        == detections["total"]
    )

    model_counts = (
        detections["individual_model_predictions"]
    )

    check(
        "Deepfake model results available",
        sum(
            model_counts["deepfake"].values()
        ) > 0
    )

    check(
        "Synthetic model results available",
        sum(
            model_counts["synthetic"].values()
        ) > 0
    )

    # =================================
    # 6. VERIFICATION ANALYTICS
    # =================================

    verification = results["verifications"]

    check(
        "Verification total matches overview",
        verification["total"]
        == overview["total_verifications"]
    )

    check(
        "Verification status counts consistent",
        sum(
            verification["by_status"].values()
        ) == verification["total"]
    )

    completed = (
        verification["verified"]
        + verification["rejected"]
    )

    expected_rate = (
        round(
            verification["verified"]
            / completed * 100,
            2
        )
        if completed else 0
    )

    check(
        "Verification pass rate calculated correctly",
        verification["verification_pass_rate"]
        == expected_rate
    )

    # =================================
    # 7. REPORT ANALYTICS
    # =================================

    reports = results["reports"]

    check(
        "Report total matches overview",
        reports["total"]
        == overview["total_reports"]
    )

    check(
        "Report type counts consistent",
        sum(reports["by_type"].values())
        == reports["total"]
    )

    check(
        "Report categories count consistent",
        reports["image_reports"]
        + reports["video_reports"]
        + reports["verification_reports"]
        == reports["total"]
    )

    # =================================
    # 8. ACTIVITY TRENDS
    # =================================

    print("\n--- Activity Trends ---\n")

    for days in [7, 30, 90]:

        response = analytics(
            "trends",
            params={"days": days}
        )

        if check(
            f"{days}-day trends accessible",
            response.status_code == 200
        ):

            trend = response.json()["result"]
            items = trend["items"]

            check(
                f"{days}-day trend length correct",
                len(items) == days
            )

            dates = [
                date.fromisoformat(item["date"])
                for item in items
            ]

            check(
                f"{days}-day dates continuous",
                len(dates) == days
                and all(
                    dates[i] - dates[i - 1]
                    == timedelta(days=1)
                    for i in range(1, len(dates))
                )
            )

            check(
                f"{days}-day counts valid",
                all(
                    type(item[key]) is int
                    and item[key] >= 0
                    for item in items
                    for key in [
                        "users",
                        "detections",
                        "verifications",
                        "reports"
                    ]
                )
            )

    response = analytics(
        "trends",
        params={"days": 999}
    )

    check(
        "Invalid trend range rejected",
        response.status_code == 400
    )

    # =================================
    # 9. SECURITY ANALYTICS
    # =================================

    security = results["security"]

    check(
        "Login event counts consistent",
        sum(
            security["login_event_types"].values()
        ) == security["total_login_events"]
    )

    check(
        "Login status counts consistent",
        sum(
            security["login_event_status"].values()
        ) == security["total_login_events"]
    )

    check(
        "Audit action counts consistent",
        sum(
            security["audit_actions"].values()
        ) == security["total_audit_events"]
    )

    check(
        "Blocked user count matches overview",
        security["blocked_users"]
        == users["blocked"]
    )

    # =================================
    # 10. RECENT ACTIVITY
    # =================================

    recent = results["recent"]

    for category in [
        "detections",
        "verifications",
        "reports"
    ]:

        check(
            f"Recent {category} limit correct",
            len(recent[category]) <= 10
        )

    # =================================
    # 11. SENSITIVE DATA PROTECTION
    # =================================

    def find_keys(value):

        keys = set()

        if isinstance(value, dict):

            for key, item in value.items():

                keys.add(key.lower())
                keys.update(find_keys(item))

        elif isinstance(value, list):

            for item in value:
                keys.update(find_keys(item))

        return keys

    forbidden = {
        "password",
        "password_hash",
        "token_hash",
        "frame_token",
        "secret_key",
        "login_id",
        "temporary_password"
    }

    check(
        "Sensitive credentials not exposed",
        not (
            find_keys(results) & forbidden
        )
    )

    # =================================
    # 12. ACTUAL DATABASE STATISTICS
    # =================================

    print("\n===== ACTUAL DASHBOARD DATA =====\n")

    print("Total users:", users["total"])
    print("Active users:", users["active"])
    print("Blocked users:", users["blocked"])
    print("Deactivated users:", users["deactivated"])

    print(
        "Administrators:",
        overview["administrators"]
    )

    print(
        "Total detections:",
        overview["total_detections"]
    )

    print(
        "Total verifications:",
        overview["total_verifications"]
    )

    print(
        "Total reports:",
        overview["total_reports"]
    )

    print("\nDetection categories:")

    print(json.dumps(
        detections["by_type"],
        indent=4
    ))

    print("\nIndividual model predictions:")

    print(json.dumps(
        model_counts,
        indent=4
    ))

    print("\nVerification outcomes:")

    print(json.dumps(
        verification["by_status"],
        indent=4
    ))

    print("\nReport categories:")

    print(json.dumps(
        reports["by_type"],
        indent=4
    ))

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
        print("ALL ADMIN ANALYTICS TESTS PASSED")
    else:
        print("ANALYTICS REVIEW REQUIRED")