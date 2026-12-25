
import cv2
import time
import numpy as np

from face_landmarks import FacialLandmarkDetector


LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]


def calculate_ear(landmarks, indices, width, height):

    points = np.array([
        [
            landmarks[i].x * width,
            landmarks[i].y * height
        ]
        for i in indices
    ])

    vertical_1 = np.linalg.norm(
        points[1] - points[5]
    )

    vertical_2 = np.linalg.norm(
        points[2] - points[4]
    )

    horizontal = np.linalg.norm(
        points[0] - points[3]
    )

    if horizontal < 0.000001:
        return None

    return (
        (vertical_1 + vertical_2)
        / (2.0 * horizontal)
    )


class EyeClosureDetector:

    def __init__(self):

        self.required_duration = 5.0

        self.close_threshold = 0.18
        self.open_threshold = 0.23

        self.max_frame_gap = 0.5

        self.state = "WAIT_OPEN"
        self.closed_at = None
        self.last_valid_at = None

        self.elapsed = 0.0
        self.completed = False

    def reset(self):

        self.__init__()

    def update(self, result, width, height):

        if len(result.face_landmarks) != 1:

            if self.state == "HOLD_CLOSED":
                print("Face tracking lost. Timer reset.")

            self.reset()
            return None, None

        landmarks = result.face_landmarks[0]

        left = calculate_ear(
            landmarks, LEFT_EYE, width, height
        )

        right = calculate_ear(
            landmarks, RIGHT_EYE, width, height
        )

        if (
            left is None
            or right is None
            or not np.isfinite(left)
            or not np.isfinite(right)
        ):

            self.reset()
            return None, None

        now = time.monotonic()

        if (
            self.last_valid_at is not None
            and now - self.last_valid_at
            > self.max_frame_gap
        ):

            print("Frame gap detected. Timer reset.")
            self.reset()

        self.last_valid_at = now

        eyes_closed = (
            left <= self.close_threshold
            and right <= self.close_threshold
        )

        eyes_open = (
            left >= self.open_threshold
            and right >= self.open_threshold
        )

        eyes_still_closed = (
            left < self.open_threshold
            and right < self.open_threshold
        )

        if self.completed:
            return left, right

        if self.state == "WAIT_OPEN":

            if eyes_open:

                self.state = "WAIT_CLOSE"

                print("Initial eye position verified.")
                print("Close both eyes for 5 seconds.")

        elif self.state == "WAIT_CLOSE":

            if eyes_closed:

                self.closed_at = now
                self.elapsed = 0.0
                self.state = "HOLD_CLOSED"

                print("Eye closure detected using EAR.")
                print("Timer started.")

        elif self.state == "HOLD_CLOSED":

            if not eyes_still_closed:

                print(
                    f"Closure interrupted at "
                    f"{self.elapsed:.2f} seconds."
                )

                print(
                    f"EAR 1: {left:.3f} | "
                    f"EAR 2: {right:.3f}"
                )

                self.elapsed = 0.0
                self.closed_at = None
                self.state = "WAIT_OPEN"

            else:

                self.elapsed = min(
                    now - self.closed_at,
                    self.required_duration
                )

                if self.elapsed >= self.required_duration:

                    self.state = "WAIT_REOPEN"

                    print("5 seconds completed!")
                    print("Please open your eyes.")

        elif self.state == "WAIT_REOPEN":

            if eyes_open:

                self.completed = True
                self.state = "PASSED"

                print("EYE CLOSURE CHALLENGE PASSED!")

        return left, right


def main():

    detector = FacialLandmarkDetector()
    eye = EyeClosureDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():

            raise RuntimeError(
                "Unable to open webcam"
            )

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== EAR EYE CLOSURE VERIFICATION =====")
        print("Keep both eyes open initially.")
        print("Press R to restart.")
        print("Press Q to exit.")

        while True:

            success, frame = camera.read()

            if not success:

                print("Unable to read camera frame")
                break

            height, width = frame.shape[:2]

            result = detector.detect(frame)

            face_count = len(result.face_landmarks)

            left, right = eye.update(
                result, width, height
            )

            if face_count == 1:

                landmarks = result.face_landmarks[0]

                for index in LEFT_EYE + RIGHT_EYE:

                    point = landmarks[index]

                    x = int(point.x * width)
                    y = int(point.y * height)

                    cv2.circle(
                        frame,
                        (x, y),
                        2,
                        (0, 255, 150),
                        -1
                    )

            color = (0, 255, 255)

            if face_count == 0:

                status = "NO FACE DETECTED"
                color = (0, 0, 255)

            elif face_count > 1:

                status = "MULTIPLE FACES DETECTED"
                color = (0, 0, 255)

            elif left is None or right is None:

                status = "EYE TRACKING UNAVAILABLE"

            elif eye.completed:

                status = "EYE CLOSURE CHALLENGE PASSED"
                color = (0, 255, 0)

            elif eye.state == "WAIT_OPEN":

                status = "Keep both eyes open"

            elif eye.state == "WAIT_CLOSE":

                status = "Close both eyes for 5 seconds"

            elif eye.state == "HOLD_CLOSED":

                status = "Keep your eyes closed"

            else:

                status = "Please open your eyes"

            cv2.rectangle(
                frame,
                (0, 0),
                (width, 175),
                (20, 20, 20),
                -1
            )

            lines = [
                "DEEPGUARD AI - EAR EYE CLOSURE",
                status,
                f"Timer: {eye.elapsed:.1f} / 5.0 sec",
                f"State: {eye.state}"
            ]

            if left is not None and right is not None:

                lines.append(
                    f"EAR 1: {left:.3f} | "
                    f"EAR 2: {right:.3f}"
                )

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

            bar_width = width - 30

            progress = min(
                eye.elapsed / eye.required_duration,
                1.0
            )

            cv2.rectangle(
                frame,
                (15, 150),
                (15 + bar_width, 165),
                (70, 70, 70),
                -1
            )

            cv2.rectangle(
                frame,
                (15, 150),
                (15 + int(bar_width * progress), 165),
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
                "DeepGuard AI - EAR Eye Closure",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("r"):

                eye.reset()

                print("\nNEW EYE CLOSURE CHALLENGE")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nEYE CLOSURE VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
