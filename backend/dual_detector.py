
import argparse
import json

from pathlib import Path
from tempfile import TemporaryDirectory

import cv2


def detect_deepfake(image_path):

    from face_detector import detect_faces
    from image_detector import predict_image

    faces = detect_faces(str(image_path))

    if faces is None or len(faces) == 0:

        return {
            "model": "Xception",
            "prediction": "NO_FACE"
        }

    with TemporaryDirectory() as temp_dir:

        face_path = Path(temp_dir) / "face.jpg"

        if not cv2.imwrite(str(face_path), faces[0]):
            raise RuntimeError("Face image saving failed")

        result = predict_image(face_path)

    return {
        "model": "Xception",
        **result
    }


def detect_synthetic(image_path):

    from synthetic_detector import predict_synthetic

    result = predict_synthetic(image_path)

    return {
        "model": "EfficientNet-B0",
        **result
    }


def detect_image(image_path, mode="both"):

    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError(image_path)

    results = {
        "image": image_path.name,
        "mode": mode
    }

    if mode in ["deepfake", "both"]:

        results["deepfake_detection"] = (
            detect_deepfake(image_path)
        )

    if mode in ["synthetic", "both"]:

        results["synthetic_detection"] = (
            detect_synthetic(image_path)
        )

    results["notice"] = (
        "Model predictions are not proof of authenticity."
    )

    return results


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("image_path")

    parser.add_argument(
        "--mode",
        choices=["deepfake", "synthetic", "both"],
        default="both"
    )

    args = parser.parse_args()

    result = detect_image(
        args.image_path,
        args.mode
    )

    print("\n===== DUAL MODEL DETECTION REPORT =====")

    print(json.dumps(result, indent=4))

    print("\nDETECTION COMPLETED!")
