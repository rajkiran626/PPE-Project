"""
Snapshot manager — fully rewritten for cascade architecture.

Verification is now implicit: the PPE states passed in ARE the result
of cascade crop inference (Stage 2), which already acts as double-check.
No separate Detector() instantiation needed.

Draws:
- All person bboxes with H:OK/MISSING V:OK/MISSING status
- Helmet and vest bboxes (from crop inference, in full-frame coords)
- Violation banner on offending person
- UTC timestamp watermark
"""
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime
from backend.violation.violation_event import ViolationEvent
from backend.detection.tracker import TrackedPerson
from backend.detection.ppe_associator import PersonPPEState
from backend.config import settings

_C_PERSON_OK   = (0, 200, 0)
_C_PERSON_VIOL = (0, 0, 255)
_C_HELMET      = (0, 215, 255)
_C_VEST        = (255, 180, 0)
_C_BANNER      = (0, 0, 220)


def _label(img, text, org, font, scale, fg, thickness=1):
    (tw, th), bl = cv2.getTextSize(text, font, scale, thickness)
    x, y = org
    cv2.rectangle(img, (x, y - th - bl - 2), (x + tw + 4, y + 2), (20, 20, 20), -1)
    cv2.putText(img, text, (x + 1, y - bl), font, scale, fg, thickness, cv2.LINE_AA)


class SnapshotManager:
    def __init__(self, snapshot_dir: Path):
        self.dir = snapshot_dir
        self.dir.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        frame: np.ndarray,
        violation: ViolationEvent,
        persons: list[TrackedPerson],
        ppe_states: list[PersonPPEState],
    ) -> Path:
        annotated = frame.copy()
        font = cv2.FONT_HERSHEY_SIMPLEX
        state_map = {s.track_id: s for s in ppe_states}
        target = next((p for p in persons if p.track_id == violation.track_id), None)
        state = state_map.get(violation.track_id)

        if target:
            x1, y1, x2, y2 = map(int, target.bbox)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), _C_PERSON_VIOL, 3)

            # Show crop-based PPE zones used for confirmation
            ph = max(1, y2 - y1)
            h_zone_y = int(y1 + ph * settings.HELMET_ZONE_BOTTOM)
            v_zone_top_y = int(y1 + ph * settings.VEST_ZONE_TOP)
            v_zone_bottom_y = int(y1 + ph * settings.VEST_ZONE_BOTTOM)
            cv2.line(annotated, (x1, h_zone_y), (x2, h_zone_y), (180, 180, 180), 1)
            cv2.line(annotated, (x1, v_zone_top_y), (x2, v_zone_top_y), (180, 180, 180), 1)
            cv2.line(annotated, (x1, v_zone_bottom_y), (x2, v_zone_bottom_y), (180, 180, 180), 1)
            _label(
                annotated,
                f"crop zones H<= {settings.HELMET_ZONE_BOTTOM:.2f} V= {settings.VEST_ZONE_TOP:.2f}-{settings.VEST_ZONE_BOTTOM:.2f}",
                (x1, min(y2 + 18, annotated.shape[0] - 4)),
                font,
                0.4,
                (200, 200, 200),
            )

            if state:
                if state.has_helmet and state.helmet_bbox:
                    hx1, hy1, hx2, hy2 = map(int, state.helmet_bbox)
                    cv2.rectangle(annotated, (hx1, hy1), (hx2, hy2), _C_HELMET, 2)
                    _label(annotated, f"Helmet {state.helmet_conf:.2f}", (hx1, hy1), font, 0.4, _C_HELMET)

                if state.has_vest and state.vest_bbox:
                    vx1, vy1, vx2, vy2 = map(int, state.vest_bbox)
                    cv2.rectangle(annotated, (vx1, vy1), (vx2, vy2), _C_VEST, 2)
                    _label(annotated, f"Vest {state.vest_conf:.2f}", (vx1, vy1), font, 0.4, _C_VEST)

            if violation.violation_type == "no_ppe":
                v_label = "NO-HELMET, NO-VEST"
            elif violation.violation_type == "no_helmet":
                v_label = "NO-HELMET"
            elif violation.violation_type == "no_vest":
                v_label = "NO-VEST"
            else:
                v_label = violation.violation_type.replace("_", " ").upper()

            label = f"Person (Violation: {v_label})"
            _label(annotated, label, (x1, max(y1 - 18, 0)), font, 0.55, _C_BANNER, 2)

        # Timestamp
        ts_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        cv2.putText(annotated, ts_str, (8, annotated.shape[0] - 8),
                    font, 0.42, (180, 180, 180), 1, cv2.LINE_AA)

        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        fname = f"{violation.track_id}_{violation.violation_type}_{ts}.jpg"
        path = self.dir / fname
        cv2.imwrite(str(path), annotated, [cv2.IMWRITE_JPEG_QUALITY, settings.SNAPSHOT_QUALITY])
        return path
