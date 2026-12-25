
import csv
from pathlib import Path
from synthetic_detector import predict_synthetic

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "final_test"

REPORT_PATH = BASE_DIR / "reports" / "synthetic_final_test.csv"

results = []

print("\n===== FINAL INDEPENDENT TESTING =====")

for category in ["real", "fake"]:

    folder = TEST_DIR / category

    images = sorted([
        p for p in folder.iterdir()
        if p.is_file() and
        p.suffix.lower() in [
            ".jpg", ".jpeg", ".png", ".webp"
        ]
    ])

    expected = category.upper()

    for image_path in images:

        try:

            result = predict_synthetic(image_path)

            prediction = result["prediction"]

            if prediction == expected:
                status = "CORRECT"

            elif prediction == "UNCERTAIN":
                status = "UNCERTAIN"

            else:
                status = "INCORRECT"

            results.append({
                "image": image_path.name,
                "actual": expected,
                "prediction": prediction,
                "confidence": result["confidence"],
                "fake_score": result["fake_score"],
                "real_score": result["real_score"],
                "status": status
            })

            print("Actual:", expected)
            print("Result:", status)

        except Exception as error:

            print("Error:", error)

            results.append({
                "image": image_path.name,
                "actual": expected,
                "prediction": "ERROR",
                "confidence": "",
                "fake_score": "",
                "real_score": "",
                "status": "SKIPPED"
            })


print("\n===== CLASS-WISE TEST REPORT =====")

for category in ["REAL", "FAKE"]:

    rows = [
        r for r in results
        if r["actual"] == category
    ]

    correct = sum(
        r["status"] == "CORRECT" for r in rows
    )

    incorrect = sum(
        r["status"] == "INCORRECT" for r in rows
    )

    uncertain = sum(
        r["status"] == "UNCERTAIN" for r in rows
    )

    skipped = sum(
        r["status"] == "SKIPPED" for r in rows
    )

    print(f"\nCategory: {category}")
    print("Total:", len(rows))
    print("Correct:", correct)
    print("Incorrect:", incorrect)
    print("Uncertain:", uncertain)
    print("Skipped:", skipped)

    if rows:
        print(
            f"Detection Rate: "
            f"{correct / len(rows) * 100:.2f}%"
        )


total = len(results)

correct = sum(
    r["status"] == "CORRECT" for r in results
)

incorrect = sum(
    r["status"] == "INCORRECT" for r in results
)

uncertain = sum(
    r["status"] == "UNCERTAIN" for r in results
)

skipped = sum(
    r["status"] == "SKIPPED" for r in results
)

print("\n===== FINAL INDEPENDENT TEST REPORT =====")

print("Total Images:", total)
print("Correct Predictions:", correct)
print("Incorrect Predictions:", incorrect)
print("Uncertain Predictions:", uncertain)
print("Skipped:", skipped)

if total > 0:

    print(
        f"Overall Correct Prediction Rate: "
        f"{correct / total * 100:.2f}%"
    )

    print(
        f"Coverage: "
        f"{(correct + incorrect) / total * 100:.2f}%"
    )

    REPORT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    with open(
        REPORT_PATH, "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print("\nReport Saved:", REPORT_PATH)

print("\nFINAL TESTING COMPLETED!")
