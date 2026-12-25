import sys
import time
from pathlib import Path

import cv2
import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "liveness"))

from challenge_verifier import ChallengeVerifier
from face_landmarks import FacialLandmarkDetector
from anti_spoofing.anti_spoof_engine import AntiSpoofEngine


class VerificationController:

    def __init__(self, engine):

        self.engine = engine

        self.reset()

    def reset(self):

        self.gesture_verifier = ChallengeVerifier()

        self.session_id = (
            self.gesture_verifier.session["session_id"]
        )

        self.stage = "PHOTO"  # DeepGuard face-first flow
        self.status = "RUNNING"

        self.message = "Look at the camera for the initial real-face check"

        self.photo_status = "RUNNING"
        self.photo_face_seen = False
        self.video_status = "PENDING"

        self.live_score = 0.0
        self.spoof_score = 0.0

        self.live_count = 0
        self.spoof_count = 0

        self.first_live_at = None
        self.stage_started = time.monotonic()

        self.last_analysis = None
        self.last_frame_at = None

        print("\nNEW COMPLETE VERIFICATION SESSION")

    def fail(self, reason):

        if self.status != "RUNNING":
            return

        if self.stage == "GESTURES":

            if self.gesture_verifier.status != "FAILED":
                self.gesture_verifier.fail(reason)

        elif self.stage == "PHOTO":

            self.photo_status = "FAILED"

        elif self.stage == "VIDEO":

            self.video_status = "FAILED"

        self.status = "REJECTED"
        self.message = reason

        print("\nVERIFICATION REJECTED")
        print("Reason:", reason)

    def start_stage(self, stage):

        self.stage = stage

        self.stage_started = time.monotonic()

        self.last_analysis = None

        self.live_count = 0
        self.spoof_count = 0

        self.first_live_at = None

        self.live_score = 0.0
        self.spoof_score = 0.0

        if stage == "PHOTO":

            self.photo_status = "RUNNING"

            self.message = (
                "Keep your face straight and visible"
            )

        elif stage == "GESTURES":
            # The initial anti-spoof check takes time. Start the gesture clock now,
            # preserving the session ID and the already generated challenges.
            self.gesture_verifier.wait_started = time.monotonic()
            self.message = "Initial live-face check passed. Look straight at the camera."

        elif stage == "VIDEO":

            self.video_status = "RUNNING"

            self.message = (
                "Keep looking at the camera naturally"
            )

        print("\nSTARTING STAGE:", stage)

    def update(self, frame, landmarks):

        if self.status != "RUNNING":
            return

        now = time.monotonic()

        height, width = frame.shape[:2]

        face_count = len(landmarks.face_landmarks)

        if face_count > 1:

            self.fail("Multiple faces detected")
            return

        if (
            self.last_frame_at is not None
            and now - self.last_frame_at > 1.25
        ):

            self.fail("Camera frame gap detected")
            return

        self.last_frame_at = now

        if self.stage == "GESTURES":

            self.gesture_verifier.update(
                landmarks,
                width,
                height
            )

            self.message = (
                self.gesture_verifier.message
            )

            if self.gesture_verifier.status == "FAILED":

                self.fail(self.message)

            elif self.gesture_verifier.status == "PASSED":

                self.start_stage("VIDEO")

            return

        timeout = (
            20 if self.stage == "PHOTO" else 30
        )

        if face_count != 1:
            if (self.stage == "PHOTO" and not self.photo_face_seen
                    and now - self.stage_started < timeout):
                self.message = "Position one face in front of the camera"
                return
            self.fail("Face detection timeout" if self.stage == "PHOTO"
                      and not self.photo_face_seen else "Face tracking lost")
            return

        if self.stage == "PHOTO":
            self.photo_face_seen = True

        if now - self.stage_started > timeout:

            self.fail("Anti-spoofing timeout")
            return

        if (
            self.last_analysis is not None
            and now - self.last_analysis < 0.5
        ):

            return

        self.last_analysis = now

        try:

            result = self.engine.analyze(frame)

        except Exception as error:

            print("Engine error:", error)

            self.fail("Anti-spoofing analysis failed")
            return

        now = time.monotonic()

        if now - self.stage_started > timeout:

            self.fail("Anti-spoofing timeout")
            return

        prediction = result["status"]

        if prediction not in (
            "LIVE", "SPOOF", "UNCERTAIN"
        ):

            self.fail(prediction)
            return

        self.live_score = result["live_score"]
        self.spoof_score = result["spoof_score"]

        if prediction == "LIVE":

            if self.live_count == 0:

                self.first_live_at = now

            self.live_count += 1
            self.spoof_count = 0

        elif prediction == "SPOOF":

            self.spoof_count += 1
            self.live_count = 0
            self.first_live_at = None

        else:

            self.live_count = 0
            self.spoof_count = 0
            self.first_live_at = None

        if self.spoof_count >= 3:

            self.fail("Spoofing attempt detected")
            return

        required = (
            5 if self.stage == "PHOTO" else 10
        )

        self.message = (
            f"{prediction} | "
            f"Live checks: {self.live_count}/{required}"
        )

        print(
            self.stage,
            "|", prediction,
            "| Live:", round(self.live_score * 100, 2),
            "| Spoof:", round(self.spoof_score * 100, 2),
            "| Progress:", f"{self.live_count}/{required}"
        )

        duration = (
            0 if self.first_live_at is None
            else now - self.first_live_at
        )

        if self.stage == "PHOTO":

            if self.live_count >= 5 and duration >= 2:

                self.photo_status = "PASSED"

                print("PHOTO ANTI-SPOOFING PASSED")

                self.start_stage("GESTURES")

        elif self.stage == "VIDEO":

            if (
                self.live_count >= 10 and duration >= 4.5
                and self.photo_status == "PASSED"
                and self.gesture_verifier.status == "PASSED"
                and self.gesture_verifier.completed_count == 7
                and self.gesture_verifier.total_challenges == 7
            ):

                self.video_status = "PASSED"

                self.status = "VERIFIED"
                self.stage = "COMPLETED"

                self.message = (
                    "All verification stages passed"
                )

                print("\nVERIFICATION SUCCESSFUL")

    def get_result(self):

        return {

            "session_id": self.session_id,

            "status": self.status,

            "stage": self.stage,

            "message": self.message,

            "gestures_completed": (
                self.gesture_verifier.completed_count
            ),

            "total_gestures": (
                self.gesture_verifier.total_challenges
            ),

            "photo_status": self.photo_status,

            "video_status": self.video_status,

            "live_score": round(
                self.live_score * 100, 2
            ),

            "spoof_score": round(
                self.spoof_score * 100, 2
            )
        }


