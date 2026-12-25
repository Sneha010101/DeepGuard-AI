
import cv2
import time
import re
import uuid
import numpy as np

from pathlib import Path
from face_landmarks import FacialLandmarkDetector
from mouth_region import MouthRegionExtractor


BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_DIR = BASE_DIR / "dataset" / "tongue_hd"

CLASSES = {
    0: "tongue_not_visible",
    1: "tongue_visible"
}

TARGET_PER_CLASS = 50
CAPTURE_INTERVAL = 1.0

MIN_BRIGHTNESS = 70
MAX_BRIGHTNESS = 210
MIN_SHARPNESS = 50


def count_images(folder):
    return len(list(folder.glob("*.jpg")))


def check_quality(mouth):

    gray = cv2.cvtColor(mouth, cv2.COLOR_BGR2GRAY)

    brightness = float(gray.mean())

    sharpness = float(
        cv2.Laplacian(gray, cv2.CV_64F).var()
    )

    if brightness < MIN_BRIGHTNESS:
        return False, brightness, sharpness, "LOW LIGHT"

    if brightness > MAX_BRIGHTNESS:
        return False, brightness, sharpness, "TOO BRIGHT"

    if sharpness < MIN_SHARPNESS:
        return False, brightness, sharpness, "POSSIBLE BLUR"

    return True, brightness, sharpness, "GOOD QUALITY"


def main():

    print("\n===== DEEPGUARD AI =====")
    print("HD TONGUE DATASET COLLECTION")

    consent = input(
        "Do you consent to saving mouth images? (yes/no): "
    ).strip().lower()

    if consent != "yes":
        print("Collection cancelled.")
        return

    participant = input(
        "Enter participant ID (example P001): "
    ).strip().upper()

    if not re.fullmatch(r"P[0-9]{3,6}", participant):
        print("Invalid participant ID.")
        return

    folders = {}

    for label, class_name in CLASSES.items():

        folder = DATASET_DIR / class_name / participant

        folder.mkdir(parents=True, exist_ok=True)

        folders[label] = folder

    counts = {
        label: count_images(folder)
        for label, folder in folders.items()
    }

    detector = FacialLandmarkDetector()
    extractor = MouthRegionExtractor()

    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    selected_class = 0
    collecting = False
    last_capture = 0.0

    accepted = 0
    rejected = 0

    first_frame = True

    try:

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        print("\nParticipant:", participant)
        print("0 - Tongue not visible")
        print("1 - Tongue visible")
        print("S - Start collection")
        print("P - Pause collection")
        print("Q - Exit")

        while True:

            success, frame = camera.read()

            if not success:
                print("Camera frame unavailable.")
                break

            height, width = frame.shape[:2]

            if first_frame:
                print(f"Actual resolution: {width} x {height}")
                first_frame = False

            result = detector.detect(frame)

            mouth, box = extractor.extract(frame, result)

            now = time.monotonic()

            preview = np.zeros(
                (256, 256, 3), dtype=np.uint8
            )

            quality_ok = False
            brightness = 0.0
            sharpness = 0.0
            quality_status = "MOUTH UNAVAILABLE"
            color = (0, 0, 255)

            if mouth is not None:

                x1, y1, x2, y2 = box

                quality_ok, brightness, sharpness, quality_status = (
                    check_quality(mouth)
                )

                if quality_ok:
                    color = (0, 255, 150)
                else:
                    color = (0, 165, 255)

                cv2.rectangle(
                    frame, (x1, y1), (x2, y2), color, 2
                )

                preview = cv2.resize(mouth, (256, 256))

                if collecting:

                    if counts[selected_class] >= TARGET_PER_CLASS:

                        collecting = False

                        print("Category target completed!")

                    elif now - last_capture >= CAPTURE_INTERVAL:

                        last_capture = now

                        if quality_ok:

                            filename = (
                                f"{participant}_{uuid.uuid4().hex}.jpg"
                            )

                            save_path = (
                                folders[selected_class] / filename
                            )

                            saved = cv2.imwrite(
                                str(save_path),
                                mouth,
                                [cv2.IMWRITE_JPEG_QUALITY, 95]
                            )

                            if saved:

                                counts[selected_class] += 1
                                accepted += 1

                                print(
                                    f"SAVED | {CLASSES[selected_class]} | "
                                    f"{counts[selected_class]}/{TARGET_PER_CLASS} | "
                                    f"Brightness: {brightness:.2f} | "
                                    f"Sharpness: {sharpness:.2f}"
                                )

                                if counts[selected_class] >= TARGET_PER_CLASS:

                                    collecting = False
                                    print("Category target completed!")

                            else:

                                collecting = False
                                print("Image saving failed.")

                        else:

                            rejected += 1

                            print(
                                f"REJECTED | {quality_status} | "
                                f"Brightness: {brightness:.2f} | "
                                f"Sharpness: {sharpness:.2f}"
                            )

            else:

                if collecting:

                    collecting = False
                    print("Tracking lost. Collection paused.")

            panel = np.zeros(
                (300, width, 3), dtype=np.uint8
            )

            lines = [
                "DEEPGUARD AI - HD DATASET COLLECTOR",
                f"Participant: {participant}",
                f"Resolution: {width} x {height}",
                f"Class: {CLASSES[selected_class]}",
                f"Tongue visible: {counts[1]}/{TARGET_PER_CLASS}",
                f"Tongue not visible: {counts[0]}/{TARGET_PER_CLASS}",
                f"Brightness: {brightness:.2f}",
                f"Sharpness: {sharpness:.2f}",
                f"Quality: {quality_status}",
                f"Status: {'COLLECTING' if collecting else 'PAUSED'}",
                f"Session saved: {accepted} | Rejected: {rejected}",
                "0/1: Class | S: Start | P: Pause | Q: Exit"
            ]

            for index, line in enumerate(lines):

                cv2.putText(
                    panel,
                    line,
                    (15, 22 + index * 24),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.60,
                    color if index == 8 else (255, 255, 255),
                    1
                )

            display = np.vstack([panel, frame])

            display = cv2.resize(display, (960, 765))

            cv2.imshow(
                "DeepGuard AI - HD Dataset Collector",
                display
            )

            cv2.imshow("HD Mouth Preview", preview)

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            elif key == ord("0"):

                selected_class = 0
                collecting = False
                print("\nSelected: TONGUE NOT VISIBLE")

            elif key == ord("1"):

                selected_class = 1
                collecting = False
                print("\nSelected: TONGUE VISIBLE")

            elif key == ord("s"):

                if mouth is None:

                    print("Mouth region unavailable.")

                elif counts[selected_class] >= TARGET_PER_CLASS:

                    print("Category already completed.")

                else:

                    collecting = True
                    last_capture = time.monotonic()

                    print("Collection started!")

            elif key == ord("p"):

                collecting = False
                print("Collection paused.")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\n===== COLLECTION SUMMARY =====")
        print("Participant:", participant)
        print("Tongue visible:", counts[1])
        print("Tongue not visible:", counts[0])
        print("Total images:", sum(counts.values()))
        print("New images saved:", accepted)
        print("Rejected capture attempts:", rejected)
        print("\nHD DATASET COLLECTION CLOSED!")


if __name__ == "__main__":
    main()
