
from pathlib import Path

import hashlib
import numpy as np
import onnxruntime as ort


BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "model"
    / "anti_spoofing"
    / "minifasnet_v2.onnx"
)

EXPECTED_HASH = (
    "d7b3cd9ba8a7ceb13baa8c4720902e27"
    "ca3112eff52f926c08804af6b6eecc7b"
)


class AntiSpoofingModel:

    def __init__(self):

        self.model_path = MODEL_PATH

        if not self.model_path.is_file():

            raise FileNotFoundError(
                "Anti-spoofing model not found"
            )

        self.verify_model()

        options = ort.SessionOptions()

        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1

        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=options,
            providers=["CPUExecutionProvider"]
        )

        model_input = self.session.get_inputs()[0]
        model_output = self.session.get_outputs()[0]

        self.input_name = model_input.name
        self.output_name = model_output.name

        if model_input.shape[1:] != [3, 80, 80]:

            raise ValueError(
                "Unexpected model input shape"
            )

        if model_output.shape[-1] != 3:

            raise ValueError(
                "Unexpected model output shape"
            )

        print("Anti-spoofing model loaded successfully")

    def verify_model(self):

        actual_hash = hashlib.sha256(
            self.model_path.read_bytes()
        ).hexdigest()

        if actual_hash != EXPECTED_HASH:

            raise RuntimeError(
                "Model integrity verification failed"
            )

        print("Model integrity verified")

    def predict_raw(self, input_tensor):

        if not isinstance(input_tensor, np.ndarray):

            raise TypeError(
                "Input must be a NumPy array"
            )

        if input_tensor.shape != (1, 3, 80, 80):

            raise ValueError(
                "Expected input shape: (1, 3, 80, 80)"
            )

        if input_tensor.dtype != np.float32:

            raise ValueError(
                "Expected float32 input"
            )

        if not np.isfinite(input_tensor).all():

            raise ValueError(
                "Invalid input values"
            )

        if input_tensor.min() < 0 or input_tensor.max() > 255:

            raise ValueError(
                "Input values must be between 0 and 255"
            )

        output = self.session.run(
            [self.output_name],
            {self.input_name: input_tensor}
        )[0]

        if output.shape != (1, 3):

            raise RuntimeError(
                "Invalid model output shape"
            )

        if not np.isfinite(output).all():

            raise RuntimeError(
                "Invalid model output values"
            )

        return output


if __name__ == "__main__":

    print("\n===== ANTI-SPOOFING MODEL TEST =====")

    model = AntiSpoofingModel()

    print("Model path:", model.model_path)

    print(
        "Execution providers:",
        model.session.get_providers()
    )

    print("Input name:", model.input_name)
    print("Output name:", model.output_name)

    dummy_input = np.zeros(
        (1, 3, 80, 80),
        dtype=np.float32
    )

    result = model.predict_raw(dummy_input)

    print("Input shape:", dummy_input.shape)
    print("Output shape:", result.shape)
    print("Raw model output:", result)

    print("\nINFERENCE TEST PASSED!")
    print("MODEL LOADER READY!")
