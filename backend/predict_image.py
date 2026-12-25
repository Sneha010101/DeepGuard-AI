
import cv2
from pathlib import Path
from tempfile import TemporaryDirectory

from face_detector import detect_faces
from image_detector import predict_image

BASE_DIR = Path(__file__).resolve().parent.parent


def analyze_image(image_path):

    print("\nAnalyzing Image...")

    faces = detect_faces(str(image_path))

    print("Total Faces Detected:", len(faces))

    if len(faces) == 0:
        print("No Face Detected!")
        return

    with TemporaryDirectory() as temp_dir:

        for i, face in enumerate(faces):

            face_path = Path(temp_dir) / f"face_{i+1}.jpg"

            if not cv2.imwrite(str(face_path), face):
                print("Face saving failed!")
                continue

            print(f"\n===== FACE {i+1} ANALYSIS =====")

            result = predict_image(face_path)

            if result is not None:
                print(result)

    print("\nIMAGE ANALYSIS COMPLETED!")


if __name__ == "__main__":

    image_path = BASE_DIR / "uploads" / "test.jpg"

    analyze_image(image_path)
