from apscheduler.schedulers.background import BackgroundScheduler
from typing import Callable


class ReportScheduler:
    def __init__(self, interval_minutes: int, callback: Callable):
        self.interval = interval_minutes
        self.callback = callback
        self._scheduler = BackgroundScheduler()

    def start(self) -> None:
        self._scheduler.add_job(
            self.callback,
            trigger="interval",
            minutes=self.interval,
            id="report_job",
        )
        self._scheduler.start()

    def stop(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)
