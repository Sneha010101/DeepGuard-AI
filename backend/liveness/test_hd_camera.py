
import cv2
import numpy as np

from face_landmarks import FacialLandmarkDetector
from mouth_region import MouthRegionExtractor


def main():

    detector = FacialLandmarkDetector()
    extractor = MouthRegionExtractor()

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    try:

        if not camera.isOpened():
            print("Camera not available.")
            return

        print("\n===== DEEPGUARD AI =====")
        print("HD CAMERA QUALITY TEST")
        print("Press Q to exit")

        first_frame = True

        while True:

            success, frame = camera.read()

            if not success:
                print("Frame unavailable.")
                break

            height, width = frame.shape[:2]

            if first_frame:
                print("Actual resolution:", width, "x", height)
                first_frame = False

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

                gray = cv2.cvtColor(
                    mouth, cv2.COLOR_BGR2GRAY
                )

                brightness = float(gray.mean())

                sharpness = cv2.Laplacian(
                    gray, cv2.CV_64F
                ).var()

                preview = cv2.resize(
                    mouth, (256, 256)
                )

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 255, 0),
                    2
                )

                if brightness < 70:

                    status = "LOW LIGHT"
                    color = (0, 0, 255)

                elif sharpness < 50:

                    status = "POSSIBLE BLUR"
                    color = (0, 165, 255)

                else:

                    status = "GOOD QUALITY"
                    color = (0, 255, 0)

                print(
                    f"Brightness: {brightness:.2f} | "
                    f"Sharpness: {sharpness:.2f} | "
                    f"Quality: {status}"
                )
                
                lines = [
                    f"Resolution: {width} x {height}",
                    f"Brightness: {brightness:.2f}",
                    f"Sharpness: {sharpness:.2f}",
                    f"Mouth crop: {x2-x1} x {y2-y1}",
                    f"Quality: {status}"
                ]

                for i, line in enumerate(lines):

                    cv2.putText(
                        frame,
                        line,
                        (20, 35 + i * 35),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        color,
                        2
                    )

            else:

                cv2.putText(
                    frame,
                    "MOUTH NOT DETECTED",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            display = cv2.resize(frame, (960, 540))

            cv2.imshow(
                "DeepGuard AI - HD Camera Test",
                display
            )

            cv2.imshow(
                "HD Mouth Preview",
                preview
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nHD CAMERA TEST CLOSED!")


if __name__ == "__main__":
    main()
