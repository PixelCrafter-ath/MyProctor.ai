from typing import TypedDict, Literal, Optional, Any
import time
import uuid

class BaseResponse(TypedDict):
    status: Literal["success", "degraded"]

class SuccessResponse(BaseResponse):
    data: Any

class FailureResponse(BaseResponse):
    error_code: str
    message: str
    retryable: bool

class FrameEvent(TypedDict):
    event_id: str
    session_id: str
    student_id: str
    exam_id: str
    timestamp: int
    frame_hash: str
    frame_data: str # base64
    source: Literal["realtime-gateway"]

class VisionAnalyzedEvent(TypedDict):
    event_id: str
    session_id: str
    face_detected: bool
    multiple_faces: bool
    spoof_detected: bool
    embedding_match_score: float
    gaze_direction: str
    confidence: float

class RiskUpdatedEvent(TypedDict):
    session_id: str
    event_type: str
    risk_delta: int
    risk_score: int
    risk_level: Literal["SAFE", "SUSPICIOUS", "HIGH_RISK", "CHEATING"]
    trigger_source: str
    timestamp: int

def create_event_id() -> str:
    return str(uuid.uuid4())

def get_current_timestamp() -> int:
    return int(time.time() * 1000)
