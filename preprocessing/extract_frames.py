
import cv2
import csv
import random
import numpy as np
from pathlib import Path
from tqdm import tqdm

BASE = Path(__file__).resolve().parent.parent
SPLITS = BASE / "dataset" / "splits"
OUTPUT = BASE / "dataset" / "pilot_frames"

FRAMES_PER_VIDEO = 5
VIDEOS_PER_CLASS = 10

random.seed(42)

total_frames = 0

for split in ["train", "val", "test"]:

    csv_file = SPLITS / f"{split}_dataset.csv"

    with open(csv_file, newline="") as file:
        rows = list(csv.DictReader(file))

    real = [r for r in rows if r["label"] == "0"]
    fake = [r for r in rows if r["label"] == "1"]

    selected = (
        random.sample(real, min(VIDEOS_PER_CLASS, len(real)))
        + random.sample(fake, min(VIDEOS_PER_CLASS, len(fake)))
    )

    print(f"\nProcessing {split.upper()} dataset...")

    split_frames = 0

    for row in tqdm(selected):

        video_path = BASE / row["video_path"]

        label = "real" if row["label"] == "0" else "fake"

        save_folder = OUTPUT / split / label
        save_folder.mkdir(parents=True, exist_ok=True)

        cap = cv2.VideoCapture(str(video_path))

        frame_count = int(
            cap.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        if frame_count <= 0:
            cap.release()
            continue

        positions = np.linspace(
            0,
            frame_count - 1,
            min(FRAMES_PER_VIDEO, frame_count),
            dtype=int
        )

        for i, position in enumerate(positions):

            cap.set(cv2.CAP_PROP_POS_FRAMES, int(position))

            success, frame = cap.read()

            if not success:
                continue

            filename = (
                f"{row['method']}_{video_path.stem}_{i}.jpg"
            )

            save_path = save_folder / filename

            if cv2.imwrite(str(save_path), frame):
                split_frames += 1
                total_frames += 1

        cap.release()

    print(f"{split.upper()} frames saved: {split_frames}")

print("\n----- FRAME EXTRACTION REPORT -----")
print("Total frames extracted:", total_frames)
print("Frame Extraction Completed!")
