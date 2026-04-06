"""Unit tests for ML trainer and inference modules."""

import pathlib
import tempfile

import numpy as np
import pytest

from ml.trainer import GestureTrainer, LABELS
from ml.inference import GestureInference


class TestGestureTrainer:
    def test_count_samples_empty(self, tmp_path):
        trainer = GestureTrainer(data_dir=tmp_path)
        counts = trainer.count_samples()
        assert set(counts.keys()) == set(LABELS)
        assert all(v == 0 for v in counts.values())

    def test_count_samples_with_images(self, tmp_path):
        (tmp_path / "rock").mkdir()
        (tmp_path / "rock" / "img1.jpg").write_bytes(b"fake")
        (tmp_path / "rock" / "img2.jpg").write_bytes(b"fake")
        trainer = GestureTrainer(data_dir=tmp_path)
        counts = trainer.count_samples()
        assert counts["rock"] == 2
        assert counts["paper"] == 0
        assert counts["scissors"] == 0

    def test_labels_are_correct(self):
        assert LABELS == ["rock", "paper", "scissors"]


class TestGestureInference:
    def test_model_not_ready_when_missing(self, tmp_path):
        engine = GestureInference(model_path=tmp_path / "nonexistent.keras")
        assert engine.is_model_ready() is False

    def test_model_ready_when_file_exists(self, tmp_path):
        model_file = tmp_path / "gesture_model.keras"
        model_file.write_bytes(b"fake model data")
        engine = GestureInference(model_path=model_file)
        assert engine.is_model_ready() is True

    def test_predict_raises_when_model_missing(self, tmp_path):
        engine = GestureInference(model_path=tmp_path / "nonexistent.keras")
        with pytest.raises(FileNotFoundError):
            engine.predict_image_bytes(b"fake image data")
