"""
Training Router for Jetson RPC Training System.

This module handles model training for rock-paper-scissors gesture recognition.
Each version (V1, V2, V3) trains independently using only its own dataset.

Endpoints:
    POST /api/training/train/{version}  - Train model for specified version
    GET  /api/training/validate/{version} - Pre-flight validation check
    GET  /api/training/status/{version}   - Get latest training status for version
    GET  /api/training/lock-status        - Check if training is in progress
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.training import (
    ValidationResult,
    TrainingResponse,
    TrainingStatusResponse,
    LockStatusResponse,
    ErrorResponse,
)
from app.services.training_service import (
    TrainingService,
    get_training_service,
)

router = APIRouter(prefix="/api/training", tags=["training"])


# =============================================================================
# Endpoints
# =============================================================================

@router.get(
    "/validate/{version}",
    response_model=ValidationResult,
    summary="Validate dataset before training",
    description="Check if dataset for the specified version is ready for training.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid version"},
    },
)
async def validate_dataset_endpoint(
    version: str,
    service: TrainingService = Depends(get_training_service),
) -> ValidationResult:
    """
    Pre-flight validation for training.
    
    Checks:
    - Dataset folder exists for the version
    - All class folders (rock, paper, scissors) exist
    - Each class has at least 1 image
    - Total images >= 6 (minimum for 80/20 split)
    """
    try:
        return service.validate_dataset(version)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Invalid version", "message": str(e)},
        )


@router.post(
    "/train/{version}",
    response_model=TrainingResponse,
    summary="Train model for specified version",
    description="Train a rock-paper-scissors classification model using the dataset for the specified version.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid version or validation failed"},
        409: {"model": ErrorResponse, "description": "Training already in progress"},
        500: {"model": ErrorResponse, "description": "Training failed"},
    },
)
async def train_model_endpoint(
    version: str,
    service: TrainingService = Depends(get_training_service),
) -> TrainingResponse:
    """
    Train model for the specified version.
    
    Training is synchronous - the request blocks until training completes.
    Frontend should show a loading indicator during this time.
    """
    try:
        # Validate version first for better error messages
        normalized = service.validate_version(version)
        
        # Validate dataset before acquiring lock
        validation = service.validate_dataset(normalized)
        if not validation.valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Dataset validation failed",
                    "message": validation.message,
                    "version": normalized,
                    "class_counts": validation.class_counts,
                    "missing_classes": validation.missing_classes,
                    "empty_classes": validation.empty_classes,
                },
            )
        
        # Train the model (service handles lock management)
        metadata = service.train(normalized)
        
        return TrainingResponse(
            success=True,
            version=normalized,
            message=f"Model trained successfully for {normalized}",
            model_path=metadata["model_path"],
            accuracy=metadata["best_accuracy"],
            total_images=metadata["total_images"],
            train_size=metadata["train_size"],
            test_size=metadata["test_size"],
            epochs=metadata["num_epochs"],
            classes=metadata["classes"],
        )
    
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Validation error", "message": str(e)},
        )
    except RuntimeError as e:
        # Lock acquisition failed
        lock_status = service.get_lock_status()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "Training in progress",
                "message": str(e),
                "currently_training": lock_status["currently_training"],
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Training failed",
                "message": f"An unexpected error occurred: {str(e)}",
            },
        )


@router.get(
    "/status/{version}",
    response_model=TrainingStatusResponse,
    summary="Get training status for version",
    description="Check if a trained model exists for the specified version.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid version"},
    },
)
async def get_training_status(
    version: str,
    service: TrainingService = Depends(get_training_service),
) -> TrainingStatusResponse:
    """Check training status for a version."""
    try:
        status_data = service.get_training_status(version)
        return TrainingStatusResponse(**status_data)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "Invalid version", "message": str(e)},
        )


@router.get(
    "/lock-status",
    response_model=LockStatusResponse,
    summary="Check if training is currently in progress",
    description="Returns whether a training job is currently running and for which version.",
)
async def get_lock_status(
    service: TrainingService = Depends(get_training_service),
) -> LockStatusResponse:
    """Check if training is currently in progress."""
    lock_data = service.get_lock_status()
    return LockStatusResponse(**lock_data)