def draw_interface(frame, controller):

    width = frame.shape[1]

    panel = np.full(
        (290, width, 3),
        (36, 21, 11),
        dtype=np.uint8
    )

    color = (0, 220, 220)

    if controller.status == "VERIFIED":

        color = (0, 220, 0)

    elif controller.status == "REJECTED":

        color = (0, 0, 255)

    instruction = controller.message

    challenge = (
        controller.gesture_verifier.current_challenge
    )

    if (
        controller.stage == "GESTURES"
        and challenge is not None
        and controller.status == "RUNNING"
    ):

        instruction = challenge["instruction"]

    lines = [

        "DEEPGUARD AI - COMPLETE VERIFICATION",

        f"Status: {controller.status}",

        f"Stage: {controller.stage}",

        (
            f"Gestures: "
            f"{controller.gesture_verifier.completed_count}/{controller.gesture_verifier.total_challenges}"
        ),

        instruction,

        controller.message,

        f"Photo check: {controller.photo_status}",

        f"Video check: {controller.video_status}",

        "R: Restart | Q: Exit"
    ]

    for index, line in enumerate(lines):

        cv2.putText(
            panel,
            line,
            (12, 25 + index * 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            color if index == 1 else (255, 255, 255),
            1,
            cv2.LINE_AA
        )

    return np.vstack([panel, frame])


def main():

    engine = AntiSpoofEngine()

    detector = FacialLandmarkDetector()

    camera = None
    controller = None

    window = "DeepGuard AI - Complete Verification"

    try:

        camera = cv2.VideoCapture(
            0, cv2.CAP_DSHOW
        )

        if not camera.isOpened():

            raise RuntimeError("Camera unavailable")

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH, 640
        )

        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT, 480
        )

        controller = VerificationController(engine)

        cv2.namedWindow(
            window, cv2.WINDOW_NORMAL
        )

        cv2.resizeWindow(
            window, 640, 770
        )

        while True:

            success, frame = camera.read()

            if not success:

                controller.fail("Camera unavailable")
                break

            landmarks = detector.detect(frame)

            controller.update(
                frame, landmarks
            )

            display_frame = detector.draw_landmarks(
                frame.copy(),
                landmarks
            )

            display = draw_interface(
                display_frame,
                controller
            )

            cv2.imshow(window, display)

            key = cv2.waitKey(1) & 0xFF

            if key in (ord("q"), ord("Q")):

                controller.fail("Verification cancelled")
                break

            elif key in (ord("r"), ord("R")):

                controller.reset()

            if cv2.getWindowProperty(
                window, cv2.WND_PROP_VISIBLE
            ) < 1:

                controller.fail("Window closed")
                break

    finally:

        if camera is not None:

            camera.release()

        detector.close()

        cv2.destroyAllWindows()

        if controller is not None:

            controller.fail("Verification interrupted")

            print("\n===== FINAL SESSION SUMMARY =====")

            for key, value in (
                controller.get_result().items()
            ):

                print(f"{key}: {value}")


if __name__ == "__main__":

    main()