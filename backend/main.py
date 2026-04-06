"""
FastAPI entry point for the Jetson RPC backend.

Endpoints
---------
REST   /api/collect  – save a training image
       /api/train    – kick off model training
       /api/predict  – classify a gesture image
       /api/status   – server / model status
WebSocket  /ws/game  – real-time Rock-Paper-Scissors game loop
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

app = FastAPI(
    title="Jetson RPC",
    description="Rock-Paper-Scissors on NVIDIA Jetson",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
