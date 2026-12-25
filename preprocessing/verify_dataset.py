
import cv2
from pathlib import Path
from tqdm import tqdm

# Dataset path
dataset_path = Path(__file__).resolve().parent.parent / "dataset"

# Find all video files
videos = list(dataset_path.rglob("*.mp4"))

valid = 0
invalid = 0
invalid_files = []

print("Starting dataset verification...")
print("Total videos found:", len(videos))

for video in tqdm(videos, desc="Checking videos"):

    cap = cv2.VideoCapture(str(video))

    success, frame = cap.read()

    if success and frame is not None:
        valid += 1
    else:
        invalid += 1
        invalid_files.append(str(video))

    cap.release()

print("\n----- DATASET VERIFICATION REPORT -----")
print("Total Videos:", len(videos))
print("Valid Videos:", valid)
print("Invalid Videos:", invalid)

if invalid_files:
    print("\nInvalid Video Files:")
    for file in invalid_files:
        print(file)

print("\nVerification Completed!")
