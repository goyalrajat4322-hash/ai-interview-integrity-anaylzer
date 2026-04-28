"""
Configuration settings for AI Interview Integrity Analyzer.
"""

import os
import logging
from pathlib import Path

# ─── Paths ───────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "sessions.db"
REPORTS_DIR = DATA_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

# ─── Auth Configs ────────────────────────────────────────
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "super-secret-key-for-dev-only-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60 * 24  # 1 day

# ─── Model Configs ──────────────────────────────────────
YOLO_MODEL = "yolov8n.pt"          # YOLOv8 nano (fast, CPU-friendly)
WHISPER_MODEL = "tiny"              # Whisper tiny (fast, CPU-friendly)
MEDIAPIPE_MAX_FACES = 2             # Max faces to detect

# ─── Processing Configs ─────────────────────────────────
FRAME_PROCESS_INTERVAL = 0.2       # Process every 200ms (5 FPS)
AUDIO_CHUNK_DURATION = 3.0         # Buffer 3 seconds of audio
AUDIO_SAMPLE_RATE = 16000          # 16kHz for Whisper

# ─── Scoring Weights ────────────────────────────────────
SCORING_WEIGHTS = {
    "gaze_off_screen": 0.25,
    "suspicious_objects": 0.20,
    "multiple_persons": 0.20,
    "audio_anomalies": 0.15,
    "lip_sync_mismatch": 0.10,
    "head_pose_anomaly": 0.10,
}

# ─── Detection Thresholds ───────────────────────────────
GAZE_OFF_SCREEN_THRESHOLD = 0.35   # Iris ratio beyond this = off-screen
HEAD_POSE_YAW_THRESHOLD = 30.0     # Degrees
HEAD_POSE_PITCH_THRESHOLD = 25.0   # Degrees
OBJECT_CONFIDENCE_THRESHOLD = 0.35 # YOLO confidence
LIP_SYNC_MISMATCH_THRESHOLD = 0.45 # Correlation below this = mismatch

# ─── Suspicious COCO Classes ────────────────────────────
SUSPICIOUS_OBJECTS = {
    67: "cell phone",
    63: "laptop",
    62: "tv/monitor",
    73: "book",
}

# ─── CORS ────────────────────────────────────────────────
CORS_ORIGINS = ["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"]

# ─── Logging ─────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s | %(name)-25s | %(levelname)-7s | %(message)s"

# ─── Create Directories ─────────────────────────────────
for d in [DATA_DIR, REPORTS_DIR, LOGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ─── Setup Logging ──────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOGS_DIR / "analyzer.log"),
    ],
)
