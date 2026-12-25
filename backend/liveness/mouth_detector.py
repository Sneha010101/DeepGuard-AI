
import cv2
import time

from face_landmarks import FacialLandmarkDetector


class MouthDetector:

    def __init__(self):

        self.open_threshold = 0.50
        self.close_threshold = 0.15

        self.state = "WAIT_CLOSED"
        self.opened_at = None
        self.completed = False

    def reset(self):

        self.__init__()

    def update(self, result):

        if (
            len(result.face_landmarks) != 1
            or len(result.face_blendshapes) != 1
        ):

            self.reset()
            return None

        scores = {
            item.category_name: item.score
            for item in result.face_blendshapes[0]
        }

        jaw_score = scores.get("jawOpen")

        if jaw_score is None:

            self.reset()
            return None

        if self.completed:
            return jaw_score

        now = time.monotonic()

        mouth_open = (
            jaw_score >= self.open_threshold
        )

        mouth_closed = (
            jaw_score <= self.close_threshold
        )

        if self.state == "WAIT_CLOSED":

            if mouth_closed:

                self.state = "WAIT_OPEN"

                print("Initial mouth position verified.")
                print("Please open your mouth.")

        elif self.state == "WAIT_OPEN":

            if mouth_open:

                self.opened_at = now
                self.state = "HOLD_OPEN"

        elif self.state == "HOLD_OPEN":

            if not mouth_open:

                self.opened_at = None
                self.state = "WAIT_OPEN"

            elif now - self.opened_at >= 0.3:

                self.state = "WAIT_CLOSE"

                print("Mouth opening detected!")
                print("Please close your mouth.")

        elif self.state == "WAIT_CLOSE":

            if mouth_closed:

                self.completed = True
                self.state = "PASSED"

                print("Mouth closing detected!")
                print("MOUTH CHALLENGE PASSED!")

        return jaw_score


def main():

    detector = FacialLandmarkDetector()
    mouth = MouthDetector()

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

        print("\n===== MOUTH VERIFICATION =====")
        print("Keep your mouth closed initially.")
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

            jaw_score = mouth.update(result)

            frame = detector.draw_landmarks(
                frame, result
            )

            color = (0, 255, 255)

            if face_count == 0:

                status = "NO FACE DETECTED"
                color = (0, 0, 255)

            elif face_count > 1:

                status = "MULTIPLE FACES DETECTED"
                color = (0, 0, 255)

            elif jaw_score is None:

                status = "MOUTH TRACKING UNAVAILABLE"

            elif mouth.completed:

                status = "MOUTH CHALLENGE PASSED"
                color = (0, 255, 0)

            elif mouth.state == "WAIT_CLOSED":

                status = "Keep your mouth closed"

            elif mouth.state == "WAIT_OPEN":

                status = "Please open your mouth"

            elif mouth.state == "HOLD_OPEN":

                status = "Keep your mouth open"

            else:

                status = "Please close your mouth"

            cv2.rectangle(
                frame,
                (0, 0),
                (frame.shape[1], 150),
                (20, 20, 20),
                -1
            )

            lines = [
                "DEEPGUARD AI - MOUTH VERIFICATION",
                status,
                f"State: {mouth.state}"
            ]

            if jaw_score is not None:

                lines.append(
                    f"Jaw Open Score: {jaw_score:.3f}"
                )

            for index, line in enumerate(lines):

                cv2.putText(
                    frame,
                    line,
                    (15, 25 + index * 30),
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
                "DeepGuard AI - Mouth Verification",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("r"):

                mouth.reset()

                print("\nNEW MOUTH CHALLENGE")
                print("Keep your mouth closed.")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nMOUTH VERIFICATION CLOSED!")


if __name__ == "__main__":

    main()
