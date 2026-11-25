"""
Abstracts video/image/webcam/RTSP sources into a unified frame iterator.
"""
import cv2
import numpy as np
from pathlib import Path
from typing import Generator, Tuple


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


class SourceHandler:
    def __init__(self, source: str | int):
        self.source = source
        self.is_image = self._check_image()
        self.cap: cv2.VideoCapture | None = None
        self.total_frames: int = 0

    def _check_image(self) -> bool:
        if isinstance(self.source, str):
            return Path(self.source).suffix.lower() in IMAGE_EXTS
        return False

    def open(self) -> None:
        if self.is_image:
            return
        self.cap = cv2.VideoCapture(self.source)
        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open source: {self.source}")
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))

    def frames(self) -> Generator[Tuple[int, np.ndarray], None, None]:
        """Yields (frame_index, frame_bgr)."""
        if self.is_image:
            frame = cv2.imread(str(self.source))
            if frame is None:
                raise RuntimeError(f"Cannot read image: {self.source}")
            yield 0, frame
            return

        idx = 0
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            yield idx, frame
            idx += 1

    def release(self) -> None:
        if self.cap:
            self.cap.release()

    @property
    def fps(self) -> float:
        if self.cap:
            return self.cap.get(cv2.CAP_PROP_FPS) or 25.0
        return 0.0

    @property
    def source_type(self) -> str:
        if self.is_image:
            return "image"
        if isinstance(self.source, int):
            return "webcam"
        if str(self.source).startswith("rtsp://"):
            return "rtsp"
        return "video"
