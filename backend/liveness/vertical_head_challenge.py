
import cv2
import time
import secrets
import numpy as np

from face_landmarks import FacialLandmarkDetector
from head_pose_detector import HeadPoseDetector


class VerticalHeadChallenge:

    def __init__(self, fixed_direction=None):

        # DeepGuard web head timing fix
        if fixed_direction is not None and fixed_direction not in ('UP', 'DOWN'):
            raise ValueError('Invalid head direction')
        self.fixed_direction = fixed_direction

        self.turn_threshold = 15.0
        self.center_threshold = 8.0
        self.hold_duration = 0.5
        self.max_frame_gap = 1.25
        self.max_hold_gap = 0.5
        self.timeout = 45.0

        self.direction_sign = {
            "UP": -1,
            "DOWN": 1
        }

        self.reset()

    def reset(self):

        self.challenges = (
            ["UP", "DOWN"]
            if secrets.randbelow(2) == 0
            else ["DOWN", "UP"]
        )

        if self.fixed_direction is not None:
            self.challenges = [self.fixed_direction]

        self.current_index = 0
        self.state = "CALIBRATE"

        self.baseline = None
        self.calibration_samples = []

        self.hold_started = None
        self.last_frame_at = None
        self.started_at = None

        self.relative_pitch = 0.0
        self.completed = False

        self.message = "Look straight at the camera"

    def show_instruction(self):

        direction = self.challenges[self.current_index]

        self.message = f"Slowly look {direction}"

        print(f"\nChallenge {self.current_index + 1}/{len(self.challenges)}")
        print(self.message)

    def update(self, pose):

        now = time.monotonic()

        if pose is None or not np.isfinite(pose).all():

            if self.state != "CALIBRATE":
                print("Face tracking lost. Challenge reset.")

            self.reset()
            self.message = "Keep exactly one face visible"
            return

        if self.last_frame_at is not None:
            gap = now - self.last_frame_at
            if gap > self.max_frame_gap:
                print("Frame gap detected. Challenge reset.")
                self.reset()
            elif gap > self.max_hold_gap:
                self.hold_started = None
                if self.state == "CALIBRATE":
                    self.calibration_samples.clear()

        self.last_frame_at = now

        if self.completed:
            return

        yaw, pitch, roll = pose

        if self.state == "CALIBRATE":

            self.message = "Look straight at the camera"

            if (
                abs(yaw) > 15
                or abs(pitch) > 20
                or abs(roll) > 15
            ):

                self.calibration_samples.clear()
                return

            self.calibration_samples.append(
                [yaw, pitch, roll]
            )

            self.message = f"Look straight at the camera ({len(self.calibration_samples)}/15)"

            if len(self.calibration_samples) >= 15:

                samples = np.asarray(
                    self.calibration_samples
                )

                if np.any(np.ptp(samples, axis=0) > 5):

                    self.calibration_samples.clear()
                    return

                self.baseline = np.median(
                    samples, axis=0
                )

                self.started_at = now
                self.state = "TURN"

                print("\nNeutral position calibrated!")
                print("Challenge order:", self.challenges)

                self.show_instruction()

            return

        if now - self.started_at > self.timeout:

            print("Challenge timed out. Restarting.")
            self.reset()
            return

        relative_yaw = yaw - self.baseline[0]

        self.relative_pitch = (
            pitch - self.baseline[1]
        )

        relative_roll = roll - self.baseline[2]

        direction = self.challenges[self.current_index]

        target = (
            self.relative_pitch
            * self.direction_sign[direction]
        )

        # Prevent sideways movement from passing
        # the vertical head challenge.

        if (
            abs(relative_yaw) > 15
            or abs(relative_roll) > 15
        ):

            self.hold_started = None
            self.message = "Keep your head facing forward"
            return

        if self.state == "TURN":

            if target >= self.turn_threshold:

                if self.hold_started is None:
                    self.hold_started = now

                self.message = f"Hold your head {direction}"

                if (
                    now - self.hold_started
                    >= self.hold_duration
                ):

                    print(f"{direction} movement verified!")

                    self.state = "RETURN_CENTER"
                    self.hold_started = None

                    self.message = "Return to center"

                    print("Return to center.")

            elif target <= -self.turn_threshold:

                self.hold_started = None

                self.message = (
                    f"Wrong direction! Look {direction}"
                )

            else:

                self.hold_started = None

                self.message = (
                    f"Slowly look {direction}"
                )

        elif self.state == "RETURN_CENTER":

            centered = (
                abs(self.relative_pitch)
                <= self.center_threshold
                and abs(relative_yaw)
                <= self.center_threshold
                and abs(relative_roll)
                <= self.center_threshold
            )

            if centered:

                if self.hold_started is None:
                    self.hold_started = now

                if (
                    now - self.hold_started
                    >= self.hold_duration
                ):

                    print("Center position verified!")

                    self.current_index += 1
                    self.hold_started = None

                    if self.current_index >= len(
                        self.challenges
                    ):

                        self.completed = True
                        self.state = "PASSED"

                        self.message = (
                            "VERTICAL HEAD CHALLENGE PASSED"
                        )

                        print(
                            "\nVERTICAL HEAD CHALLENGE PASSED!"
                        )

                    else:

                        self.state = "TURN"
                        self.show_instruction()

            else:

                self.hold_started = None
                self.message = "Return to center"


def main():

    detector = FacialLandmarkDetector()
    head = HeadPoseDetector()
    challenge = VerticalHeadChallenge()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== VERTICAL HEAD CHALLENGE =====")
        print("Follow the automatic instructions.")
        print("Press R to restart.")
        print("Press Q to exit.")

        while True:

            success, frame = camera.read()

            if not success:
                break

            result = detector.detect(frame)

            pose = head.estimate_pose(result)

            challenge.update(pose)

            frame = detector.draw_landmarks(
                frame, result
            )

            panel = np.zeros(
                (185, frame.shape[1], 3),
                dtype=np.uint8
            )

            width = panel.shape[1]

            color = (
                (0, 255, 150)
                if challenge.completed
                else (0, 255, 255)
            )

            remaining = challenge.timeout

            if challenge.started_at is not None:

                remaining = max(
                    0,
                    challenge.timeout
                    - (
                        time.monotonic()
                        - challenge.started_at
                    )
                )

            if challenge.completed:

                timer_text = "Verification completed"

            else:

                timer_text = (
                    f"Time remaining: {remaining:.1f}s"
                )

            lines = [
                "DEEPGUARD AI - VERTICAL HEAD CHECK",
                challenge.message,
                f"Completed: {challenge.current_index}/2",
                f"Pitch: {challenge.relative_pitch:.2f} degrees",
                timer_text
            ]

            for index, line in enumerate(lines):

                cv2.putText(
                    panel,
                    line,
                    (15, 25 + index * 27),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color if index == 1
                    else (255, 255, 255),
                    1
                )

            progress = challenge.current_index / 2

            cv2.rectangle(
                panel,
                (15, 145),
                (width - 15, 155),
                (70, 70, 70),
                -1
            )

            cv2.rectangle(
                panel,
                (15, 145),
                (15 + int((width - 30) * progress), 155),
                (0, 255, 150),
                -1
            )

            cv2.putText(
                panel,
                "R: Restart | Q: Exit",
                (15, 175),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1
            )

            display = np.vstack(
                [panel, frame]
            )

            cv2.imshow(
                "DeepGuard AI - UP DOWN Challenge",
                display
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("r"):

                challenge.reset()

                print("\nNEW RANDOM CHALLENGE")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nVERTICAL HEAD VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
