
import cv2
import time
import numpy as np

from collections import Counter
from face_landmarks import FacialLandmarkDetector
from head_pose_detector import HeadPoseDetector


def main():

    detector = FacialLandmarkDetector()
    head = HeadPoseDetector()

    camera = cv2.VideoCapture(
        0, cv2.CAP_DSHOW
    )

    stats = Counter()

    previous_status = None
    previous_time = None

    max_gap = 0.0
    last_print = 0.0

    start_time = time.monotonic()

    try:

        if not camera.isOpened():
            raise RuntimeError("Unable to open webcam")

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        print("\n===== HEAD TRACKING DIAGNOSTIC =====")
        print("Look straight initially.")
        print("Slowly turn left and right.")
        print("Press Q to exit.\n")

        while True:

            success, frame = camera.read()

            if not success:
                print("CAMERA FRAME FAILED")
                break

            result = detector.detect(frame)

            now = time.monotonic()

            elapsed = now - start_time

            gap = (
                0.0
                if previous_time is None
                else now - previous_time
            )

            previous_time = now
            max_gap = max(max_gap, gap)

            face_count = len(
                result.face_landmarks
            )

            matrix_count = len(
                result.facial_transformation_matrixes
            )

            pose = None
            details = ""

            if face_count == 0:

                status = "NO FACE DETECTED"

            elif face_count > 1:

                status = "MULTIPLE FACES DETECTED"

            elif matrix_count != 1:

                status = "MATRIX UNAVAILABLE"

            else:

                matrix = np.asarray(
                    result.facial_transformation_matrixes[0]
                )

                if matrix.shape != (4, 4):

                    status = "INVALID MATRIX SHAPE"
                    details = str(matrix.shape)

                elif not np.isfinite(matrix).all():

                    status = "INVALID MATRIX VALUES"

                else:

                    try:

                        pose = head.estimate_pose(result)

                        if pose is None:

                            status = "POSE ESTIMATION FAILED"

                        elif not np.isfinite(pose).all():

                            status = "INVALID POSE VALUES"

                        else:

                            status = "TRACKING OK"

                    except Exception as error:

                        status = "POSE CALCULATION ERROR"
                        details = str(error)

            stats[status] += 1

            if (
                status != previous_status
                or now - last_print >= 0.5
            ):

                message = (
                    f"Time={elapsed:.2f}s | "
                    f"Faces={face_count} | "
                    f"Matrices={matrix_count} | "
                    f"Gap={gap:.3f}s | "
                    f"{status}"
                )

                if pose is not None:

                    yaw, pitch, roll = pose

                    message += (
                        f" | Yaw={yaw:.2f}"
                        f" | Pitch={pitch:.2f}"
                        f" | Roll={roll:.2f}"
                    )

                if details:
                    message += f" | {details}"

                print(message)

                last_print = now
                previous_status = status

            frame = detector.draw_landmarks(
                frame, result
            )

            color = (
                (0, 255, 150)
                if status == "TRACKING OK"
                else (0, 0, 255)
            )

            lines = [
                "DEEPGUARD AI - TRACKING DIAGNOSTIC",
                status,
                f"Faces: {face_count}",
                f"Matrices: {matrix_count}",
                f"Frame gap: {gap:.3f}s"
            ]

            if pose is not None:

                lines.append(
                    f"Yaw: {pose[0]:.2f} degrees"
                )

            # Separate panel to keep face visible.
            panel = np.zeros(
                (190, frame.shape[1], 3),
                dtype=np.uint8
            )

            for index, line in enumerate(lines):

                cv2.putText(
                    panel,
                    line,
                    (15, 25 + index * 26),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color if index == 1
                    else (255, 255, 255),
                    1
                )

            display = np.vstack(
                [panel, frame]
            )

            cv2.imshow(
                "DeepGuard AI - Tracking Diagnostic",
                display
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\n===== TRACKING SUMMARY =====")

        total = sum(stats.values())

        print(f"Total frames: {total}")

        for status, count in stats.items():

            percentage = (
                count / total * 100
                if total else 0
            )

            print(
                f"{status}: {count} "
                f"({percentage:.2f}%)"
            )

        print(f"Maximum frame gap: {max_gap:.3f}s")

        print("\nHEAD TRACKING DIAGNOSTIC COMPLETED!")


if __name__ == "__main__":

    main()
