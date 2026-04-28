# 🛡️ AI Interview Integrity Analyzer

A real-time AI-powered system that analyzes candidates during video interviews to detect suspicious behavior and generate a **Cheating Risk Score (0–100)** with explainable flags.

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     BROWSER (React)                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────────┐ │
│  │ Webcam   │  │ Risk     │  │ Event    │  │ Flag        │ │
│  │ Feed     │  │ Meter    │  │ Timeline │  │ Alerts      │ │
│  └────┬─────┘  └──────────┘  └──────────┘  └─────────────┘ │
│       │ WebSocket (frames + audio)                           │
└───────┼──────────────────────────────────────────────────────┘
        │
┌───────▼──────────────────────────────────────────────────────┐
│                   BACKEND (FastAPI)                           │
│                                                              │
│  ┌─────────────────┐  ┌──────────────────┐                  │
│  │ Vision Service  │  │ Audio Service    │                  │
│  │ • YOLOv8 (obj)  │  │ • Whisper (STT)  │                  │
│  │ • MediaPipe     │  │ • Speaker diar.  │                  │
│  │ • Head pose     │  │ • Noise detect.  │                  │
│  │ • Gaze track    │  │ • VAD            │                  │
│  └────────┬────────┘  └────────┬─────────┘                  │
│           │                    │                             │
│  ┌────────▼────────────────────▼─────────┐                  │
│  │         Lip Sync Service              │                  │
│  │  • Mouth-Audio correlation            │                  │
│  └────────────────┬──────────────────────┘                  │
│                   │                                          │
│  ┌────────────────▼──────────────────────┐                  │
│  │         Behavior Engine               │                  │
│  │  • Gaze patterns    • Object tracking │                  │
│  │  • Speech anomalies • Person count    │                  │
│  └────────────────┬──────────────────────┘                  │
│                   │                                          │
│  ┌────────────────▼──────────────────────┐                  │
│  │         Scoring Engine                │                  │
│  │  • Weighted risk score (0-100)        │                  │
│  │  • Explainable breakdown             │                  │
│  └────────────────┬──────────────────────┘                  │
│                   │                                          │
│  ┌────────────────▼──────┐  ┌────────────┐                  │
│  │  Report Service       │  │  SQLite DB │                  │
│  │  • JSON / PDF export  │  │  Sessions  │                  │
│  └───────────────────────┘  └────────────┘                  │
└──────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
ai-interview-analyzer/
├── backend/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Configuration & thresholds
│   ├── database.py                # SQLite persistence layer
│   ├── requirements.txt           # Python dependencies
│   ├── services/
│   │   ├── vision_service.py      # YOLOv8 + MediaPipe pipeline
│   │   ├── audio_service.py       # Whisper + speaker diarization
│   │   ├── lip_sync_service.py    # Audio-visual correlation
│   │   ├── behavior_engine.py     # Pattern tracking & flag generation
│   │   ├── scoring_engine.py      # Weighted risk scoring
│   │   └── report_service.py      # JSON/PDF report generation
│   ├── api/
│   │   ├── routes.py              # REST endpoints
│   │   └── websocket.py           # Real-time WebSocket handler
│   ├── models/
│   │   └── schemas.py             # Pydantic data models
│   ├── tests/
│   │   └── test_services.py       # Unit tests with scenarios
│   ├── data/                      # SQLite DB + reports (auto-created)
│   └── logs/                      # Log files (auto-created)
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css              # Global design system
│       ├── components/
│       │   ├── Header.jsx         # App header with status
│       │   ├── WebcamFeed.jsx     # Webcam + mic capture
│       │   ├── RiskMeter.jsx      # Circular risk gauge
│       │   ├── EventTimeline.jsx  # Vertical event timeline
│       │   ├── FlagAlerts.jsx     # Severity-sorted flag cards
│       │   └── SessionControls.jsx # Start/stop controls
│       ├── pages/
│       │   └── Dashboard.jsx      # Main dashboard layout
│       ├── hooks/
│       │   └── useWebSocket.js    # WebSocket connection hook
│       └── utils/
│           └── api.js             # REST API utilities
└── README.md
```

---

## ⚙️ Setup Instructions

### Prerequisites

- **Python 3.10+** with pip
- **Node.js 18+** with npm
- **ffmpeg** (required by Whisper)
  ```bash
  # macOS
  brew install ffmpeg

  # Ubuntu/Debian
  sudo apt install ffmpeg

  # Windows (via choco)
  choco install ffmpeg
  ```

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# YOLOv8 model will auto-download on first run (~6MB for nano)
# Whisper model will auto-download on first run (~75MB for tiny)
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

---

## 🚀 How to Run

### Start Backend (Terminal 1)

```bash
cd backend
source venv/bin/activate
python main.py
```

The API server starts at **http://localhost:8000**
- Swagger docs: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/ws/analyze

### Start Frontend (Terminal 2)

```bash
cd frontend
npm run dev
```

The dashboard opens at **http://localhost:5173**

### Run Tests

```bash
cd backend
source venv/bin/activate
python -m tests.test_services
```

---

## 🎮 Usage

1. Open the dashboard at `http://localhost:5173`
2. Wait for the **"Connected"** indicator (green dot in header)
3. Enter a candidate name and click **"Start Analysis"**
4. Allow camera/microphone access when prompted
5. The system will analyze the webcam feed in real-time:
   - **Risk Score** updates live in the circular gauge
   - **Flags** appear when suspicious behavior is detected
   - **Events** are logged in the timeline
