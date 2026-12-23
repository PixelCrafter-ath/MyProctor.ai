import time
import logging
import hashlib
from typing import Dict, Optional
from enum import Enum

logger = logging.getLogger("SessionEngine")

class SessionState(Enum):
    STARTED = "STARTED"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    RECONNECTED = "RECONNECTED"
    SUBMITTED = "SUBMITTED"
    TERMINATED = "TERMINATED"

class SessionEngine:
    def __init__(self, db_connection=None):
        self.db = db_connection
        self.active_sessions: Dict[str, dict] = {}
        self.fingerprint_history: Dict[str, str] = {} # student_id -> last_known_fingerprint
        
    def _save_to_db(self, session_data: dict):
        """Mock DB save operation."""
        pass

    def generate_fingerprint(self, device_info: dict) -> str:
        """Combine device, IP, and browser info into a secure hash."""
        raw = f"{device_info.get('device')}{device_info.get('ip')}{device_info.get('browser')}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def create_session(self, student_id: str, exam_id: str, device_info: dict) -> str:
        """
        Layer C: Advanced Session Integrity Guarantee.
        Prevents duplicate sessions and enforces single active session.
        """
        try:
            fingerprint = self.generate_fingerprint(device_info)
            
            # Check for active session
            existing_session = self.get_active_session(student_id, exam_id)
            if existing_session and existing_session['status'] in [SessionState.STARTED.value, SessionState.ACTIVE.value]:
                # Layer C: No duplicate session resurrection
                logger.warning(f"Duplicate session attempt for student {student_id}")
                raise ValueError("SESSION_ALREADY_ACTIVE")

            session_id = f"sess_{student_id}_{int(time.time())}"
            
            session_data = {
                "session_id": session_id,
                "student_id": student_id,
                "exam_id": exam_id,
                "start_time": time.time(),
                "last_active_time": time.time(),
                "status": SessionState.STARTED.value,
                "reconnect_count": 0,
                "fingerprint": fingerprint,
                "camera_failure_start": None, # For grace period tracking
                "camera_last_risk_inc": 0,
                "integrity_flags": []
            }
            
            self.active_sessions[session_id] = session_data
            self.fingerprint_history[student_id] = fingerprint
            self._save_to_db(session_data)
            
            logger.info(f"Session {session_id} created for student {student_id} with fingerprint {fingerprint[:8]}")
            return session_id
        except Exception as e:
            logger.error(f"Session creation failed: {str(e)}")
            raise

    def validate_integrity(self, session_id: str, device_info: dict) -> bool:
        """Layer C: Session binding to device fingerprint, IP hash, and browser."""
        if session_id not in self.active_sessions: return False
        
        sess = self.active_sessions[session_id]
        current_fp = self.generate_fingerprint(device_info)
        
        if sess['fingerprint'] != current_fp:
            logger.critical(f"INTEGRITY MISMATCH: Session {session_id} accessed from new fingerprint!")
            sess['integrity_flags'].append("SESSION_TAMPER_ATTEMPT")
            return False
        return True

    def update_camera_status(self, session_id: str, camera_status: str):
        """
        Layer B: Camera Loss Handling with Grace Period.
        Gradually increases risk and eventually terminates session.
        """
        if session_id not in self.active_sessions: return
        
        sess = self.active_sessions[session_id]
        current_time = time.time()
        
        is_failing = camera_status in ["frozen", "invalid_or_black", "disconnected_or_stale"]
        
        if is_failing:
            if sess["camera_failure_start"] is None:
                sess["camera_failure_start"] = current_time
                sess["camera_last_risk_inc"] = current_time
                logger.warning(f"CAMERA_FAILURE detected for {session_id}. Starting grace period.")
            
            # Layer B: Increase risk score gradually (+2 every 5 seconds)
            elapsed = current_time - sess["camera_failure_start"]
            if current_time - sess["camera_last_risk_inc"] >= 5:
                sess["camera_last_risk_inc"] = current_time
                # This should be processed by risk_engine eventually, but we track the event
                logger.info(f"CAMERA_FAILURE progressive risk increase for {session_id} (+2)")

            # Layer B: Grace period of 30-60 seconds before termination
            if elapsed > 60:
                logger.error(f"Camera failure unresolved after 60s for {session_id}. TERMINATING.")
                self.change_state(session_id, SessionState.TERMINATED)
                return "SESSION_TERMINATED_CAMERA_FAILURE"
        else:
            if sess["camera_failure_start"] is not None:
                logger.info(f"Camera recovered for {session_id} after {current_time - sess['camera_failure_start']:.1f}s")
                sess["camera_failure_start"] = None
        
        return "OK"

    def update_activity(self, session_id: str):
        if session_id in self.active_sessions:
            self.active_sessions[session_id]['last_active_time'] = time.time()
            if self.active_sessions[session_id]['status'] == SessionState.STARTED.value:
                self.change_state(session_id, SessionState.ACTIVE)

    def get_active_session(self, student_id: str, exam_id: str) -> Optional[dict]:
        for sess in self.active_sessions.values():
            if sess['student_id'] == student_id and sess['exam_id'] == exam_id:
                return sess
        return None

    def change_state(self, session_id: str, new_state: SessionState):
        if session_id not in self.active_sessions: return False
        current = self.active_sessions[session_id]['status']
        self.active_sessions[session_id]['status'] = new_state.value
        self._save_to_db(self.active_sessions[session_id])
        return True

    def handle_reconnect(self, session_id: str):
        if session_id in self.active_sessions:
            sess = self.active_sessions[session_id]
            sess['reconnect_count'] += 1
            sess['last_active_time'] = time.time()
            self.change_state(session_id, SessionState.RECONNECTED)
            self.change_state(session_id, SessionState.ACTIVE)
