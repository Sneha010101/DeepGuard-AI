
import cv2
import numpy as np

from pathlib import Path
from tempfile import TemporaryDirectory

from face_detector import detect_faces
from image_detector import predict_image

BASE_DIR = Path(__file__).resolve().parent.parent

MAX_FRAMES = 20
THRESHOLD = 70.0
MIN_VALID_FRAMES = 5


def predict_video(video_path):

    video_path = Path(video_path)

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        cap.release()
        return {"error": "Unable to open video"}

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    fps = cap.get(cv2.CAP_PROP_FPS)

    print("\n===== VIDEO INFORMATION =====")
    print("Video:", video_path.name)
    print("Total Frames:", total_frames)
    print("FPS:", round(fps, 2))

    if total_frames <= 0:
        cap.release()
        return {"error": "Invalid frame count"}

    frame_indices = np.unique(
        np.linspace(
            0,
            total_frames - 1,
            min(MAX_FRAMES, total_frames),
            dtype=int
        )
    )

    fake_scores = []
    real_scores = []

    fake_count = 0
    real_count = 0
    uncertain_count = 0
    skipped = 0

    try:

        with TemporaryDirectory() as temp_dir:

            temp_dir = Path(temp_dir)

            for index in frame_indices:

                cap.set(
                    cv2.CAP_PROP_POS_FRAMES,
                    int(index)
                )

                success, frame = cap.read()

                if not success:
                    skipped += 1
                    continue

                print(f"\nAnalyzing Frame: {index}")

                frame_path = temp_dir / "frame.png"

                if not cv2.imwrite(str(frame_path), frame):
                    skipped += 1
                    continue

                faces = detect_faces(str(frame_path))

                if len(faces) == 0:
                    print("No Face Detected!")
                    skipped += 1
                    continue

                face_path = temp_dir / "face.jpg"

                if not cv2.imwrite(
                    str(face_path), faces[0]
                ):
                    skipped += 1
                    continue

                result = predict_image(face_path)

                fake_scores.append(result["fake_score"])
                real_scores.append(result["real_score"])

                prediction = result["prediction"]

                if prediction == "FAKE":
                    fake_count += 1

                elif prediction == "REAL":
                    real_count += 1

                else:
                    uncertain_count += 1

    finally:

        cap.release()

    analyzed = len(fake_scores)

    if analyzed == 0:

        return {
            "prediction": "NO_FACE",
            "analyzed_frames": 0,
            "skipped_frames": skipped
        }

    avg_fake = float(np.mean(fake_scores))
    avg_real = float(np.mean(real_scores))

    if analyzed < MIN_VALID_FRAMES:

        prediction = "UNCERTAIN"

    elif avg_fake >= THRESHOLD:

        prediction = "FAKE"

    elif avg_real >= THRESHOLD:

        prediction = "REAL"

    else:

        prediction = "UNCERTAIN"

    result = {
        "video": video_path.name,
        "prediction": prediction,
        "confidence": round(max(avg_fake, avg_real), 2),
        "fake_score": round(avg_fake, 2),
        "real_score": round(avg_real, 2),
        "sampled_frames": len(frame_indices),
        "analyzed_frames": analyzed,
        "fake_frames": fake_count,
        "real_frames": real_count,
        "uncertain_frames": uncertain_count,
        "skipped_frames": skipped
    }

    print("\n===== FINAL VIDEO ANALYSIS =====")

    for key, value in result.items():

        print(f"{key}: {value}")

    print("\nVIDEO ANALYSIS COMPLETED!")

    return result


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser()

    parser.add_argument("video_path")

    args = parser.parse_args()

    result = predict_video(args.video_path)

    print(result)
