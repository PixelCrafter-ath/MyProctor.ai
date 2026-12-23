import time
import hmac
import hashlib
import logging
from typing import Dict, List

logger = logging.getLogger("SecurityValidator")

class SecurityValidator:
    def __init__(self, secret_key="super_secret_enterprise_key"):
        self.secret_key = secret_key.encode('utf-8')
        self.processed_signatures: Dict[str, float] = {}  # signature -> timestamp
        self.frame_hashes: Dict[str, List[str]] = {} # session_id -> list of hashes
        self.last_timestamps: Dict[str, float] = {} # session_id -> float
        self.frame_counts: Dict[str, list] = {} # session_id -> list of timestamps for rate limiting

    def verify_session_token(self, student_id: str, token: str) -> bool:
        if not token or len(token) < 10:
            logger.warning(f"Invalid session token for {student_id}")
            return False
        return True

    def validate_frame_payload(self, session_id: str, frame_b64: str, timestamp: float, signature: str) -> bool:
        """
        Layer D: Server-Side Behavior Validation.
        Enforces anti-cheat backend core rules.
        """
        current_time = time.time()
        
        # 1. Reject frames older than 3 seconds
        if (current_time - timestamp) > 3.0:
            logger.error(f"SYSTEM_ATTACK_EVENT: Stale frame rejected for {session_id} (age: {current_time - timestamp:.2f}s)")
            return False
            
        # 2. Reject out-of-order timestamps
        last_ts = self.last_timestamps.get(session_id, 0)
        if timestamp <= last_ts:
            logger.error(f"SYSTEM_ATTACK_EVENT: Out-of-order timestamp for {session_id} ({timestamp} <= {last_ts})")
            return False

        # 3. Reject duplicate frame hashes (Layer D: Prevent freeze-frame injection)
        frame_hash = hashlib.md5(frame_b64.encode()).hexdigest()
        if session_id not in self.frame_hashes: self.frame_hashes[session_id] = []
        if frame_hash in self.frame_hashes[session_id]:
            logger.error(f"SYSTEM_ATTACK_EVENT: Duplicate frame hash detected for {session_id}. Blocking potential replay.")
            return False
            
        # 4. HMAC + Session Token validation (token should be validated separately or passed in)
        payload_data = f"{session_id}{timestamp}{len(frame_b64)}".encode('utf-8')
        expected_sig = hmac.new(self.secret_key, payload_data, hashlib.sha256).hexdigest()
        # In production: if not hmac.compare_digest(expected_sig, signature): return False

        # 5. Block rapid spam (>10 frames/sec attempt)
        if session_id not in self.frame_counts: self.frame_counts[session_id] = []
        # Filter timestamps within the last second
        self.frame_counts[session_id] = [ts for ts in self.frame_counts[session_id] if current_time - ts < 1.0]
        if len(self.frame_counts[session_id]) >= 10:
            logger.error(f"SYSTEM_ATTACK_EVENT: Rate limit exceeded for {session_id} (>10 fps attempt)")
            return False

        # Update state
        self.last_timestamps[session_id] = timestamp
        self.frame_counts[session_id].append(current_time)
        self.processed_signatures[signature] = current_time
        
        # Limit history size per session to prevent memory leaks
        if len(self.frame_hashes[session_id]) > 50: self.frame_hashes[session_id].pop(0)
        self.frame_hashes[session_id].append(frame_hash)
        
        self._cleanup_old_data(current_time)
        return True

    def _cleanup_old_data(self, current_time: float):
        """Cleanup signatures older than 60s."""
        to_del = [sig for sig, ts in self.processed_signatures.items() if current_time - ts > 60]
        for sig in to_del: del self.processed_signatures[sig]
