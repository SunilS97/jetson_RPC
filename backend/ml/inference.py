"""
Gesture inference – load the trained model and classify a single frame.

Usage
-----
    from ml.inference import GestureInference
    engine = GestureInference()
    label, confidence = engine.predict_image_bytes(jpeg_bytes)
"""

import io
import pathlib
from typing import Optional, Tuple

import numpy as np

try:
    import tensorflow as tf
    from PIL import Image

    _TF_AVAILABLE = True
except ImportError:
    _TF_AVAILABLE = False

LABELS = ["rock", "paper", "scissors"]
IMG_SIZE = (96, 96)

MODEL_PATH = (
    pathlib.Path(__file__).parent.parent.parent / "ml_models" / "saved" / "gesture_model.keras"
)


class GestureInference:
    """Load a saved Keras model and run inference on image bytes."""

    def __init__(self, model_path: Optional[pathlib.Path] = None) -> None:
        self._model_path = model_path or MODEL_PATH
        self._model = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_model_ready(self) -> bool:
        """Return True if the model file exists on disk."""
        return self._model_path.exists()

    def predict_image_bytes(self, image_bytes: bytes) -> Tuple[str, float]:
        """
        Classify a JPEG/PNG image supplied as raw bytes.

        Returns
        -------
        (label, confidence)  e.g.  ("rock", 0.97)
        """
        if not self.is_model_ready():
            raise FileNotFoundError(
                f"Model not found at {self._model_path}. "
                "Please train the model first."
            )
        if not _TF_AVAILABLE:
            raise RuntimeError("TensorFlow is not installed.")
        model = self._load_model()
        tensor = self._preprocess(image_bytes)
        probs = model.predict(tensor, verbose=0)[0]
        idx = int(np.argmax(probs))
        return LABELS[idx], float(probs[idx])

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_model(self):
        if self._model is None:
            if not self.is_model_ready():
                raise FileNotFoundError(
                    f"Model not found at {self._model_path}. "
                    "Please train the model first."
                )
            self._model = tf.keras.models.load_model(str(self._model_path))
        return self._model

    def _preprocess(self, image_bytes: bytes) -> np.ndarray:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize(IMG_SIZE)
        arr = np.array(img, dtype=np.float32) / 255.0
        return np.expand_dims(arr, axis=0)
