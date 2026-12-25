import os
import sys
import time
from pathlib import Path
from collections import deque

import cv2
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[2]

REPO_DIR = (
    BASE_DIR
    / "external_models_clean"
    / "Silent-Face-Anti-Spoofing-master"
)

MODEL_DIR = REPO_DIR / "resources" / "anti_spoof_models"

sys.path.insert(0, str(REPO_DIR))

from src.anti_spoof_predict import AntiSpoofPredict
from src.generate_patches import CropImage
from src.utility import parse_model_name


class OriginalAntiSpoofDetector:

    def __init__(self):

        self.model = AntiSpoofPredict(0)
        self.cropper = CropImage()

        self.model_paths = sorted(
            MODEL_DIR.glob("*.pth")
        )

        if len(self.model_paths) != 2:
            raise RuntimeError(
                "Expected two pretrained models"
            )

        self.threshold = 0.70
        self.history = deque(maxlen=5)

        print("Original anti-spoofing detector ready")

        for path in self.model_paths:
            print("Model:", path.name)

    def analyze(self, frame):

        bbox = self.model.get_bbox(frame)

        if bbox is None:
            self.history.clear()
            return None

        prediction = np.zeros((1, 3))

        for model_path in self.model_paths:

            h, w, model_type, scale = (
                parse_model_name(model_path.name)
            )

            params = {
                "org_img": frame,
                "bbox": bbox,
                "scale": scale,
                "out_w": w,
                "out_h": h,
                "crop": scale is not None
            }

            image = self.cropper.crop(**params)

            prediction += self.model.predict(
                image,
                str(model_path)
            )

        prediction /= len(self.model_paths)

        if not np.isfinite(prediction).all():
            self.history.clear()
            return None

        live_score = float(prediction[0][1])

        spoof_score = float(
            prediction[0][0] + prediction[0][2]
        )

        self.history.append(
            [live_score, spoof_score]
        )

        live, spoof = np.mean(
            self.history, axis=0
        )

        if len(self.history) < 5:

            status = "ANALYZING"

        elif live >= self.threshold:

            status = "LIVE"

        elif spoof >= self.threshold:

            status = "SPOOF"

        else:

            status = "UNCERTAIN"

        return {
            "status": status,
            "live_score": float(live),
            "spoof_score": float(spoof),
            "bbox": bbox
        }


def main():

    os.chdir(REPO_DIR)

    detector = OriginalAntiSpoofDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        camera.release()
        raise RuntimeError("Camera not available")

    last_analysis = 0
    result = None
    inference_ms = 0

    print("\n===== DEEPGUARD AI =====")
    print("REAL-TIME ANTI-SPOOFING")
    print("R - Reset analysis")
    print("S - Print current result")
    print("Q - Exit")

    try:

        while True:

            success, frame = camera.read()

            if not success:
                print("Camera frame unavailable")
                break

            now = time.monotonic()

            if now - last_analysis >= 0.5:

                start = time.perf_counter()

                try:

                    result = detector.analyze(frame)

                except Exception as error:

                    detector.history.clear()
                    result = None

                    print("Analysis error:", error)

                inference_ms = (
                    time.perf_counter() - start
                ) * 1000

                last_analysis = time.monotonic()

                if result is not None:
                    if result["status"] != "ANALYZING":
                        print(
                            f"FINAL RESULT: {result['status']} | "
                            f"Live: {result['live_score'] * 100:.2f}% | "
                            f"Spoof: {result['spoof_score'] * 100:.2f}%"
                        )

            height, width = frame.shape[:2]

            panel = np.zeros(
                (200, width, 3),
                dtype=np.uint8
            )

            panel[:] = (25, 25, 25)

            cv2.putText(
                panel,
                "DEEPGUARD AI - ANTI-SPOOFING",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            if result is not None:

                status = result["status"]

                live = result["live_score"] * 100

                spoof = result["spoof_score"] * 100

                if status == "LIVE":
                    color = (0, 220, 0)

                elif status == "SPOOF":
                    color = (0, 0, 255)

                else:
                    color = (0, 220, 255)

                x, y, w, h = map(
                    int, result["bbox"]
                )

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    color,
                    2
                )

                cv2.putText(
                    panel,
                    f"STATUS: {status}",
                    (15, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.85,
                    color,
                    2
                )

                cv2.putText(
                    panel,
                    f"Live score: {live:.2f}%",
                    (15, 105),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 220, 0),
                    2
                )

                cv2.putText(
                    panel,
                    f"Spoof score: {spoof:.2f}%",
                    (15, 135),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 0, 255),
                    2
                )

            else:

                cv2.putText(
                    panel,
                    "NO VALID RESULT",
                    (15, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    (0, 220, 255),
                    2
                )

            cv2.putText(
                panel,
                f"Inference: {inference_ms:.0f} ms",
                (15, 165),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (200, 200, 200),
                1
            )

            cv2.putText(
                panel,
                "R: Reset | S: Save result | Q: Quit",
                (15, 190),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (200, 200, 200),
                1
            )

            display = np.vstack(
                (panel, frame)
            )

            cv2.imshow(
                "DeepGuard AI - Anti-Spoofing",
                display
            )

            key = cv2.waitKey(1) & 0xFF

            if key in (ord("q"), ord("Q")):
                break

            elif key in (ord("r"), ord("R")):

                detector.history.clear()
                result = None
                last_analysis = 0

                print("\nAnalysis reset")

            elif key in (ord("s"), ord("S")):

                if result is not None:

                    print("\n===== TEST RESULT =====")

                    print(
                        "Status:",
                        result["status"]
                    )

                    print(
                        "Live score:",
                        round(
                            result["live_score"] * 100,
                            2
                        )
                    )

                    print(
                        "Spoof score:",
                        round(
                            result["spoof_score"] * 100,
                            2
                        )
                    )

                else:

                    print("No valid result")

    finally:

        camera.release()
        cv2.destroyAllWindows()

        print("\nANTI-SPOOFING TEST CLOSED")


if __name__ == "__main__":
    main()