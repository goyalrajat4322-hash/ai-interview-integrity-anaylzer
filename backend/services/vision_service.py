"""
Vision Service — Computer Vision Layer
Handles: Object detection (YOLOv8), Face mesh (MediaPipe Tasks API),
         Head pose estimation, Gaze tracking.
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from config import (
    YOLO_MODEL, MEDIAPIPE_MAX_FACES, OBJECT_CONFIDENCE_THRESHOLD,
    SUSPICIOUS_OBJECTS, GAZE_OFF_SCREEN_THRESHOLD,
    HEAD_POSE_YAW_THRESHOLD, HEAD_POSE_PITCH_THRESHOLD,
    BASE_DIR,
)

logger = logging.getLogger(__name__)

# Face landmarker model path
FACE_LANDMARKER_MODEL = BASE_DIR / "face_landmarker.task"


class VisionService:
    """Processes video frames for object detection, face tracking, and gaze analysis."""

    def __init__(self):
        logger.info("Initializing Vision Service...")
        self._load_yolo()
        self._load_mediapipe()
        # 3D model reference points for head pose estimation (generic face model)
        self.model_points_3d = np.array([
            (0.0, 0.0, 0.0),             # Nose tip
            (0.0, -330.0, -65.0),         # Chin
            (-225.0, 170.0, -135.0),      # Left eye left corner
            (225.0, 170.0, -135.0),       # Right eye right corner
            (-150.0, -150.0, -125.0),     # Left mouth corner
            (150.0, -150.0, -125.0),      # Right mouth corner
        ], dtype=np.float64)
        # MediaPipe face landmark indices for the 3D reference points
        self.pose_landmark_indices = [1, 152, 33, 263, 61, 291]
        # Eye landmark indices for gaze estimation
        self.LEFT_EYE_INNER = 133
        self.LEFT_EYE_OUTER = 33
        self.RIGHT_EYE_INNER = 362
        self.RIGHT_EYE_OUTER = 263
        self.LEFT_EYE_TOP = 159
        self.LEFT_EYE_BOTTOM = 145
        # Iris landmarks (indices 468-477 in full 478-landmark mesh)
        self.LEFT_IRIS = [468, 469, 470, 471, 472]
        self.RIGHT_IRIS = [473, 474, 475, 476, 477]
        # Mouth landmarks
        self.UPPER_LIP = 13
        self.LOWER_LIP = 14
        self.LEFT_MOUTH = 61
        self.RIGHT_MOUTH = 291
        logger.info("Vision Service ready.")

    def _load_yolo(self):
        """Load YOLOv8 nano model for object detection."""
        try:
            from ultralytics import YOLO
            self.yolo = YOLO(YOLO_MODEL)
            logger.info("YOLOv8 model loaded: %s", YOLO_MODEL)
        except Exception as e:
            logger.error("Failed to load YOLOv8: %s", e)
            self.yolo = None

    def _load_mediapipe(self):
        """Load MediaPipe FaceLandmarker using the Tasks API."""
        self.face_landmarker = None
        try:
            import mediapipe as mp
            from mediapipe.tasks.python import BaseOptions
            from mediapipe.tasks.python.vision import (
                FaceLandmarker, FaceLandmarkerOptions, RunningMode,
            )

            if not FACE_LANDMARKER_MODEL.exists():
                logger.warning("Face landmarker model not found at %s. "
                               "Download from: https://storage.googleapis.com/mediapipe-models/"
                               "face_landmarker/face_landmarker/float16/1/face_landmarker.task",
                               FACE_LANDMARKER_MODEL)
                return

            options = FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(FACE_LANDMARKER_MODEL)),
                running_mode=RunningMode.IMAGE,
                num_faces=MEDIAPIPE_MAX_FACES,
                min_face_detection_confidence=0.5,
                min_face_presence_confidence=0.5,
                min_tracking_confidence=0.5,
                output_face_blendshapes=False,
                output_facial_transformation_matrixes=False,
            )
            self.face_landmarker = FaceLandmarker.create_from_options(options)
            logger.info("MediaPipe FaceLandmarker loaded (max_faces=%d)", MEDIAPIPE_MAX_FACES)
        except Exception as e:
            logger.error("Failed to load MediaPipe: %s", e)

    # ─── Main Processing Pipeline ────────────────────────

    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Run full vision pipeline on a single BGR frame.
        Returns dict with objects, person_count, head_pose, gaze, mouth_openness, face_detected.
        """
        h, w = frame.shape[:2]
        result = {
            "objects": [],
            "person_count": 0,
            "head_pose": None,
            "gaze": None,
            "mouth_openness": 0.0,
            "face_detected": False,
        }

        # ── Object Detection ──
        result["objects"], result["person_count"] = self._detect_objects(frame)

        # ── Face Mesh Analysis ──
        if self.face_landmarker:
            try:
                import mediapipe as mp
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                face_result = self.face_landmarker.detect(mp_image)

                if face_result.face_landmarks and len(face_result.face_landmarks) > 0:
                    landmarks = face_result.face_landmarks[0]  # Primary face
                    result["face_detected"] = True
                    result["head_pose"] = self._estimate_head_pose(landmarks, w, h)
                    result["gaze"] = self._estimate_gaze(landmarks, w, h)
                    result["mouth_openness"] = self._compute_mouth_openness(landmarks, w, h)
            except Exception as e:
                logger.debug("Face analysis failed: %s", e)

        return result

    # ─── Object Detection (YOLOv8) ──────────────────────

    def _detect_objects(self, frame: np.ndarray) -> tuple:
        """Detect objects using YOLOv8. Returns (suspicious_objects, person_count)."""
        if not self.yolo:
            return [], 0

        try:
            detections = self.yolo(frame, verbose=False, conf=OBJECT_CONFIDENCE_THRESHOLD)
            objects = []
            person_count = 0

            for det in detections:
                for box in det.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])

                    if cls_id == 0:  # COCO "person" class
                        person_count += 1

                    if cls_id in SUSPICIOUS_OBJECTS:
                        x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                        objects.append({
                            "class": SUSPICIOUS_OBJECTS[cls_id],
                            "confidence": round(conf, 3),
                            "bbox": [x1, y1, x2, y2],
                        })

            return objects, person_count
        except Exception as e:
            logger.debug("Object detection failed: %s", e)
            return [], 0

    # ─── Head Pose Estimation ───────────────────────────

    def _estimate_head_pose(self, landmarks, w: int, h: int) -> dict:
        """
        Estimate head pose using landmark positions.
        Uses simple geometric approach based on nose and face edge positions.
        """
        try:
            nose = landmarks[1]
            left_ear = landmarks[234]
            right_ear = landmarks[454]
            forehead = landmarks[10]
            chin = landmarks[152]

            face_center_x = (left_ear.x + right_ear.x) / 2
            face_center_y = (forehead.y + chin.y) / 2

            yaw = (nose.x - face_center_x) * 180
            pitch = (nose.y - face_center_y) * 180
            roll_dx = right_ear.x - left_ear.x
            roll_dy = right_ear.y - left_ear.y
            roll = float(np.degrees(np.arctan2(roll_dy, roll_dx))) if roll_dx != 0 else 0.0

            return {
                "yaw": round(float(yaw), 2),
                "pitch": round(float(pitch), 2),
                "roll": round(float(roll), 2),
            }
        except Exception as e:
            logger.debug("Head pose estimation failed: %s", e)
            return {"yaw": 0.0, "pitch": 0.0, "roll": 0.0}

    # ─── Gaze Tracking ─────────────────────────────────

    def _estimate_gaze(self, landmarks, w: int, h: int) -> dict:
        """
        Estimate gaze direction using iris position relative to eye corners.
        Returns horizontal_ratio (0=left, 1=right), vertical_ratio, direction, is_off_screen.
        """
        try:
            num_landmarks = len(landmarks)

            # Need iris landmarks (indices 468+)
            if num_landmarks < 478:
                # Fall back to eye center estimation without iris
                return self._estimate_gaze_from_eyes(landmarks, w, h)

            # Left eye iris center
            left_iris_pts = [(landmarks[i].x * w, landmarks[i].y * h)
                             for i in self.LEFT_IRIS]
            left_iris_center = np.mean(left_iris_pts, axis=0)

            # Left eye corners
            left_inner = np.array([landmarks[self.LEFT_EYE_INNER].x * w,
                                   landmarks[self.LEFT_EYE_INNER].y * h])
            left_outer = np.array([landmarks[self.LEFT_EYE_OUTER].x * w,
                                   landmarks[self.LEFT_EYE_OUTER].y * h])

            # Right eye iris center
            right_iris_pts = [(landmarks[i].x * w, landmarks[i].y * h)
                              for i in self.RIGHT_IRIS]
            right_iris_center = np.mean(right_iris_pts, axis=0)

            # Right eye corners
            right_inner = np.array([landmarks[self.RIGHT_EYE_INNER].x * w,
                                    landmarks[self.RIGHT_EYE_INNER].y * h])
            right_outer = np.array([landmarks[self.RIGHT_EYE_OUTER].x * w,
                                    landmarks[self.RIGHT_EYE_OUTER].y * h])

            left_eye_width = np.linalg.norm(left_inner - left_outer)
            right_eye_width = np.linalg.norm(right_inner - right_outer)

            if left_eye_width < 1 or right_eye_width < 1:
                return {"horizontal_ratio": 0.5, "vertical_ratio": 0.5,
                        "is_off_screen": False, "direction": "center"}

            left_h_ratio = (left_iris_center[0] - left_outer[0]) / left_eye_width
            right_h_ratio = (right_iris_center[0] - right_outer[0]) / right_eye_width
            h_ratio = (left_h_ratio + right_h_ratio) / 2

            # Vertical
            left_top = landmarks[self.LEFT_EYE_TOP].y * h
            left_bottom = landmarks[self.LEFT_EYE_BOTTOM].y * h
            left_eye_height = abs(left_bottom - left_top)
            v_ratio = 0.5
            if left_eye_height > 1:
                v_ratio = (left_iris_center[1] - left_top) / left_eye_height
                v_ratio = np.clip(v_ratio, 0, 1)

            h_ratio = float(np.clip(h_ratio, 0, 1))
            v_ratio = float(v_ratio)

            return self._classify_gaze(h_ratio, v_ratio)
        except Exception as e:
            logger.debug("Gaze estimation failed: %s", e)
            return {"horizontal_ratio": 0.5, "vertical_ratio": 0.5,
                    "is_off_screen": False, "direction": "center"}

    def _estimate_gaze_from_eyes(self, landmarks, w: int, h: int) -> dict:
        """Fallback gaze estimation using eye center positions."""
        try:
            left_eye_center_x = (landmarks[self.LEFT_EYE_INNER].x + landmarks[self.LEFT_EYE_OUTER].x) / 2
            right_eye_center_x = (landmarks[self.RIGHT_EYE_INNER].x + landmarks[self.RIGHT_EYE_OUTER].x) / 2
            nose_x = landmarks[1].x
            avg_eye_x = (left_eye_center_x + right_eye_center_x) / 2
            h_ratio = 0.5 + (nose_x - avg_eye_x) * 2
            h_ratio = float(np.clip(h_ratio, 0, 1))
            return self._classify_gaze(h_ratio, 0.5)
        except Exception:
            return {"horizontal_ratio": 0.5, "vertical_ratio": 0.5,
                    "is_off_screen": False, "direction": "center"}

    def _classify_gaze(self, h_ratio: float, v_ratio: float) -> dict:
        """Classify gaze direction from ratios."""
        direction = "center"
        is_off = False
        if h_ratio < GAZE_OFF_SCREEN_THRESHOLD:
            direction = "left"
            is_off = True
        elif h_ratio > (1 - GAZE_OFF_SCREEN_THRESHOLD):
            direction = "right"
            is_off = True
        if v_ratio < 0.25:
            direction = "up" if direction == "center" else direction + "-up"
            is_off = True
        elif v_ratio > 0.75:
            direction = "down" if direction == "center" else direction + "-down"
            is_off = True

        return {
            "horizontal_ratio": round(h_ratio, 3),
            "vertical_ratio": round(v_ratio, 3),
            "is_off_screen": is_off,
            "direction": direction,
        }

    # ─── Mouth Openness ────────────────────────────────

    def _compute_mouth_openness(self, landmarks, w: int, h: int) -> float:
        """
        Compute mouth aspect ratio (MAR) as a measure of mouth openness.
        Used for lip-sync analysis.
        """
        try:
            upper_lip = np.array([landmarks[self.UPPER_LIP].x * w,
                                  landmarks[self.UPPER_LIP].y * h])
            lower_lip = np.array([landmarks[self.LOWER_LIP].x * w,
                                  landmarks[self.LOWER_LIP].y * h])
            left_mouth = np.array([landmarks[self.LEFT_MOUTH].x * w,
                                   landmarks[self.LEFT_MOUTH].y * h])
            right_mouth = np.array([landmarks[self.RIGHT_MOUTH].x * w,
                                    landmarks[self.RIGHT_MOUTH].y * h])

            vertical = np.linalg.norm(upper_lip - lower_lip)
            horizontal = np.linalg.norm(left_mouth - right_mouth)

            if horizontal < 1:
                return 0.0

            mar = vertical / horizontal
            return round(float(mar), 4)
        except Exception as e:
            logger.debug("Mouth openness computation failed: %s", e)
            return 0.0

    def cleanup(self):
        """Release resources."""
        if self.face_landmarker:
            self.face_landmarker.close()
        logger.info("Vision Service cleaned up.")
