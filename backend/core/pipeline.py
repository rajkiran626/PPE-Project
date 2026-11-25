"""
Main pipeline — cascade architecture:
  1. Track persons (BoT-SORT + ReID)
  2. Per-person crop → PPE classification (Stage 2)
  3. Anti-spam stack (confidence already baked into cascade)
  4. Confirmed violations → snapshot + store
  5. Interval reports via APScheduler
"""
import logging
import uuid
from datetime import datetime
from pathlib import Path
import time
import cv2
import threading

from backend.config import settings
from backend.core.source_handler import SourceHandler
from backend.core.frame_sampler import FrameSampler
from backend.detection.detector import Detector
from backend.detection.tracker import TrackerWrapper
from backend.detection.ppe_associator import PPEAssociator
from backend.filtering.confirmation_buffer import ConfirmationBuffer
from backend.filtering.cooldown_engine import CooldownEngine
from backend.violation.violation_classifier import ViolationClassifier
from backend.violation.violation_store import ViolationStore
from backend.reporting.snapshot_manager import SnapshotManager
from backend.reporting.report_builder import ReportBuilder
from backend.reporting.report_scheduler import ReportScheduler
from backend.display.debug_window import DebugWindow

logger = logging.getLogger(__name__)

_C_OK = (0, 200, 0)
_C_PENDING = (0, 200, 255)
_C_VIOL = (0, 0, 255)
_C_HELMET = (0, 215, 255)
_C_VEST = (255, 180, 0)
_C_ZONE = (180, 180, 180)


