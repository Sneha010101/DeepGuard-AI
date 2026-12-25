
import json
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATASET = BASE / "dataset"
SPLITS = DATASET / "splits"

METHODS = [
    "Deepfakes",
    "Face2Face",
    "FaceShifter",
    "FaceSwap",
    "NeuralTextures"
]

all_ids = set()

for split in ["train", "val", "test"]:

    with open(SPLITS / f"{split}.json") as file:
        pairs = json.load(file)

    ids = {video_id for pair in pairs for video_id in pair}

    if all_ids.intersection(ids):
        raise ValueError("Data leakage detected!")

    all_ids.update(ids)

    rows = []
    real_count = 0
    fake_count = 0

    # Real videos
    real_folder = (
        DATASET / "original_sequences"
        / "youtube" / "c40" / "videos"
    )

    for video_id in sorted(ids):
        video = real_folder / f"{video_id}.mp4"

        if video.exists():
            rows.append([str(video.relative_to(BASE)), 0, "Real"])
            real_count += 1

    # Fake videos
    for method in METHODS:

        fake_folder = (
            DATASET / "manipulated_sequences"
            / method / "c40" / "videos"
        )

        for video in sorted(fake_folder.glob("*.mp4")):

            parts = video.stem.split("_")

            if len(parts) == 2 and all(p in ids for p in parts):
                rows.append([
                    str(video.relative_to(BASE)), 1, method
                ])
                fake_count += 1

    # Save dataset manifest
    output = SPLITS / f"{split}_dataset.csv"

    with open(output, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["video_path", "label", "method"])
        writer.writerows(rows)

    print(f"\n{split.upper()} DATASET")
    print("Real Videos:", real_count)
    print("Fake Videos:", fake_count)
    print("Total Videos:", len(rows))

print("\nDataset Splitting Completed!")
