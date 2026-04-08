"""
Image Upload Router for Jetson RPC Training System.

This module handles the upload and storage of training images
for rock-paper-scissors gesture recognition.

Naming Convention: v{version}_{gesture}
- version: 1, 2, or 3
- gesture: rock, paper, or scissors (case-insensitive)

Storage Structure:
    DATASET/
    ├── V1/
    │   ├── rock/
    │   ├── paper/
    │   └── scissors/
    ├── V2/
    │   └── ...
    └── V3/
        └── ...
"""

import os
import re
import base64
from pathlib import Path
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, field_validator

router = APIRouter(prefix="/api/images", tags=["images"])

# Constants
VALID_VERSIONS = {"1", "2", "3"}
VALID_GESTURES = {"rock", "paper", "scissors"}
# Path: images.py -> routers/ -> app/ -> backend/ -> data/datasets/
DATASET_BASE_PATH = Path(__file__).parent.parent.parent / "data" / "datasets"

# Regex pattern for image name validation: v{1,2,3}_{rock|paper|scissors}
NAME_PATTERN = re.compile(r"^v([1-3])_(rock|paper|scissors)$", re.IGNORECASE)


class ImageUploadRequest(BaseModel):
    """Request model for image upload."""
    
    image_name: str
    image_data: str  # Base64 encoded image data
    
    @field_validator("image_name")
    @classmethod
    def validate_image_name(cls, v: str) -> str:
        """Validate image name format: v{1,2,3}_{rock|paper|scissors}."""
        v = v.strip()
        if not v:
            raise ValueError("Image name cannot be empty")
        
        match = NAME_PATTERN.match(v)
        if not match:
            raise ValueError(
                "Invalid image name format. Expected: v{1,2,3}_{rock|paper|scissors} "
                f"(e.g., v1_rock, v2_paper, v3_scissors). Received: '{v}'"
            )
        return v.lower()  # Normalize to lowercase
    
    @field_validator("image_data")
    @classmethod
    def validate_image_data(cls, v: str) -> str:
        """Validate base64 image data."""
        if not v:
            raise ValueError("Image data cannot be empty")
        
        # Handle data URL format (data:image/jpeg;base64,...)
        if v.startswith("data:"):
            try:
                # Extract base64 part after comma
                v = v.split(",", 1)[1]
            except IndexError:
                raise ValueError("Invalid data URL format")
        
        # Validate base64 encoding
        try:
            decoded = base64.b64decode(v, validate=True)
            if len(decoded) < 100:  # Minimum reasonable image size
                raise ValueError("Image data too small, possibly corrupted")
            if len(decoded) > 10 * 1024 * 1024:  # 10 MB limit
                raise ValueError("Image size exceeds 10 MB limit")
        except Exception as e:
            raise ValueError(f"Invalid base64 image data: {str(e)}")
        
        return v


class ImageUploadResponse(BaseModel):
    """Response model for successful image upload."""
    
    success: bool
    message: str
    file_path: str
    version: str
    gesture: str
    filename: str


class ErrorResponse(BaseModel):
    """Response model for errors."""
    
    success: bool = False
    error: str
    detail: Optional[str] = None


def parse_image_name(image_name: str) -> tuple[str, str]:
    """
    Parse validated image name to extract version and gesture.
    
    Args:
        image_name: Validated image name (e.g., 'v1_rock')
    
    Returns:
        Tuple of (version, gesture) - e.g., ('1', 'rock')
    """
    match = NAME_PATTERN.match(image_name)
    if not match:
        raise ValueError(f"Invalid image name: {image_name}")
    
    return match.group(1), match.group(2).lower()


