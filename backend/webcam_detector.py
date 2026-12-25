
import cv2
import time

from pathlib import Path
from tempfile import TemporaryDirectory

from dual_detector import detect_image

# Analyze one frame every 3 seconds
ANALYSIS_INTERVAL = 3

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    raise RuntimeError("Unable to open webcam")

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

last_analysis = 0

deepfake_text = "Waiting..."
synthetic_text = "Waiting..."

deepfake_color = (255, 255, 255)
synthetic_color = (255, 255, 255)


def get_color(prediction):

    if prediction == "REAL":
        return (0, 255, 0)

    elif prediction == "FAKE":
        return (0, 0, 255)

    return (0, 255, 255)


print("\n===== LIVE WEBCAM DETECTION =====")
print("Press Q to close the camera.")

try:

    with TemporaryDirectory() as temp_dir:

        frame_path = Path(temp_dir) / "webcam_frame.jpg"

        while True:

            success, frame = camera.read()

            if not success:
                print("Unable to read camera frame")
                break

            current_time = time.monotonic()

            if current_time - last_analysis >= ANALYSIS_INTERVAL:

                try:

                    if not cv2.imwrite(str(frame_path), frame):
                        raise RuntimeError("Frame saving failed")

                    result = detect_image(
                        frame_path,
                        mode="both"
                    )

                    deepfake = result["deepfake_detection"]

                    synthetic = result["synthetic_detection"]

                    d_prediction = deepfake["prediction"]
                    s_prediction = synthetic["prediction"]

                    print("Xception Prediction:", d_prediction)
                    print("Synthetic Prediction:", s_prediction)

                    if d_prediction == "NO_FACE":

                        deepfake_text = "Xception: NO FACE"
                        synthetic_text = "Synthetic: NO FACE"

                        deepfake_color = (0, 255, 255)
                        synthetic_color = (0, 255, 255)

                    else:

                        deepfake_text = (
                            f"Xception: {d_prediction} "
                            f"{deepfake.get('confidence', 0):.2f}%"
                        )

                        synthetic_text = (
                            f"Synthetic: {s_prediction} "
                            f"{synthetic.get('confidence', 0):.2f}%"
                        )

                        deepfake_color = get_color(d_prediction)
                        synthetic_color = get_color(s_prediction)

                except Exception as error:

                    print("Analysis error:", error)

                    deepfake_text = "Analysis error"
                    synthetic_text = "Analysis error"

                    deepfake_color = (0, 255, 255)
                    synthetic_color = (0, 255, 255)

                last_analysis = time.monotonic()

            # Information panel
            cv2.rectangle(
                frame,
                (0, 0),
                (frame.shape[1], 125),
                (20, 20, 20),
                -1
            )

            cv2.putText(
                frame,
                "AI FACE DETECTION SYSTEM",
                (15, 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                deepfake_text,
                (15, 55),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                deepfake_color,
                2
            )

            cv2.putText(
                frame,
                synthetic_text,
                (15, 85),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                synthetic_color,
                2
            )

            cv2.putText(
                frame,
                "Experimental results - not proof",
                (15, 110),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (200, 200, 200),
                1
            )

            cv2.putText(
                frame,
                "Press Q to Exit",
                (15, frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

            cv2.imshow("AI Face Detection System", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

finally:

    camera.release()
    cv2.destroyAllWindows()

print("\nWEBCAM DETECTION CLOSED!")
