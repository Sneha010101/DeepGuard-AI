from pathlib import Path
from dual_detector import detect_deepfake

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_FOLDERS = {
    "REAL": BASE_DIR / "uploads" / "real_test",
    "FAKE": BASE_DIR / "uploads" / "fake_test"
}

summary = {}

for expected, folder in TEST_FOLDERS.items():

    counts = {
        "REAL": 0,
        "FAKE": 0,
        "UNCERTAIN": 0,
        "NO_FACE": 0,
        "ERROR": 0
    }

    if not folder.is_dir():
        print("Folder missing:", folder)
        continue

    files = [
        p for p in sorted(folder.iterdir())
        if p.is_file()
        and p.suffix.lower() in
        [".jpg", ".jpeg", ".png", ".webp"]
    ]

    print(f"\n===== {expected} IMAGE TEST =====")

    for image_path in files:

        try:

            result = detect_deepfake(image_path)

            prediction = result["prediction"]

            if prediction not in counts:
                prediction = "ERROR"

            counts[prediction] += 1

            print(
                image_path.name,
                "| Expected:", expected,
                "| Predicted:", prediction,
                "| Confidence:",
                result.get("confidence", "N/A")
            )

        except Exception as error:

            counts["ERROR"] += 1

            print(image_path.name, "| Error:", error)

    summary[expected] = counts

    print("\n===== CLASS SUMMARY =====")
    print("Total images:", len(files))
    print("Correct:", counts[expected])
    print("REAL predictions:", counts["REAL"])
    print("FAKE predictions:", counts["FAKE"])
    print("Uncertain:", counts["UNCERTAIN"])
    print("No face detected:", counts["NO_FACE"])
    print("Errors:", counts["ERROR"])

    if files:
        rate = counts[expected] / len(files) * 100
        print(f"Correct classification rate: {rate:.2f}%")

print("\n===== FINAL CONFUSION MATRIX =====")

print("Actual REAL:", summary.get("REAL", {}))
print("Actual FAKE:", summary.get("FAKE", {}))

print("\nTESTING COMPLETED!")