"""
Model training pipeline for gesture recognition.

Uses MobileNetV2 as the base (pre-trained on ImageNet) and fine-tunes
the top layers on the collected Rock / Paper / Scissors images.

Usage
-----
    from ml.trainer import GestureTrainer
    trainer = GestureTrainer()
    result = trainer.train()
"""

import os
import pathlib
from typing import Optional

import numpy as np

# Lazy-import TensorFlow so the module can be imported without a GPU
try:
    import tensorflow as tf
    from tensorflow.keras import layers, models
    from tensorflow.keras.applications import MobileNetV2
    from tensorflow.keras.preprocessing.image import ImageDataGenerator

    _TF_AVAILABLE = True
except ImportError:
    _TF_AVAILABLE = False

LABELS = ["rock", "paper", "scissors"]
IMG_SIZE = (96, 96)
BATCH_SIZE = 16
EPOCHS = 10

DATA_DIR = pathlib.Path(__file__).parent.parent / "data" / "collected"
MODEL_DIR = pathlib.Path(__file__).parent.parent.parent / "ml_models" / "saved"


class GestureTrainer:
    """Train a MobileNetV2-based gesture classifier."""

    def __init__(
        self,
        data_dir: Optional[pathlib.Path] = None,
        model_dir: Optional[pathlib.Path] = None,
    ) -> None:
        self.data_dir = data_dir or DATA_DIR
        self.model_dir = model_dir or MODEL_DIR
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.model: Optional[object] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def train(self) -> dict:
        """
        Train the classifier on collected images.

        Returns
        -------
        dict  {"accuracy": float, "val_accuracy": float, "epochs": int,
               "model_path": str}
        """
        if not _TF_AVAILABLE:
            raise RuntimeError("TensorFlow is not installed.")

        train_gen, val_gen = self._build_generators()
        self.model = self._build_model()
        history = self.model.fit(
            train_gen,
            validation_data=val_gen,
            epochs=EPOCHS,
        )
        model_path = str(self.model_dir / "gesture_model.keras")
        self.model.save(model_path)

        last = -1
        return {
            "accuracy": float(history.history["accuracy"][last]),
            "val_accuracy": float(history.history["val_accuracy"][last]),
            "epochs": EPOCHS,
            "model_path": model_path,
        }

    def count_samples(self) -> dict:
        """Return the number of collected images per class."""
        counts = {}
        for label in LABELS:
            label_dir = self.data_dir / label
            if label_dir.is_dir():
                counts[label] = len(list(label_dir.glob("*.jpg")) + list(label_dir.glob("*.png")))
            else:
                counts[label] = 0
        return counts

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_generators(self):
        datagen = ImageDataGenerator(
            rescale=1.0 / 255,
            validation_split=0.2,
            horizontal_flip=True,
            zoom_range=0.1,
            rotation_range=15,
        )
        common = dict(
            target_size=IMG_SIZE,
            batch_size=BATCH_SIZE,
            class_mode="categorical",
            classes=LABELS,
        )
        train_gen = datagen.flow_from_directory(
            str(self.data_dir), subset="training", **common
        )
        val_gen = datagen.flow_from_directory(
            str(self.data_dir), subset="validation", **common
        )
        return train_gen, val_gen

    def _build_model(self):
        base = MobileNetV2(
            input_shape=(*IMG_SIZE, 3),
            include_top=False,
            weights="imagenet",
        )
        base.trainable = False

        model = models.Sequential(
            [
                base,
                layers.GlobalAveragePooling2D(),
                layers.Dropout(0.3),
                layers.Dense(128, activation="relu"),
                layers.Dense(len(LABELS), activation="softmax"),
            ]
        )
        model.compile(
            optimizer="adam",
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )
        return model
