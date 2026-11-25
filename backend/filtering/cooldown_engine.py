"""
Once a violation fires for (track_id, violation_type), suppress re-alerts
for COOLDOWN_SECONDS. Prevents flooding from stationary workers.
"""
import time
from collections import defaultdict


class CooldownEngine:
    def __init__(self, cooldown_seconds: int = 30):
        self.cooldown = cooldown_seconds
        self._last_fired: dict[tuple, float] = defaultdict(float)

    def check_and_arm(self, track_id: int, violation_type: str) -> bool:
        """Returns True if violation should fire (not in cooldown). Arms the timer."""
        key = (track_id, violation_type)
        now = time.monotonic()
        if now - self._last_fired[key] >= self.cooldown:
            self._last_fired[key] = now
            return True
        return False

    def remaining(self, track_id: int, violation_type: str) -> float:
        key = (track_id, violation_type)
        elapsed = time.monotonic() - self._last_fired[key]
        return max(0.0, self.cooldown - elapsed)
