import shutil
import threading
import uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import Response
from backend.api.schemas import SessionStartRequest, SessionStartResponse
from backend.core.pipeline import Pipeline
from backend.config import settings

router = APIRouter(prefix="/session", tags=["session"])

UPLOAD_DIR = settings.STORAGE_BASE / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

_pipeline: Pipeline | None = None
_thread: threading.Thread | None = None


def _reset_if_finished() -> None:
    global _pipeline, _thread
    if _thread and not _thread.is_alive():
        _thread = None


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    suffix = Path(file.filename).suffix.lower()
    dest = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    with dest.open("xb") as f:
        shutil.copyfileobj(file.file, f)
    return {"path": str(dest), "original_name": file.filename}


@router.post("/start", response_model=SessionStartResponse)
def start_session(req: SessionStartRequest):
    global _pipeline, _thread

    _reset_if_finished()

    if _thread and _thread.is_alive():
        raise HTTPException(status_code=409, detail="A session is already running.")

    if req.confidence_threshold is not None:
        settings.CONFIDENCE_THRESHOLD = req.confidence_threshold
    if req.confirmation_frames is not None:
        settings.CONFIRMATION_FRAMES = req.confirmation_frames
    if req.cooldown_seconds is not None:
        settings.COOLDOWN_SECONDS = req.cooldown_seconds
    if req.report_interval_minutes is not None:
        settings.REPORT_INTERVAL_MINUTES = req.report_interval_minutes
    if req.debug_window is not None:
        settings.DEBUG_WINDOW = req.debug_window

    source = int(req.source) if req.source.isdigit() else req.source
    _pipeline = Pipeline(source=source)

    def _run_and_cleanup() -> None:
        global _pipeline, _thread
        try:
            _pipeline.run()
        finally:
            _thread = None

    _thread = threading.Thread(target=_run_and_cleanup, daemon=True)
    _thread.start()

    return SessionStartResponse(
        session_id=_pipeline.session_id,
        status="started",
        source=req.source,
    )


@router.post("/stop")
def stop_session():
    global _pipeline
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No active session.")
    _pipeline.stop()
    if _thread:
        _thread.join(timeout=20)
    return {"status": "stopping", "session_id": _pipeline.session_id}


@router.get("/live_preview.jpg")
def get_live_preview():
    global _pipeline
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No active session.")
    img_path = _pipeline.get_latest_preview()
    if not img_path or not img_path.is_file():
        raise HTTPException(status_code=404, detail="Preview image not found.")
    return Response(img_path.read_bytes(), media_type="image/jpeg")


@router.get("/preview")
def preview_frame():
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No active preview.")
    frame = _pipeline.get_preview_frame()
    if frame is None:
        raise HTTPException(status_code=404, detail="Preview not ready.")
    return Response(content=frame, media_type="image/jpeg", headers={"Cache-Control": "no-store"})