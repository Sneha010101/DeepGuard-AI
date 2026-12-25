
import cv2
import csv
import numpy as np
from pathlib import Path
from tqdm import tqdm

BASE = Path(__file__).resolve().parent.parent

SPLITS = BASE / "dataset" / "splits"
OUTPUT = BASE / "dataset" / "full_frames"

FRAMES_PER_VIDEO = 5

total_frames = 0
failed_frames = 0

for split in ["train", "val", "test"]:

    csv_file = SPLITS / f"{split}_dataset.csv"

    with open(csv_file, newline="") as file:
        rows = list(csv.DictReader(file))

    print(f"\nProcessing {split.upper()} dataset...")
    print("Total videos:", len(rows))

    split_frames = 0

    for row in tqdm(rows):

        video_path = BASE / row["video_path"]

        label = "real" if row["label"] == "0" else "fake"

        save_folder = OUTPUT / split / label
        save_folder.mkdir(parents=True, exist_ok=True)

        cap = cv2.VideoCapture(str(video_path))

        frame_count = int(
            cap.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        if frame_count <= 0:
            failed_frames += FRAMES_PER_VIDEO
            cap.release()
            continue

        positions = np.linspace(
            0,
            frame_count - 1,
            min(FRAMES_PER_VIDEO, frame_count),
            dtype=int
        )

        for i, position in enumerate(positions):

            filename = (
                f"{row['method']}_{video_path.stem}_{i}.jpg"
            )

            save_path = save_folder / filename

            # Skip already extracted images
            if save_path.exists():
                split_frames += 1
                total_frames += 1
                continue

            cap.set(
                cv2.CAP_PROP_POS_FRAMES,
                int(position)
            )

            success, frame = cap.read()

            if not success:
                failed_frames += 1
                continue

            if cv2.imwrite(str(save_path), frame):
                split_frames += 1
                total_frames += 1
            else:
                failed_frames += 1

        cap.release()

    print(f"{split.upper()} frames saved: {split_frames}")

print("\n----- FULL FRAME EXTRACTION REPORT -----")
print("Total Frames:", total_frames)
print("Failed Frames:", failed_frames)
print("Full Frame Extraction Completed!")
