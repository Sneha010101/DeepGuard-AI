
import cv2
import numpy as np

from face_landmarks import FacialLandmarkDetector
from challenge_verifier import ChallengeVerifier


WINDOW_NAME = "DeepGuard AI - Live Verification"

BACKGROUND = (36, 21, 11)
WHITE = (255, 255, 255)
TEAL = (191, 212, 45)
GREEN = (80, 220, 80)
RED = (70, 70, 255)
YELLOW = (0, 220, 255)


def draw_interface(frame, verifier, face_count):

    height, width = frame.shape[:2]

    panel = np.full(
        (270, width, 3),
        BACKGROUND,
        dtype=np.uint8
    )

    if verifier.status == "PASSED":

        color = GREEN
        status_text = "GESTURE VERIFICATION PASSED"

    elif verifier.status == "FAILED":

        color = RED
        status_text = "VERIFICATION FAILED"

    elif verifier.status == "RUNNING":

        color = TEAL
        status_text = "VERIFICATION IN PROGRESS"

    else:

        color = YELLOW
        status_text = "WAITING FOR FACE"

    challenge = verifier.current_challenge

    if (
        challenge is not None
        and verifier.status == "RUNNING"
    ):

        instruction = challenge["instruction"]

        challenge_number = (
            f"Challenge: {verifier.current_index + 1}/"
            f"{verifier.total_challenges}"
        )

        timer_text = (
            f"Time remaining: "
            f"{verifier.remaining_time:.1f} sec"
        )

    else:

        instruction = "Follow the instructions"

        challenge_number = (
            f"Completed: {verifier.completed_count}/"
            f"{verifier.total_challenges}"
        )

        timer_text = "Timer inactive"

    if face_count == 1:

        face_status = "Single face detected"

    elif face_count == 0:

        face_status = "No face detected"

    else:

        face_status = "Multiple faces detected"

    lines = [
        ("DEEPGUARD AI - LIVE VERIFICATION", TEAL),
        (status_text, color),
        (challenge_number, WHITE),
        (instruction, WHITE),
        (verifier.message, color),
        (timer_text, WHITE),
        (face_status, WHITE)
    ]

    for index, (line, line_color) in enumerate(lines):

        cv2.putText(
            panel,
            line,
            (15, 26 + index * 29),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            line_color,
            1,
            cv2.LINE_AA
        )

    progress = (
        verifier.completed_count /
        verifier.total_challenges
    )

    cv2.rectangle(
        panel,
        (15, 220),
        (width - 15, 233),
        (65, 65, 65),
        -1
    )

    if progress > 0:

        cv2.rectangle(
            panel,
            (15, 220),
            (
                15 + int((width - 30) * progress),
                233
            ),
            GREEN,
            -1
        )

    cv2.putText(
        panel,
        "R: Restart | Q: Exit",
        (15, 257),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        WHITE,
        1,
        cv2.LINE_AA
    )

    display = np.vstack([panel, frame])

    return display


def main():

    detector = FacialLandmarkDetector()

    camera = None
    verifier = None

    try:

        camera = cv2.VideoCapture(
            0, cv2.CAP_DSHOW
        )

        if not camera.isOpened():

            raise RuntimeError(
                "Unable to open webcam"
            )

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH, 640
        )

        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT, 480
        )

        cv2.namedWindow(
            WINDOW_NAME,
            cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            WINDOW_NAME, 640, 750
        )

        print("\n===== DEEPGUARD AI =====")
        print("COMBINED LIVE GESTURE VERIFICATION")
        print("Follow the instructions on screen.")
        print("R - Restart verification")
        print("Q - Exit")

        verifier = ChallengeVerifier()

        while True:

            success, frame = camera.read()

            if not success:

                if verifier.status in (
                    "WAITING", "RUNNING"
                ):

                    verifier.fail(
                        "Camera frame unavailable"
                    )

                break

            height, width = frame.shape[:2]

            result = detector.detect(frame)

            face_count = len(
                result.face_landmarks
            )

            verifier.update(
                result,
                width,
                height
            )

            frame = detector.draw_landmarks(
                frame, result
            )

            display = draw_interface(
                frame,
                verifier,
                face_count
            )

            cv2.imshow(
                WINDOW_NAME,
                display
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                if verifier.status in (
                    "WAITING", "RUNNING"
                ):

                    verifier.fail(
                        "Verification cancelled"
                    )

                break

            elif key == ord("r"):

                verifier.reset()

            if cv2.getWindowProperty(
                WINDOW_NAME,
                cv2.WND_PROP_VISIBLE
            ) < 1:

                if verifier.status in (
                    "WAITING", "RUNNING"
                ):

                    verifier.fail(
                        "Verification window closed"
                    )

                break

    finally:

        if camera is not None:
            camera.release()

        detector.close()

        cv2.destroyAllWindows()

        print("\n===== SESSION SUMMARY =====")

        if verifier is not None:

            print("Final status:", verifier.status)

            print(
                "Completed challenges:",
                f"{verifier.completed_count}/"
                f"{verifier.total_challenges}"
            )

            for challenge in verifier.challenges:

                print(
                    challenge["type"],
                    "-",
                    challenge["status"]
                )

        print("\nLIVE VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
