
from pathlib import Path
from image_detector import predict_image

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "fake_test"

images = sorted([
    file for file in TEST_DIR.iterdir()
    if file.suffix.lower() in [".jpg", ".jpeg", ".png"]
])

correct = 0
incorrect = 0
uncertain = 0
skipped = 0

for image_path in images:

    print("\nTesting:", image_path.name)

    try:

        result = predict_image(image_path)

        prediction = result["prediction"]

        if prediction == "FAKE":
            correct += 1

        elif prediction == "REAL":
            incorrect += 1

        elif prediction == "UNCERTAIN":
            uncertain += 1

        else:
            skipped += 1

    except Exception as error:

        print("Error:", error)
        skipped += 1

evaluated = correct + incorrect + uncertain

print("\n===== FAKE IMAGE TEST REPORT =====")

print("Total Images:", len(images))
print("Correct FAKE Predictions:", correct)
print("Incorrect REAL Predictions:", incorrect)
print("Uncertain Predictions:", uncertain)
print("Skipped Images:", skipped)

if evaluated > 0:

    print(
        f"Fake Detection Rate: "
        f"{correct / evaluated * 100:.2f}%"
    )

    print(
        f"False Negative Rate: "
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
