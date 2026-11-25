from backend.detection.ppe_associator import PersonPPEState
from backend.violation.violation_event import ViolationEvent


class ViolationClassifier:
    def classify(self, person_states: list[PersonPPEState]) -> list[ViolationEvent]:
        """
        Emits one ViolationEvent per missing item per person.
        A person missing both helmet AND vest gets TWO events.
        """
        violations = []
        for p in person_states:
            if not p.has_helmet and not p.has_vest:
                violations.append(ViolationEvent(
                    track_id=p.track_id,
                    violation_type="no_ppe",
                    confidence=p.confidence,
                    bbox=p.bbox,
                ))
                continue
            if not p.has_helmet:
                violations.append(ViolationEvent(
                    track_id=p.track_id,
                    violation_type="no_helmet",
                    confidence=p.confidence,
                    bbox=p.bbox,
                ))
            if not p.has_vest:
                violations.append(ViolationEvent(
                    track_id=p.track_id,
                    violation_type="no_vest",
                    confidence=p.confidence,
                    bbox=p.bbox,
                ))
        return violations