
import csv
from pathlib import Path
from video_detector import predict_video

BASE_DIR = Path(__file__).resolve().parent.parent

TEST_DIR = BASE_DIR / "uploads" / "video_test"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

results = []

for category in ["real", "fake"]:

    folder = TEST_DIR / category
    videos = sorted(folder.glob("*.mp4"))[:5]

    expected = category.upper()

    print(f"\n===== TESTING {expected} VIDEOS =====")

    for index, video in enumerate(videos, 1):

        print(f"\nVideo {index}/{len(videos)}")
        print("File:", video.name)

        try:

            result = predict_video(video)

            prediction = result.get(
                "prediction", "ERROR"
            )

            if prediction == expected:
                status = "CORRECT"

            elif prediction == "UNCERTAIN":
                status = "UNCERTAIN"

            elif prediction in ["REAL", "FAKE"]:
                status = "INCORRECT"

            else:
                status = "SKIPPED"

            results.append({
                "video": video.name,
                "actual": expected,
                "prediction": prediction,
                "fake_score": result.get("fake_score", ""),
                "real_score": result.get("real_score", ""),
                "status": status
            })

        except Exception as error:

            print("Error:", error)

            results.append({
                "video": video.name,
                "actual": expected,
                "prediction": "ERROR",
                "fake_score": "",
                "real_score": "",
                "status": "SKIPPED"
            })

print("\n===== FINAL BATCH TEST REPORT =====")

for category in ["REAL", "FAKE"]:

    subset = [
        r for r in results
        if r["actual"] == category
    ]

    print(f"\n{category} VIDEOS:")
    print("Total:", len(subset))

    for status in [
        "CORRECT",
        "INCORRECT",
        "UNCERTAIN",
        "SKIPPED"
    ]:

        count = sum(
            r["status"] == status
            for r in subset
        )

        print(f"{status}: {count}")

report_path = REPORT_DIR / "video_batch_results.csv"

with open(
    report_path, "w", newline="", encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "video",
            "actual",
            "prediction",
            "fake_score",
            "real_score",
            "status"
        ]
    )

    writer.writeheader()
    writer.writerows(results)

print("\nTotal Videos Tested:", len(results))
print("Report Saved:", report_path)
print("\nBATCH TESTING COMPLETED!")
