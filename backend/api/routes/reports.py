import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from backend.api.schemas import ReportSummary

router = APIRouter(prefix="/reports", tags=["reports"])


def _session_dir() -> Path:
    from backend.api.routes.session import _pipeline
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No session active.")
    return _pipeline.session_dir / "reports"


def _active_session_dir() -> Path:
    from backend.api.routes.session import _pipeline
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No session active.")
    return _pipeline.session_dir


@router.get("/snapshots/list")
def list_snapshots():
    snapshot_dir = _active_session_dir() / "snapshots"
    files = sorted(snapshot_dir.glob("*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        {"filename": f.name, "url": f"/reports/snapshots/{f.name}", "size_bytes": f.stat().st_size}
        for f in files
    ]


@router.get("/snapshots/{filename}")
def get_snapshot(filename: str):
    snapshot_dir = _active_session_dir() / "snapshots"
    path = snapshot_dir / filename
    if not path.exists() or path.suffix.lower() != ".jpg":
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    return FileResponse(path, media_type="image/jpeg")


@router.get("/video")
def get_annotated_video():
    from backend.api.routes.session import _pipeline
    if not _pipeline or not _pipeline.video_path:
        raise HTTPException(status_code=404, detail="Annotated video not ready.")
    path = _pipeline.video_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="Annotated video not found.")
    return FileResponse(path, media_type="video/mp4", filename="annotated.mp4")


@router.get("/", response_model=list[ReportSummary])
def list_reports():
    report_dir = _session_dir()
    files = sorted(report_dir.glob("report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [
        ReportSummary(filename=f.name, path=str(f), size_bytes=f.stat().st_size)
        for f in files
    ]


@router.get("/{filename}")
def get_report(filename: str):
    report_dir = _session_dir()
    path = report_dir / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found.")
    return JSONResponse(content=json.loads(path.read_text()))
