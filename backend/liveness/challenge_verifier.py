
import time
import numpy as np

from challenge_generator import ChallengeGenerator
from blink_detector import BlinkDetector
from mouth_detector import MouthDetector
from eye_closure_detector import EyeClosureDetector
from head_pose_detector import HeadPoseDetector
from head_movement_challenge import HeadMovementChallenge
from vertical_head_challenge import VerticalHeadChallenge


class ChallengeVerifier:

    def __init__(self):

        self.generator = ChallengeGenerator()
        self.head_pose = HeadPoseDetector()

        self.max_frame_gap = 1.25

        self.reset()

    def reset(self):

        self.session = self.generator.generate_challenges(
            count=7
        )

        self.challenges = self.session["challenges"]

        self.current_index = 0
        self.active_detector = None

        self.status = "WAITING"
        self.message = "Look straight at the camera"

        self.challenge_started = None
        self.last_frame_at = None
        self.wait_started = time.monotonic()

        self.session["status"] = "PENDING"

        print("\n===== NEW LIVENESS SESSION =====")

    @property
    def completed_count(self):

        return self.current_index

    @property
    def total_challenges(self):

        return len(self.challenges)

    @property
    def current_challenge(self):

        if self.current_index >= len(self.challenges):
            return None

        return self.challenges[self.current_index]

    @property
    def remaining_time(self):

        challenge = self.current_challenge

        if challenge is None:
            return 0.0

        if self.status != "RUNNING":
            return 0.0

        return max(
            0.0,
            challenge["timeout"] -
            (time.monotonic() - self.challenge_started)
        )

    def start_challenge(self):

        challenge = self.current_challenge

        challenge_type = challenge["type"]

        if challenge_type == "BLINK":

            self.active_detector = BlinkDetector()

            self.active_detector.target_blinks = (
                challenge["target"]
            )

        elif challenge_type == "MOUTH":

            self.active_detector = MouthDetector()

        elif challenge_type == "EYE_CLOSURE":

            self.active_detector = EyeClosureDetector()

            self.active_detector.required_duration = (
                challenge["duration"]
            )

        elif challenge_type in (
            "HEAD_LEFT", "HEAD_RIGHT"
        ):

            direction = challenge_type.split("_")[1]
            self.active_detector = HeadMovementChallenge(fixed_direction=direction)

        elif challenge_type in (
            "HEAD_UP", "HEAD_DOWN"
        ):

            direction = challenge_type.split("_")[1]
            self.active_detector = VerticalHeadChallenge(fixed_direction=direction)

        else:

            raise ValueError(
                "Unsupported challenge type"
            )

        challenge["status"] = "RUNNING"

        self.challenge_started = time.monotonic()

        self.status = "RUNNING"
        self.session["status"] = "RUNNING"

        self.message = challenge["instruction"]

        print(
            f"\nChallenge "
            f"{self.current_index + 1}/"
            f"{self.total_challenges}"
        )

        print(self.message)

    def fail(self, reason):

        self.status = "FAILED"
        self.session["status"] = "FAILED"

        challenge = self.current_challenge

        if challenge is not None:
            challenge["status"] = "FAILED"

        self.message = reason

        self.active_detector = None

        print("\nLIVENESS VERIFICATION FAILED!")
        print("Reason:", reason)

    def pass_challenge(self):

        self.current_challenge["status"] = "PASSED"

        print(
            "Challenge passed:",
            self.current_challenge["type"]
        )

        self.current_index += 1

        if self.current_index >= self.total_challenges:

            self.status = "PASSED"
            self.session["status"] = "PASSED"

            self.message = "ALL GESTURE CHALLENGES PASSED"

            self.active_detector = None

            print("\n===== FINAL RESULT =====")
            print("GESTURE VERIFICATION PASSED!")
            print(
                f"Completed: "
                f"{self.completed_count}/"
                f"{self.total_challenges}"
            )

        else:

            self.start_challenge()

    def update(self, result, width, height):

        if self.status in ("PASSED", "FAILED"):
            return

        now = time.monotonic()

        face_count = len(result.face_landmarks)

        if face_count > 1:

            self.fail("Multiple faces detected")
            return

        if self.status == "WAITING":

            if now - self.wait_started > 20:

                self.fail("Face detection timeout")
                return

            if face_count != 1:

                self.message = "Keep one face visible"
                return

            self.last_frame_at = now
            self.start_challenge()

            return

        if self.remaining_time <= 0:

            self.fail("Challenge timeout")
            return

        if face_count != 1:

            self.fail("Face tracking lost")
            return

        if (
            self.last_frame_at is not None
            and now - self.last_frame_at >
            self.max_frame_gap
        ):

            self.fail("Camera frame gap detected")
            return

        self.last_frame_at = now

        challenge_type = self.current_challenge["type"]

        detector = self.active_detector

        if challenge_type == "BLINK":

            left, right = detector.update(result)

            if left is None or right is None:

                self.fail("Eye tracking unavailable")
                return

            self.message = (
                f"Blink: {detector.blink_count}/"
                f"{detector.target_blinks}"
            )

        elif challenge_type == "MOUTH":

            jaw_score = detector.update(result)

            if jaw_score is None:

                self.fail("Mouth tracking unavailable")
                return

            instructions = {
                "WAIT_CLOSED": "Close your mouth first",
                "WAIT_OPEN": "Open your mouth",
                "HOLD_OPEN": "Keep your mouth open",
                "WAIT_CLOSE": "Close your mouth",
                "PASSED": "Mouth challenge passed"
            }

            self.message = instructions.get(
                detector.state,
                "Open and close your mouth"
            )

        elif challenge_type == "EYE_CLOSURE":

            left, right = detector.update(
                result, width, height
            )

            if left is None or right is None:

                self.fail("Eye landmarks unavailable")
                return

            if detector.state == "WAIT_OPEN":

                self.message = "Open your eyes first"

            elif detector.state == "WAIT_CLOSE":

                self.message = "Close your eyes for 5 seconds"

            elif detector.state == "HOLD_CLOSED":

                self.message = (
                    f"Keep eyes closed: "
                    f"{detector.elapsed:.1f}/5.0 sec"
                )

            elif detector.state == "WAIT_REOPEN":

                self.message = "Now open your eyes"

        elif challenge_type.startswith("HEAD_"):

            pose = self.head_pose.estimate_pose(result)

            if pose is None or not np.isfinite(pose).all():

                self.fail("Head tracking unavailable")
                return

            expected_directions = list(
                detector.challenges
            )

            detector.update(pose)

            if detector.challenges != expected_directions:

                self.fail("Head challenge reset detected")
                return

            self.message = detector.message

        if self.remaining_time <= 0:

            self.fail("Challenge timeout")
            return

        if detector.completed:

            self.pass_challenge()


if __name__ == "__main__":

    verifier = ChallengeVerifier()

    print("Challenge verifier initialized successfully")
    print("Total challenges:", verifier.total_challenges)
    print("Status:", verifier.status)
    print("Supported gestures: 7")
    print("INITIALIZATION TEST COMPLETED!")
