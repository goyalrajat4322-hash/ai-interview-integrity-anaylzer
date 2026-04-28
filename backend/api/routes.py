"""
REST API Routes — Session management and report endpoints.
"""

import uuid
import logging
import json
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

from models.schemas import SessionCreate, SessionResponse
import database
import auth
from services.report_service import ReportService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["sessions"])
report_service = ReportService()


class EventCreate(BaseModel):
    session_id: str
    event_type: str
    description: str
    severity: str = "low"
    timestamp: float


class SessionEnd(BaseModel):
    session_id: str
    risk_score: float
    flags: list = []


@router.post("/start_session", response_model=dict)
async def start_session(data: SessionCreate, current_user: dict = Depends(auth.get_current_user)):
    """Create a new interview analysis session."""
    session_id = str(uuid.uuid4())[:8]
    session = database.create_session(session_id, data.candidate_name, current_user["id"])
    logger.info("API: Session started — %s (%s) for user %s", session_id, data.candidate_name, current_user["id"])
    return session


@router.post("/log_event")
async def log_event(data: EventCreate, current_user: dict = Depends(auth.get_current_user)):
    """Log an event for a session."""
    # Verify session belongs to user
    session = database.get_session(data.session_id)
    if not session or session["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Session not found")
        
    database.add_event(
        session_id=data.session_id,
        timestamp=data.timestamp,
        event_type=data.event_type,
        description=data.description,
        severity=data.severity
    )
    return {"status": "success"}


@router.post("/end_session")
async def end_session(data: SessionEnd, current_user: dict = Depends(auth.get_current_user)):
    """End a session and generate report."""
    session = database.get_session(data.session_id)
    if not session or session["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Session not found")
        
    result = database.end_session(data.session_id, data.risk_score, data.flags)
    
    # Auto-generate PDF report on end
    events = database.get_session_events(data.session_id)
    report_service.generate_pdf_report(
        session_id=data.session_id,
        score_result={
            "risk_score": data.risk_score,
            "risk_level": _score_to_level(data.risk_score),
            "confidence": 0.9,
            "breakdown": {},
        },
        behavior_events=events,
        flags=data.flags,
    )
    return result


@router.get("/sessions", response_model=list)
async def list_sessions(current_user: dict = Depends(auth.get_current_user)):
    """List all sessions for the current user."""
    return database.get_all_sessions(current_user["id"])


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, current_user: dict = Depends(auth.get_current_user)):
    """Get session details."""
    session = database.get_session(session_id)
    if not session or session["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    events = database.get_session_events(session_id)
    return {"session": session, "events": events}


@router.get("/download_report/{session_id}")
async def download_report(session_id: str, current_user: dict = Depends(auth.get_current_user)):
    """Generate and download a PDF report."""
    session = database.get_session(session_id)
    if not session or session["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Session not found")

    events = database.get_session_events(session_id)
    flags = session.get("flags", [])

    pdf_path = report_service.generate_pdf_report(
        session_id=session_id,
        score_result={
            "risk_score": session.get("final_risk_score", 0),
            "risk_level": _score_to_level(session.get("final_risk_score", 0)),
            "confidence": 0.9,
            "breakdown": {}, # In a real scenario, you'd store this in the session table
        },
        behavior_events=events,
        flags=flags,
        user=current_user,
    )

    if not pdf_path:
        raise HTTPException(status_code=500, detail="PDF generation failed")
    return FileResponse(pdf_path, media_type="application/pdf",
                        filename=f"report_{session_id}.pdf")


@router.get("/download_video/{session_id}")
async def download_video(session_id: str, current_user: dict = Depends(auth.get_current_user)):
    """Download the session video recording."""
    session = database.get_session(session_id)
    if not session or session["user_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Session not found")

    from config import REPORTS_DIR
    import os
    video_path = str(REPORTS_DIR / f"session_{session_id}.mp4")
    
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video recording not found for this session")
        
    return FileResponse(video_path, media_type="video/mp4",
                        filename=f"session_video_{session_id}.mp4")


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "1.0.0"}


def _score_to_level(score: float) -> str:
    if score < 20:
        return "low"
    elif score < 45:
        return "medium"
    elif score < 70:
        return "high"
    return "critical"
