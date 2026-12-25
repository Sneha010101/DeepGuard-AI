
from pathlib import Path
from PIL import Image
from tempfile import TemporaryDirectory
from synthetic_detector import predict_synthetic

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "synthetic_test"

images = sorted(TEST_DIR.glob("*.jpg"))

correct = 0
incorrect = 0
uncertain = 0

print("\n===== RESOLUTION COMPATIBILITY TEST =====")

with TemporaryDirectory() as temp_dir:

    for image_path in images:

        with Image.open(image_path) as img:

            image = img.convert("RGB")

            resized = image.resize(
                (256, 256),
                Image.Resampling.BILINEAR
            )

        temp_path = Path(temp_dir) / image_path.name

        resized.save(temp_path, quality=95)

        result = predict_synthetic(temp_path)

        prediction = result["prediction"]

        if prediction == "FAKE":
            correct += 1

        elif prediction == "REAL":
            incorrect += 1

        else:
            uncertain += 1

print("\n===== FINAL RESIZE TEST REPORT =====")

print("Total Images:", len(images))
print("Correct FAKE:", correct)
print("Incorrect REAL:", incorrect)
print("Uncertain:", uncertain)

if images:
    print(
        f"FAKE Detection Rate: "
        f"{correct / len(images) * 100:.2f}%"
    )

print("\nRESOLUTION TEST COMPLETED!")
