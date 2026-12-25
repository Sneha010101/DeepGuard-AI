
import cv2
import hashlib

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = BASE_DIR / "dataset" / "tongue"

CLASSES = [
    "tongue_visible",
    "tongue_not_visible"
]

EXPECTED_SIZE = (128, 128)

BLUR_THRESHOLD = 50.0


def verify_dataset():

    total = 0
    valid = 0
    corrupted = 0
    wrong_size = 0
    duplicates = 0
    blurry = 0

    seen_hashes = {}

    print("\n===== DEEPGUARD AI =====")
    print("TONGUE DATASET VERIFICATION")

    for class_name in CLASSES:

        folder = DATASET_DIR / class_name

        images = sorted(folder.rglob("*.jpg"))

        print(f"\nCategory: {class_name}")
        print(f"Images found: {len(images)}")

        for image_path in images:

            total += 1

            image = cv2.imread(str(image_path))

            if image is None:

                corrupted += 1

                print("CORRUPTED:", image_path.name)

                continue

            height, width = image.shape[:2]

            if (width, height) != EXPECTED_SIZE:

                wrong_size += 1

                print("WRONG SIZE:", image_path.name)

                continue

            valid += 1

            image_hash = hashlib.sha256(
                image.tobytes()
            ).hexdigest()

            if image_hash in seen_hashes:

                duplicates += 1

                print("DUPLICATE:", image_path.name)

            else:

                seen_hashes[image_hash] = image_path

            gray = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2GRAY
            )

            blur_score = cv2.Laplacian(
                gray,
                cv2.CV_64F
            ).var()

            if blur_score < BLUR_THRESHOLD:

                blurry += 1

                print(
                    "POSSIBLE BLUR:",
                    image_path.name,
                    round(blur_score, 2)
                )

    print("\n===== VERIFICATION SUMMARY =====")

    print("Total images:", total)
    print("Valid images:", valid)
    print("Corrupted images:", corrupted)
    print("Wrong resolution:", wrong_size)
    print("Exact duplicates:", duplicates)
    print("Possibly blurry images:", blurry)

    if total == 0:

        print("\nNO IMAGES FOUND!")

    elif corrupted == 0 and wrong_size == 0:

        print("\nBASIC DATASET VALIDATION PASSED!")

    else:

        print("\nDATASET NEEDS CORRECTION!")

    print("\nManual label and crop review pending.")


if __name__ == "__main__":

    verify_dataset()
