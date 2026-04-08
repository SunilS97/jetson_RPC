"""
Pydantic schemas for Training API.

These models define the request/response contracts for training endpoints.
"""

from typing import Optional

from pydantic import BaseModel


class ValidationResult(BaseModel):
    """Response model for dataset validation."""
    
    valid: bool
    version: str
    message: str
    class_counts: dict[str, int]
    total_images: int
    minimum_required: int = 6
    missing_classes: list[str] = []
    empty_classes: list[str] = []


class TrainingRequest(BaseModel):
    """Optional request body for training (for future extensibility)."""
    
    # Future options: epochs, learning_rate, etc.
    # Currently empty - version comes from path
    pass


class TrainingResponse(BaseModel):
    """Response model for successful training."""
    
    success: bool
    version: str
    message: str
    model_path: str
    accuracy: float
    total_images: int
    train_size: int
    test_size: int
    epochs: int
    classes: list[str]


class TrainingStatusResponse(BaseModel):
    """Response model for training status check."""
    
    version: str
    has_trained_model: bool
    model_path: Optional[str] = None
    accuracy: Optional[float] = None
    trained_at: Optional[str] = None
    class_counts: Optional[dict[str, int]] = None


class ErrorResponse(BaseModel):
    """Standard error response model."""
    
    success: bool = False
    error: str
    detail: Optional[str] = None
    version: Optional[str] = None


class LockStatusResponse(BaseModel):
    """Response model for training lock status."""
    
    is_training: bool
    currently_training: Optional[str] = None
