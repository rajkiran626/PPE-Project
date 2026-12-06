# PPE Safety Monitor

A native FastAPI + React PPE monitoring system for uploaded videos, images, webcam streams, and RTSP sources. It tracks people, detects missing helmets or vests, generates snapshots and JSON reports, provides a live annotated preview, and produces an annotated MP4.

## Current Stack

- Backend: FastAPI, Ultralytics YOLO, OpenCV, PyTorch
- Frontend: React 19, Vite
- Interface: Responsive light-mode PPE operations dashboard
- Execution: Native virtual environment plus npm (no Docker required)

## Quick Start

### 1. Backend setup

```bash
cd /home/lsn/POCs/ppe-monitor-prod
python3 -m venv backend/.venv
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
```

### 2. Start backend

Run from the project root:

```bash
cd /home/lsn/POCs/ppe-monitor-prod
PYTHONPATH="$PWD" backend/.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend:

- API: `http://localhost:8000`
- Health: `http://localhost:8000/health`
- Swagger: `http://localhost:8000/docs`

### 3. Frontend setup and start

In another terminal:

```bash
cd /home/lsn/POCs/ppe-monitor-prod/frontend/ppe-frontend
npm install
npm run dev
```

Frontend:

- Normally `http://localhost:5173/`
- Use the URL printed by Vite if port 5173 is occupied

## Simple User Flow

1. Upload a video or image, or select webcam/RTSP.
2. Start inference.
3. Watch live annotated frames and processing progress.
4. When processing completes, the UI becomes DONE.
5. Open the final report and download its JSON.
6. Browse snapshots in the Snapshots tab.
7. Download the annotated MP4 from the report action area.

## Main API Endpoints

- `POST /session/upload`
- `POST /session/start`
- `POST /session/stop`
- `GET /session/preview`
- `GET /status/`
- `GET /reports/`
- `GET /reports/{filename}`
- `GET /reports/snapshots/list`
- `GET /reports/snapshots/{filename}`
- `GET /reports/video`

## Runtime Data

```text
backend/storage/uploads/             Uploaded source media
backend/storage/sessions/<id>/       Per-session generated output
backend/storage/sessions/<id>/snapshots/
backend/storage/sessions/<id>/reports/
backend/storage/sessions/<id>/video/
```

All runtime directories are intentionally excluded from Git.

## Active Model

The active model configured in `backend/.env` is:

```text
100-epoch-imgsz-large-trained.pt
```

Only this model is retained in the repository.

## Frontend Validation

```bash
cd /home/lsn/POCs/ppe-monitor-prod/frontend/ppe-frontend
npm run lint
npm run build
```

## Backend Validation

```bash
cd /home/lsn/POCs/ppe-monitor-prod
PYTHONPATH="$PWD" backend/.venv/bin/python -m compileall -q backend
curl http://localhost:8000/health
```
# PPE-Project
