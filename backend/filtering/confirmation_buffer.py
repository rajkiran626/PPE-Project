"""
Sliding-window confirmation gate.
Confirms a violation when it appears in >= 80% of the last N frames.
"""
from __future__ import annotations

from collections import defaultdict, deque


class ConfirmationBuffer:
    def __init__(self, required_frames: int = 5, min_ratio: float = 0.80) -> None:
        self.required = required_frames
        self.min_ratio = min_ratio
        self._buffers: dict[tuple[int, str], deque[int]] = defaultdict(
            lambda: deque(maxlen=self.required)
        )
        self._active: set[tuple[int, str]] = set()

    def begin_frame(self) -> None:
        """Call at the start of each processed frame to track disappearances."""
        self._active.clear()

    def confirm(self, track_id: int, violation_type: str) -> bool:
        """
        Mark this (track_id, violation_type) as seen this frame.
        Returns True if it appears in >= min_ratio of the window.
        """
        key = (track_id, violation_type)
        self._active.add(key)
        buf = self._buffers[key]
        buf.append(1)
        if len(buf) < self.required:
            return False
        return (sum(buf) / len(buf)) >= self.min_ratio

    def end_frame(self, all_track_ids: set[int]) -> None:
        """
        Append 0 for any (track_id, violation_type) not seen this frame.
        Also prune tracks that are no longer present at all.
        """
        for key, buf in list(self._buffers.items()):
            track_id = key[0]
            if track_id not in all_track_ids:
                del self._buffers[key]
                continue
            if key not in self._active:
                buf.append(0)

    def reset_track(self, track_id: int) -> None:
        """Clear all window buffers for a removed track id."""
        keys = [k for k in self._buffers if k[0] == track_id]
        for k in keys:
            del self._buffers[k]