import requests
import getpass
import io

from pathlib import Path
from PIL import Image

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

print("\n===== HISTORY MANAGEMENT TEST =====\n")

try:

    # 1. Unauthenticated access

    response = guest.get(
        BASE + "/history/detections",
        timeout=30
    )

    check(
        "Unauthenticated history access blocked",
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

    # 3. Normal user login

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

    # 4. User profile

    response = user.get(
        BASE + "/auth/me",
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    profile = data.get(
        "user",
        data.get("result", data)
    )

    user_id = profile["id"]

    # 5. Existing history

    response = user.get(
        BASE + "/history/detections",
        timeout=30
    )

    response.raise_for_status()

    before = response.json()["result"]["total"]

    check("User detection history accessible", True)

    print("Existing detection records:", before)

    # 6. Image detection and automatic saving

    image_path = Path("uploads/test.jpg")

    if not image_path.is_file():

        raise RuntimeError(
            "uploads/test.jpg not found"
        )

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
            data={"mode": "both"},
            timeout=300
        )

    if not check(
        "Dual-model image detection successful",
        response.status_code == 200
    ):
        raise RuntimeError("Image detection failed")

    result = response.json()["result"]

    history_id = result.get("history_id")

    check(
        "Image history ID generated",
        isinstance(history_id, int)
    )

    # 7. Verify saved record

    response = user.get(
        BASE + f"/history/detections/{history_id}",
        timeout=30
    )

    check(
        "Saved detection record accessible",
        response.status_code == 200
    )

    if response.status_code == 200:

        record = response.json()["result"]

        check(
            "Detection belongs to correct user",
            record["user_id"] == user_id
        )

        check(
            "Dual-model result stored correctly",
            record["detection_type"] == "image_both"
            and record["prediction"] == "MULTI_MODEL"
        )

    # 8. History count

    response = user.get(
        BASE + "/history/detections",
        timeout=30
    )

    response.raise_for_status()

    after = response.json()["result"]["total"]

    check(
        "Detection history count increased",
        after == before + 1
    )

    # 9. Admin history access blocked for normal user

    response = user.get(
        BASE + "/admin/history/detections",
        timeout=30
    )

    check(
        "Normal user admin history access blocked",
        response.status_code == 403
    )

    # 10. Cross-account history isolation

    response = admin.get(
        BASE + f"/history/detections/{history_id}",
        timeout=30
    )

    check(
        "Other account cannot access private history",
        response.status_code == 404
    )

    # 11. Administrator history

    response = admin.get(
        BASE + "/admin/history/detections",
        params={"user_id": user_id},
        timeout=30
    )

    check(
        "Administrator can view user detection history",
        response.status_code == 200
    )

    response = admin.get(
        BASE + f"/admin/history/detections/{history_id}",
        timeout=30
    )

    check(
        "Administrator can view detection details",
        response.status_code == 200
    )

    # 12. Video detection and automatic saving

    video_path = Path("uploads/real_video.mp4")

    if not video_path.is_file():

        raise RuntimeError(
            "uploads/real_video.mp4 not found"
        )

    with video_path.open("rb") as file:

        response = user.post(
            BASE + "/detect/video",
            files={
                "video": (
                    video_path.name,
                    file,
                    "video/mp4"
                )
            },
            timeout=600
        )

    check(
        "Video detection successful",
        response.status_code == 200
    )

    if response.status_code == 200:

        video_id = response.json()["result"].get(
            "history_id"
        )

        response = user.get(
            BASE + f"/history/detections/{video_id}",
            timeout=30
        )

        check(
            "Video history automatically saved",
            response.status_code == 200
            and response.json()["result"]["detection_type"]
            == "video"
        )

    # 13. Verification history

    response = user.get(
        BASE + "/history/verifications",
        timeout=30
    )

    check(
        "User verification history accessible",
        response.status_code == 200
    )

    response = admin.get(
        BASE + "/admin/history/verifications",
        timeout=30
    )

    check(
        "Admin verification history accessible",
        response.status_code == 200
    )

    # 14. Missing endpoint check

    response = admin.get(
        BASE + "/admin/history/verifications/999999999",
        timeout=30
    )

    try:
        body = response.json()
    except ValueError:
        body = {}

    check(
        "Admin verification detail endpoint registered",
        response.status_code == 404
        and body.get("message") == "History record not found"
    )

    # 15. Rejected verification history

    response = user.post(
        BASE + "/liveness/start",
        json={},
        timeout=60
    )

    if not check(
        "Live verification session started",
        response.status_code == 201
    ):
        raise RuntimeError("Verification start failed")

    state = response.json()["result"]
    session_id = state["session_id"]

    buffer = io.BytesIO()

    Image.new(
        "RGB",
        (640, 480),
        "black"
    ).save(buffer, format="JPEG")

    frame = buffer.getvalue()

    response = user.post(
        BASE + "/liveness/frame",
        data={
            "session_id": session_id,
            "sequence": state["next_sequence"],
            "frame_token": state["frame_token"]
        },
        files={
            "frame": (
                "blank.jpg",
                frame,
                "image/jpeg"
            )
        },
        timeout=30
    )

    response.raise_for_status()

    state = response.json()["result"]

    if state["status"] == "RUNNING":

        import time
        time.sleep(0.15)

        response = user.post(
            BASE + "/liveness/frame",
            data={
                "session_id": session_id,
                "sequence": state["next_sequence"],
                "frame_token": state["frame_token"]
            },
            files={
                "frame": (
                    "blank.jpg",
                    frame,
                    "image/jpeg"
                )
            },
            timeout=30
        )

        response.raise_for_status()

        state = response.json()["result"]

    check(
        "Invalid verification rejected",
        state["status"] == "REJECTED"
    )

    verification_id = state.get("history_id")

    check(
        "Rejected verification automatically saved",
        isinstance(verification_id, int)
    )

    if isinstance(verification_id, int):

        response = user.get(
            BASE + f"/history/verifications/{verification_id}",
            timeout=30
        )

        check(
            "Saved verification details accessible",
            response.status_code == 200
        )

        response = user.get(
            BASE + "/liveness/status",
            params={"session_id": session_id},
            timeout=30
        )

        check(
            "Duplicate verification record prevented",
            response.status_code == 200
            and response.json()["result"].get("history_id")
            == verification_id
        )

        response = admin.get(
            BASE
            + f"/admin/history/verifications/{verification_id}",
            timeout=30
        )

        check(
            "Admin can view saved verification details",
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

    print("\n===== FINAL TEST SUMMARY =====")
    print("Total tests:", passed + failed)
    print("Passed:", passed)
    print("Failed:", failed)

    if failed == 0:
        print("ALL HISTORY TESTS PASSED")
    else:
        print("HISTORY REVIEW REQUIRED")