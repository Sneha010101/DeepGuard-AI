import sys
import math
import threading
from pathlib import Path

import cv2
import torch
import numpy as np


BASE_DIR = Path(__file__).resolve().parents[2]

REPO_DIR = (
    BASE_DIR
    / "external_models_clean"
    / "Silent-Face-Anti-Spoofing-master"
)

MODEL_DIR = REPO_DIR / "resources" / "anti_spoof_models"

DETECTION_DIR = (
    REPO_DIR / "resources" / "detection_model"
)

if not REPO_DIR.is_dir():
    raise FileNotFoundError(
        "Original anti-spoofing repository not found"
    )

sys.path.insert(0, str(REPO_DIR))

from src.anti_spoof_predict import MODEL_MAPPING
from src.generate_patches import CropImage
from src.utility import get_kernel, parse_model_name
from src.data_io import transform as trans


class AntiSpoofEngine:

    def __init__(self):

        self.device = torch.device("cpu")

        self.lock = threading.Lock()

        self.cropper = CropImage()

        self.transform = trans.Compose([
            trans.ToTensor()
        ])

        self.models = []

        self.threshold = 0.70
        self.face_confidence = 0.60

        self.load_face_detector()
        self.load_models()

        print("\nAnti-spoofing engine ready")
        print("Device:", self.device)
        print("Loaded models:", len(self.models))

    def load_face_detector(self):

        deploy = DETECTION_DIR / "deploy.prototxt"

        weights = (
            DETECTION_DIR
            / "Widerface-RetinaFace.caffemodel"
        )

        if not deploy.is_file():
            raise FileNotFoundError(deploy)

        if not weights.is_file():
            raise FileNotFoundError(weights)

        self.face_detector = (
            cv2.dnn.readNetFromCaffe(
                str(deploy),
                str(weights)
            )
        )

        print("Face detector loaded")

    def load_models(self):

        model_names = [
            "2.7_80x80_MiniFASNetV2.pth",
            "4_0_0_80x80_MiniFASNetV1SE.pth"
        ]

        for name in model_names:

            path = MODEL_DIR / name

            if not path.is_file():
                raise FileNotFoundError(path)

            h, w, model_type, scale = (
                parse_model_name(name)
            )

            kernel = get_kernel(h, w)

            model = MODEL_MAPPING[model_type](
                conv6_kernel=kernel
            )

            state_dict = torch.load(
                str(path),
                map_location=self.device,
                weights_only=True
            )

            state_dict = {
                key.removeprefix("module."): value
                for key, value in state_dict.items()
            }

            model.load_state_dict(
                state_dict,
                strict=True
            )

            model.to(self.device)
            model.eval()

            self.models.append({
                "name": name,
                "model": model,
                "height": h,
                "width": w,
                "scale": scale
            })

            print("Model loaded:", name)

    def detect_faces(self, frame):

        height, width = frame.shape[:2]

        image = frame

        aspect_ratio = width / height

        if width * height >= 192 * 192:

            image = cv2.resize(
                frame,
                (
                    max(1, int(
                        192 * math.sqrt(aspect_ratio)
                    )),
                    max(1, int(
                        192 / math.sqrt(aspect_ratio)
                    ))
                ),
                interpolation=cv2.INTER_LINEAR
            )

        blob = cv2.dnn.blobFromImage(
            image,
            1,
            mean=(104, 117, 123)
        )

        self.face_detector.setInput(
            blob, "data"
        )

        output = self.face_detector.forward(
            "detection_out"
        ).reshape(-1, 7)

        boxes = []
        scores = []

        for detection in output:

            if not np.isfinite(detection).all():
                continue

            confidence = float(detection[2])

            if confidence < self.face_confidence:
                continue

            x1 = max(
                0, int(detection[3] * width)
            )

            y1 = max(
                0, int(detection[4] * height)
            )

            x2 = min(
                width, int(detection[5] * width) + 1
            )

            y2 = min(
                height, int(detection[6] * height) + 1
            )

            w = x2 - x1
            h = y2 - y1

            if w <= 0 or h <= 0:
                continue

            boxes.append([x1, y1, w, h])
            scores.append(confidence)

        if not boxes:
            return []

        indices = cv2.dnn.NMSBoxes(
            boxes,
            scores,
            self.face_confidence,
            0.40
        )

        return [
            boxes[int(index)]
            for index in np.asarray(indices).flatten()
        ]

    def analyze(self, frame):

        if (
            not isinstance(frame, np.ndarray)
            or frame.ndim != 3
            or frame.shape[2] != 3
            or frame.size == 0
            or frame.dtype != np.uint8
        ):

            return {
                "status": "INVALID_FRAME"
            }

        with self.lock:

            faces = self.detect_faces(frame)

            if len(faces) == 0:

                return {
                    "status": "NO_FACE",
                    "face_count": 0
                }

            if len(faces) > 1:

                return {
                    "status": "MULTIPLE_FACES",
                    "face_count": len(faces)
                }

            bbox = faces[0]

            if bbox[2] < 80 or bbox[3] < 80:

                return {
                    "status": "FACE_TOO_SMALL",
                    "face_count": 1
                }

            prediction = np.zeros(
                (1, 3),
                dtype=np.float64
            )

            with torch.inference_mode():

                for item in self.models:

                    image = self.cropper.crop(
                        org_img=frame,
                        bbox=bbox,
                        scale=item["scale"],
                        out_w=item["width"],
                        out_h=item["height"],
                        crop=item["scale"] is not None
                    )

                    tensor = self.transform(image)

                    tensor = tensor.unsqueeze(0)

                    tensor = tensor.to(self.device)

                    logits = item["model"](tensor)

                    probabilities = torch.softmax(
                        logits, dim=1
                    ).cpu().numpy()

                    if (
                        probabilities.shape != (1, 3)
                        or not np.isfinite(
                            probabilities
                        ).all()
                    ):

                        return {
                            "status": "INVALID_RESULT"
                        }

                    prediction += probabilities

            prediction /= len(self.models)

            live_score = float(prediction[0][1])

            spoof_score = float(
                prediction[0][0]
                + prediction[0][2]
            )

            if live_score >= self.threshold:

                status = "LIVE"

            elif spoof_score >= self.threshold:

                status = "SPOOF"

            else:

                status = "UNCERTAIN"

            return {
                "status": status,
                "face_count": 1,
                "live_score": live_score,
                "spoof_score": spoof_score,
                "bbox": bbox
            }


