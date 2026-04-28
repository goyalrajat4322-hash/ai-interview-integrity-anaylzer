"""
Behavior Analysis Engine — Rule-Based + Statistical Hybrid
Tracks patterns over time and generates behavior flags:
  - Gaze frequency off-screen
  - Object presence duration
  - Speech anomalies
  - Multi-person detection
  - Head pose anomalies
"""

import time
import logging
import numpy as np
from collections import deque, defaultdict
from config import (
    HEAD_POSE_YAW_THRESHOLD, HEAD_POSE_PITCH_THRESHOLD,
    GAZE_OFF_SCREEN_THRESHOLD,
)

logger = logging.getLogger(__name__)


class BehaviorEngine:
    """
    Aggregates frame-by-frame analysis results into temporal patterns
    and generates behavior flags with severity levels.
    """

    def __init__(self, window_size: int = 60):
        """
        Args:
            window_size: Number of frames to track for pattern analysis (~12s at 5 FPS).
        """
        self.window_size = window_size
        self._reset_state()
        logger.info("Behavior Engine initialized (window=%d frames).", window_size)

    def _reset_state(self):
        """Initialize or reset all tracking state."""
        self.frame_count = 0
        self.session_start_time = time.time()

        # Gaze tracking
        self.gaze_history = deque(maxlen=self.window_size)
        self.off_screen_count = 0
        self.total_gaze_frames = 0

        # Head pose tracking
        self.head_pose_history = deque(maxlen=self.window_size)
        self.extreme_pose_count = 0

        # Object tracking
        self.object_presence = defaultdict(lambda: {"frames": 0, "first_seen": None, "last_seen": None})
        self.object_history = deque(maxlen=self.window_size)

        # Person count tracking
        self.person_count_history = deque(maxlen=self.window_size)
        self.multi_person_frames = 0

        # Audio tracking
        self.speaker_count_history = deque(maxlen=self.window_size)
        self.multi_speaker_frames = 0
        self.whisper_frames = 0

        # Lip sync tracking
        self.lip_sync_history = deque(maxlen=self.window_size)

        # Event log
        self.events = []

    # ─── Main Analysis Pipeline ──────────────────────────

    def analyze(self, vision_result: dict, audio_result: dict, lip_sync_result: dict) -> dict:
        """
        Process a frame's analysis results and update behavior patterns.

        Returns:
            flags: List of behavior flags with severity.
            events: New events detected in this frame.
            stats: Current behavior statistics.
        """
        self.frame_count += 1
        elapsed = time.time() - self.session_start_time
        new_events = []
        flags = []

        # ── Process Vision Data ──
        if vision_result:
            self._track_gaze(vision_result.get("gaze"), elapsed, new_events)
            self._track_head_pose(vision_result.get("head_pose"), elapsed, new_events)
            self._track_objects(vision_result.get("objects", []), elapsed, new_events)
            self._track_persons(vision_result.get("person_count", 0), elapsed, new_events)

        # ── Process Audio Data ──
        if audio_result:
            self._track_speakers(audio_result, elapsed, new_events)
            self._track_whispers(audio_result, elapsed, new_events)

        # ── Process Lip Sync Data ──
        if lip_sync_result:
            self._track_lip_sync(lip_sync_result, elapsed, new_events)

        # ── Generate Flags ──
        flags = self._generate_flags()

        # ── Add new events to log ──
        self.events.extend(new_events)

        return {
            "flags": flags,
            "events": new_events,
            "stats": self._get_stats(),
        }

    # ─── Gaze Tracking ──────────────────────────────────

    def _track_gaze(self, gaze: dict, elapsed: float, events: list):
        if not gaze:
            return

        is_off = gaze.get("is_off_screen", False)
        self.gaze_history.append(is_off)
        self.total_gaze_frames += 1
        if is_off:
            self.off_screen_count += 1

        # Detect sustained off-screen gaze (5+ consecutive frames)
        if len(self.gaze_history) >= 5:
            recent = list(self.gaze_history)[-5:]
            if all(recent):
                direction = gaze.get("direction", "unknown")
                events.append({
                    "time": round(elapsed, 2),
                    "event_type": "sustained_off_screen_gaze",
                    "description": f"Sustained off-screen gaze ({direction}) for 1+ seconds",
                    "severity": "medium",
                })

    # ─── Head Pose Tracking ─────────────────────────────

    def _track_head_pose(self, head_pose: dict, elapsed: float, events: list):
        if not head_pose:
            return

        yaw = abs(head_pose.get("yaw", 0))
        pitch = abs(head_pose.get("pitch", 0))
        is_extreme = yaw > HEAD_POSE_YAW_THRESHOLD or pitch > HEAD_POSE_PITCH_THRESHOLD
        self.head_pose_history.append(is_extreme)

        if is_extreme:
            self.extreme_pose_count += 1

        # Detect sustained head turn
        if len(self.head_pose_history) >= 5:
            recent = list(self.head_pose_history)[-5:]
            if all(recent):
                events.append({
                    "time": round(elapsed, 2),
                    "event_type": "sustained_head_turn",
                    "description": f"Sustained extreme head pose (yaw={head_pose.get('yaw', 0):.1f}°)",
                    "severity": "medium",
                })

    # ─── Object Tracking ────────────────────────────────

    def _track_objects(self, objects: list, elapsed: float, events: list):
        current_objects = set()
        for obj in objects:
            obj_class = obj.get("class", "unknown")
            current_objects.add(obj_class)
            tracker = self.object_presence[obj_class]
            tracker["frames"] += 1
            tracker["last_seen"] = elapsed
            if tracker["first_seen"] is None:
                tracker["first_seen"] = elapsed
                events.append({
                    "time": round(elapsed, 2),
                    "event_type": "object_detected",
                    "description": f"Suspicious object detected: {obj_class} "
                                   f"(confidence: {obj.get('confidence', 0):.0%})",
                    "severity": "high",
                })

        self.object_history.append(current_objects)

    # ─── Person Count Tracking ──────────────────────────

    def _track_persons(self, person_count: int, elapsed: float, events: list):
        self.person_count_history.append(person_count)

        if person_count > 1:
            self.multi_person_frames += 1
            # Detect new multi-person appearance
            if len(self.person_count_history) >= 2:
                prev = list(self.person_count_history)[-2]
                if prev <= 1:
                    events.append({
                        "time": round(elapsed, 2),
                        "event_type": "multiple_persons",
                        "description": f"Multiple persons detected in frame ({person_count} people)",
                        "severity": "high",
                    })

    # ─── Speaker Tracking ───────────────────────────────

    def _track_speakers(self, audio_result: dict, elapsed: float, events: list):
        speaker_count = audio_result.get("speaker_count", 1)
        self.speaker_count_history.append(speaker_count)

        if speaker_count > 1:
            self.multi_speaker_frames += 1
            if len(self.speaker_count_history) >= 2:
                prev = list(self.speaker_count_history)[-2]
                if prev <= 1:
                    events.append({
                        "time": round(elapsed, 2),
                        "event_type": "multiple_speakers",
                        "description": "Multiple distinct speakers detected in audio",
                        "severity": "high",
                    })

    # ─── Whisper Detection ──────────────────────────────

    def _track_whispers(self, audio_result: dict, elapsed: float, events: list):
        if audio_result.get("whisper_detected", False):
            self.whisper_frames += 1
            if self.whisper_frames % 10 == 1:  # Log every 10th occurrence
                events.append({
                    "time": round(elapsed, 2),
                    "event_type": "whisper_detected",
                    "description": "Whispering or quiet secondary speech detected",
                    "severity": "medium",
                })

    # ─── Lip Sync Tracking ──────────────────────────────

    def _track_lip_sync(self, lip_sync_result: dict, elapsed: float, events: list):
        mismatch = lip_sync_result.get("mismatch_score", 0)
        self.lip_sync_history.append(mismatch)

        # Detect sustained mismatch
        if len(self.lip_sync_history) >= 10:
            recent = list(self.lip_sync_history)[-10:]
            avg_mismatch = np.mean(recent)
            if avg_mismatch > 0.6:
                events.append({
                    "time": round(elapsed, 2),
                    "event_type": "lip_sync_mismatch",
                    "description": f"Audio-video lip sync mismatch detected (score: {avg_mismatch:.2f})",
                    "severity": "high",
                })

    # ─── Flag Generation ────────────────────────────────

    def _generate_flags(self) -> list:
        """Generate current behavior flags based on accumulated patterns."""
        flags = []

        # Gaze flags
        if self.total_gaze_frames > 10:
            off_screen_ratio = self.off_screen_count / self.total_gaze_frames
            if off_screen_ratio > 0.4:
                flags.append({
                    "flag_type": "gaze_off_screen",
                    "severity": "high" if off_screen_ratio > 0.6 else "medium",
                    "message": f"Frequent off-screen gaze ({off_screen_ratio:.0%} of time)",
                    "score_contribution": off_screen_ratio * 100,
                })
            elif off_screen_ratio > 0.2:
                flags.append({
                    "flag_type": "gaze_off_screen",
                    "severity": "low",
                    "message": f"Occasional off-screen gaze ({off_screen_ratio:.0%} of time)",
                    "score_contribution": off_screen_ratio * 50,
                })

        # Object flags
        for obj_class, tracker in self.object_presence.items():
            duration = (tracker["last_seen"] or 0) - (tracker["first_seen"] or 0)
            flags.append({
                "flag_type": "suspicious_object",
                "severity": "high" if duration > 5 else "medium",
                "message": f"Suspicious object detected: {obj_class} (visible for {duration:.1f}s)",
                "score_contribution": min(30, 10 + duration * 2),
            })

        # Multi-person flags
        if self.frame_count > 10:
            multi_ratio = self.multi_person_frames / self.frame_count
            if multi_ratio > 0.1:
                flags.append({
                    "flag_type": "multiple_persons",
                    "severity": "high" if multi_ratio > 0.3 else "medium",
                    "message": f"Multiple persons detected ({multi_ratio:.0%} of frames)",
                    "score_contribution": min(40, multi_ratio * 100),
                })

        # Multi-speaker flags
        if len(self.speaker_count_history) > 5:
            multi_speaker_ratio = self.multi_speaker_frames / len(self.speaker_count_history)
            if multi_speaker_ratio > 0.1:
                flags.append({
                    "flag_type": "multiple_speakers",
                    "severity": "high" if multi_speaker_ratio > 0.3 else "medium",
                    "message": f"Multiple speakers detected in audio ({multi_speaker_ratio:.0%})",
                    "score_contribution": min(35, multi_speaker_ratio * 100),
                })

        # Lip sync flags
        if len(self.lip_sync_history) > 10:
            avg_mismatch = np.mean(list(self.lip_sync_history))
            if avg_mismatch > 0.4:
                flags.append({
                    "flag_type": "lip_sync_mismatch",
                    "severity": "high" if avg_mismatch > 0.6 else "medium",
                    "message": f"Audio-video mismatch detected (score: {avg_mismatch:.2f})",
                    "score_contribution": avg_mismatch * 40,
                })

        # Head pose flags
        if self.frame_count > 10:
            extreme_ratio = self.extreme_pose_count / self.frame_count
            if extreme_ratio > 0.3:
                flags.append({
                    "flag_type": "head_pose_anomaly",
                    "severity": "medium" if extreme_ratio < 0.5 else "high",
                    "message": f"Abnormal head pose detected ({extreme_ratio:.0%} of time)",
                    "score_contribution": extreme_ratio * 30,
                })

        # Whisper flags
        if self.frame_count > 10 and self.whisper_frames > 5:
            whisper_ratio = self.whisper_frames / self.frame_count
            if whisper_ratio > 0.1:
                flags.append({
                    "flag_type": "whisper_detected",
                    "severity": "medium",
                    "message": f"Background whispering detected ({self.whisper_frames} occurrences)",
                    "score_contribution": min(20, whisper_ratio * 50),
                })

        return flags

    # ─── Statistics ─────────────────────────────────────

    def _get_stats(self) -> dict:
        """Get current behavior statistics."""
        return {
            "frame_count": self.frame_count,
            "elapsed_seconds": round(time.time() - self.session_start_time, 2),
            "off_screen_ratio": round(
                self.off_screen_count / max(1, self.total_gaze_frames), 3
            ),
            "extreme_pose_ratio": round(
                self.extreme_pose_count / max(1, self.frame_count), 3
            ),
            "multi_person_ratio": round(
                self.multi_person_frames / max(1, self.frame_count), 3
            ),
            "objects_detected": list(self.object_presence.keys()),
            "multi_speaker_frames": self.multi_speaker_frames,
            "whisper_frames": self.whisper_frames,
        }

    def get_all_events(self) -> list:
        """Return all events logged during this session."""
        return self.events.copy()

    def reset(self):
        """Reset for a new session."""
        self._reset_state()
        logger.info("Behavior Engine reset.")
