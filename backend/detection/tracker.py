"""
BoT-SORT tracker wrapper with ReID enabled.
Only tracks persons — gear is handled via cascade crop inference.
Uses a custom tuned config (botsort_ppe.yaml).
"""
import numpy as np
from dataclasses import dataclass
from pathlib import Path
import logging

from ultralytics import YOLO

from backend.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TrackedPerson:
    track_id: int
    bbox: list[float]       # [x1, y1, x2, y2]
    confidence: float


@dataclass
class TrackedObject:
    """Kept for backward compat with display/snapshot code."""
    track_id: int
    bbox: list[float]
    class_id: int
    confidence: float


class TrackerWrapper:
    def __init__(self):
        self._model = YOLO(settings.MODEL_PATH)
        self._model.to(settings.DEVICE)
        self.class_person = self._resolve_person_class_id()

    def _resolve_person_class_id(self) -> int:
        names = getattr(self._model, "names", None)
        if names is None and hasattr(self._model, "model"):
            names = getattr(self._model.model, "names", None)

        def _normalize(n):
            if isinstance(n, dict):
                return {int(k): str(v) for k, v in n.items()}
            if isinstance(n, (list, tuple)):
                return {i: str(v) for i, v in enumerate(n)}
            return {}

        nmap = _normalize(names)
        if not nmap:
            return settings.CLASS_PERSON

        for idx, name in nmap.items():
            label = name.lower().replace("_", " ").replace("-", " ")
            if "person" in label or "worker" in label:
                if idx != settings.CLASS_PERSON:
                    logger.info("Resolved person class id from model names: %s", idx)
                return idx

        return settings.CLASS_PERSON

    def update(self, frame: np.ndarray) -> list[TrackedPerson]:
        """
        Run BoT-SORT on full frame, persons only.
        Returns tracked persons with stable IDs.
        """
        results = self._model.track(
            frame,
            imgsz=settings.IMG_SIZE,
            conf=settings.CONFIDENCE_THRESHOLD * 0.8,  # lower than final threshold to feed tracker
            iou=settings.IOU_THRESHOLD,
            classes=[self.class_person],
            tracker=str(Path(__file__).resolve().parents[1] / "botsort_ppe.yaml"),
            persist=True,
            verbose=False,
            device=settings.DEVICE,
        )

        tracked = []
        for r in results:
            if r.boxes.id is None:
                continue
            for box, tid in zip(r.boxes, r.boxes.id):
                conf = float(box.conf[0])
                if conf < settings.CONFIDENCE_THRESHOLD:
                    continue
                tracked.append(TrackedPerson(
                    track_id=int(tid),
                    bbox=box.xyxy[0].tolist(),
                    confidence=conf,
                ))
        return tracked

    def to_tracked_objects(self, persons: list[TrackedPerson]) -> list[TrackedObject]:
        """Convert for display/snapshot compatibility."""
        return [
            TrackedObject(
                track_id=p.track_id,
                bbox=p.bbox,
                class_id=self.class_person,
                confidence=p.confidence,
            )
            for p in persons
        ]
