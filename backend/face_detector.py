
import cv2

from pathlib import Path

cascade_path = (
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

face_cascade = cv2.CascadeClassifier(cascade_path)

if face_cascade.empty():
    raise RuntimeError("Face cascade loading failed")


def detect_faces(image_path):

    image = cv2.imread(str(image_path))

    if image is None:
        return []

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    # Original face detection
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(40, 40)
    )

    # Fallback for low-light images
    if len(faces) == 0:

        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        enhanced_gray = clahe.apply(gray)

        faces = face_cascade.detectMultiScale(
            enhanced_gray,
            scaleFactor=1.05,
            minNeighbors=4,
            minSize=(40, 40)
        )

    if len(faces) == 0:
        print("Face Detection: NO FACE FOUND")
        return []

    # Select largest detected face
    x, y, w, h = max(
        faces,
        key=lambda face: face[2] * face[3]
    )

    # Preserve original training crop margin
    margin = int(0.15 * max(w, h))

    x1 = max(0, x - margin)
    y1 = max(0, y - margin)

    x2 = min(
        image.shape[1],
        x + w + margin
    )

    y2 = min(
        image.shape[0],
        y + h + margin
    )

    face = image[y1:y2, x1:x2]

    if face.size == 0:
        return []

    face = cv2.resize(face, (224, 224))

    print("Face Detection: SUCCESS")

    return [face]
