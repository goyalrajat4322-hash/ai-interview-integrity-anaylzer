"""
Lip Sync Service — Audio-Visual Correlation Analysis
Detects mismatch between mouth movement and audio activity,
indicating possible lip-syncing, silent mouthing, or external audio feed.
"""

import numpy as np
import logging
from collections import deque
from config import LIP_SYNC_MISMATCH_THRESHOLD

logger = logging.getLogger(__name__)


class LipSyncService:
    """Compares mouth openness from vision with audio energy to detect A/V mismatch."""

    def __init__(self, history_size: int = 30):
        self.history_size = history_size  # ~6 seconds at 5 FPS
        self._mouth_history = deque(maxlen=history_size)
        self._energy_history = deque(maxlen=history_size)
        self._mismatch_scores = deque(maxlen=history_size)
        # Thresholds
        self.mouth_open_threshold = 0.08    # MAR above this = mouth is open
        self.energy_speech_threshold = 0.01  # RMS above this = audio has speech
        logger.info("Lip Sync Service initialized (window=%d frames).", history_size)

    def analyze(self, mouth_openness: float, audio_energy: float) -> dict:
        """
        Compare mouth openness with audio energy.

        Returns:
            is_synced: Whether mouth and audio are correlated.
            mismatch_score: 0.0 (perfect sync) to 1.0 (complete mismatch).
            mouth_moving: Whether mouth is open/moving.
            audio_active: Whether audio contains speech-level energy.
        """
        self._mouth_history.append(mouth_openness)
        self._energy_history.append(audio_energy)

        mouth_moving = mouth_openness > self.mouth_open_threshold
        audio_active = audio_energy > self.energy_speech_threshold

        # ── Frame-Level Mismatch ──
        frame_mismatch = self._compute_frame_mismatch(mouth_moving, audio_active,
                                                       mouth_openness, audio_energy)
        self._mismatch_scores.append(frame_mismatch)

        # ── Window-Level Correlation ──
        window_mismatch = self._compute_window_mismatch()

        # Combined score (weighted: 40% frame, 60% window)
        combined = 0.4 * frame_mismatch + 0.6 * window_mismatch
        is_synced = combined < LIP_SYNC_MISMATCH_THRESHOLD

        return {
            "is_synced": is_synced,
            "mismatch_score": round(float(combined), 4),
            "mouth_moving": mouth_moving,
            "audio_active": audio_active,
        }

    def _compute_frame_mismatch(self, mouth_moving: bool, audio_active: bool,
                                 mouth_openness: float, audio_energy: float) -> float:
        """
        Compute per-frame mismatch score.
        - Audio but no mouth movement → high mismatch (someone else speaking / recorded)
        - Mouth moving but no audio → moderate mismatch (silent mouthing / fed answers)
        - Both active or both inactive → low mismatch
        """
        if audio_active and not mouth_moving:
            # Strong indicator: audio playing but candidate's mouth closed
            # Could be external audio source or someone else speaking
            return 0.9
        elif mouth_moving and not audio_active:
            # Moderate indicator: mouthing without audio
            # Could be silent reading or delay
            return 0.6
        elif audio_active and mouth_moving:
            # Both active — check proportionality
            # Normalize and compare magnitudes
            norm_mouth = min(mouth_openness / 0.3, 1.0)  # Normalize to [0,1]
            norm_energy = min(audio_energy / 0.1, 1.0)
            diff = abs(norm_mouth - norm_energy)
            return min(diff, 0.5)  # Cap at 0.5 since both are active
        else:
            # Both quiet — perfectly fine (silence)
            return 0.0

    def _compute_window_mismatch(self) -> float:
        """
        Compute correlation-based mismatch over the analysis window.
        Low correlation between mouth movement and audio energy = suspicious.
        """
        if len(self._mouth_history) < 10:
            return 0.0

        mouth_arr = np.array(list(self._mouth_history))
        energy_arr = np.array(list(self._energy_history))

        # Normalize
        mouth_std = np.std(mouth_arr)
        energy_std = np.std(energy_arr)

        if mouth_std < 1e-6 and energy_std < 1e-6:
            # Both constant — check if there's a sustained state mismatch
            mean_mouth = np.mean(mouth_arr)
            mean_energy = np.mean(energy_arr)
            mouth_active = mean_mouth > self.mouth_open_threshold
            audio_active = mean_energy > self.energy_speech_threshold
            if audio_active and not mouth_active:
                return 0.8  # Sustained audio without mouth movement
            if mouth_active and not audio_active:
                return 0.6  # Sustained mouth movement without audio
            return 0.0  # Both truly silent or both active
        if mouth_std < 1e-6 or energy_std < 1e-6:
            # One is varying while other is constant
            if energy_std > 0.005:
                return 0.7  # Audio varying but mouth static
            return 0.3

        # Pearson correlation
        correlation = np.corrcoef(mouth_arr, energy_arr)[0, 1]
        if np.isnan(correlation):
            return 0.3

        # Convert correlation to mismatch score
        # correlation of 1.0 → mismatch 0.0
        # correlation of 0.0 → mismatch 0.5
        # correlation of -1.0 → mismatch 1.0
        mismatch = (1.0 - correlation) / 2.0
        return float(np.clip(mismatch, 0, 1))

    def get_recent_mismatch_trend(self) -> float:
        """Get the average mismatch over recent frames."""
        if not self._mismatch_scores:
            return 0.0
        return float(np.mean(list(self._mismatch_scores)))

    def reset(self):
        """Clear history for new session."""
        self._mouth_history.clear()
        self._energy_history.clear()
        self._mismatch_scores.clear()
        logger.info("Lip Sync Service reset.")
