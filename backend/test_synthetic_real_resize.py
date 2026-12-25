
from pathlib import Path
from PIL import Image
from tempfile import TemporaryDirectory
from synthetic_detector import predict_synthetic

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "real_test"

images = sorted([
    p for p in TEST_DIR.iterdir()
    if p.is_file() and
    p.suffix.lower() in [".jpg", ".jpeg", ".png"]
])

correct = 0
incorrect = 0
uncertain = 0

print("\n===== REAL IMAGE RESOLUTION TEST =====")

with TemporaryDirectory() as temp_dir:

    for index, image_path in enumerate(images):

        with Image.open(image_path) as img:

            image = img.convert("RGB")

            resized = image.resize(
                (256, 256),
                Image.Resampling.BILINEAR
            )

        temp_path = Path(temp_dir) / f"real_{index + 1}.jpg"

        resized.save(temp_path, quality=95)

        result = predict_synthetic(temp_path)

        prediction = result["prediction"]

        if prediction == "REAL":
            correct += 1

        elif prediction == "FAKE":
            incorrect += 1

        else:
            uncertain += 1

print("\n===== FINAL REAL RESIZE TEST REPORT =====")

print("Total Images:", len(images))
print("Correct REAL:", correct)
print("Incorrect FAKE:", incorrect)
print("Uncertain:", uncertain)

if images:

    print(
        f"REAL Detection Rate: "
        f"{correct / len(images) * 100:.2f}%"
    )

    print(
        f"False Positive Rate: "
        f"{incorrect / len(images) * 100:.2f}%"
    )

print("\nREAL RESOLUTION TEST COMPLETED!")
