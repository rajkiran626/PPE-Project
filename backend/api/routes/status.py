from fastapi import APIRouter, HTTPException
from backend.api.schemas import SessionStatusResponse

router = APIRouter(prefix="/status", tags=["status"])


@router.get("/", response_model=SessionStatusResponse)
def get_status():
    from backend.api.routes.session import _pipeline
    if not _pipeline:
        raise HTTPException(status_code=404, detail="No session started yet.")
    return SessionStatusResponse(**_pipeline.status())
