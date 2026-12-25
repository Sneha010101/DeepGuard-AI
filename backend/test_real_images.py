
import cv2
from pathlib import Path
from tempfile import TemporaryDirectory

from face_detector import detect_faces
from image_detector import predict_image

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "real_test"

images = sorted([
    file for file in TEST_DIR.iterdir()
    if file.suffix.lower() in [".jpg", ".jpeg", ".png"]
])

correct = 0
incorrect = 0
uncertain = 0
skipped = 0

with TemporaryDirectory() as temp_dir:

    for index, image_path in enumerate(images):

        print("\nTesting:", image_path.name)

        faces = detect_faces(str(image_path))

        if len(faces) == 0:

            print("No Face Detected!")
            skipped += 1
            continue

        face_path = Path(temp_dir) / f"face_{index}.jpg"

        if not cv2.imwrite(str(face_path), faces[0]):
            print("Face saving failed!")
            skipped += 1
            continue

        result = predict_image(face_path)

        prediction = result["prediction"]

        if prediction == "REAL":
            correct += 1

        elif prediction == "FAKE":
            incorrect += 1

        elif prediction == "UNCERTAIN":
            uncertain += 1

        else:
            skipped += 1

evaluated = correct + incorrect + uncertain

print("\n===== REAL IMAGE TEST REPORT =====")

print("Total Images:", len(images))
print("Correct REAL Predictions:", correct)
print("Incorrect FAKE Predictions:", incorrect)
print("Uncertain Predictions:", uncertain)
print("Skipped Images:", skipped)

if evaluated > 0:

    print(
        f"Real Detection Rate: "
        f"{correct / evaluated * 100:.2f}%"
    )

    print(
        f"False Positive Rate: "
        f"{incorrect / evaluated * 100:.2f}%"
    )

    print(
        f"Uncertain Rate: "
        f"{uncertain / evaluated * 100:.2f}%"
    )

    print(
        f"Coverage: "
        f"{(correct + incorrect) / evaluated * 100:.2f}%"
    )

print("\nTESTING COMPLETED!")
