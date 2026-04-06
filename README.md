# Jetson RPC — Rock Paper Scissors on NVIDIA Jetson

A kid-friendly full-stack web app that lets children interact with an NVIDIA Jetson computer to:

1. **Train a gesture-recognition model** by collecting labelled webcam images.
2. **Play Rock-Paper-Scissors** against the trained AI in real time.

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                      Browser (React)                  │
│   Landing → Training UI → Game Board → Results        │
└────────────────────┬─────────────────────────────────┘
                     │  HTTP / WebSocket
┌────────────────────▼─────────────────────────────────┐
│              Backend  (Python / FastAPI)              │
│   /api/train   /api/predict   /ws/game               │
└────────────────────┬─────────────────────────────────┘
                     │  OpenCV + TensorFlow / TensorRT
┌────────────────────▼─────────────────────────────────┐
│            NVIDIA Jetson  (camera + GPU)              │
└──────────────────────────────────────────────────────┘
```

---

## Quick Start (Docker Compose)

```bash
# Clone
git clone https://github.com/SunilS97/jetson_RPC.git
cd jetson_RPC

# Build & start
docker-compose up --build

# Open in browser
open http://localhost:3000
```

> **Jetson note:** Make sure the NVIDIA Container Toolkit is installed and the camera device (`/dev/video0`) is accessible.

---

## Manual Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run the API server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install
npm start        # development
npm run build    # production build
```

---

## Project Layout

```
jetson_RPC/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── requirements.txt
│   ├── game/
│   │   └── rock_paper_scissors.py   # Game logic
│   ├── ml/
│   │   ├── trainer.py       # Model training pipeline
│   │   └── inference.py     # Gesture inference
│   ├── api/
│   │   └── routes.py        # REST & WebSocket routes
│   └── tests/
│       ├── test_game.py
│       └── test_ml.py
├── frontend/
│   ├── package.json
│   ├── public/
│   └── src/
│       ├── App.js
│       ├── components/
│       │   ├── GameBoard.js
│       │   ├── Camera.js
│       │   └── Training.js
│       └── styles/
│           └── App.css
├── docker-compose.yml
└── README.md
```

---

## Gameplay

1. Visit the app in your browser.
2. Go to **Train** and capture 20+ images each of ✊ Rock, ✋ Paper, ✌️ Scissors.
3. Hit **Train Model** — the Jetson trains a MobileNetV2 classifier.
4. Switch to **Play** — show your hand to the camera and beat the AI!

---

## Model Training Details

- Base model: **MobileNetV2** (pre-trained on ImageNet)
- Fine-tuned top layers with collected gesture images
- Exported to **TensorRT** for fast Jetson inference
- Accuracy typically reaches **>95%** after ~60 training images

---

## License

MIT