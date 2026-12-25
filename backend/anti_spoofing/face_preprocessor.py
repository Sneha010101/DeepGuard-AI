
from pathlib import Path
import cv2
import numpy as np
import mediapipe as mp
import time

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = Path(__file__).resolve().parents[2]

LANDMARK_MODEL = (
    BASE_DIR
    / "model"
    / "liveness"
    / "face_landmarker.task"
)


class FacePreprocessor:

    def __init__(self):

        if not LANDMARK_MODEL.is_file():
            raise FileNotFoundError(
                "Face landmark model not found"
            )

        options = vision.FaceLandmarkerOptions(
            base_options=python.BaseOptions(
                model_asset_path=str(LANDMARK_MODEL)
            ),
            running_mode=vision.RunningMode.VIDEO,
            num_faces=2,
            min_face_detection_confidence=0.6,
            min_face_presence_confidence=0.6,
            min_tracking_confidence=0.5
        )

        self.detector = (
            vision.FaceLandmarker.create_from_options(
                options
            )
        )

        self.crop_scale = 2.7
        self.input_size = 80
        self.last_timestamp = -1

        print("MediaPipe face detector ready")

    def detect_faces(self, frame):

        height, width = frame.shape[:2]

        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=np.ascontiguousarray(rgb)
        )

        timestamp = max(
            int(time.monotonic() * 1000),
            self.last_timestamp + 1
        )

        self.last_timestamp = timestamp

        result = self.detector.detect_for_video(
            image,
            timestamp
        )

        faces = []

        for landmarks in result.face_landmarks:

            xs = [point.x * width for point in landmarks]
            ys = [point.y * height for point in landmarks]

            x1 = max(0, int(min(xs)))
            y1 = max(0, int(min(ys)))

            x2 = min(width, int(np.ceil(max(xs))))
            y2 = min(height, int(np.ceil(max(ys))))

            w = x2 - x1
            h = y2 - y1

            if w > 0 and h > 0:

                faces.append(
                    (x1, y1, w, h)
                )

        return faces

    def crop_face(self, frame, bbox):

        x, y, w, h = map(int, bbox)

        image_height, image_width = frame.shape[:2]

        if w <= 0 or h <= 0:
            raise ValueError("Invalid face bounding box")

        scale = min(
            self.crop_scale,
            image_width / w,
            image_height / h
        )

        crop_width = max(1, int(w * scale))
        crop_height = max(1, int(h * scale))

        center_x = x + w / 2
        center_y = y + h / 2

        x1 = int(center_x - crop_width / 2)
        y1 = int(center_y - crop_height / 2)

        x1 = max(
            0,
            min(x1, image_width - crop_width)
        )

        y1 = max(
            0,
            min(y1, image_height - crop_height)
        )

        x2 = x1 + crop_width
        y2 = y1 + crop_height

        crop = frame[y1:y2, x1:x2]

        if crop.size == 0:
            raise ValueError("Empty face crop")

        return crop, (x1, y1, x2, y2)

    def preprocess(self, frame, bbox):

        crop, crop_box = self.crop_face(
            frame,
            bbox
        )

        resized = cv2.resize(
            crop,
            (self.input_size, self.input_size),
            interpolation=cv2.INTER_LINEAR
        )

        tensor = resized.astype(np.float32)

        tensor = np.transpose(
            tensor,
            (2, 0, 1)
        )

        tensor = np.expand_dims(
            tensor,
            axis=0
        )

        tensor = np.ascontiguousarray(
            tensor,
            dtype=np.float32
        )

        return tensor, crop, crop_box

    def close(self):
        self.detector.close()
