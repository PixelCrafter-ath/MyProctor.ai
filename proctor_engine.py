import time
import json
import logging
from vision_module import VisionModule

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('ProctorEngine')

class ProctorEngine:
    def __init__(self):
        self.vision = VisionModule()
        self.active_sessions = {}
        logger.info("Proctor Engine Initialized.")

    def start_session(self, student_id):
        self.active_sessions[student_id] = {
            "start_time": time.time(),
            "risk_score": 0,
            "violations": [],
            "last_frame_time": time.time()
        }
        logger.info(f"Started session for student {student_id}")

    def log_violation(self, student_id, event_type, severity):
        """Standardized violation event logger."""
        if student_id not in self.active_sessions:
            return

        session = self.active_sessions[student_id]
        
        # Calculate risk based on severity
        risk_increment = {"LOW": 5, "MEDIUM": 15, "HIGH": 30, "CRITICAL": 50}.get(severity, 0)
        session["risk_score"] = min(100, session["risk_score"] + risk_increment)

        event = {
            "timestamp": time.time(),
            "event_type": event_type,
            "severity": severity,
            "current_risk": session["risk_score"]
        }
        session["violations"].append(event)
        logger.warning(f"Violation: {student_id} -> {event_type} ({severity})")

    def process_camera_frame(self, student_id, base64_image):
        """Process real-time camera stream safely."""
        if student_id not in self.active_sessions:
            self.start_session(student_id)
            
        session = self.active_sessions[student_id]
        
        # Frame rate throttling (max 5 FPS processing for performance)
        current_time = time.time()
        if current_time - session["last_frame_time"] < 0.2:
            return {"status": "skipped_throttle"}
            
        session["last_frame_time"] = current_time

        # Process through hardened vision pipeline
        result = self.vision.process_frame(base64_image)

        if not result.get("success"):
            return {"status": "error_safe_fallback"}

        # Analyze behaviors and log violations
        if result["person_status"] == 1:
            self.log_violation(student_id, "NO_FACE_DETECTED", "HIGH")
        elif result["person_status"] == 2:
            self.log_violation(student_id, "MULTIPLE_FACES_DETECTED", "CRITICAL")
            
        if result["mob_status"] == 1:
            self.log_violation(student_id, "MOBILE_PHONE_DETECTED", "CRITICAL")
            
        # Return structured data for frontend UI update
        return {
            "status": "success",
            "risk_score": session["risk_score"],
            "image_data": result.get("jpg_as_text", ""),
            "warnings": [v for v in session["violations"] if v["timestamp"] > current_time - 5] # last 5 seconds
        }

    def process_frontend_event(self, student_id, event_data):
        """Process JS events like tab switch, right click."""
        event_type = event_data.get("type")
        
        if event_type == "TAB_SWITCH":
            self.log_violation(student_id, "BROWSER_TAB_SWITCH", "HIGH")
        elif event_type == "FULLSCREEN_EXIT":
            self.log_violation(student_id, "FULLSCREEN_EXIT", "MEDIUM")
        elif event_type == "COPY_PASTE":
            self.log_violation(student_id, "COPY_PASTE_ATTEMPT", "HIGH")
        
        return {"status": "logged"}
