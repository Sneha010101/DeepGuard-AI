
import cv2
import time
import mediapipe as mp

from pathlib import Path
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Face Landmarker model path
MODEL_PATH = (
    BASE_DIR / "model" / "liveness" /
    "face_landmarker.task"
)


class FacialLandmarkDetector:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(MODEL_PATH)

        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(MODEL_PATH)
            ),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=2,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.4,
            min_tracking_confidence=0.4,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True
        )

        self.detector = (
            vision.FaceLandmarker.create_from_options(
                options
            )
        )

        self.last_timestamp = -1

    def detect(self, frame):

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        timestamp = time.monotonic_ns() // 1_000_000

        timestamp = max(
            timestamp,
            self.last_timestamp + 1
        )

        self.last_timestamp = timestamp

        result = self.detector.detect_for_video(
            mp_image,
            timestamp
        )

        return result

    def draw_landmarks(self, frame, result):

        height, width = frame.shape[:2]

        for face in result.face_landmarks:

            for landmark in face:

                x = int(landmark.x * width)
                y = int(landmark.y * height)

                cv2.circle(
                    frame,
                    (x, y),
                    1,
                    (0, 255, 150),
                    -1
                )

        return frame

    def close(self):

        self.detector.close()


def main():

    detector = FacialLandmarkDetector()

    camera = cv2.VideoCapture(
        0,
        cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== FACIAL LANDMARK DETECTION =====")
        print("Model loaded successfully!")
        print("Webcam started!")
        print("Press Q to exit.")

        while True:

            success, frame = camera.read()

            if not success:
                print("Unable to read camera frame")
                break

            result = detector.detect(frame)

            face_count = len(result.face_landmarks)

            frame = detector.draw_landmarks(
                frame,
                result
            )

            if face_count == 1:

                landmark_count = len(
                    result.face_landmarks[0]
                )

                status = "SINGLE FACE DETECTED"

                color = (0, 255, 0)

            elif face_count > 1:

                landmark_count = 0

                status = "MULTIPLE FACES DETECTED"

                color = (0, 0, 255)

            else:

                landmark_count = 0

                status = "NO FACE DETECTED"

                color = (0, 0, 255)

            cv2.rectangle(
                frame,
                (0, 0),
                (frame.shape[1], 120),
                (20, 20, 20),
                -1
            )

            cv2.putText(
                frame,
                "DEEPGUARD AI - LIVENESS",
                (15, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                status,
                (15, 55),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color,
                2
            )

            cv2.putText(
                frame,
                f"Faces: {face_count}",
                (15, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1
            )

            cv2.putText(
                frame,
                f"Landmarks: {landmark_count}",
                (15, 105),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                1
            )

            cv2.putText(
                frame,
                "Press Q to Exit",
                (15, frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "DeepGuard AI - Facial Landmarks",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nFACIAL LANDMARK DETECTION CLOSED!")


if __name__ == "__main__":

    main()
