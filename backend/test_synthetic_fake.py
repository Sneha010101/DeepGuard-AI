
from pathlib import Path
from synthetic_detector import predict_synthetic

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "synthetic_test"

images = sorted([
    f for f in TEST_DIR.iterdir()
    if f.is_file() and
    f.suffix.lower() in [".jpg", ".jpeg", ".png", ".webp"]
])

correct = 0
incorrect = 0
uncertain = 0
skipped = 0

print("\n===== AI-GENERATED FACE TESTING =====")

for image_path in images:

    try:

        result = predict_synthetic(image_path)

        prediction = result["prediction"]

        if prediction == "FAKE":

            correct += 1
            print("Result: CORRECT")

        elif prediction == "REAL":

            incorrect += 1
            print("Result: INCORRECT")

        else:

            uncertain += 1
            print("Result: UNCERTAIN")

    except Exception as error:

        skipped += 1
        print("Error:", error)

evaluated = correct + incorrect + uncertain

print("\n===== FINAL SYNTHETIC FACE TEST REPORT =====")

print("Total Images:", len(images))
print("Correct FAKE:", correct)
print("Incorrect REAL:", incorrect)
print("Uncertain:", uncertain)
print("Skipped:", skipped)

if evaluated > 0:

    print(
        f"FAKE Detection Rate: "
        f"{correct / evaluated * 100:.2f}%"
    )

    print(
        f"False REAL Rate: "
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

else:
    print("No valid images found!")

print("\nSYNTHETIC FACE TESTING COMPLETED!")
