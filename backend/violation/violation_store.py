import threading
from backend.violation.violation_event import ViolationEvent


class ViolationStore:
    """Thread-safe in-memory store. Flushed when report is built."""

    def __init__(self):
        self._lock = threading.Lock()
        self._events: list[ViolationEvent] = []

    def add(self, event: ViolationEvent) -> None:
        with self._lock:
            self._events.append(event)

    def flush(self) -> list[ViolationEvent]:
        """Returns all events and clears the store."""
        with self._lock:
            events = list(self._events)
            self._events.clear()
            return events

    def peek(self) -> list[ViolationEvent]:
        with self._lock:
            return list(self._events)

    def count(self) -> int:
        with self._lock:
            return len(self._events)
