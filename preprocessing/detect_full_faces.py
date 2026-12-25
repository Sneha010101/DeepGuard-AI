
import cv2
from pathlib import Path
from tqdm import tqdm

BASE = Path(__file__).resolve().parent.parent

INPUT = BASE / "dataset" / "full_frames"
OUTPUT = BASE / "dataset" / "full_faces"

# Load face detection model
face_detector = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

if face_detector.empty():
    raise RuntimeError("Face detector could not be loaded")

images = sorted(INPUT.rglob("*.jpg"))

if not images:
    raise RuntimeError("No input images found")

detected = 0
not_detected = 0
failed = 0
skipped = 0

print("Starting Full Face Detection...")
print("Total Images:", len(images))

for image_path in tqdm(images):

    relative_path = image_path.relative_to(INPUT)
    save_path = OUTPUT / relative_path

    # Skip previously processed valid images
    if save_path.exists():
        existing = cv2.imread(str(save_path))

        if existing is not None and existing.shape[:2] == (224, 224):
            skipped += 1
            continue

    image = cv2.imread(str(image_path))

    if image is None:
        failed += 1
        continue

    gray = cv2.cvtColor(
        image, cv2.COLOR_BGR2GRAY
    )

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(40, 40)
    )

    if len(faces) == 0:
        not_detected += 1
        continue

    # Select largest face
    x, y, w, h = max(
        faces, key=lambda f: f[2] * f[3]
    )

    # Add margin
    margin = int(0.15 * max(w, h))

    x1 = max(0, x - margin)
    y1 = max(0, y - margin)

    x2 = min(image.shape[1], x + w + margin)
    y2 = min(image.shape[0], y + h + margin)

    # Crop and resize
    face = image[y1:y2, x1:x2]

    if face.size == 0:
        failed += 1
        continue

    face = cv2.resize(face, (224, 224))

    save_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    if cv2.imwrite(str(save_path), face):
        detected += 1
    else:
        failed += 1

total_saved = detected + skipped

print("\n----- FULL FACE DETECTION REPORT -----")
print("Total Images:", len(images))
print("New Faces Saved:", detected)
print("Previously Saved:", skipped)
print("Total Faces Saved:", total_saved)
print("Faces Not Detected:", not_detected)
print("Read/Write Failures:", failed)

rate = total_saved / len(images) * 100

print(f"Face Detection Rate: {rate:.2f}%")

print("\nFull Face Detection Completed!")
