import redis
import json
import time
import logging
from typing import Optional

logger = logging.getLogger("DistributedRedis")

class DistributedRedis:
    def __init__(self, host='localhost', port=6379, db=0):
        self.client = redis.Redis(host=host, port=port, db=db, decode_responses=True)

    def set_session(self, session_id: str, data: dict, ttl: int = 3600):
        """Cache session data in Redis with TTL."""
        self.client.set(f"session:{session_id}", json.dumps(data), ex=ttl)

    def get_session(self, session_id: str) -> Optional[dict]:
        data = self.client.get(f"session:{session_id}")
        return json.loads(data) if data else None

    def acquire_lock(self, lock_name: str, timeout: int = 10) -> bool:
        """Distributed Lock using SETNX."""
        identifier = str(time.time())
        if self.client.set(f"lock:{lock_name}", identifier, nx=True, ex=timeout):
            return True
        return False

    def release_lock(self, lock_name: str):
        self.client.delete(f"lock:{lock_name}")

    def increment_rate_limit(self, key: str, window: int = 60) -> int:
        """Sliding window rate limit."""
        current_count = self.client.incr(f"rate:{key}")
        if current_count == 1:
            self.client.expire(f"rate:{key}", window)
        return current_count

    def publish_realtime(self, channel: str, message: dict):
        """Used for SocketIO horizontal scaling adapter."""
        self.client.publish(channel, json.dumps(message))
