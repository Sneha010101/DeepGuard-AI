
import cv2
import numpy as np

from face_landmarks import FacialLandmarkDetector


class MouthRegionExtractor:

    MOUTH_INDICES = [
        61, 146, 91, 181, 84,
        17, 314, 405, 321, 375,
        291, 409, 270, 269, 267,
        0, 37, 39, 40, 185
    ]

    def extract(self, frame, result):

        if len(result.face_landmarks) != 1:
            return None, None

        height, width = frame.shape[:2]

        landmarks = result.face_landmarks[0]

        points = np.array([
            [
                landmarks[i].x * width,
                landmarks[i].y * height
            ]
            for i in self.MOUTH_INDICES
        ])

        if not np.isfinite(points).all():
            return None, None

        x_min, y_min = points.min(axis=0)
        x_max, y_max = points.max(axis=0)

        mouth_width = x_max - x_min
        mouth_height = y_max - y_min

        if mouth_width < 20 or mouth_height < 3:
            return None, None

        # Extra space around the mouth.
        # More space below for protruding tongue.

        x1 = max(
            0, int(x_min - mouth_width * 0.20)
        )

        x2 = min(
            width, int(x_max + mouth_width * 0.20)
        )

        y1 = max(
            0, int(y_min - mouth_width * 0.20)
        )

        y2 = min(
            height, int(y_max + mouth_width * 0.60)
        )

        if x2 <= x1 or y2 <= y1:
            return None, None

        mouth = frame[y1:y2, x1:x2].copy()

        if mouth.size == 0:
            return None, None

        mouth = cv2.resize(
            mouth,
            (128, 128),
            interpolation=cv2.INTER_LINEAR
        )

        return mouth, (x1, y1, x2, y2)


def main():

    detector = FacialLandmarkDetector()

    extractor = MouthRegionExtractor()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    try:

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

        print("\n===== MOUTH REGION EXTRACTION =====")
        print("Look straight at the camera.")
        print("Open your mouth.")
        print("Show your tongue.")
        print("Press Q to exit.")

        previous_status = None

        while True:

            success, frame = camera.read()

            if not success:
                print("Camera frame unavailable.")
                break

            result = detector.detect(frame)

            mouth, box = extractor.extract(
                frame, result
            )

            preview = np.zeros(
                (256, 256, 3),
                dtype=np.uint8
            )

            if mouth is not None:

                x1, y1, x2, y2 = box

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 150),
                    2
                )

                status = "MOUTH REGION DETECTED"

                preview = cv2.resize(
                    mouth,
                    (256, 256)
                )

                color = (0, 255, 150)

            else:

                status = "MOUTH REGION UNAVAILABLE"

                color = (0, 0, 255)

            if status != previous_status:

                print(status)

                previous_status = status

            cv2.putText(
                frame,
                "DEEPGUARD AI - MOUTH EXTRACTION",
                (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                status,
                (10, 55),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

            cv2.imshow(
                "DeepGuard AI - Webcam",
                frame
            )

            cv2.imshow(
                "Extracted Mouth Region",
                preview
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nMOUTH REGION EXTRACTION CLOSED!")


if __name__ == "__main__":

    main()
