
import torch
import torch.nn as nn

from torchvision import models
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Model path
MODEL_PATH = (
    BASE_DIR / "model" / "synthetic" /
    "synthetic_best_model.pth"
)

# Check model file
if not MODEL_PATH.exists():
    raise FileNotFoundError(MODEL_PATH)

# Device configuration
device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

# Create EfficientNet-B0 architecture
model = models.efficientnet_b0(weights=None)

# Binary classification layer
model.classifier[1] = nn.Linear(
    model.classifier[1].in_features, 2
)

# Load trained checkpoint
checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=False
)

model.load_state_dict(
    checkpoint["model_state_dict"],
    strict=True
)

model = model.to(device)
model.eval()

print("===== SYNTHETIC MODEL LOADING REPORT =====")
print("Architecture: EfficientNet-B0")
print("Model File:", MODEL_PATH.name)
print("Device:", device)
print("Best Epoch:", checkpoint["epoch"])
print("Class Mapping:", checkpoint["class_mapping"])

# Verify model
if __name__ == "__main__":

    dummy_input = torch.zeros(
        1, 3, 224, 224
    ).to(device)

    with torch.inference_mode():
        output = model(dummy_input)

    print("Output Shape:", output.shape)
    print("Valid Outputs:", torch.isfinite(output).all().item())
    print("SYNTHETIC MODEL LOADED SUCCESSFULLY!")
