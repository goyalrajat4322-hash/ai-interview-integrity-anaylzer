"""
Scoring Engine — Risk Score Calculator
Computes a weighted 0–100 risk score from behavior flags
with explainable breakdown.
"""

import logging
import numpy as np
from config import SCORING_WEIGHTS

logger = logging.getLogger(__name__)


class ScoringEngine:
    """Computes weighted risk score from behavior analysis flags."""

    def __init__(self):
        self.weights = SCORING_WEIGHTS.copy()
        self._score_history = []
        logger.info("Scoring Engine initialized with weights: %s", self.weights)

    def compute_score(self, flags: list, stats: dict) -> dict:
        """
        Compute overall risk score from behavior flags.

        Returns:
            risk_score: Float 0–100
            breakdown: Per-category score contributions
            confidence: How confident we are in the score
            risk_level: "low", "medium", "high", "critical"
        """
        breakdown = {
            "gaze_off_screen": 0.0,
            "suspicious_objects": 0.0,
            "multiple_persons": 0.0,
            "audio_anomalies": 0.0,
            "lip_sync_mismatch": 0.0,
            "head_pose_anomaly": 0.0,
        }

        # ── Map Flags to Categories ──
        for flag in flags:
            flag_type = flag.get("flag_type", "")
            contribution = flag.get("score_contribution", 0)

            if flag_type == "gaze_off_screen":
                breakdown["gaze_off_screen"] = max(breakdown["gaze_off_screen"], contribution)
            elif flag_type == "suspicious_object":
                breakdown["suspicious_objects"] = min(
                    100, breakdown["suspicious_objects"] + contribution
                )
            elif flag_type == "multiple_persons":
                breakdown["multiple_persons"] = max(breakdown["multiple_persons"], contribution)
            elif flag_type in ("multiple_speakers", "whisper_detected"):
                breakdown["audio_anomalies"] = min(
                    100, breakdown["audio_anomalies"] + contribution
                )
            elif flag_type == "lip_sync_mismatch":
                breakdown["lip_sync_mismatch"] = max(breakdown["lip_sync_mismatch"], contribution)
            elif flag_type == "head_pose_anomaly":
                breakdown["head_pose_anomaly"] = max(breakdown["head_pose_anomaly"], contribution)

        # ── Cap Individual Scores at 100 ──
        for key in breakdown:
            breakdown[key] = min(100.0, breakdown[key])

        # ── Weighted Aggregation ──
        weighted_score = sum(
            breakdown[key] * self.weights.get(key, 0)
            for key in breakdown
        )

        # ── Apply Nonlinear Scaling ──
        # Boost score if multiple categories are flagged simultaneously
        active_categories = sum(1 for v in breakdown.values() if v > 20)
        if active_categories >= 3:
            weighted_score *= 1.15  # 15% boost for multi-category flags
        elif active_categories >= 4:
            weighted_score *= 1.25

        risk_score = float(np.clip(weighted_score, 0, 100))

        # ── Confidence Based on Data Amount ──
        frame_count = stats.get("frame_count", 0)
        if frame_count < 10:
            confidence = 0.2
        elif frame_count < 30:
            confidence = 0.5
        elif frame_count < 100:
            confidence = 0.8
        else:
            confidence = 0.95

        # ── Risk Level ──
        if risk_score < 20:
            risk_level = "low"
        elif risk_score < 45:
            risk_level = "medium"
        elif risk_score < 70:
            risk_level = "high"
        else:
            risk_level = "critical"

        self._score_history.append(risk_score)

        return {
            "risk_score": round(risk_score, 1),
            "breakdown": {k: round(v, 1) for k, v in breakdown.items()},
            "confidence": confidence,
            "risk_level": risk_level,
            "active_flags": active_categories,
        }

    def get_score_trend(self, window: int = 20) -> list:
        """Get recent score history for trend analysis."""
        return self._score_history[-window:]

    def get_average_score(self) -> float:
        """Get average score across the session."""
        if not self._score_history:
            return 0.0
        return float(np.mean(self._score_history))

    def reset(self):
        """Reset for new session."""
        self._score_history.clear()
        logger.info("Scoring Engine reset.")
