import logging
import time
from flask import Flask, request
from flask_socketio import SocketIO, emit, join_room
from session_engine import SessionEngine, SessionState
from risk_engine import RiskEngine
from security_validator import SecurityValidator
from vision_module import VisionModule
from monitoring import init_monitoring, is_safe_mode

logger = logging.getLogger("RealtimeServer")

app = Flask(__name__)
app.config['SECRET_KEY'] = 'proctoring_secret_enterprise_key'
# asynchronous server setup
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

session_engine = SessionEngine()
risk_engine = RiskEngine()
security_validator = SecurityValidator()
vision_module = VisionModule()

init_monitoring(app, session_engine)

@socketio.on('join_exam')
def on_join(data):
    """Layer G: Student assigned to room exam_id + student_id."""
    student_id = data.get('student_id')
    exam_id = data.get('exam_id')
    device_info = data.get('device_info', {}) # fingerprinting data
    token = data.get('token')

    if not security_validator.verify_session_token(student_id, token):
        emit('error', {'msg': 'Invalid session token'})
        return

    try:
        session_id = session_engine.create_session(student_id, exam_id, device_info)
        # Layer G: Unique student room
        room_id = f"{exam_id}_{student_id}"
        join_room(room_id)
        join_room(f"dashboard_{exam_id}")
        emit('session_started', {'session_id': session_id, 'room_id': room_id})
    except ValueError as e:
        if str(e) == "SESSION_ALREADY_ACTIVE":
            emit('error', {'msg': 'Duplicate session attempt blocked.'})
            risk_engine.process_event(student_id, "SYSTEM_EVENT_ATTACK")
        else:
            emit('error', {'msg': str(e)})

@socketio.on('video_frame')
def handle_video_frame(data):
    """Layer G: Live updates with < 300ms latency."""
    session_id = data.get('session_id')
    student_id = data.get('student_id')
    exam_id = data.get('exam_id')
    frame_b64 = data.get('frame')
    timestamp = data.get('timestamp')
    signature = data.get('signature')
    device_info = data.get('device_info', {})

    # 1. Security Validation (Layer D)
    if not security_validator.validate_frame_payload(session_id, frame_b64, timestamp, signature):
        risk_engine.process_event(session_id, "SYSTEM_EVENT_ATTACK")
        emit('security_warning', {'msg': 'Frame rejected. Logged as attack attempt.'})
        return

    # 2. Session Integrity Check (Layer C)
    if not session_engine.validate_integrity(session_id, device_info):
        risk_engine.process_event(session_id, "SYSTEM_EVENT_ATTACK")
        emit('error', {'msg': 'Session integrity failure. Device mismatch.'})
        return

    session_engine.update_activity(session_id)

    # 3. Safe Mode Throttling (Layer H)
    # If safe mode is active, we skip 60% of frames to save CPU
    if is_safe_mode() and time.time() % 1.0 > 0.4:
        return

    # 4. Vision Processing (Layer A & F)
    vision_result = vision_module.process_frame(frame_b64, student_id)
    
    # 5. Event-Driven Risk Assessment (Layer E)
    if vision_result["camera_status"] != "active":
        # Layer B: Increase risk gradually (+2 every 5s handled via engine tracking)
        res = session_engine.update_camera_status(session_id, vision_result["camera_status"])
        risk_engine.process_event(session_id, "SYSTEM_EVENT_CAMERA_FAILURE")
        if res == "SESSION_TERMINATED_CAMERA_FAILURE":
            emit('terminate', {'reason': 'Unresolved camera failure'})
            return

    if vision_result["person_status"] == 1:
        risk_engine.process_event(session_id, "FACE_EVENT_NOT_DETECTED")
    elif vision_result["person_status"] == 2:
        risk_engine.process_event(session_id, "FACE_EVENT_MULTIPLE")
        
    if vision_result.get("face_mismatch"):
        risk_engine.process_event(session_id, "FACE_EVENT_MISMATCH")
        # Handle layer-based termination (Layer F)
        if vision_result["mismatch_details"].get("mismatch_count", 0) >= 3:
            session_engine.change_state(session_id, SessionState.TERMINATED)
            emit('terminate', {'reason': 'Face verification failed 3 times.'})
            return

    # 6. Real-time Dashboard Update (Layer G)
    risk_status = risk_engine.get_risk_status(session_id)
    emit('dashboard_update', {
        'student_id': student_id,
        'risk': risk_status,
        'camera': vision_result["camera_status"],
        'state': "ACTIVE"
    }, room=f"dashboard_{exam_id}")

@socketio.on('disconnect')
def handle_disconnect():
    # Log network event
    # risk_engine.process_event(sid_to_session[request.sid], "NETWORK_EVENT_DISCONNECT")
    pass

if __name__ == '__main__':
    socketio.run(app, debug=False, port=5000)
