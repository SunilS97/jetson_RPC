"""
FastAPI router – REST endpoints + WebSocket game loop.

Endpoints
---------
GET  /api/status     – server & model health
POST /api/collect    – upload a labelled training image
POST /api/train      – start model training (blocking)
POST /api/predict    – classify an uploaded image
WS   /ws/game        – real-time Rock-Paper-Scissors game
"""

import asyncio
import json
import pathlib
import shutil
import uuid
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect

from game.rock_paper_scissors import play_round
from ml.inference import GestureInference
from ml.trainer import GestureTrainer, DATA_DIR, LABELS

router = APIRouter()

_inference = GestureInference()
_trainer = GestureTrainer()

# ---------------------------------------------------------------------------
# REST helpers
# ---------------------------------------------------------------------------


@router.get("/api/status")
async def status():
    """Return server health and model availability."""
    return {
        "status": "ok",
        "model_ready": _inference.is_model_ready(),
        "samples": _trainer.count_samples(),
    }


@router.post("/api/collect")
async def collect(
    label: str = Form(...),
    file: UploadFile = File(...),
):
    """
    Save an uploaded image to the training data directory.

    Parameters
    ----------
    label : str  one of "rock", "paper", "scissors"
    file  : image file (JPEG / PNG)
    """
    if label not in LABELS:
        raise HTTPException(status_code=400, detail=f"label must be one of {LABELS}")

    # Use the validated value looked up from the code-defined LABELS list
    # to prevent any path traversal, even though the in-check above already
    # ensures label equals one of the safe, hardcoded class names.
    safe_label = LABELS[LABELS.index(label)]
    dest_dir = DATA_DIR / safe_label
    dest_dir = dest_dir.resolve()
    if not str(dest_dir).startswith(str(DATA_DIR.resolve())):
        raise HTTPException(status_code=400, detail="Invalid label path")
    dest_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    dest = dest_dir / filename

    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    counts = _trainer.count_samples()
    return {"saved": filename, "label": label, "counts": counts}


@router.post("/api/train")
async def train():
    """Kick off model training on the collected images."""
    counts = _trainer.count_samples()
    total = sum(counts.values())
    if total < 3:
        raise HTTPException(
            status_code=400,
            detail="Need at least 1 image per class before training.",
        )
    try:
        result = _trainer.train()
        # Reload inference model after training
        _inference._model = None
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return result


@router.post("/api/predict")
async def predict(file: UploadFile = File(...)):
    """Classify an uploaded gesture image."""
    if not _inference.is_model_ready():
        raise HTTPException(status_code=503, detail="Model not trained yet.")
    image_bytes = await file.read()
    try:
        label, confidence = _inference.predict_image_bytes(image_bytes)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return {"label": label, "confidence": round(confidence, 4)}


# ---------------------------------------------------------------------------
# WebSocket – real-time game loop
# ---------------------------------------------------------------------------


@router.websocket("/ws/game")
async def ws_game(websocket: WebSocket):
    """
    WebSocket endpoint for the real-time Rock-Paper-Scissors game.

    Message protocol (JSON)
    -----------------------
    Client → Server:
        { "type": "move",  "move": "rock"|"paper"|"scissors" }
        { "type": "image", "data": "<base64-jpeg>" }   (use model)

    Server → Client:
        { "type": "result", "player": "...", "ai": "...", "outcome": "win"|"lose"|"draw" }
        { "type": "error",  "message": "..." }
    """
    await websocket.accept()
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = msg.get("type")

            if msg_type == "move":
                move = msg.get("move", "")
                try:
                    result = play_round(move)
                    await websocket.send_json({"type": "result", **result})
                except ValueError as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})

            elif msg_type == "image":
                if not _inference.is_model_ready():
                    await websocket.send_json(
                        {"type": "error", "message": "Model not trained yet."}
                    )
                    continue
                import base64

                try:
                    image_bytes = base64.b64decode(msg.get("data", ""))
                    label, confidence = _inference.predict_image_bytes(image_bytes)
                    result = play_round(label)
                    await websocket.send_json(
                        {"type": "result", **result, "confidence": round(confidence, 4)}
                    )
                except Exception as exc:
                    await websocket.send_json({"type": "error", "message": str(exc)})

            else:
                await websocket.send_json(
                    {"type": "error", "message": f"Unknown message type: {msg_type}"}
                )

    except WebSocketDisconnect:
        pass
