"""Dev-only OpenCV debug window. Updated for cascade — no gear boxes on tracked objects."""
import cv2
import numpy as np
from backend.detection.tracker import TrackedObject
from backend.violation.violation_event import ViolationEvent

_C_OK   = (0, 220, 0)
_C_VIOL = (0, 0, 255)
_C_MUTE = (120, 120, 120)


class DebugWindow:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def show(
        self,
        frame: np.ndarray,
        tracked: list[TrackedObject],
        frame_idx: int,
        violations: list[ViolationEvent] | None = None,
    ) -> None:
        if not self.enabled:
            return
        display = frame.copy()
        viol_ids = {v.track_id for v in (violations or [])}

        for t in tracked:
            x1, y1, x2, y2 = map(int, t.bbox)
            color = _C_VIOL if t.track_id in viol_ids else _C_OK
            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)
            cv2.putText(display, f"ID:{t.track_id} {t.confidence:.2f}",
                        (x1, max(y1 - 6, 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        cv2.putText(display, f"Frame:{frame_idx} | Persons:{len(tracked)} | Violations:{len(viol_ids)}",
                    (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.imshow("PPE Monitor [DEV]", display)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            raise KeyboardInterrupt

    def close(self):
        if self.enabled:
            cv2.destroyAllWindows()
