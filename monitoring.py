import psutil
import time
import logging
from flask import Blueprint, jsonify
from session_engine import SessionEngine

logger = logging.getLogger("Monitoring")
monitoring_bp = Blueprint('monitoring', __name__)

_session_engine_ref = None 
_safe_mode_active = False

def init_monitoring(app, session_engine: SessionEngine):
    global _session_engine_ref
    _session_engine_ref = session_engine
    app.register_blueprint(monitoring_bp, url_prefix='/system')
    logger.info("Monitoring & Auto-Recovery initialized.")

@monitoring_bp.route('/status', methods=['GET'])
def system_status():
    return jsonify({
        "status": "online",
        "safe_mode": _safe_mode_active,
        "timestamp": time.time(),
        "version": "2.1.0-resilience-ready"
    })

def check_system_health():
    """
    Layer H: System Health Auto-Recovery Loop.
    Detects degradation and switches to SAFE MODE.
    """
    global _safe_mode_active
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory().percent
    
    # 1. Memory leak monitoring / CPU spike detection
    if cpu > 90 or mem > 90:
        if not _safe_mode_active:
            _safe_mode_active = True
            logger.critical("SYSTEM DEGRADATION DETECTED! Switching to SAFE MODE.")
            # Actions for SAFE MODE:
            # - Reduce CV processing to 2 FPS (handled in realtime_server or engine)
            # - Disable non-critical AI (e.g. detailed gaze analysis)
    elif cpu < 70 and mem < 80:
        if _safe_mode_active:
            _safe_mode_active = False
            logger.info("System healthy. Disabling SAFE MODE.")

    return {
        "cpu": cpu,
        "mem": mem,
        "safe_mode": _safe_mode_active
    }

@monitoring_bp.route('/metrics', methods=['GET'])
def system_metrics():
    health = check_system_health()
    active_sessions_count = len(_session_engine_ref.active_sessions) if _session_engine_ref else 0
    
    return jsonify({
        "hardware": {
            "cpu_usage_percent": health["cpu"],
            "memory_usage_percent": health["mem"],
        },
        "application": {
            "safe_mode": health["safe_mode"],
            "active_exam_sessions": active_sessions_count,
            "status": "HEALTHY" if not health["safe_mode"] else "DEGRADED_SAFE_MODE"
        }
    })

def is_safe_mode():
    return _safe_mode_active
