"""
Single-pass PPE associator.
Matches PPE detections to tracked persons using inclusion ratio and zone rules.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, TypedDict

import numpy as np

from backend.config import settings
from backend.detection.tracker import TrackedPerson


PPEItem = TypedDict("PPEItem", {"class": str, "box": list[float], "conf": float})


class InferenceResult(TypedDict):
    people: list[list[float]]
    ppe: list[PPEItem]


class DetectorLike(Protocol):
    def infer(self, frame: np.ndarray) -> InferenceResult: ...


@dataclass
class PersonPPEState:
    track_id: int
    bbox: list[float]
    confidence: float
    has_helmet: bool = False
    has_vest: bool = False
    helmet_conf: float = 0.0
    vest_conf: float = 0.0
    helmet_bbox: list[float] = field(default_factory=list)
    vest_bbox: list[float] = field(default_factory=list)


class PPEAssociator:
    def __init__(self, min_inclusion: float = 0.80) -> None:
        self.min_inclusion = min_inclusion

    def _normalize_box(self, bbox: list[float]) -> list[float]:
        x1, y1, x2, y2 = (float(v) for v in bbox)
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        return [x1, y1, x2, y2]

    def _inclusion_ratio(self, ppe_box: list[float], person_box: list[float]) -> float:
        px1, py1, px2, py2 = self._normalize_box(ppe_box)
        x1, y1, x2, y2 = self._normalize_box(person_box)

        ix1 = max(px1, x1)
        iy1 = max(py1, y1)
        ix2 = min(px2, x2)
        iy2 = min(py2, y2)

        iw = max(0.0, ix2 - ix1)
        ih = max(0.0, iy2 - iy1)
        inter = iw * ih

        ppe_area = max(0.0, (px2 - px1)) * max(0.0, (py2 - py1))
        if ppe_area == 0.0:
            return 0.0

        return inter / ppe_area

    def _in_zone(self, gear_bbox: list[float], person_bbox: list[float], zone_top: float, zone_bottom: float) -> bool:
        py1, py2 = person_bbox[1], person_bbox[3]
        ph = py2 - py1
        if ph <= 0:
            return False
        zone_y1 = py1 + ph * zone_top
        zone_y2 = py1 + ph * zone_bottom
        gear_cy = (gear_bbox[1] + gear_bbox[3]) / 2
        return zone_y1 <= gear_cy <= zone_y2

    def associate(
        self,
        persons: list[TrackedPerson],
        frame: np.ndarray,
        detector: DetectorLike,
    ) -> list[PersonPPEState]:
        """Attach PPE to tracked persons using inclusion ratio + zone rules."""
        states = [
            PersonPPEState(
                track_id=p.track_id,
                bbox=self._normalize_box(p.bbox),
                confidence=p.confidence,
            )
            for p in persons
        ]
        state_by_id = {s.track_id: s for s in states}

        detections = detector.infer(frame)
        ppe_items = detections.get("ppe", [])

        for item in sorted(ppe_items, key=lambda x: float(x.get("conf", 0.0)), reverse=True):
            cls = item.get("class")
            bbox = item.get("box", [])
            conf = float(item.get("conf", 0.0))
            if len(bbox) != 4:
                continue

            ppe_box = self._normalize_box(bbox)
            best_id = None
            best_ratio = 0.0

            for p in persons:
                ratio = self._inclusion_ratio(ppe_box, p.bbox)
                if ratio > self.min_inclusion and ratio > best_ratio:
                    best_ratio = ratio
                    best_id = p.track_id

            if best_id is None:
                continue

            state = state_by_id[best_id]
            if cls == "helmet":
                if not self._in_zone(ppe_box, state.bbox, 0.0, settings.HELMET_ZONE_BOTTOM):
                    continue
                if conf > state.helmet_conf:
                    state.has_helmet = True
                    state.helmet_conf = conf
                    state.helmet_bbox = ppe_box
            elif cls == "vest":
                if not self._in_zone(ppe_box, state.bbox, settings.VEST_ZONE_TOP, settings.VEST_ZONE_BOTTOM):
                    continue
                if conf > state.vest_conf:
                    state.has_vest = True
                    state.vest_conf = conf
                    state.vest_bbox = ppe_box

        return states

    def to_debug_map(self, states: list[PersonPPEState]) -> dict[int, dict[str, bool]]:
        """Return {track_id: {has_helmet: bool, has_vest: bool}} for debugging."""
        return {
            s.track_id: {
                "has_helmet": s.has_helmet,
                "has_vest": s.has_vest,
            }
            for s in states
        }