if __name__ == "__main__":

    import time

    engine = AntiSpoofEngine()

    sample_dir = REPO_DIR / "images" / "sample"

    tests = [
        ("image_T1.jpg", "LIVE"),
        ("image_F1.jpg", "SPOOF"),
        ("image_F2.jpg", "SPOOF")
    ]

    passed = 0

    print("\n===== ENGINE REGRESSION TEST =====")

    for filename, expected in tests:

        image = cv2.imread(
            str(sample_dir / filename)
        )

        start = time.perf_counter()

        result = engine.analyze(image)

        elapsed = time.perf_counter() - start

        success = result["status"] == expected

        passed += int(success)

        print("\nImage:", filename)
        print("Expected:", expected)
        print("Result:", result)
        print("Time:", round(elapsed, 3), "sec")
        print("Test:", "PASS" if success else "FAIL")

    blank = np.zeros(
        (480, 640, 3),
        dtype=np.uint8
    )

    result = engine.analyze(blank)

    success = result["status"] == "NO_FACE"

    passed += int(success)

    print("\nBlank image test:", result)
    print("Test:", "PASS" if success else "FAIL")

    print("\n===== TEST SUMMARY =====")
    print(f"Passed: {passed}/4")

    if passed == 4:
        print("ANTI-SPOOFING ENGINE TEST PASSED")
    else:
        print("ENGINE NEEDS REVIEW")