def _label(img, text, org, color, scale=0.55, thickness=1):
    (tw, th), bl = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    x, y = org
    cv2.rectangle(img, (x, y - th - bl - 2), (x + tw + 4, y + 2), (20, 20, 20), -1)
    cv2.putText(img, text, (x + 1, y - bl), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


class Pipeline:
    def __init__(self, source: str | int, session_id: str | None = None):
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.source = source
        self.started_at = datetime.utcnow()

        self.session_dir = settings.STORAGE_BASE / "sessions" / self.session_id
        (self.session_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        (self.session_dir / "reports").mkdir(parents=True, exist_ok=True)

        self.source_handler  = SourceHandler(source)
        self.sampler         = FrameSampler(settings.FRAME_SAMPLE_RATE)
        self.detector        = Detector()
        self.tracker         = TrackerWrapper()
        self.associator      = PPEAssociator()
        self.confirm_buf     = ConfirmationBuffer(settings.CONFIRMATION_FRAMES)
        self.cooldown        = CooldownEngine(settings.COOLDOWN_SECONDS)
        self.classifier      = ViolationClassifier()
        self.store           = ViolationStore()
        self.snapshot_mgr    = SnapshotManager(self.session_dir / "snapshots")
        self.report_builder  = ReportBuilder(self.session_id, self.session_dir / "reports")
        self.scheduler       = ReportScheduler(
            interval_minutes=settings.REPORT_INTERVAL_MINUTES,
            callback=self._emit_report,
        )
        self.debug_window    = DebugWindow(enabled=settings.DEBUG_WINDOW)
        self.running         = False
        self.last_frame_idx  = None
        self.last_frame_at   = None
        self.last_error      = None
        self.processed_frames = 0
        self.video_writer = None
        self.video_path = None
        self.last_state_map = {}
        self.sticky_violations = {}
        self.preview_jpeg: bytes | None = None
        self.preview_lock = threading.Lock()
        self.total_frames = 0

    def set_preview_frame(self, frame) -> None:
        ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            with self.preview_lock:
                self.preview_jpeg = encoded.tobytes()

    def get_preview_frame(self) -> bytes | None:
        with self.preview_lock:
            return self.preview_jpeg

    def get_latest_preview(self) -> Path | None:
        if not self.preview_jpeg:
            return None
        preview_path = self.session_dir / "live_preview.jpg"
        preview_path.write_bytes(self.preview_jpeg)
        return preview_path

    def _init_video_writer(self, frame) -> None:
        if not settings.SAVE_ANNOTATED_VIDEO or self.source_handler.is_image:
            return
        if self.video_writer is not None:
            return
        video_dir = self.session_dir / settings.VIDEO_OUTPUT_DIRNAME
        video_dir.mkdir(parents=True, exist_ok=True)
        self.video_path = video_dir / settings.VIDEO_FILENAME
        h, w = frame.shape[:2]
        fps = self.source_handler.fps or 25.0
        fourcc = cv2.VideoWriter_fourcc(*settings.VIDEO_CODEC)
        self.video_writer = cv2.VideoWriter(str(self.video_path), fourcc, fps, (w, h))
        logger.info(f"[{self.session_id}] Annotated video → {self.video_path}")

    def _add_sticky_violation(self, violation_type: str, track_id: int) -> None:
        sticky = self.sticky_violations.setdefault(track_id, set())
        if violation_type == "no_ppe":
            sticky.update({"no_helmet", "no_vest"})
            return
        sticky.add(violation_type)

    def _violation_label(self, missing: set[str]) -> str:
        if not missing:
            return "SAFE"
        if "no_helmet" in missing and "no_vest" in missing:
            return "NO-HELMET, NO-VEST"
        if "no_helmet" in missing:
            return "NO-HELMET"
        if "no_vest" in missing:
            return "NO-VEST"
        return "VIOLATION"

    def _annotate_video_frame(self, frame, tracked_persons, state_map):
        annotated = frame.copy()
        for p in tracked_persons:
            state = state_map.get(p.track_id)
            missing = set()
            if state:
                if not state.has_helmet:
                    missing.add("no_helmet")
                if not state.has_vest:
                    missing.add("no_vest")

            sticky = self.sticky_violations.get(p.track_id, set())
            if sticky:
                missing = set(sticky)

            if sticky:
                color = _C_VIOL
                status = "Violation"
            elif missing:
                color = _C_PENDING
                status = "Pending"
            elif state is None:
                color = _C_PENDING
                status = "Unknown"
            else:
                color = _C_OK
                status = "Safe"

            x1, y1, x2, y2 = map(int, p.bbox)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            _label(annotated, f"Person ({status}: {self._violation_label(missing)})", (x1, max(y1 - 10, 0)), color)

            if sticky:
                ph = max(1, y2 - y1)
                h_zone_y = int(y1 + ph * settings.HELMET_ZONE_BOTTOM)
                v_zone_top_y = int(y1 + ph * settings.VEST_ZONE_TOP)
                v_zone_bottom_y = int(y1 + ph * settings.VEST_ZONE_BOTTOM)
                cv2.line(annotated, (x1, h_zone_y), (x2, h_zone_y), _C_ZONE, 1)
                cv2.line(annotated, (x1, v_zone_top_y), (x2, v_zone_top_y), _C_ZONE, 1)
                cv2.line(annotated, (x1, v_zone_bottom_y), (x2, v_zone_bottom_y), _C_ZONE, 1)

            if state:
                if state.has_helmet and state.helmet_bbox:
                    hx1, hy1, hx2, hy2 = map(int, state.helmet_bbox)
                    cv2.rectangle(annotated, (hx1, hy1), (hx2, hy2), _C_HELMET, 2)
                    _label(annotated, f"Helmet {state.helmet_conf:.2f}", (hx1, hy1), _C_HELMET, 0.45)

                if state.has_vest and state.vest_bbox:
                    vx1, vy1, vx2, vy2 = map(int, state.vest_bbox)
                    cv2.rectangle(annotated, (vx1, vy1), (vx2, vy2), _C_VEST, 2)
                    _label(annotated, f"Vest {state.vest_conf:.2f}", (vx1, vy1), _C_VEST, 0.45)

        return annotated

    def run(self) -> None:
        self.running = True
        self.last_error = None
        last_log_at = time.monotonic()

        try:
            self.source_handler.open()
            self.total_frames = self.source_handler.total_frames
            self.scheduler.start()
            logger.info(
                f"[{self.session_id}] Started | source={self.source} "
                f"type={self.source_handler.source_type} fps={self.source_handler.fps:.2f} "
                f"frames={self.source_handler.total_frames or 'unknown'}"
            )
            for frame_idx, frame in self.source_handler.frames():
                if not self.running:
                    break
                self.last_frame_idx = frame_idx
                self.last_frame_at = datetime.utcnow()

                self._init_video_writer(frame)

                # ── Stage 1: Track persons (every frame for video) ─────
                tracked_persons = self.tracker.update(frame)
                tracked_objs = self.tracker.to_tracked_objects(tracked_persons)
                state_map = self.last_state_map

                confirmed = []
                if self.sampler.should_process(frame_idx):
                    self.processed_frames += 1

                    # ── Stage 2: Per-person crop PPE inference ──────────
                    ppe_states = self.associator.associate(tracked_persons, frame, self.detector)

                    # ── Violation classification ────────────────────────
                    candidate_violations = self.classifier.classify(ppe_states)

                    # ── Anti-spam stack ─────────────────────────────────
                    self.confirm_buf.begin_frame()
                    active_ids = {p.track_id for p in tracked_persons}

                    for v in candidate_violations:
                        if self.confirm_buf.confirm(v.track_id, v.violation_type):
                            if self.cooldown.check_and_arm(v.track_id, v.violation_type):
                                confirmed.append(v)
                                self._add_sticky_violation(v.violation_type, v.track_id)

                    self.confirm_buf.end_frame(active_ids)

                    # ── Record & snapshot ───────────────────────────────
                    for v in confirmed:
                        snap_path = self.snapshot_mgr.save(frame, v, tracked_persons, ppe_states)
                        v.snapshot_path = str(snap_path)
                        self.store.add(v)
                        logger.info(
                            f"VIOLATION track={v.track_id} type={v.violation_type} "
                            f"conf={v.confidence:.2f} snap={snap_path.name}"
                        )

                    state_map = {s.track_id: s for s in ppe_states}
                    self.last_state_map = state_map

                preview_frame = frame
                if self.video_writer is not None:
                    preview_frame = self._annotate_video_frame(frame, tracked_persons, state_map)
                    self.video_writer.write(preview_frame)
                else:
                    preview_frame = self._annotate_video_frame(frame, tracked_persons, state_map)
                self.set_preview_frame(preview_frame)

                self.debug_window.show(frame, tracked_objs, frame_idx, confirmed)

                now = time.monotonic()
                if now - last_log_at >= 5:
                    logger.info(
                        f"[{self.session_id}] Progress | frame={frame_idx} "
                        f"processed={self.processed_frames} pending={self.store.count()}"
                    )
                    last_log_at = now

        except KeyboardInterrupt:
            logger.info("Interrupted.")
        except Exception as exc:
            self.last_error = str(exc)
            logger.exception(f"[{self.session_id}] Pipeline error")
        finally:
            self._emit_report(final=True)
            self.scheduler.stop()
            self.source_handler.release()
            self.debug_window.close()
            if self.video_writer is not None:
                self.video_writer.release()
            self.running = False
            logger.info(f"[{self.session_id}] Session ended.")

    def stop(self):
        self.running = False

    def _emit_report(self, final: bool = False) -> Path:
        violations = self.store.flush()
        path = self.report_builder.build(violations, self.started_at, final=final)
        logger.info(f"Report → {path}")
        return path

    def status(self) -> dict:
        return {
            "session_id": self.session_id,
            "running": self.running,
            "source": str(self.source),
            "started_at": self.started_at.isoformat(),
            "pending_violations": self.store.count(),
            "last_frame_idx": self.last_frame_idx,
            "total_frames": self.total_frames,
            "last_frame_at": self.last_frame_at.isoformat() if self.last_frame_at else None,
            "last_error": self.last_error,
        }
