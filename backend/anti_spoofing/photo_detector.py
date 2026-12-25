
import cv2
import numpy as np
import time

from model_loader import AntiSpoofingModel
from face_preprocessor import FacePreprocessor


class PhotoAntiSpoofingDetector:

    def __init__(self):

        self.model = AntiSpoofingModel()
        self.preprocessor = FacePreprocessor()

    @staticmethod
    def softmax(logits):

        logits = np.asarray(
            logits,
            dtype=np.float64
        ).reshape(-1)

        exp_values = np.exp(
            logits - np.max(logits)
        )

        return exp_values / np.sum(exp_values)

    def analyze(self, frame):

        faces = self.preprocessor.detect_faces(
            frame
        )

        if len(faces) == 0:

            return {
                "status": "NO_FACE"
            }

        if len(faces) > 1:

            return {
                "status": "MULTIPLE_FACES"
            }

        bbox = faces[0]

        tensor, crop, crop_box = (
            self.preprocessor.preprocess(
                frame,
                bbox
            )
        )

        start = time.perf_counter()

        raw_output = self.model.predict_raw(
            tensor
        )

        scores = self.softmax(
            raw_output[0]
        )

        inference_time = (
            time.perf_counter() - start
        ) * 1000

        return {
            "status": "ANALYZED",
            "class_id": int(np.argmax(scores)),
            "class_0": float(scores[0]),
            "class_1": float(scores[1]),
            "class_2": float(scores[2]),
            "bbox": tuple(map(int, bbox)),
            "crop_box": crop_box,
            "inference_ms": inference_time
        }


def main():

    detector = PhotoAntiSpoofingDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():

            raise RuntimeError(
                "Unable to open webcam"
            )

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH, 640
        )

        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT, 480
        )

        print("\n===== DEEPGUARD AI =====")
        print("PHOTO ANTI-SPOOFING DIAGNOSTIC")
        print("R - Capture real face result")
        print("P - Capture photo spoof result")
        print("Q - Exit")

        real_results = []
        photo_results = []

        while True:

            success, frame = camera.read()

            if not success:

                print("Camera frame unavailable")
                break

            result = detector.analyze(frame)

            display = frame.copy()

            status = result["status"]

            if status == "ANALYZED":

                x, y, w, h = result["bbox"]

                cv2.rectangle(
                    display,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

                x1, y1, x2, y2 = (
                    result["crop_box"]
                )

                cv2.rectangle(
                    display,
                    (x1, y1),
                    (x2, y2),
                    (0, 200, 255),
                    1
                )

                lines = [
                    "DEEPGUARD AI - ANTI-SPOOFING",
                    f"Class 0: {result['class_0'] * 100:.2f}%",
                    f"Class 1: {result['class_1'] * 100:.2f}%",
                    f"Class 2: {result['class_2'] * 100:.2f}%",
                    f"Predicted class: {result['class_id']}",
                    f"Inference: {result['inference_ms']:.1f} ms"
                ]

            else:

                lines = [
                    "DEEPGUARD AI - ANTI-SPOOFING",
                    status
                ]

            lines.append(
                "R: Real | P: Photo | Q: Exit"
            )

            height, width = display.shape[:2]

            panel = np.full(
                (210, width, 3),
                (36, 21, 11),
                dtype=np.uint8
            )

            for index, line in enumerate(lines):

                cv2.putText(
                    panel,
                    line,
                    (12, 25 + index * 27),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA
                )

            display = np.vstack(
                [panel, display]
            )

            cv2.imshow(
                "DeepGuard AI - Photo Diagnostic",
                display
            )

            key = cv2.waitKey(30) & 0xFF

            if key != 255:
                print("Keyboard key detected:", key)

            if key == ord("R"):
                key = ord("r")

            if key == ord("P"):
                key = ord("p")

            if key == ord("Q"):
                key = ord("q")

            if key == ord("q"):

                break

            if key in (ord("r"), ord("p")):

                if status != "ANALYZED":

                    print(
                        "Capture rejected:", status
                    )

                    continue

                scores = [
                    result["class_0"],
                    result["class_1"],
                    result["class_2"]
                ]

                if key == ord("r"):

                    real_results.append(scores)

                    label = (
                        f"REAL SAMPLE {len(real_results)}"
                    )

                else:

                    photo_results.append(scores)

                    label = (
                        f"PHOTO SAMPLE {len(photo_results)}"
                    )

                print(f"\n{label}")

                for index, score in enumerate(scores):

                    print(
                        f"Class {index}: "
                        f"{score * 100:.2f}%"
                    )

                print(
                    "Predicted class:",
                    result["class_id"]
                )

    finally:

        camera.release()
        detector.preprocessor.close()
        cv2.destroyAllWindows()

        print("\n===== TEST SUMMARY =====")

        for label, samples in [
            ("REAL FACE", real_results),
            ("PHOTO SPOOF", photo_results)
        ]:

            print(f"\n{label}")

            print("Total samples:", len(samples))

            if samples:

                averages = np.mean(
                    samples, axis=0
                )

                for index, score in enumerate(averages):

                    print(
                        f"Average Class {index}: "
                        f"{score * 100:.2f}%"
                    )

        print("\nPHOTO DIAGNOSTIC CLOSED!")


if __name__ == "__main__":

    main()
