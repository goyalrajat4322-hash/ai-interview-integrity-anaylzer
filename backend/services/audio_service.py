"""
Audio Service — Audio Intelligence Layer
Handles: Speech-to-text (Whisper), speaker diarization,
         background noise detection, voice activity detection.
"""

import numpy as np
import logging
import io
import wave
import struct
from collections import deque
from typing import Optional

logger = logging.getLogger(__name__)

# Lazy imports for heavy dependencies
_whisper = None
_librosa = None


def _get_whisper():
    global _whisper
    if _whisper is None:
        import whisper
        _whisper = whisper
    return _whisper


def _get_librosa():
    global _librosa
    if _librosa is None:
        import librosa
        _librosa = librosa
    return _librosa


class AudioService:
    """Processes audio for transcription, speaker detection, and anomaly analysis."""

    def __init__(self, whisper_model_name: str = "tiny", sample_rate: int = 16000):
        logger.info("Initializing Audio Service...")
        self.sample_rate = sample_rate
        self.whisper_model_name = whisper_model_name
        self.whisper_model = None
        self._audio_buffer = deque(maxlen=sample_rate * 30)  # 30s rolling buffer
        self._energy_history = deque(maxlen=150)  # ~30s at 5 FPS
        self._spectral_history = deque(maxlen=50)
        self._speaker_embeddings = []
        self._load_whisper()
        logger.info("Audio Service ready.")

    def _load_whisper(self):
        """Load Whisper model for speech-to-text."""
        try:
            whisper = _get_whisper()
            self.whisper_model = whisper.load_model(self.whisper_model_name)
            logger.info("Whisper model loaded: %s", self.whisper_model_name)
        except Exception as e:
            logger.error("Failed to load Whisper model: %s", e)
            self.whisper_model = None

    # ─── Main Processing Pipeline ────────────────────────

    def process_audio(self, audio_samples: np.ndarray) -> dict:
        """
        Process an audio chunk (float32, 16kHz mono).
        Returns transcript, speaker info, noise level, energy.
        """
        result = {
            "transcript": "",
            "speaker_count": 1,
            "has_speech": False,
            "background_noise_level": 0.0,
            "audio_energy": 0.0,
            "whisper_detected": False,
        }

        if audio_samples is None or len(audio_samples) == 0:
            return result

        # Ensure float32 normalized to [-1, 1]
        audio = audio_samples.astype(np.float32)
        if np.max(np.abs(audio)) > 1.0:
            audio = audio / 32768.0

        # Add to rolling buffer
        self._audio_buffer.extend(audio.tolist())

        # ── Energy Analysis ──
        energy = float(np.sqrt(np.mean(audio ** 2)))
        result["audio_energy"] = round(energy, 6)
        self._energy_history.append(energy)

        # ── Voice Activity Detection ──
        result["has_speech"] = self._detect_speech(audio, energy)

        # ── Background Noise Level ──
        result["background_noise_level"] = self._estimate_noise_level(audio)

        # ── Whisper Detection (quiet secondary speech) ──
        result["whisper_detected"] = self._detect_whisper(audio, energy)

        # ── Speech-to-Text (only if enough audio and speech detected) ──
        if result["has_speech"] and len(audio) >= self.sample_rate:
            result["transcript"] = self._transcribe(audio)

        # ── Speaker Count Estimation ──
        if result["has_speech"] and len(audio) >= self.sample_rate:
            result["speaker_count"] = self._estimate_speaker_count(audio)

        return result

    # ─── Voice Activity Detection ───────────────────────

    def _detect_speech(self, audio: np.ndarray, energy: float) -> bool:
        """
        Detect if the audio chunk contains speech using energy
        and zero-crossing rate heuristics.
        """
        if energy < 0.005:
            return False

        # Zero-crossing rate — speech typically has moderate ZCR
        zcr = np.mean(np.abs(np.diff(np.sign(audio)))) / 2
        # Speech usually has ZCR between 0.02 and 0.3
        if zcr < 0.01 or zcr > 0.5:
            return False

        return energy > 0.01

    # ─── Background Noise Estimation ────────────────────

    def _estimate_noise_level(self, audio: np.ndarray) -> float:
        """
        Estimate background noise level using spectral flatness.
        Higher flatness = more noise-like signal.
        """
        try:
            librosa = _get_librosa()
            flatness = librosa.feature.spectral_flatness(y=audio, n_fft=min(2048, len(audio)))
            noise_level = float(np.mean(flatness))
            return round(noise_level, 4)
        except Exception:
            # Fallback: use low-percentile energy as noise floor estimate
            if len(self._energy_history) > 10:
                sorted_energy = sorted(self._energy_history)
                noise_floor = sorted_energy[len(sorted_energy) // 5]  # 20th percentile
                return round(float(noise_floor), 4)
            return 0.0

    # ─── Whisper/Secondary Speech Detection ─────────────

    def _detect_whisper(self, audio: np.ndarray, energy: float) -> bool:
        """
        Detect whispering or quiet secondary speech.
        Whispers have high spectral centroid relative to energy.
        """
        if energy < 0.003 or energy > 0.03:
            return False

        try:
            librosa = _get_librosa()
            centroid = librosa.feature.spectral_centroid(
                y=audio, sr=self.sample_rate, n_fft=min(2048, len(audio))
            )
            mean_centroid = float(np.mean(centroid))
            # Whispers tend to have higher spectral centroid (2000-6000 Hz range)
            # with lower energy than normal speech
            return mean_centroid > 2500 and energy < 0.025
        except Exception:
            return False

    # ─── Speech-to-Text ─────────────────────────────────

    def _transcribe(self, audio: np.ndarray) -> str:
        """Transcribe audio using Whisper."""
        if self.whisper_model is None:
            return ""

        try:
            # Pad or trim to 30 seconds as Whisper expects
            whisper = _get_whisper()
            audio_padded = whisper.pad_or_trim(audio)
            mel = whisper.log_mel_spectrogram(audio_padded).to(self.whisper_model.device)
            options = whisper.DecodingOptions(language="en", fp16=False)
            result = whisper.decode(self.whisper_model, mel, options)
            transcript = result.text.strip()
            if transcript and transcript not in ["", ".", "(silence)", "[BLANK_AUDIO]"]:
                return transcript
            return ""
        except Exception as e:
            logger.debug("Transcription failed: %s", e)
            return ""

    # ─── Speaker Count Estimation ───────────────────────

    def _estimate_speaker_count(self, audio: np.ndarray) -> int:
        """
        Estimate number of distinct speakers using MFCC-based
        spectral clustering on voiced segments.
        """
        try:
            librosa = _get_librosa()
            from sklearn.cluster import AgglomerativeClustering
            from sklearn.preprocessing import StandardScaler

            # Extract MFCCs
            n_fft = min(2048, len(audio))
            hop_length = n_fft // 4
            mfccs = librosa.feature.mfcc(
                y=audio, sr=self.sample_rate, n_mfcc=13,
                n_fft=n_fft, hop_length=hop_length,
            )

            if mfccs.shape[1] < 10:
                return 1

            # Segment MFCCs into windows
            window_size = 10
            segments = []
            for i in range(0, mfccs.shape[1] - window_size, window_size // 2):
                segment = mfccs[:, i:i + window_size]
                segment_mean = np.mean(segment, axis=1)
                segment_std = np.std(segment, axis=1)
                segments.append(np.concatenate([segment_mean, segment_std]))

            if len(segments) < 3:
                return 1

            segments = np.array(segments)
            scaler = StandardScaler()
            segments_scaled = scaler.fit_transform(segments)

            # Try clustering with 2 speakers
            clustering = AgglomerativeClustering(
                n_clusters=2, metric="euclidean", linkage="ward"
            )
            labels = clustering.fit_predict(segments_scaled)

            # Check if clusters are sufficiently distinct
            cluster_0 = segments_scaled[labels == 0]
            cluster_1 = segments_scaled[labels == 1]

            if len(cluster_0) < 2 or len(cluster_1) < 2:
                return 1

            centroid_0 = np.mean(cluster_0, axis=0)
            centroid_1 = np.mean(cluster_1, axis=0)
            distance = np.linalg.norm(centroid_0 - centroid_1)

            # If clusters are well-separated, likely 2 speakers
            if distance > 3.0:
                return 2
            return 1

        except Exception as e:
            logger.debug("Speaker count estimation failed: %s", e)
            return 1

    # ─── Utility ────────────────────────────────────────

    def get_current_energy(self) -> float:
        """Get the most recent audio energy value."""
        if self._energy_history:
            return self._energy_history[-1]
        return 0.0

    def get_average_energy(self, window: int = 10) -> float:
        """Get average energy over the last N frames."""
        if not self._energy_history:
            return 0.0
        recent = list(self._energy_history)[-window:]
        return float(np.mean(recent))

    def reset_buffer(self):
        """Clear audio buffers for a new session."""
        self._audio_buffer.clear()
        self._energy_history.clear()
        self._spectral_history.clear()
        self._speaker_embeddings.clear()

    def cleanup(self):
        """Release resources."""
        self.reset_buffer()
        self.whisper_model = None
        logger.info("Audio Service cleaned up.")
