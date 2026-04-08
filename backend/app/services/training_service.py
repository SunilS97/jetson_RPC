from pathlib import Path
from datetime import datetime
import json
import threading
from typing import Optional

import torch
import torch.optim as optim
import torch.nn.functional as F
from torch.utils.data import DataLoader, random_split

import torchvision.datasets as datasets
import torchvision.models as models
import torchvision.transforms as transforms

from app.schemas.training import ValidationResult


# backend/app/services/training_service.py
# Current project structure assumed:
#
# JETSON_RPC/
#   backend/
#     app/
#       services/
#         training_service.py
#     data/
#       datasets/
#         V1/
#         V2/
#         V3/
#     models/
#       V1/
#       V2/
#       V3/


BASE_DIR = Path(__file__).resolve().parents[2]   # points to backend/
DATASETS_DIR = BASE_DIR / "data" / "datasets"
MODELS_DIR = BASE_DIR / "models"

ALLOWED_VERSIONS = {"V1", "V2", "V3"}
REQUIRED_CLASSES = ["paper", "rock", "scissors"]


# =============================================================================
# TrainingService Class - Encapsulates all training business logic
# =============================================================================

class TrainingService:
    """
    Service class for managing model training operations.
    
    Handles:
    - Version validation and normalization
    - Dataset validation
    - Training lock management (prevents concurrent training)
    - Model cleanup
    - Training orchestration
    """
    
    # Class-level lock shared across all instances (singleton pattern for lock)
    _training_lock = threading.Lock()
    _currently_training: Optional[str] = None
    
    def __init__(self):
        """Initialize the training service."""
        pass
    
    # -------------------------------------------------------------------------
    # Version Management
    # -------------------------------------------------------------------------
    
    def validate_version(self, version: str) -> str:
        """
        Validate and normalize version string.
        
        Args:
            version: Version string (v1, V1, 1, etc.)
        
        Returns:
            Normalized version (V1, V2, or V3)
        
        Raises:
            ValueError: If version is invalid
        """
        normalized = version.strip().upper()
        
        # Handle "1", "2", "3" -> "V1", "V2", "V3"
        if normalized in {"1", "2", "3"}:
            normalized = f"V{normalized}"
        
        if normalized not in ALLOWED_VERSIONS:
            raise ValueError(
                f"Version must be one of: V1, V2, V3. Received: '{version}'"
            )
        
        return normalized
    
    # -------------------------------------------------------------------------
    # Dataset Validation
    # -------------------------------------------------------------------------
    
    def validate_dataset(self, version: str) -> ValidationResult:
        """
        Perform comprehensive dataset validation for a version.
        
        Args:
            version: Version string (will be normalized)
        
        Returns:
            ValidationResult with detailed status
        """
        normalized = self.validate_version(version)
        
        missing_classes: list[str] = []
        empty_classes: list[str] = []
        class_counts: dict[str, int] = {}
        total_images = 0
        
        dataset_path = DATASETS_DIR / normalized
        
        if not dataset_path.exists():
            return ValidationResult(
                valid=False,
                version=normalized,
                message=f"Dataset folder for {normalized} does not exist",
                class_counts={},
                total_images=0,
                missing_classes=list(REQUIRED_CLASSES),
                empty_classes=[],
            )
        
        # Check each required class folder
        image_extensions = {".jpg", ".jpeg", ".png", ".webp"}
        
        for class_name in REQUIRED_CLASSES:
            class_dir = dataset_path / class_name
            
            if not class_dir.exists():
                missing_classes.append(class_name)
                class_counts[class_name] = 0
                continue
            
            # Count valid image files
            image_files = [
                f for f in class_dir.iterdir()
                if f.is_file() and f.suffix.lower() in image_extensions
            ]
            
            count = len(image_files)
            class_counts[class_name] = count
            total_images += count
            
            if count == 0:
                empty_classes.append(class_name)
        
        # Determine validity
        is_valid = (
            len(missing_classes) == 0 and
            len(empty_classes) == 0 and
            total_images >= 6
        )
        
        # Build message
        if is_valid:
            message = f"Dataset {normalized} is ready for training with {total_images} images"
        elif missing_classes:
            message = f"Missing class folders: {', '.join(missing_classes)}"
        elif empty_classes:
            message = f"Empty class folders (need at least 1 image each): {', '.join(empty_classes)}"
        elif total_images < 6:
            message = f"Insufficient images: {total_images} found, minimum 6 required"
        else:
            message = "Dataset validation failed"
        
        return ValidationResult(
            valid=is_valid,
            version=normalized,
            message=message,
            class_counts=class_counts,
            total_images=total_images,
            missing_classes=missing_classes,
            empty_classes=empty_classes,
        )
    
    # -------------------------------------------------------------------------
    # Model Management
    # -------------------------------------------------------------------------
    
    def cleanup_old_models(self, version: str) -> int:
        """
        Remove previous model files for a version before new training.
        
        Args:
            version: Version string (will be normalized)
        
        Returns:
            Number of files removed
        """
        normalized = self.validate_version(version)
        model_dir = get_model_output_dir(normalized)
        removed_count = 0
        
        for pattern in ["*.pth", "*.json"]:
            for file_path in model_dir.glob(pattern):
                try:
                    file_path.unlink()
                    removed_count += 1
                except Exception:
                    pass
        
        return removed_count
    
    def get_training_status(self, version: str) -> dict:
        """
        Get training status for a version.
        
        Args:
            version: Version string
        
        Returns:
            Dict with model info if exists, None values otherwise
        """
        normalized = self.validate_version(version)
        model_dir = get_model_output_dir(normalized)
        latest_metadata_path = model_dir / "latest_model.json"
        
        if not latest_metadata_path.exists():
            return {
                "version": normalized,
                "has_trained_model": False,
                "model_path": None,
                "accuracy": None,
                "trained_at": None,
                "class_counts": None,
            }
        
        try:
            with open(latest_metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            
            return {
                "version": normalized,
                "has_trained_model": True,
                "model_path": metadata.get("model_path"),
                "accuracy": metadata.get("best_accuracy"),
                "trained_at": metadata.get("run_id"),
                "class_counts": metadata.get("class_counts"),
            }
        except Exception:
            return {
                "version": normalized,
                "has_trained_model": False,
                "model_path": None,
                "accuracy": None,
                "trained_at": None,
                "class_counts": None,
            }
    
    # -------------------------------------------------------------------------
    # Lock Management
    # -------------------------------------------------------------------------
    
    def acquire_lock(self, version: str) -> bool:
        """
        Try to acquire the training lock.
        
        Args:
            version: Version being trained
        
        Returns:
            True if lock acquired, False if another training is in progress
        """
        if not TrainingService._training_lock.acquire(blocking=False):
            return False
        TrainingService._currently_training = version
        return True
    
    def release_lock(self) -> None:
        """Release the training lock."""
        TrainingService._currently_training = None
        TrainingService._training_lock.release()
    
    def get_lock_status(self) -> dict:
        """
        Get current lock status.
        
        Returns:
            Dict with is_training and currently_training keys
        """
        return {
            "is_training": TrainingService._currently_training is not None,
            "currently_training": TrainingService._currently_training,
        }
    
    # -------------------------------------------------------------------------
    # Training Orchestration
    # -------------------------------------------------------------------------
    
    def train(self, version: str) -> dict:
        """
        Train a model for the specified version.
        
        This is the main orchestration method that:
        1. Validates the version
        2. Validates the dataset
        3. Acquires the training lock
        4. Cleans up old models
        5. Runs training
        6. Releases the lock
        
        Args:
            version: Version to train (V1, V2, or V3)
        
        Returns:
            Training metadata dict
        
        Raises:
            ValueError: If version or dataset is invalid
            RuntimeError: If training lock cannot be acquired
            Exception: If training fails
        """
        normalized = self.validate_version(version)
        
        # Validate dataset
        validation = self.validate_dataset(normalized)
        if not validation.valid:
            raise ValueError(validation.message)
        
        # Acquire lock
        if not self.acquire_lock(normalized):
            currently = TrainingService._currently_training
            raise RuntimeError(
                f"Training in progress for {currently}. Please wait."
            )
        
        try:
            # Cleanup old models
            self.cleanup_old_models(normalized)
            
            # Run training
            metadata = train_model_for_version(normalized)
            
            return metadata
        finally:
            self.release_lock()


# =============================================================================
# Dependency Injection Helper
# =============================================================================

def get_training_service() -> TrainingService:
    """
    Dependency injection factory for TrainingService.
    
    Usage in routers:
        @router.post("/train/{version}")
        async def train(
            version: str, 
            service: TrainingService = Depends(get_training_service)
        ):
            return service.train(version)
    """
    return TrainingService()


# =============================================================================
# Legacy Functions (kept for backward compatibility)
# =============================================================================


def get_dataset_path(version: str) -> Path:
    """
    Returns dataset path for the given version.
    Example:
        V1 -> backend/data/datasets/V1
    """
    version = version.upper()

    if version not in ALLOWED_VERSIONS:
        raise ValueError(f"Invalid version '{version}'. Allowed: V1, V2, V3")

    dataset_path = DATASETS_DIR / version

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset folder not found: {dataset_path}")

    return dataset_path


def get_model_output_dir(version: str) -> Path:
    """
    Returns model output folder for the given version.
    Creates it if missing.
    Example:
        V1 -> backend/models/V1
    """
    version = version.upper()
    model_dir = MODELS_DIR / version
    model_dir.mkdir(parents=True, exist_ok=True)
    return model_dir


def validate_dataset(dataset_path: Path) -> dict:
    """
    Validates that:
    - paper, rock, scissors folders exist
    - each folder has at least 1 image
    Returns image counts per class.
    """
    counts = {}

    for class_name in REQUIRED_CLASSES:
        class_dir = dataset_path / class_name

        if not class_dir.exists():
            raise FileNotFoundError(f"Missing class folder: {class_dir}")

        image_files = [
            f for f in class_dir.iterdir()
            if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ]

        if len(image_files) == 0:
            raise ValueError(f"No images found in folder: {class_dir}")

        counts[class_name] = len(image_files)

    return counts


def build_model():
    """
    Builds AlexNet model with final layer changed to 3 classes.
    Uses pretrained weights if available.
    """
    try:
        weights = models.AlexNet_Weights.DEFAULT
        model = models.alexnet(weights=weights)
    except AttributeError:
        # fallback for older torchvision
        model = models.alexnet(pretrained=True)

    model.classifier[6] = torch.nn.Linear(
        model.classifier[6].in_features,
        3
    )

    return model


def train_model_for_version(version: str) -> dict:
    """
    Trains a model for the selected version (V1 / V2 / V3).

    Reads images from:
        backend/data/datasets/<version>/

    Saves model to:
        backend/models/<version>/

    Returns metadata including saved model path.
    """
    version = version.upper()

    dataset_path = get_dataset_path(version)
    class_counts = validate_dataset(dataset_path)

    transform = transforms.Compose([
        transforms.ColorJitter(0.1, 0.1, 0.1, 0.1),
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(
            [0.485, 0.456, 0.406],
            [0.229, 0.224, 0.225]
        )
    ])

    dataset = datasets.ImageFolder(
        root=str(dataset_path),
        transform=transform
    )

    total_images = len(dataset)

    # minimum safety check
    if total_images < 6:
        raise ValueError(
            f"Not enough total images in {dataset_path}. "
            f"Found {total_images}, need at least 6."
        )

    # safer split than fixed [len(dataset)-25, 25]
    test_size = max(1, int(total_images * 0.2))
    train_size = total_images - test_size

    if train_size <= 0:
        raise ValueError("Training set became empty after split. Add more images.")

    train_dataset, test_dataset = random_split(dataset, [train_size, test_size])

    train_loader = DataLoader(
        train_dataset,
        batch_size=16,
        shuffle=True,
        num_workers=0
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=16,
        shuffle=False,
        num_workers=0
    )

    model = build_model()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model.to(device)

    optimizer = optim.SGD(model.parameters(), lr=0.001, momentum=0.9)

    NUM_EPOCHS = 30
    best_accuracy = 0.0

    model_output_dir = get_model_output_dir(version)
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    best_model_path = model_output_dir / f"{version}_best_model_{run_id}.pth"
    metadata_path = model_output_dir / f"{version}_training_metadata_{run_id}.json"
    latest_metadata_path = model_output_dir / "latest_model.json"

    epoch_logs = []

    for epoch in range(NUM_EPOCHS):
        model.train()

        for images, labels in train_loader:
            images = images.to(device)
            labels = labels.to(device)

            optimizer.zero_grad()
            outputs = model(images)
            loss = F.cross_entropy(outputs, labels)
            loss.backward()
            optimizer.step()

        model.eval()
        correct = 0
        total = 0

        with torch.no_grad():
            for images, labels in test_loader:
                images = images.to(device)
                labels = labels.to(device)

                outputs = model(images)
                predictions = outputs.argmax(1)

                correct += (predictions == labels).sum().item()
                total += labels.size(0)

        accuracy = correct / total if total > 0 else 0.0

        epoch_logs.append({
            "epoch": epoch + 1,
            "accuracy": round(accuracy, 4)
        })

        print(f"Epoch {epoch + 1}/{NUM_EPOCHS} - accuracy: {accuracy:.4f}")

        if accuracy > best_accuracy:
            torch.save(model.state_dict(), best_model_path)
            best_accuracy = accuracy

    metadata = {
        "version": version,
        "run_id": run_id,
        "dataset_path": str(dataset_path),
        "model_path": str(best_model_path),
        "device": str(device),
        "classes": dataset.classes,
        "class_counts": class_counts,
        "total_images": total_images,
        "train_size": train_size,
        "test_size": test_size,
        "num_epochs": NUM_EPOCHS,
        "best_accuracy": round(best_accuracy, 4),
        "epoch_logs": epoch_logs
    }

    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    with open(latest_metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata