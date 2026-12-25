
import cv2
import time
import secrets
import numpy as np

from face_landmarks import FacialLandmarkDetector
from head_pose_detector import HeadPoseDetector


class HeadMovementChallenge:

    def __init__(self, fixed_direction=None):

        # DeepGuard web head timing fix
        if fixed_direction is not None and fixed_direction not in ('LEFT', 'RIGHT'):
            raise ValueError('Invalid head direction')
        self.fixed_direction = fixed_direction

        self.turn_threshold = 18.0
        self.center_threshold = 10.0
        self.hold_duration = 0.5
        self.max_frame_gap = 1.25
        self.max_hold_gap = 0.5
        self.timeout = 45.0

        self.direction_sign = {
            "LEFT": -1,
            "RIGHT": 1
        }

        self.reset()

    def reset(self):

        self.challenges = (
            ["LEFT", "RIGHT"]
            if secrets.randbelow(2) == 0
            else ["RIGHT", "LEFT"]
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

        self.completed = False
        self.relative_yaw = 0.0

        self.message = "Look straight at the camera"

    def update(self, pose):

        now = time.monotonic()

        if pose is None:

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

            self.calibration_samples.append(yaw)

            self.message = f"Look straight at the camera ({len(self.calibration_samples)}/15)"

            if len(self.calibration_samples) >= 15:

                if np.ptp(self.calibration_samples) > 5:

                    self.calibration_samples.clear()
                    return

                self.baseline = float(
                    np.median(self.calibration_samples)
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

        self.relative_yaw = yaw - self.baseline

        direction = self.challenges[self.current_index]

        target = (
            self.relative_yaw
            * self.direction_sign[direction]
        )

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
                    f"Wrong direction! Turn {direction}"
                )

            else:

                self.hold_started = None

                self.message = (
                    f"Slowly turn SLIGHTLY {direction}"
                )

        elif self.state == "RETURN_CENTER":

            if abs(self.relative_yaw) <= self.center_threshold:

                if self.hold_started is None:
                    self.hold_started = now

                if (
                    now - self.hold_started
                    >= self.hold_duration
                ):

                    print("Center position verified!")

                    self.current_index += 1
                    self.hold_started = None

                    if self.current_index >= len(self.challenges):

                        self.completed = True
                        self.state = "PASSED"

                        self.message = (
                            "HEAD MOVEMENT CHALLENGE PASSED"
                        )

                        print(
                            "\nHEAD MOVEMENT CHALLENGE PASSED!"
                        )

                    else:

                        self.state = "TURN"
                        self.show_instruction()

            else:

                self.hold_started = None
                self.message = "Return to center"

    def show_instruction(self):

        direction = self.challenges[self.current_index]

        self.message = f"Turn your head {direction}"

        print(
            f"\nChallenge {self.current_index + 1}/{len(self.challenges)}"
        )

        print(self.message)


def main():

    detector = FacialLandmarkDetector()
    head = HeadPoseDetector()
    challenge = HeadMovementChallenge()

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    try:

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== AUTOMATIC HEAD MOVEMENT CHALLENGE =====")
        print("Follow the instructions on the screen.")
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
                (175, frame.shape[1], 3),
                dtype=np.uint8
            )

            frame = np.vstack([panel, frame])

            height, width = frame.shape[:2]

            color = (
                (0, 255, 150)
                if challenge.completed
                else (0, 255, 255)
            )

            cv2.rectangle(
                frame,
                (0, 0),
                (width, 165),
                (20, 20, 20),
                -1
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

            lines = [
                "DEEPGUARD AI - HEAD VERIFICATION",
                challenge.message,
                f"Completed: {challenge.current_index}/2",
                f"Yaw: {challenge.relative_yaw:.2f} degrees",
                f"Time remaining: {remaining:.1f} sec"
            ]

            for index, line in enumerate(lines):

                cv2.putText(
                    frame,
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
                frame,
                (15, 145),
                (width - 15, 155),
                (70, 70, 70),
                -1
            )

            cv2.rectangle(
                frame,
                (15, 145),
                (15 + int((width - 30) * progress), 155),
                (0, 255, 150),
                -1
            )

            cv2.putText(
                frame,
                "R: Restart | Q: Exit",
                (15, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "DeepGuard AI - Head Challenge",
                frame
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

        print("\nHEAD MOVEMENT VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
