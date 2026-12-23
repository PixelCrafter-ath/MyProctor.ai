import time
import logging
from typing import Callable, Any, Optional

logger = logging.getLogger("CircuitBreaker")

class CircuitBreaker:
    def __init__(self, name: str, failure_threshold: int = 5, cooldown: int = 30):
        self.name = name
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = "CLOSED" # CLOSED, OPEN, HALF_OPEN

    def call(self, func: Callable, fallback: Callable, *args, **kwargs) -> Any:
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.cooldown:
                logger.info(f"Circuit {self.name} entering HALF_OPEN state.")
                self.state = "HALF_OPEN"
            else:
                logger.warning(f"Circuit {self.name} is OPEN. Executing fallback.")
                return fallback(*args, **kwargs)

        try:
            result = func(*args, **kwargs)
            # Success: reset state
            if self.state == "HALF_OPEN":
                logger.info(f"Circuit {self.name} reset to CLOSED.")
            self.state = "CLOSED"
            self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            logger.error(f"Circuit {self.name} failure {self.failure_count}/{self.failure_threshold}: {str(e)}")
            
            if self.failure_count >= self.failure_threshold:
                logger.critical(f"Circuit {self.name} tripped to OPEN state!")
                self.state = "OPEN"
                
            return fallback(*args, **kwargs)

def default_fallback(*args, **kwargs):
    return {
        "status": "degraded",
        "error_code": "CIRCUIT_OPEN",
        "message": "Service temporarily unavailable. Circuit breaker active.",
        "retryable": True
    }
