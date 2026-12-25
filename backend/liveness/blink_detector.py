
import cv2
import time
import secrets

from face_landmarks import FacialLandmarkDetector


class BlinkDetector:

    def __init__(self):

        self.blink_count = 0
        self.target_blinks = secrets.choice([2, 3])

        self.close_threshold = 0.55
        self.open_threshold = 0.30

        self.eye_state = "WAIT_OPEN"
        self.closed_at = None
        self.completed = False

    def reset(self):

        self.__init__()

    def update(self, result):

        if (
            len(result.face_landmarks) != 1
            or len(result.face_blendshapes) != 1
        ):

            self.eye_state = "WAIT_OPEN"
            self.closed_at = None

            return None, None

        scores = {
            item.category_name: item.score
            for item in result.face_blendshapes[0]
        }

        left = scores.get("eyeBlinkLeft")
        right = scores.get("eyeBlinkRight")

        if left is None or right is None:
            return None, None

        if self.completed:
            return left, right

        now = time.monotonic()

        eyes_closed = (
            left >= self.close_threshold
            and right >= self.close_threshold
        )

        eyes_open = (
            left <= self.open_threshold
            and right <= self.open_threshold
        )

        if self.eye_state == "WAIT_OPEN":

            if eyes_open:
                self.eye_state = "OPEN"

        elif self.eye_state == "OPEN":

            if eyes_closed:

                self.eye_state = "CLOSED"
                self.closed_at = now

        elif self.eye_state == "CLOSED":

            if eyes_open:

                duration = now - self.closed_at

                if 0.05 <= duration <= 0.8:

                    self.blink_count += 1

                    print(
                        f"Blink detected: "
                        f"{self.blink_count}/"
                        f"{self.target_blinks}"
                    )

                self.eye_state = "OPEN"
                self.closed_at = None

        if self.blink_count >= self.target_blinks:

            self.completed = True

            print("BLINK CHALLENGE PASSED!")

        return left, right


def main():

    detector = FacialLandmarkDetector()
    blink = BlinkDetector()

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

        print("\n===== BLINK VERIFICATION =====")
        print(f"Please blink {blink.target_blinks} times")
        print("Press R to restart.")
        print("Press Q to exit.")

        while True:

            success, frame = camera.read()

            if not success:
                print("Unable to read camera frame")
                break

            result = detector.detect(frame)

            face_count = len(
                result.face_landmarks
            )

            left, right = blink.update(result)

            frame = detector.draw_landmarks(
                frame, result
            )

            if face_count == 0:

                status = "NO FACE DETECTED"
                color = (0, 0, 255)

            elif face_count > 1:

                status = "MULTIPLE FACES DETECTED"
                color = (0, 0, 255)

            elif left is None or right is None:

                status = "EYE TRACKING UNAVAILABLE"
                color = (0, 255, 255)

            elif blink.completed:

                status = "BLINK CHALLENGE PASSED"
                color = (0, 255, 0)

            else:

                status = (
                    f"Please blink "
                    f"{blink.target_blinks} times"
                )

                color = (0, 255, 255)

            cv2.rectangle(
                frame,
                (0, 0),
                (frame.shape[1], 155),
                (20, 20, 20),
                -1
            )

            lines = [
                "DEEPGUARD AI - BLINK VERIFICATION",
                status,
                (
                    f"Blink Count: "
                    f"{blink.blink_count}/"
                    f"{blink.target_blinks}"
                ),
                f"Eye State: {blink.eye_state}"
            ]

            if left is not None and right is not None:

                lines.append(
                    f"Left: {left:.2f} | Right: {right:.2f}"
                )

            for index, line in enumerate(lines):

                cv2.putText(
                    frame,
                    line,
                    (15, 25 + index * 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color if index == 1
                    else (255, 255, 255),
                    1
                )

            cv2.putText(
                frame,
                "R: Restart | Q: Exit",
                (15, frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "DeepGuard AI - Blink Verification",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("r"):

                blink.reset()

                print("\nNEW CHALLENGE")
                print(
                    f"Please blink "
                    f"{blink.target_blinks} times"
                )

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nBLINK VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
