import logging
from backend.api.routes import reports, session
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import status
from backend.config import settings

logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="PPE Safety Monitor",
    description="Enterprise construction site PPE violation detection API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(session.router)
app.include_router(status.router)
app.include_router(reports.router)


@app.get("/health")
def health():
    return {"status": "ok"}