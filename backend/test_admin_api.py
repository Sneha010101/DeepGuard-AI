import getpass
import requests

BASE_URL = "http://127.0.0.1:5000"

ADMIN_EMAIL = "admin@deepguard.example"
USER_EMAIL = "test@deepguard.example"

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


def login(email, password):

    client = requests.Session()

    response = client.get(
        BASE_URL + "/api/auth/csrf",
        timeout=30
    )

    response.raise_for_status()

    token = response.json()["csrf_token"]

    response = client.post(
        BASE_URL + "/api/auth/login",
        json={
            "email": email,
            "password": password
        },
        headers={
            "X-CSRFToken": token
        },
        timeout=30
    )

    if response.status_code != 200:

        raise RuntimeError(
            f"Login failed for {email}: "
            f"{response.status_code}"
        )

    data = response.json()

    client.headers.update({
        "X-CSRFToken": data["csrf_token"]
    })

    return client, data["user"]


admin_password = getpass.getpass(
    "Enter admin password: "
)

user_password = getpass.getpass(
    "Enter test user password: "
)

print("\n===== ADMIN SECURITY TEST =====\n")

admin = None
user_id = None
original = None
modified = False


try:

    # 1. Unauthenticated access

    response = requests.get(
        BASE_URL + "/api/admin/users",
        timeout=30
    )

    check(
        "Unauthenticated admin access blocked",
        response.status_code == 401
    )

    # 2. Admin login

    admin, admin_data = login(
        ADMIN_EMAIL,
        admin_password
    )

    check(
        "Administrator login",
        admin_data["role"] == "admin"
    )

    # 3. Normal user login

    user, user_data = login(
        USER_EMAIL,
        user_password
    )

    user_id = user_data["id"]

    check(
        "Normal user login",
        user_data["role"] == "user"
    )

    # 4. Normal user restrictions

    response = user.get(
        BASE_URL + "/api/admin/users",
        timeout=30
    )

    check(
        "Normal user admin access blocked",
        response.status_code == 403
    )

    # 5. Admin dashboard

    response = admin.get(
        BASE_URL + "/api/admin/dashboard",
        timeout=30
    )

    check(
        "Admin dashboard accessible",
        response.status_code == 200
    )

    # 6. View users

    response = admin.get(
        BASE_URL + "/api/admin/users",
        timeout=30
    )

    check(
        "Registered users accessible",
        response.status_code == 200
    )

    # 7. Search user

    response = admin.get(
        BASE_URL + "/api/admin/users",
        params={"search": USER_EMAIL},
        timeout=30
    )

    check(
        "User search working",
        response.status_code == 200
        and any(
            item["id"] == user_id
            for item in response.json()
            ["result"]["users"]
        )
    )

    # 8. User details

    url = BASE_URL + f"/api/admin/users/{user_id}"

    response = admin.get(url, timeout=30)

    response.raise_for_status()

    original = response.json()["result"]["user"]

    check(
        "Individual user details accessible",
        original["id"] == user_id
    )

    # 9. Sensitive information protection

    check(
        "Password hash not exposed",
        "password_hash" not in original
    )

    # 10. CSRF protection

    response = admin.patch(
        url,
        json={"name": "Unauthorized Change"},
        headers={"X-CSRFToken": ""},
        timeout=30
    )

    check(
        "Missing CSRF blocked",
        response.status_code == 400
    )

    # 11. Role escalation protection

    response = admin.patch(
        url,
        json={"role": "admin"},
        timeout=30
    )

    check(
        "Unauthorized role modification blocked",
        response.status_code == 400
    )

    # 12. Edit user

    modified = True

    response = admin.patch(
        url,
        json={"name": "DeepGuard Security Test"},
        timeout=30
    )

    check(
        "Admin can edit user",
        response.status_code == 200
        and response.json()["result"]["name"]
        == "DeepGuard Security Test"
    )

    # 13. Block user

    response = admin.patch(
        url + "/status",
        json={"status": "blocked"},
        timeout=30
    )

    check(
        "Admin can block user",
        response.status_code == 200
        and response.json()["result"]["user"]["status"]
        == "blocked"
    )

    # 14. Existing session revoked

    response = user.get(
        BASE_URL + "/api/auth/me",
        timeout=30
    )

    check(
        "Blocked user session revoked",
        response.status_code == 401
    )

    # 15. Blocked login denied

    blocked_client = requests.Session()

    token = blocked_client.get(
        BASE_URL + "/api/auth/csrf",
        timeout=30
    ).json()["csrf_token"]

    response = blocked_client.post(
        BASE_URL + "/api/auth/login",
        json={
            "email": USER_EMAIL,
            "password": user_password
        },
        headers={"X-CSRFToken": token},
        timeout=30
    )

    check(
        "Blocked account login denied",
        response.status_code == 403
    )

    # 16. Unblock user

    response = admin.patch(
        url + "/status",
        json={"status": "active"},
        timeout=30
    )

    check(
        "Admin can unblock user",
        response.status_code == 200
        and response.json()["result"]["user"]["status"]
        == "active"
    )

    # 17. Old session remains invalid

    response = user.get(
        BASE_URL + "/api/auth/me",
        timeout=30
    )

    check(
        "Old session remains revoked after unblock",
        response.status_code == 401
    )

    # 18. Fresh login

    fresh_user, fresh_data = login(
        USER_EMAIL,
        user_password
    )

    check(
        "Unblocked user can login again",
        fresh_data["status"] == "active"
    )

    # 19. Protect administrator account

    response = admin.patch(
        BASE_URL
        + f"/api/admin/users/{admin_data['id']}/status",
        json={"status": "blocked"},
        timeout=30
    )

    check(
        "Administrator account protected",
        response.status_code == 403
    )

    # 20. Login activity

    response = admin.get(
        BASE_URL + "/api/admin/login-activity",
        timeout=30
    )

    check(
        "Login activity recorded",
        response.status_code == 200
        and any(
            item["user_id"] == user_id
            and item["event_type"] == "LOGIN"
            for item in response.json()
            ["result"]["activities"]
        )
    )

    # 21. Audit logs

    response = admin.get(
        BASE_URL + "/api/admin/audit-logs",
        timeout=30
    )

    check(
        "Admin audit logs recorded",
        response.status_code == 200
        and any(
            item["target_user_id"] == user_id
            and item["action"] == "USER_STATUS_CHANGED"
            for item in response.json()["result"]["logs"]
        )
    )

    # 22. Logout and cookie replay protection

    old_cookie = fresh_user.cookies.copy()

    response = fresh_user.post(
        BASE_URL + "/api/auth/logout",
        timeout=30
    )

    replay = requests.Session()
    replay.cookies.update(old_cookie)

    replay_response = replay.get(
        BASE_URL + "/api/auth/me",
        timeout=30
    )

    check(
        "Logged-out cookie replay blocked",
        response.status_code == 200
        and replay_response.status_code == 401
    )


except Exception as error:

    failed += 1
    print("[ERROR]", error)


finally:

    if admin and original and modified:

        print("\nRestoring original test user details...")

        try:

            response = admin.patch(
                BASE_URL + f"/api/admin/users/{user_id}",
                json={"name": original["name"]},
                timeout=30
            )

            response.raise_for_status()

            response = admin.patch(
                BASE_URL
                + f"/api/admin/users/{user_id}/status",
                json={"status": original["status"]},
                timeout=30
            )

            response.raise_for_status()

            print("[PASS] Original user details restored")

        except Exception as error:

            failed += 1
            print("[ERROR] Restore failed:", error)

    if admin:

        try:
            admin.post(
                BASE_URL + "/api/auth/logout",
                timeout=30
            )

        except requests.RequestException:
            print("[WARNING] Admin logout failed")


print("\n===== FINAL TEST SUMMARY =====")
print("Total tests:", passed + failed)
print("Passed:", passed)
print("Failed:", failed)

if passed == 22 and failed == 0:

    print("ALL ADMIN SECURITY TESTS PASSED")

else:

    print("SECURITY TEST REVIEW REQUIRED")