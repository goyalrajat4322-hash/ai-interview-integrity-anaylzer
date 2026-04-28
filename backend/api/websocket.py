"""
WebSocket Handler — Real-time video/audio analysis pipeline.
Receives frames + audio from the browser, processes through all AI modules,
and returns analysis results in real-time.
"""

import asyncio
import base64
import json
import time
import uuid
import logging
import numpy as np
import cv2
from fastapi import WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

import database
from services.vision_service import VisionService
from services.audio_service import AudioService
from services.lip_sync_service import LipSyncService
from services.behavior_engine import BehaviorEngine
from services.scoring_engine import ScoringEngine
from services.report_service import ReportService
from config import AUDIO_SAMPLE_RATE

logger = logging.getLogger(__name__)


class AnalysisPipeline:
    """Manages per-session AI analysis pipeline instances."""

    def __init__(self):
        self.vision = VisionService()
        self.audio = AudioService(sample_rate=AUDIO_SAMPLE_RATE)
        self.lip_sync = LipSyncService()
        self.behavior = BehaviorEngine()
        self.scoring = ScoringEngine()
        self.report = ReportService()
        self.last_process_time = 0
        logger.info("Analysis Pipeline ready.")


# Shared pipeline (models loaded once, reused across sessions)
_pipeline: AnalysisPipeline = None


def get_pipeline() -> AnalysisPipeline:
    """Lazy-initialize the shared analysis pipeline."""
    global _pipeline
    if _pipeline is None:
        logger.info("Loading AI models (first request)...")
        _pipeline = AnalysisPipeline()
    return _pipeline


