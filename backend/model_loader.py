
import torch
import timm
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Improved model path
MODEL_PATH = BASE_DIR / "model" / "improved_best_model.pth"

# Select device
device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

# Create Xception model
model = timm.create_model(
    "legacy_xception",
    pretrained=False,
    num_classes=2
)

# Load trained checkpoint
checkpoint = torch.load(
    MODEL_PATH,
    map_location=device,
    weights_only=False
)

state_dict = checkpoint["model_state_dict"]

state_dict = {
    key.removeprefix("module."): value
    for key, value in state_dict.items()
}

model.load_state_dict(state_dict, strict=True)

model = model.to(device)
model.eval()

print("===== MODEL LOADING REPORT =====")
print("Model: Improved Xception")
print("File:", MODEL_PATH.name)
print("Device:", device)
print("Best Epoch:", checkpoint.get("epoch"))
print("Model Loaded Successfully!")
