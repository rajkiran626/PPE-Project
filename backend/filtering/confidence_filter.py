from backend.detection.detector import Detection


class ConfidenceFilter:
    def __init__(self, threshold: float = 0.60):
        self.threshold = threshold

    def filter(self, detections: list[Detection]) -> list[Detection]:
        return [d for d in detections if d.confidence >= self.threshold]