6. Click **"End Session"** to finalize
7. Reports are auto-generated in `backend/data/reports/`

---

## 📊 Detection Capabilities

| Module | What It Detects | Technology |
|--------|----------------|------------|
| **Object Detection** | Phones, laptops, screens, books | YOLOv8 (COCO) |
| **Face Tracking** | Face presence, multiple faces | MediaPipe Face Mesh |
| **Head Pose** | Extreme head turns (looking away) | solvePnP + MediaPipe |
| **Gaze Tracking** | Off-screen gaze direction | Iris landmarks |
| **Speech-to-Text** | Transcription of speech | OpenAI Whisper |
| **Speaker Count** | Multiple speakers | MFCC clustering |
| **Lip Sync** | Audio-visual mismatch | MAR ↔ Energy correlation |
| **Noise Detection** | Background whispers, noise | Spectral analysis |

---

## 🏋️ Scoring System

The risk score is a **weighted sum** of individual category scores:

| Category | Weight | Triggers |
|----------|--------|----------|
| Gaze Off-Screen | 25% | Frequent looking away |
| Suspicious Objects | 20% | Phone, extra screen, etc. |
| Multiple Persons | 20% | Extra person in frame |
| Audio Anomalies | 15% | Multiple speakers, whispers |
| Lip Sync Mismatch | 10% | A/V desynchronization |
| Head Pose Anomaly | 10% | Extreme head turns |

**Risk Levels:**
- 🟢 **Low** (0–19): No concerns
- 🟡 **Medium** (20–44): Minor concerns, review recommended
- 🟠 **High** (45–69): Significant concerns
- 🔴 **Critical** (70–100): Probable integrity violation

---

## 📝 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/sessions` | Create session |
| GET | `/api/sessions` | List all sessions |
| GET | `/api/sessions/:id` | Get session details |
| GET | `/api/sessions/:id/events` | Get session events |
| GET | `/api/sessions/:id/report/json` | Download JSON report |
| GET | `/api/sessions/:id/report/pdf` | Download PDF report |
| WS | `/ws/analyze` | Real-time analysis stream |

---

## 🎁 Bonus Features

- ✅ **Logging System** — File + console logging with configurable levels
- ✅ **SQLite Database** — Session and event persistence
- ✅ **PDF/JSON Reports** — Auto-generated on session end
- ✅ **Live Transcription** — Real-time speech-to-text display
- ✅ **Score Breakdown** — Per-category score visualization
- ✅ **Event Timeline** — Chronological event log with severity

---

## ⚠️ Notes

- **First run** will download YOLOv8 nano (~6MB) and Whisper tiny (~75MB) models
- **CPU mode** — all models run on CPU by default. For GPU acceleration, install `torch` with CUDA support
- **Browser permissions** — Camera and microphone access must be granted
- Models are loaded once and shared across sessions for efficiency
