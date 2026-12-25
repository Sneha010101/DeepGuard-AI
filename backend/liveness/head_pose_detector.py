
import cv2
import time
import numpy as np

from face_landmarks import FacialLandmarkDetector


class HeadPoseDetector:

    def __init__(self):

        self.baseline = None

    def reset(self):

        self.baseline = None

    def estimate_pose(self, result):

        if len(result.face_landmarks) != 1:
            return None

        matrices = result.facial_transformation_matrixes

        if len(matrices) != 1:
            return None

        matrix = np.asarray(
            matrices[0],
            dtype=np.float64
        )

        if matrix.shape != (4, 4):
            return None

        if not np.isfinite(matrix).all():
            return None

        rotation = matrix[:3, :3]

        # Extract rotation without scale.
        u, _, vt = np.linalg.svd(rotation)

        rotation = u @ vt

        if np.linalg.det(rotation) < 0:

            u[:, -1] *= -1
            rotation = u @ vt

        angles = cv2.RQDecomp3x3(rotation)[0]

        pitch = float(angles[0])
        yaw = float(angles[1])
        roll = float(angles[2])

        return yaw, pitch, roll


def main():

    detector = FacialLandmarkDetector()
    head = HeadPoseDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    last_print = 0.0

    try:

        if not camera.isOpened():

            raise RuntimeError(
                "Unable to open webcam"
            )

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== HEAD POSE DIAGNOSTIC =====")
        print("Look straight at the camera.")
        print("Press C to calibrate neutral position.")
        print("Turn your head left and right.")
        print("Press R to reset calibration.")
        print("Press Q to exit.")

        while True:

            success, frame = camera.read()

            if not success:
                break

            result = detector.detect(frame)

            pose = head.estimate_pose(result)

            frame = detector.draw_landmarks(
                frame, result
            )

            status = "LOOK STRAIGHT - PRESS C"
            color = (0, 255, 255)

            lines = [
                "DEEPGUARD AI - HEAD POSE"
            ]

            if pose is None:

                status = "INVALID FACE TRACKING"
                color = (0, 0, 255)

            else:

                yaw, pitch, roll = pose

                lines.extend([
                    f"Yaw: {yaw:.2f} degrees",
                    f"Pitch: {pitch:.2f} degrees",
                    f"Roll: {roll:.2f} degrees"
                ])

                if head.baseline is not None:

                    relative_yaw = (
                        yaw - head.baseline[0]
                    )

                    relative_pitch = (
                        pitch - head.baseline[1]
                    )

                    relative_roll = (
                        roll - head.baseline[2]
                    )

                    lines.extend([
                        f"Relative Yaw: {relative_yaw:.2f}",
                        f"Relative Pitch: {relative_pitch:.2f}",
                        f"Relative Roll: {relative_roll:.2f}"
                    ])

                    if relative_yaw >= 20:

                        status = "POSITIVE YAW"
                        color = (0, 255, 150)

                    elif relative_yaw <= -20:

                        status = "NEGATIVE YAW"
                        color = (0, 255, 150)

                    else:

                        status = "NEAR CENTER"

                    now = time.monotonic()

                    if now - last_print >= 0.5:

                        print(
                            f"Yaw: {relative_yaw:.2f} | "
                            f"Pitch: {relative_pitch:.2f} | "
                            f"Roll: {relative_roll:.2f} | "
                            f"{status}"
                        )

                        last_print = now

            lines.insert(1, status)

            cv2.rectangle(
                frame,
                (0, 0),
                (frame.shape[1], 225),
                (20, 20, 20),
                -1
            )

            for index, line in enumerate(lines):

                cv2.putText(
                    frame,
                    line,
                    (15, 25 + index * 26),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color if index == 1
                    else (255, 255, 255),
                    1
                )

            cv2.putText(
                frame,
                "C: Calibrate | R: Reset | Q: Exit",
                (15, frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

            cv2.imshow(
                "DeepGuard AI - Head Pose",
                frame
            )

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):
                break

            if key == ord("c"):

                if pose is not None:

                    head.baseline = pose

                    print("\nNEUTRAL POSITION CALIBRATED!")

                else:

                    print("Calibration failed. Face unavailable.")

            if key == ord("r"):

                head.reset()

                print("\nCALIBRATION RESET!")

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nHEAD POSE DIAGNOSTIC COMPLETED!")


if __name__ == "__main__":

    main()
