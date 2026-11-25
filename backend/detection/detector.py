"""
Single-pass detector:
  One full-frame inference for person + PPE classes.
  PPE association is handled purely by geometry downstream.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict
import logging

import numpy as np
from ultralytics import YOLO

from backend.config import settings

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    bbox: list[float]       # [x1, y1, x2, y2] in full-frame coords
    class_id: int
    confidence: float


PPEItem = TypedDict("PPEItem", {"class": str, "box": list[float], "conf": float})


class InferenceResult(TypedDict):
    people: list[list[float]]
    ppe: list[PPEItem]


class Detector:
    def __init__(self) -> None:
        self.model = YOLO(settings.MODEL_PATH)
        self.model.to(settings.DEVICE)
        self.class_person, self.class_helmet, self.class_vest = self._resolve_class_ids()

    def _resolve_class_ids(self) -> tuple[int, int, int]:
        names = getattr(self.model, "names", None)
        if names is None and hasattr(self.model, "model"):
            names = getattr(self.model.model, "names", None)

        def _normalize(n):
            if isinstance(n, dict):
                return {int(k): str(v) for k, v in n.items()}
            if isinstance(n, (list, tuple)):
                return {i: str(v) for i, v in enumerate(n)}
            return {}

        def _find(nmap, candidates):
            for idx, name in nmap.items():
                label = name.lower().replace("_", " ").replace("-", " ")
                for cand in candidates:
                    if cand in label:
                        return idx
            return None

        nmap = _normalize(names)
        if not nmap:
            return settings.CLASS_PERSON, settings.CLASS_HELMET, settings.CLASS_VEST

        person_id = _find(nmap, ["person", "worker"]) or settings.CLASS_PERSON
        helmet_id = _find(nmap, ["helmet", "hardhat", "hard hat", "safety helmet"]) or settings.CLASS_HELMET
        vest_id = _find(nmap, ["vest", "safety vest", "reflective vest", "hi vis"]) or settings.CLASS_VEST

        if (person_id, helmet_id, vest_id) != (
            settings.CLASS_PERSON,
            settings.CLASS_HELMET,
            settings.CLASS_VEST,
        ):
            logger.info(
                "Resolved class ids from model names: person=%s helmet=%s vest=%s",
                person_id,
                helmet_id,
                vest_id,
            )

        return person_id, helmet_id, vest_id

    def _as_float_box(self, bbox) -> list[float]:
        return [float(v) for v in bbox]

    def infer(self, frame: np.ndarray) -> InferenceResult:
        """Run a single full-frame inference and return people + PPE detections."""
        min_conf = min(settings.CONFIDENCE_THRESHOLD, settings.PPE_CONFIDENCE)
        results = self.model.predict(
            frame,
            imgsz=settings.IMG_SIZE,
            conf=min_conf,
            iou=settings.IOU_THRESHOLD,
            classes=[self.class_person, self.class_helmet, self.class_vest],
            verbose=False,
            device=settings.DEVICE,
        )

        people: list[list[float]] = []
        ppe: list[PPEItem] = []

        for r in results:
            for box in r.boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                bbox = self._as_float_box(box.xyxy[0].tolist())

                if cls == self.class_person:
                    if conf >= settings.CONFIDENCE_THRESHOLD:
                        people.append([*bbox, conf])
                elif cls == self.class_helmet:
                    if conf >= settings.PPE_CONFIDENCE:
                        ppe.append({"class": "helmet", "box": bbox, "conf": conf})
                elif cls == self.class_vest:
                    if conf >= settings.PPE_CONFIDENCE:
                        ppe.append({"class": "vest", "box": bbox, "conf": conf})

        return {"people": people, "ppe": ppe}

    def detect_persons(self, frame: np.ndarray) -> list[Detection]:
        """Backward-compatible helper that returns person detections only."""
        detections = self.infer(frame)
        people = detections.get("people", [])
        results: list[Detection] = []
        for person in people:
            if len(person) != 5:
                continue
            results.append(
                Detection(
                    bbox=person[:4],
                    class_id=self.class_person,
                    confidence=person[4],
                )
            )
        return results