from pydantic import BaseModel
from typing import Optional


class SessionStartRequest(BaseModel):
    source: str           # path, RTSP URL, or "0" for webcam
    report_interval_minutes: Optional[int] = None
    confidence_threshold: Optional[float] = None
    confirmation_frames: Optional[int] = None
    cooldown_seconds: Optional[int] = None
    debug_window: Optional[bool] = None


class SessionStartResponse(BaseModel):
    session_id: str
    status: str
    source: str


class SessionStatusResponse(BaseModel):
    session_id: str
    running: bool
    source: str
    started_at: str
    pending_violations: int
    last_frame_idx: Optional[int] = None
    total_frames: Optional[int] = None
    last_frame_at: Optional[str] = None
    last_error: Optional[str] = None


class ReportSummary(BaseModel):
    filename: str
    path: str
    size_bytes: int
