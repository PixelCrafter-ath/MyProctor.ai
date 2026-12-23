import cv2
import numpy as np
import base64
import time
import logging
import math
import random

# Try to import face_recognition for embeddings. Fallback gracefully if not installed.
try:
    # pyrefly: ignore [missing-import]
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('VisionModule')

class VisionModule:
    def __init__(self, use_mediapipe=True):
        self.use_mediapipe = use_mediapipe
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.classes = []
        self._load_yolo()
        
        # Identity Tracking (Multi-Layer)
        self.active_embeddings = {} # student_id -> encoding
        self.last_verification_time = {} # student_id -> float
        self.mismatch_count = {} # student_id -> int
        
        # Periodic Intervals
        self.VERIFICATION_INTERVAL = 60 * 3 # Periodic check every 3 minutes
        self.SPOT_CHECK_PROBABILITY = 0.01 # 1% chance per frame for spot check
        
        # Camera Diagnostics
        self.last_frame_time = {} # student_id -> float
        self.consecutive_invalid_frames = {} # student_id -> int
        
        logger.info(f"Vision Module Initialized. Face Recognition available: {FACE_RECOGNITION_AVAILABLE}")

    def _load_yolo(self):
        try:
            self.classes = ["person", "cell phone"]
            logger.info("YOLO models loaded (mock/placeholder).")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {str(e)}")

    def detect_faces(self, gray_img):
        """Standard Haar Cascade face detection."""
        return self.face_cascade.detectMultiScale(gray_img, 1.3, 5)

    def register_initial_face(self, student_id: str, image_np: np.ndarray) -> bool:
        """Layer 1: Enrollment Face (at login)."""
        if not FACE_RECOGNITION_AVAILABLE:
            return True

        try:
            rgb_image = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)
            encodings = face_recognition.face_encodings(rgb_image)
            if len(encodings) > 0:
                self.active_embeddings[student_id] = encodings[0]
                self.last_verification_time[student_id] = time.time()
                self.mismatch_count[student_id] = 0
                logger.info(f"Enrollment face registered for {student_id}")
                return True
        except Exception as e:
            logger.error(f"Enrollment failed for {student_id}: {str(e)}")
        return False

    def check_face_authority(self, student_id: str, image_np: np.ndarray) -> dict:
        """
        Layer 2 & 3: Periodic and Random Spot Checks.
        Enforces 3-layer identity check.
        """
        if not FACE_RECOGNITION_AVAILABLE or student_id not in self.active_embeddings:
            return {"mismatch": False, "layer": None}
            
        current_time = time.time()
        is_periodic = (current_time - self.last_verification_time.get(student_id, 0)) >= self.VERIFICATION_INTERVAL
        is_spot_check = random.random() < self.SPOT_CHECK_PROBABILITY
        
        if not (is_periodic or is_spot_check):
            return {"mismatch": False, "layer": None}

        layer = "PERIODIC" if is_periodic else "SPOT_CHECK"
        logger.info(f"Triggering {layer} face check for {student_id}")

        try:
            rgb_image = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)
            encodings = face_recognition.face_encodings(rgb_image)
            
            if len(encodings) == 0:
                return {"mismatch": True, "layer": layer, "reason": "no_face_found"}
                
            matches = face_recognition.compare_faces([self.active_embeddings[student_id]], encodings[0])
            
            if matches[0]:
                self.last_verification_time[student_id] = current_time
                return {"mismatch": False, "layer": layer}
            else:
                self.mismatch_count[student_id] = self.mismatch_count.get(student_id, 0) + 1
                return {"mismatch": True, "layer": layer, "mismatch_count": self.mismatch_count[student_id]}
        except Exception as e:
            logger.error(f"Face authority check failed: {str(e)}")
            return {"mismatch": False, "layer": layer, "error": str(e)}

    def is_frame_invalid(self, image_np: np.ndarray) -> bool:
        """Detect black screens, extremely dark, or low-variance (frozen) frames."""
        if image_np is None: return True
        
        # Check for black screen (low mean)
        mean_val = np.mean(image_np)
        if mean_val < 5: return True
        
        # Check for low variance (potential freeze or solid color)
        std_val = np.std(image_np)
        if std_val < 2: return True
        
        return False

    def process_frame(self, base64_data, student_id="unknown"):
        """
        Main entry point. Implements Global Fail-Safe Policy.
        Returns structured responses to ensure exam continuity.
        """
        current_time = time.time()
        
        # Initialize diagnostics for student
        if student_id not in self.last_frame_time:
            self.last_frame_time[student_id] = current_time
            self.consecutive_invalid_frames[student_id] = 0

        result = {
            "status": "success",
            "person_status": 0,
            "mob_status": 0,
            "face_mismatch": False,
            "mismatch_details": None,
            "camera_status": "active",
            "jpg_as_text": ""
        }
        
        try:
            # Check for frame freeze (based on last success)
            if current_time - self.last_frame_time.get(student_id, current_time) > 10:
                result["camera_status"] = "frozen"
                logger.warning(f"Camera freeze detected for {student_id}")

            # Decode Image
            img_data = base64.b64decode(base64_data)
            nparr = np.frombuffer(img_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None or image.size == 0 or self.is_frame_invalid(image):
                self.consecutive_invalid_frames[student_id] += 1
                if self.consecutive_invalid_frames[student_id] > 5:
                    result["camera_status"] = "invalid_or_black"
                raise ValueError("Invalid frame detected")

            # Reset diagnostics on valid frame
            self.last_frame_time[student_id] = current_time
            self.consecutive_invalid_frames[student_id] = 0

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # 1. Face Detection
            faces = self.detect_faces(gray)
            if len(faces) == 0:
                result["person_status"] = 1
            elif len(faces) > 1:
                result["person_status"] = 2
            else:
                result["person_status"] = 0
                # 2. Identity Verification (Multi-Layer)
                auth_check = self.check_face_authority(student_id, image)
                if auth_check["mismatch"]:
                    result["face_mismatch"] = True
                    result["mismatch_details"] = auth_check

            # 3. Safe Encoding
            ret, jpeg = cv2.imencode('.jpg', image)
            if ret:
                result["jpg_as_text"] = base64.b64encode(jpeg).decode('utf-8')

        except Exception as e:
            # GLOBAL FAIL-SAFE POLICY: Return degraded status, don't crash
            logger.error(f"Vision fail-safe triggered for {student_id}: {str(e)}")
            result["status"] = "degraded"
            result["reason"] = str(e)
            result["risk_score_delta"] = 0 # Safety first
            
            # If it's a decoding error or truly missing data, check if we've seen frames recently
            if current_time - self.last_frame_time.get(student_id, 0) > 10:
                result["camera_status"] = "disconnected_or_stale"

        return result