def get_next_filename(folder_path: Path, gesture: str) -> str:
    """
    Generate the next available filename with auto-increment.
    
    Args:
        folder_path: Path to the gesture folder
        gesture: Gesture name (rock, paper, scissors)
    
    Returns:
        Next available filename (e.g., 'rock_001.jpg')
    """
    existing_files = list(folder_path.glob(f"{gesture}_*.jpg"))
    
    if not existing_files:
        return f"{gesture}_001.jpg"
    
    # Extract numbers from existing files
    max_num = 0
    pattern = re.compile(rf"^{gesture}_(\d+)\.jpg$", re.IGNORECASE)
    
    for file in existing_files:
        match = pattern.match(file.name)
        if match:
            num = int(match.group(1))
            max_num = max(max_num, num)
    
    return f"{gesture}_{max_num + 1:03d}.jpg"


def ensure_folder_exists(folder_path: Path) -> None:
    """Create folder if it doesn't exist."""
    folder_path.mkdir(parents=True, exist_ok=True)


@router.post(
    "/upload",
    response_model=ImageUploadResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Upload training image",
    description="Upload a training image for rock-paper-scissors gesture recognition.",
)
async def upload_image(request: ImageUploadRequest) -> ImageUploadResponse:
    """
    Upload and save a training image.
    
    The image will be saved to the appropriate folder based on the image name:
    - v1_rock → DATASET/V1/rock/rock_001.jpg
    - v2_paper → DATASET/V2/paper/paper_001.jpg
    - etc.
    
    Filenames are auto-incremented to prevent overwrites.
    """
    try:
        # Parse image name
        version, gesture = parse_image_name(request.image_name)
        
        # Construct folder path
        version_folder = f"V{version}"
        folder_path = DATASET_BASE_PATH / version_folder / gesture
        
        # Ensure gesture subfolder exists
        ensure_folder_exists(folder_path)
        
        # Generate unique filename
        filename = get_next_filename(folder_path, gesture)
        file_path = folder_path / filename
        
        # Decode and save image
        image_bytes = base64.b64decode(request.image_data)
        
        with open(file_path, "wb") as f:
            f.write(image_bytes)
        
        # Verify file was written
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save image file",
            )
        
        return ImageUploadResponse(
            success=True,
            message=f"Image uploaded successfully to V{version}/{gesture}/",
            file_path=str(file_path.relative_to(DATASET_BASE_PATH)),
            version=version,
            gesture=gesture,
            filename=filename,
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Permission denied when saving image",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )


@router.get(
    "/stats",
    summary="Get dataset statistics",
    description="Get count of images per version and gesture.",
)
async def get_dataset_stats() -> dict:
    """
    Get statistics about the current dataset.
    
    Returns count of images for each version and gesture.
    """
    stats = {}
    
    for version in VALID_VERSIONS:
        version_folder = DATASET_BASE_PATH / f"V{version}"
        stats[f"v{version}"] = {}
        
        for gesture in VALID_GESTURES:
            gesture_folder = version_folder / gesture
            if gesture_folder.exists():
                count = len(list(gesture_folder.glob("*.jpg")))
            else:
                count = 0
            stats[f"v{version}"][gesture] = count
        
        # Total for this version
        stats[f"v{version}"]["total"] = sum(stats[f"v{version}"][g] for g in VALID_GESTURES)
    
    return {
        "success": True,
        "stats": stats,
        "max_per_gesture": 10,  # Can be made configurable
    }


@router.delete(
    "/clear/{version}",
    summary="Clear dataset for a version",
    description="Delete all images for a specific version (for testing/reset).",
)
async def clear_version_dataset(version: str) -> dict:
    """
    Clear all images for a specific version.
    
    USE WITH CAUTION: This deletes all training images for the specified version.
    """
    if version not in VALID_VERSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid version: {version}. Must be 1, 2, or 3.",
        )
    
    version_folder = DATASET_BASE_PATH / f"V{version}"
    deleted_count = 0
    
    for gesture in VALID_GESTURES:
        gesture_folder = version_folder / gesture
        if gesture_folder.exists():
            for file in gesture_folder.glob("*.jpg"):
                file.unlink()
                deleted_count += 1
    
    return {
        "success": True,
        "message": f"Cleared {deleted_count} images from V{version}",
        "deleted_count": deleted_count,
    }