async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time interview analysis.

    Protocol:
        Client → Server:
            {"type": "start_session", "candidate_name": "John Doe"}
            {"type": "analyze", "frame": "<base64_jpeg>", "audio": "<base64_float32>", "timestamp": 123.45}
            {"type": "end_session"}

        Server → Client:
            {"type": "session_started", "session_id": "abc123"}
            {"type": "analysis_result", ...}
            {"type": "session_ended", ...}
    """
    await websocket.accept()
    session_id = None
    pipeline = get_pipeline()
    video_writer = None

    logger.info("WebSocket connection established.")

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "message": "Invalid JSON"})
                continue

            msg_type = msg.get("type", "")

            # ── Start Session ──
            if msg_type == "start_session":
                token = msg.get("token")
                from auth import authenticate_ws_token
                user = authenticate_ws_token(token) if token else None
                if not user:
                    await websocket.send_json({"type": "error", "message": "Unauthorized. Please log in."})
                    continue
                    
                session_id = str(uuid.uuid4())[:8]
                candidate = msg.get("candidate_name", "Unknown")
                database.create_session(session_id, candidate, user["id"])

                # Initialize VideoWriter
                from config import REPORTS_DIR
                import os
                video_path = str(REPORTS_DIR / f"session_{session_id}.mp4")
                # Using mp4v codec for standard mp4 compatibility. FPS set to 10 assuming standard web streaming rate. Frame size is typical webcam 640x480. We'll grab the real frame size from the first frame if possible, but cv2.VideoWriter requires it upfront. Wait, we can initialize it lazily in _process_frame! Let's do lazy initialization instead to get the exact dimensions.
                video_writer = {"path": video_path, "writer": None}

                # Reset per-session state
                pipeline.behavior.reset()
                pipeline.scoring.reset()
                pipeline.lip_sync.reset()
                pipeline.audio.reset_buffer()

                await websocket.send_json({
                    "type": "session_started",
                    "session_id": session_id,
                    "message": f"Session started for {candidate}",
                })
                logger.info("Session started: %s (%s) for user %s", session_id, candidate, user["id"])

            # ── Analyze Frame + Audio ──
            elif msg_type == "analyze":
                if not session_id:
                    await websocket.send_json({
                        "type": "error",
                        "message": "No active session. Send start_session first.",
                    })
                    continue

                msg["video_context"] = video_writer
                result = await _process_frame(pipeline, msg, session_id)
                await websocket.send_json(result)

            # ── End Session ──
            elif msg_type == "end_session":
                if session_id:
                    if video_writer and video_writer.get("writer"):
                        video_writer["writer"].release()
                        
                    final_score = pipeline.scoring.get_average_score()
                    events = pipeline.behavior.get_all_events()

                    # Get final flags
                    behavior_result = pipeline.behavior.analyze({}, {}, {})
                    flags = behavior_result.get("flags", [])

                    # Persist to database
                    database.end_session(session_id, final_score, flags)
                    for event in events:
                        database.add_event(
                            session_id, event["time"], event["event_type"],
                            event["description"], event["severity"],
                        )

                    # Generate reports
                    score_result = pipeline.scoring.compute_score(
                        flags, pipeline.behavior._get_stats()
                    )
                    pipeline.report.generate_json_report(
                        session_id, score_result, events, flags
                    )
                    try:
                        session_data = database.get_session(session_id)
                        user_data = {"id": session_data["user_id"], "name": "User"} if session_data else None
                        pipeline.report.generate_pdf_report(
                            session_id, score_result, events, flags, user_data
                        )
                    except Exception as e:
                        logger.warning("PDF report generation failed: %s", e)

                    await websocket.send_json({
                        "type": "session_ended",
                        "session_id": session_id,
                        "final_risk_score": round(final_score, 1),
                        "total_events": len(events),
                        "flags": flags,
                        "video_path": video_writer["path"] if video_writer else None,
                    })
                    logger.info("Session ended: %s (score=%.1f)", session_id, final_score)
                    session_id = None
                    video_writer = None

            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}",
                })

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected (session=%s)", session_id)
        if video_writer and video_writer.get("writer"):
            video_writer["writer"].release()
        if session_id:
            database.end_session(
                session_id,
                pipeline.scoring.get_average_score(),
                [],
            )
    except Exception as e:
        logger.exception("WebSocket error: %s", e)
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass


async def _process_frame(pipeline: AnalysisPipeline, msg: dict, session_id: str) -> dict:
    """Process a single frame + audio through the full analysis pipeline."""
    timestamp = msg.get("timestamp", time.time())

    # ── Decode Frame ──
    vision_result = {}
    frame_b64 = msg.get("frame", "")
    if frame_b64:
        try:
            frame_bytes = base64.b64decode(frame_b64)
            frame_arr = np.frombuffer(frame_bytes, dtype=np.uint8)
            frame = cv2.imdecode(frame_arr, cv2.IMREAD_COLOR)
            if frame is not None:
                # Save frame to video writer if provided
                video_context = msg.get("video_context")
                if video_context:
                    if video_context["writer"] is None:
                        h, w = frame.shape[:2]
                        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                        video_context["writer"] = cv2.VideoWriter(video_context["path"], fourcc, 10.0, (w, h))
                        logger.info(f"Initialized video writer: {video_context['path']} at {w}x{h}")
                    video_context["writer"].write(frame)
                
                vision_result = await run_in_threadpool(pipeline.vision.process_frame, frame)
        except Exception as e:
            logger.debug("Frame decode/process error: %s", e)

    # ── Decode Audio ──
    audio_result = {}
    audio_b64 = msg.get("audio", "")
    if audio_b64:
        try:
            audio_bytes = base64.b64decode(audio_b64)
            audio_samples = np.frombuffer(audio_bytes, dtype=np.float32)
            if len(audio_samples) > 0:
                audio_result = await run_in_threadpool(pipeline.audio.process_audio, audio_samples)
        except Exception as e:
            logger.debug("Audio decode/process error: %s", e)

    # ── Lip Sync Analysis ──
    lip_sync_result = pipeline.lip_sync.analyze(
        vision_result.get("mouth_openness", 0.0),
        audio_result.get("audio_energy", 0.0),
    )

    # ── Behavior Analysis ──
    behavior_result = pipeline.behavior.analyze(vision_result, audio_result, lip_sync_result)

    # ── Scoring ──
    score_result = pipeline.scoring.compute_score(
        behavior_result.get("flags", []),
        behavior_result.get("stats", {}),
    )

    # ── Store significant events ──
    for event in behavior_result.get("events", []):
        database.add_event(
            session_id, event["time"], event["event_type"],
            event["description"], event.get("severity", "low"),
        )

    return {
        "type": "analysis_result",
        "session_id": session_id,
        "timestamp": timestamp,
        "risk_score": score_result["risk_score"],
        "risk_level": score_result["risk_level"],
        "confidence": score_result["confidence"],
        "breakdown": score_result["breakdown"],
        "flags": behavior_result.get("flags", []),
        "events": behavior_result.get("events", []),
        "details": {
            "vision": {
                "objects": vision_result.get("objects", []),
                "person_count": vision_result.get("person_count", 0),
                "head_pose": vision_result.get("head_pose"),
                "gaze": vision_result.get("gaze"),
                "face_detected": vision_result.get("face_detected", False),
            },
            "audio": {
                "has_speech": audio_result.get("has_speech", False),
                "speaker_count": audio_result.get("speaker_count", 1),
                "transcript": audio_result.get("transcript", ""),
                "noise_level": audio_result.get("background_noise_level", 0),
            },
            "lip_sync": lip_sync_result,
        },
    }
