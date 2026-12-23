import os
import logging
from flask import Flask, request
from flask_socketio import SocketIO, emit, join_room
from event_bus import EventBus
from distributed_redis import DistributedRedis
from security_validator import SecurityValidator

# Setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RealtimeGateway")

app = Flask(__name__)

# HORIZONTAL SCALING: Use Redis message queue to sync SocketIO across multiple instances
# In production, use: socketio = SocketIO(app, message_queue='redis://localhost:6379')
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet', 
                    message_queue=os.getenv('REDIS_URL', 'redis://localhost:6379'))

# Distributed Utils
bus = EventBus(host=os.getenv('RABBITMQ_HOST', 'localhost'))
redis_store = DistributedRedis(host=os.getenv('REDIS_HOST', 'localhost'))
validator = SecurityValidator()

@socketio.on('connect')
def on_connect():
    logger.info(f"Connected: {request.sid}")

@socketio.on('join_exam')
def on_join(data):
    session_id = data.get('session_id')
    exam_id = data.get('exam_id')
    student_id = data.get('student_id')
    
    # 1. Distributed Session Lock
    if not redis_store.acquire_lock(f"join:{student_id}", timeout=5):
        emit('error', {'msg': 'Concurrent join attempt blocked.'})
        return
        
    join_room(f"exam:{exam_id}")
    join_room(f"student:{student_id}")
    logger.info(f"Student {student_id} joined distributed room for exam {exam_id}")
    
    redis_store.release_lock(f"join:{student_id}")

@socketio.on('video_frame')
def on_frame(data):
    """
    ENTERPRISE FLOW: Gateway receives frame -> Immediately pushes to MQ.
    Zero synchronous processing in the Gateway to ensure max throughput.
    """
    session_id = data.get('session_id')
    student_id = data.get('student_id')
    
    # 1. Edge Validation (HMAC + Timestamp)
    if not validator.validate_frame_payload(session_id, data['frame'], data['timestamp'], data['signature']):
        return # Dropped at edge

    # 2. Rate Limiting at Edge (Redis-backed)
    count = redis_store.increment_rate_limit(f"fps:{student_id}", window=1)
    if count > 10:
        return # Blocked at edge

    # 3. Offload to Event Bus for processing by Vision/Risk services
    bus.publish("FRAME_RECEIVED", {
        "session_id": session_id,
        "student_id": student_id,
        "frame": data['frame'],
        "timestamp": data['timestamp']
    })
    
    # Optional: Acknowledge receipt to student
    # emit('frame_ack', {'t': data['timestamp']})

# Background Consumer for UI Updates
# This would typically run in a separate process/thread
def start_update_listener():
    def on_event(etype, payload):
        if etype == "RISK_UPDATED":
            # Broadcast to Professor Dashboard
            socketio.emit('dashboard_update', payload, room=f"exam:{payload['exam_id']}")
    
    bus.consume(on_event)

if __name__ == '__main__':
    socketio.run(app, debug=False, port=5000)
