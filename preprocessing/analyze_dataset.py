
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

DATASET = BASE / "dataset" / "full_faces"
FRAMES = BASE / "dataset" / "full_frames"

total_real = 0
total_fake = 0

print("----- DATASET ANALYSIS REPORT -----")

for split in ["train", "val", "test"]:

    real = len(list(
        (DATASET / split / "real").glob("*.jpg")
    ))

    fake = len(list(
        (DATASET / split / "fake").glob("*.jpg")
    ))

    original_real = len(list(
        (FRAMES / split / "real").glob("*.jpg")
    ))

    original_fake = len(list(
        (FRAMES / split / "fake").glob("*.jpg")
    ))

    total = real + fake

    total_real += real
    total_fake += fake

    print(f"\n{split.upper()} DATASET")
    print("Real Faces:", real)
    print("Fake Faces:", fake)
    print("Total Faces:", total)

    if total > 0:
        print(f"Real Percentage: {real/total*100:.2f}%")
        print(f"Fake Percentage: {fake/total*100:.2f}%")

    if real > 0:
        print(f"Fake to Real Ratio: {fake/real:.2f}:1")

    if original_real > 0:
        print(f"Real Detection Rate: {real/original_real*100:.2f}%")

    if original_fake > 0:
        print(f"Fake Detection Rate: {fake/original_fake*100:.2f}%")

print("\n----- FINAL SUMMARY -----")
print("Total Real Faces:", total_real)
print("Total Fake Faces:", total_fake)
print("Total Dataset:", total_real + total_fake)

print("\nDataset Analysis Completed!")
