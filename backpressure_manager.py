import logging
from typing import Dict

logger = logging.getLogger("BackpressureManager")

class BackpressureManager:
    def __init__(self, queue_threshold: int = 1000):
        self.queue_threshold = queue_threshold
        self.adaptive_rates: Dict[str, float] = {} # session_id -> frames_per_second

    def check_load(self, current_queue_size: int) -> str:
        """Returns the load level: NORMAL, HIGH, CRITICAL."""
        if current_queue_size > self.queue_threshold * 1.5:
            return "CRITICAL"
        elif current_queue_size > self.queue_threshold:
            return "HIGH"
        return "NORMAL"

    def get_adaptive_fps(self, session_id: str, load_level: str) -> float:
        """Dynamically reduce frame rate per user under load."""
        if load_level == "CRITICAL":
            return 1.0 # 1 FPS
        elif load_level == "HIGH":
            return 2.0 # 2 FPS
        return 5.0 # Default 5 FPS

    def should_drop_frame(self, confidence: float, load_level: str) -> bool:
        """Vision Service: Drop low-confidence frames under extreme load."""
        if load_level == "CRITICAL" and confidence < 0.8:
            logger.warning("Backpressure: Dropping low-confidence frame under CRITICAL load.")
            return True
        if load_level == "HIGH" and confidence < 0.5:
            logger.warning("Backpressure: Dropping low-confidence frame under HIGH load.")
            return True
        return False

    def should_batch_risk(self, load_level: str) -> bool:
        """Risk Service: Switch to batch processing under load."""
        return load_level in ["HIGH", "CRITICAL"]
