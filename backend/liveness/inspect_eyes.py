
import cv2
import time
import numpy as np

from face_landmarks import FacialLandmarkDetector


LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]


def calculate_ear(landmarks, indices, width, height):

    points = np.array([
        [
            landmarks[i].x * width,
            landmarks[i].y * height
        ]
        for i in indices
    ])

    vertical_1 = np.linalg.norm(
        points[1] - points[5]
    )

    vertical_2 = np.linalg.norm(
        points[2] - points[4]
    )

    horizontal = np.linalg.norm(
        points[0] - points[3]
    )

    if horizontal < 0.000001:
        return None

    return (
        (vertical_1 + vertical_2)
        / (2.0 * horizontal)
    )


def main():

    detector = FacialLandmarkDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    try:

        if not camera.isOpened():
            raise RuntimeError(
                "Unable to open webcam"
            )

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== EYE DIAGNOSTIC TEST =====")
        print("Keep eyes open for 5 seconds.")
        print("Close both eyes for 8 seconds.")
        print("Open eyes again for 5 seconds.")
        print("Press Q to exit.\n")

        last_print = 0.0
        previous_frame = None
        max_gap = 0.0
        start_time = time.monotonic()

        while True:

            success, frame = camera.read()

            if not success:
                print("Camera frame unavailable")
                break

            result = detector.detect(frame)

            now = time.monotonic()

            elapsed = now - start_time

            frame_gap = (
                0.0 if previous_frame is None
                else now - previous_frame
            )

            previous_frame = now

            max_gap = max(max_gap, frame_gap)

            height, width = frame.shape[:2]

            lines = [
                "DEEPGUARD AI - EYE DIAGNOSTIC",
                f"Time: {elapsed:.1f} sec",
                f"Frame gap: {frame_gap:.3f} sec"
            ]

            if (
                len(result.face_landmarks) == 1
                and len(result.face_blendshapes) == 1
            ):

                landmarks = result.face_landmarks[0]

                scores = {
                    item.category_name: item.score
                    for item in result.face_blendshapes[0]
                }

                left_score = scores.get("eyeBlinkLeft")
                right_score = scores.get("eyeBlinkRight")

                left_ear = calculate_ear(
                    landmarks, LEFT_EYE, width, height
                )

                right_ear = calculate_ear(
                    landmarks, RIGHT_EYE, width, height
                )

                if all(value is not None for value in [
                    left_score, right_score,
                    left_ear, right_ear
                ]):

                    lines.extend([
                        f"Blink L: {left_score:.3f}",
                        f"Blink R: {right_score:.3f}",
                        f"EAR L: {left_ear:.3f}",
                        f"EAR R: {right_ear:.3f}"
                    ])

                    if now - last_print >= 0.25:

                        print(
                            f"Time={elapsed:.1f}s | "
                            f"Blink L={left_score:.3f} | "
                            f"Blink R={right_score:.3f} | "
                            f"EAR L={left_ear:.3f} | "
                            f"EAR R={right_ear:.3f} | "
                            f"Gap={frame_gap:.3f}s"
                        )

                        last_print = now

                else:
                    lines.append("EYE SCORES UNAVAILABLE")

                for index in LEFT_EYE + RIGHT_EYE:

                    point = landmarks[index]

                    x = int(point.x * width)
                    y = int(point.y * height)

                    cv2.circle(
                        frame,
                        (x, y),
                        3,
                        (0, 255, 150),
                        -1
                    )

            else:

                lines.append("INVALID FACE TRACKING")

                if now - last_print >= 0.25:

                    print(
                        f"Time={elapsed:.1f}s | "
                        "INVALID FACE TRACKING | "
                        f"Gap={frame_gap:.3f}s"
                    )

                    last_print = now

            cv2.rectangle(
                frame,
                (0, 0),
                (width, 205),
                (20, 20, 20),
                -1
            )

            for index, line in enumerate(lines):

                cv2.putText(
                    frame,
                    line,
                    (15, 25 + index * 25),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 150),
                    1
                )

            cv2.imshow(
                "DeepGuard AI - Eye Diagnostic",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        print(f"\nMaximum frame gap: {max_gap:.3f}s")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nEYE DIAGNOSTIC COMPLETED!")


if __name__ == "__main__":

    main()
