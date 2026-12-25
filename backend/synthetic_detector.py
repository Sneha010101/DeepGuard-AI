
import torch
import argparse

from io import BytesIO
from pathlib import Path
from PIL import Image
from torchvision import transforms

from synthetic_model_loader import model, device

CONFIDENCE_THRESHOLD = 0.70

transform = transforms.Compose([

    transforms.Resize((224, 224)),

    transforms.ToTensor(),

    transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225]
    )
])


def preprocess_image(image_path):

    with Image.open(image_path) as img:

        image = img.convert("RGB")

    # Resize to training dataset resolution
    image = image.resize(
        (256, 256),
        Image.Resampling.BILINEAR
    )

    # JPEG re-encoding in memory
    buffer = BytesIO()

    image.save(
        buffer,
        format="JPEG",
        quality=95
    )

    buffer.seek(0)

    with Image.open(buffer) as img:

        image = img.convert("RGB")

    image_tensor = transform(image)

    return image_tensor.unsqueeze(0).to(device)


def predict_synthetic(image_path):

    image_path = Path(image_path)

    if not image_path.is_file():

        raise FileNotFoundError(image_path)

    image_tensor = preprocess_image(image_path)

    model.eval()

    with torch.inference_mode():

        outputs = model(image_tensor)

        probabilities = torch.softmax(
            outputs, dim=1
        )[0]

    fake_score = probabilities[0].item()
    real_score = probabilities[1].item()

    if fake_score >= CONFIDENCE_THRESHOLD:

        prediction = "FAKE"

    elif real_score >= CONFIDENCE_THRESHOLD:

        prediction = "REAL"

    else:

        prediction = "UNCERTAIN"

    confidence = max(fake_score, real_score)

    result = {
        "prediction": prediction,
        "confidence": round(confidence * 100, 2),
        "fake_score": round(fake_score * 100, 2),
        "real_score": round(real_score * 100, 2)
    }

    print("\n===== SYNTHETIC FACE DETECTION =====")

    print("Image:", image_path.name)
    print("Model: EfficientNet-B0")
    print("Preprocessing: 256x256 + JPEG + 224x224")
    print("Prediction:", prediction)

    print(f"Model Score: {confidence * 100:.2f}%")
    print(f"FAKE Score: {fake_score * 100:.2f}%")
    print(f"REAL Score: {real_score * 100:.2f}%")

    if prediction == "UNCERTAIN":

        print("Status: Manual verification required.")

    return result


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("image_path")

    args = parser.parse_args()

    predict_synthetic(args.image_path)
