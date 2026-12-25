import csv
import random
import cv2

from pathlib import Path
from collections import Counter
from tempfile import TemporaryDirectory

from dual_detector import detect_deepfake


BASE = Path(__file__).resolve().parent.parent
SPLITS = BASE / "dataset" / "splits"

random_generator = random.Random(42)


def read_dataset(filename):

    with open(
        SPLITS / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


train = read_dataset("train_dataset.csv")
validation = read_dataset("val_dataset.csv")
test = read_dataset("test_dataset.csv")


def video_paths(rows):

    return {
        row["video_path"].replace("\\", "/").lower()
        for row in rows
    }


overlap = video_paths(test) & (
    video_paths(train) | video_paths(validation)
)

print("\n===== DATASET CHECK =====")

print("Training videos:", len(train))
print("Validation videos:", len(validation))
print("Testing videos:", len(test))
print("Duplicate video paths:", len(overlap))

if overlap:
    raise SystemExit(
        "STOP: Dataset split overlap detected."
    )


def source_ids(rows):

    ids = set()

    for row in rows:

        name = Path(
            row["video_path"].replace("\\", "/")
        ).stem

        ids.update(
            part for part in name.split("_")
            if part.isdigit()
        )

    return ids


source_overlap = source_ids(test) & (
    source_ids(train) | source_ids(validation)
)

print("Overlapping source IDs:", len(source_overlap))

if source_overlap:
    raise SystemExit(
        "STOP: Possible source-video leakage detected."
    )


real_samples = [
    row for row in test
    if row["method"] == "Real"
]

selected = random_generator.sample(
    real_samples, 25
)

methods = [
    "Deepfakes",
    "Face2Face",
    "FaceShifter",
    "FaceSwap",
    "NeuralTextures"
]

for method in methods:

    samples = [
        row for row in test
        if row["method"] == method
    ]

    selected.extend(
        random_generator.sample(samples, 5)
    )

random_generator.shuffle(selected)


actual_real = Counter()
actual_fake = Counter()

print("\n===== XCEPTION EVALUATION =====")
print("Selected videos:", len(selected))


with TemporaryDirectory() as temp_dir:

    frame_path = Path(temp_dir) / "frame.png"

    for index, row in enumerate(selected, start=1):

        video_path = BASE / row["video_path"]

        expected = (
            "REAL"
            if row["method"] == "Real"
            else "FAKE"
        )

        prediction = "ERROR"

        if video_path.is_file():

            cap = cv2.VideoCapture(str(video_path))

            try:

                frames = int(
                    cap.get(cv2.CAP_PROP_FRAME_COUNT)
                )

                if cap.isOpened() and frames > 0:

                    cap.set(
                        cv2.CAP_PROP_POS_FRAMES,
                        frames // 2
                    )

                    success, frame = cap.read()

                    if success:

                        if cv2.imwrite(
                            str(frame_path), frame
                        ):

                            result = detect_deepfake(
                                frame_path
                            )

                            prediction = result.get(
                                "prediction", "ERROR"
                            )

            except Exception as error:

                print("Error:", error)

            finally:

                cap.release()

        else:

            print("Missing video:", video_path)

        if expected == "REAL":
            actual_real[prediction] += 1
        else:
            actual_fake[prediction] += 1

        print(
            f"[{index}/{len(selected)}] "
            f"{video_path.name} | "
            f"Actual: {expected} | "
            f"Predicted: {prediction}"
        )


correct = (
    actual_real["REAL"] +
    actual_fake["FAKE"]
)

total = len(selected)

uncertain = (
    actual_real["UNCERTAIN"] +
    actual_fake["UNCERTAIN"]
)

wrong = (
    actual_real["FAKE"] +
    actual_fake["REAL"]
)

print("\n===== FINAL EVALUATION =====")

print("Actual REAL:", dict(actual_real))
print("Actual FAKE:", dict(actual_fake))

print("Total:", total)
print("Correct:", correct)
print("Wrong:", wrong)
print("Uncertain:", uncertain)

print(
    "No face:",
    actual_real["NO_FACE"] +
    actual_fake["NO_FACE"]
)

print(
    "Errors:",
    actual_real["ERROR"] +
    actual_fake["ERROR"]
)

print(
    "Correct Classification Rate:",
    f"{correct / total * 100:.2f}%"
)

print(
    "Real Detection Rate:",
    f"{actual_real['REAL'] / 25 * 100:.2f}%"
)

print(
    "Fake Detection Rate:",
    f"{actual_fake['FAKE'] / 25 * 100:.2f}%"
)

print("\nEVALUATION COMPLETED!")