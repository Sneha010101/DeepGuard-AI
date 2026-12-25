
import torch
from PIL import Image
from pathlib import Path
from torchvision import transforms
from model_loader import model, device

# Decision threshold
CONFIDENCE_THRESHOLD = 0.70

# Image preprocessing
transform = transforms.Compose([
    transforms.Resize(
        (299, 299),
        interpolation=transforms.InterpolationMode.BILINEAR
    ),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5]
    )
])


def predict_image(image_path):

    image_path = Path(image_path)

    with Image.open(image_path) as img:
        image = img.convert("RGB")

    image_tensor = transform(image)
    image_tensor = image_tensor.unsqueeze(0).to(device)

    model.eval()

    with torch.inference_mode():

        outputs = model(image_tensor)

        probabilities = torch.softmax(
            outputs, dim=1
        )[0]

    fake_score = probabilities[0].item()
    real_score = probabilities[1].item()

    confidence = max(fake_score, real_score)

    # Final decision
    if fake_score >= CONFIDENCE_THRESHOLD:

        prediction = "FAKE"

    elif real_score >= CONFIDENCE_THRESHOLD:

        prediction = "REAL"

    else:

        prediction = "UNCERTAIN"

    result = {
        "prediction": prediction,
        "confidence": round(confidence * 100, 2),
        "fake_score": round(fake_score * 100, 2),
        "real_score": round(real_score * 100, 2)
    }

    print("\n===== DETECTION RESULT =====")
    print("Image:", image_path.name)
    print("Prediction:", prediction)
    print(f"Model Score: {confidence * 100:.2f}%")
    print(f"Fake Score: {fake_score * 100:.2f}%")
    print(f"Real Score: {real_score * 100:.2f}%")

    if prediction == "UNCERTAIN":

        print("Status: Manual verification required.")

    return result
