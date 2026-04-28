"""Pydantic schemas for API request/response models."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ─── Auth Schemas ────────────────────────────────────────

class UserCreate(BaseModel):
    email: str
    password: str
    name: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str


# ─── Vision Results ─────────────────────────────────────

class DetectedObject(BaseModel):
    class_name: str = Field(..., alias="class")
    confidence: float
    bbox: list[int]

    class Config:
        populate_by_name = True


class HeadPose(BaseModel):
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0


class GazeInfo(BaseModel):
    horizontal_ratio: float = 0.5
    vertical_ratio: float = 0.5
    is_off_screen: bool = False
    direction: str = "center"


class VisionResult(BaseModel):
    objects: list[dict] = []
    person_count: int = 0
    head_pose: Optional[dict] = None
    gaze: Optional[dict] = None
    mouth_openness: float = 0.0
    face_detected: bool = False


# ─── Audio Results ──────────────────────────────────────

class AudioResult(BaseModel):
    transcript: str = ""
    speaker_count: int = 1
    has_speech: bool = False
    background_noise_level: float = 0.0
    audio_energy: float = 0.0
    whisper_detected: bool = False


# ─── Lip Sync Results ──────────────────────────────────

class LipSyncResult(BaseModel):
    is_synced: bool = True
    mismatch_score: float = 0.0
    mouth_moving: bool = False
    audio_active: bool = False


# ─── Analysis Flag ──────────────────────────────────────

class AnalysisFlag(BaseModel):
    flag_type: str
    severity: str  # low, medium, high, critical
    message: str
    score_contribution: float = 0.0


# ─── Event ──────────────────────────────────────────────

class AnalysisEvent(BaseModel):
    time: float
    event_type: str
    description: str
    severity: str = "low"


# ─── Full Analysis Result ──────────────────────────────

class AnalysisResult(BaseModel):
    session_id: str
    timestamp: float
    risk_score: float = 0.0
    flags: list[AnalysisFlag] = []
    events: list[AnalysisEvent] = []
    vision: Optional[VisionResult] = None
    audio: Optional[AudioResult] = None
    lip_sync: Optional[LipSyncResult] = None


# ─── Session Models ────────────────────────────────────

class SessionCreate(BaseModel):
    candidate_name: str = "Unknown Candidate"


class SessionResponse(BaseModel):
    id: str
    candidate_name: str
    start_time: str
    end_time: Optional[str] = None
    final_risk_score: float = 0.0
    flags: list = []
    status: str = "active"


class SessionReport(BaseModel):
    session: SessionResponse
    events: list[dict] = []
    summary: dict = {}
