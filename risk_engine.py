import time
import logging
from typing import Dict, List

logger = logging.getLogger("RiskEngine")

class RiskEngine:
    def __init__(self):
        # Layer E: Event-Driven Risk Engine
        # Config: weight, cooldown (seconds), decay_amount, decay_interval (seconds)
        self.event_config = {
            "FACE_EVENT_NOT_DETECTED": {"weight": 10, "cooldown": 5, "decay": 1, "interval": 10},
            "FACE_EVENT_MULTIPLE": {"weight": 20, "cooldown": 5, "decay": 2, "interval": 10},
            "FACE_EVENT_MISMATCH": {"weight": 40, "cooldown": 30, "decay": 5, "interval": 60},
            "BEHAVIOR_EVENT_TAB_SWITCH": {"weight": 5, "cooldown": 10, "decay": 1, "interval": 15},
            "BEHAVIOR_EVENT_MOBILE": {"weight": 30, "cooldown": 10, "decay": 5, "interval": 30},
            "SYSTEM_EVENT_CAMERA_FAILURE": {"weight": 2, "cooldown": 5, "decay": 1, "interval": 10},
            "SYSTEM_EVENT_ATTACK": {"weight": 50, "cooldown": 0, "decay": 10, "interval": 300},
            "NETWORK_EVENT_DISCONNECT": {"weight": 5, "cooldown": 60, "decay": 1, "interval": 120}
        }
        
        self.profiles: Dict[str, dict] = {} # session_id -> data

    def _init_profile(self, session_id: str):
        if session_id not in self.profiles:
            self.profiles[session_id] = {
                "score": 0.0,
                "event_timers": {}, # event_type -> last_timestamp
                "decay_timers": {}, # event_type -> last_decay_time
                "history": []
            }

    def _apply_event_decay(self, session_id: str):
        """Apply individual decay curves per event type."""
        profile = self.profiles[session_id]
        current_time = time.time()
        
        # We track how many of each event have occurred to apply decay correctly
        # Simplified: Check each active event type in the history and apply decay if time passed
        active_event_types = set([h['type'] for h in profile['history']])
        
        for etype in active_event_types:
            config = self.event_config.get(etype)
            if not config or config['decay'] <= 0: continue
            
            last_decay = profile["decay_timers"].get(etype, current_time)
            elapsed = current_time - last_decay
            
            if elapsed >= config['interval']:
                intervals_passed = int(elapsed / config['interval'])
                decay_total = intervals_passed * config['decay']
                profile["score"] = max(0.0, profile["score"] - decay_total)
                profile["decay_timers"][etype] = current_time

    def process_event(self, session_id: str, event_type: str) -> dict:
        """Process event with cooldown and weight."""
        self._init_profile(session_id)
        self._apply_event_decay(session_id)
        
        profile = self.profiles[session_id]
        current_time = time.time()
        config = self.event_config.get(event_type, {"weight": 0, "cooldown": 0})
        
        # Check Cooldown Window
        last_event_time = profile["event_timers"].get(event_type, 0)
        if current_time - last_event_time < config["cooldown"]:
            logger.info(f"Risk event {event_type} for {session_id} ignored (cooldown)")
            return self.get_risk_status(session_id)

        # Apply Weight
        profile["score"] = min(100.0, profile["score"] + config["weight"])
        profile["event_timers"][event_type] = current_time
        if event_type not in profile["decay_timers"]:
            profile["decay_timers"][event_type] = current_time
            
        profile["history"].append({"type": event_type, "timestamp": current_time})
        
        logger.warning(f"Risk Event: {event_type} (+{config['weight']}) -> New Score: {profile['score']:.1f}")
        return self.get_risk_status(session_id)

    def get_risk_status(self, session_id: str) -> dict:
        self._init_profile(session_id)
        self._apply_event_decay(session_id)
        score = self.profiles[session_id]["score"]
        
        if score <= 20: level = "SAFE"
        elif score <= 50: level = "SUSPICIOUS"
        elif score <= 80: level = "HIGH RISK"
        else: level = "CHEATING"
            
        return {
            "session_id": session_id,
            "risk_score": round(score, 1),
            "risk_level": level
        }
