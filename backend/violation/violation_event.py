from dataclasses import dataclass, field
from datetime import datetime


VIOLATION_TYPES = {
    "no_helmet",
    "no_vest",
    "no_ppe",       # missing both
}


@dataclass
class ViolationEvent:
    track_id: int
    violation_type: str
    confidence: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    snapshot_path: str = ""
    bbox: list[float] = field(default_factory=list)
