
import cv2

from face_landmarks import FacialLandmarkDetector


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

        print("\n===== BLENDSHAPE INSPECTION =====")
        print("Keep your face in front of the camera.")

        while True:

            success, frame = camera.read()

            if not success:
                print("Unable to read camera frame")
                break

            result = detector.detect(frame)

            if (
                len(result.face_landmarks) == 1
                and len(result.face_blendshapes) == 1
            ):

                scores = {
                    item.category_name: item.score
                    for item in result.face_blendshapes[0]
                }

                print("\n===== AVAILABLE BLENDSHAPES =====")

                for name, score in sorted(scores.items()):

                    print(f"{name}: {score:.4f}")

                tongue_features = [
                    name for name in scores
                    if "tongue" in name.lower()
                ]

                print("\nTotal Blendshapes:", len(scores))

                print(
                    "Tongue Features:",
                    tongue_features
                )

                if tongue_features:

                    print("Tongue-related score available.")

                else:

                    print(
                        "No dedicated tongue score available."
                    )

                break

            cv2.imshow(
                "DeepGuard AI - Inspection",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:

        camera.release()
        detector.close()
        cv2.destroyAllWindows()

        print("\nINSPECTION COMPLETED!")


if __name__ == "__main__":

    main()
