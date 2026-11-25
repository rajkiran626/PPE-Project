# PPE Safety Monitor Backend

FastAPI and Ultralytics-based backend for PPE violation detection in uploaded videos, images, webcam sources, or RTSP streams.

## Features

- Person tracking with BoT-SORT
- Helmet and vest classification
- Violation confirmation and cooldown filtering
- Live annotated frame preview
- Violations, JSON reports, JPEG snapshots, and annotated MP4 output
- File, webcam, and RTSP session sources
- Native virtual-environment execution; Docker is not required

## Project Structure

```text
backend/
├── api/routes/       Session, status, and report endpoints
├── core/             Pipeline and source handling
├── detection/        Tracking and PPE detection
├── filtering/        Confirmation and cooldown logic
├── reporting/        Snapshots and JSON report generation
├── violation/        Violation events and storage
├── models/           Trained inference model
├── storage/          Runtime uploads, reports, snapshots, and videos
├── main.py           FastAPI application entry point
├── requirements.txt  Python dependencies
└── .venv/             Local Python environment (not committed)

frontend/ppe-frontend/
├── src/components/   React UI components
├── src/hooks/        Session and report hooks
├── src/services/     API client
└── src/styles.css    Light application theme
```

## Requirements

- Linux
- Python 3.12
- Node.js 20 or newer
- npm
- OpenCV system libraries (`libgl1`, `libglib2.0-0`, and `libgomp1` if running outside the package environment)

## Initial Setup

From the project root:

```bash
cd /home/lsn/POCs/ppe-monitor-prod

# Create the backend virtual environment
python3 -m venv backend/.venv

# Install backend dependencies
backend/.venv/bin/pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

# Install frontend dependencies
cd frontend/ppe-frontend
npm install
cd ../..
```

Copy the example environment file before editing configuration:

```bash
cp backend/.env.example backend/.env
```

The current active model is:

```text
models/100-epoch-imgsz-large-trained.pt
```

## Run the Backend

Always run the backend from the project root so imports and storage paths resolve correctly:

```bash
cd /home/lsn/POCs/ppe-monitor-prod
PYTHONPATH="$PWD" backend/.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend URLs:

- API: `http://localhost:8000`
- Health check: `http://localhost:8000/health`
- Swagger documentation: `http://localhost:8000/docs`

## Run the Frontend

Open a second terminal:

```bash
cd /home/lsn/POCs/ppe-monitor-prod/frontend/ppe-frontend
npm run dev
```

Open the local URL printed by Vite, normally:

```text
http://localhost:5173/
```

The frontend development server proxies `/api` requests to `http://localhost:8000`.

## Frontend Workflow

1. Upload a video or image, or choose webcam/RTSP.
2. Configure confidence, confirmation frames, cooldown, and report interval.
3. Click **Start Inference**.
4. The UI displays live annotated frames and frame progress.
5. When processing finishes naturally, the final JSON report is generated.
6. The snapshots panel lists violation images.
7. The report page provides copy and JSON/video download actions.

Clicking **Stop** stops an active session and waits for final report generation.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/session/upload` | Upload source media |
| `POST` | `/session/start` | Start an inference session |
| `POST` | `/session/stop` | Stop processing and finalize outputs |
| `GET` | `/session/preview` | Latest live annotated JPEG |
| `GET` | `/status/` | Session running state and progress |
| `GET` | `/reports/` | List reports for the active session |
| `GET` | `/reports/{filename}` | Read a report JSON |
| `GET` | `/reports/snapshots/list` | List violation snapshots |
| `GET` | `/reports/snapshots/{filename}` | Download a snapshot |
| `GET` | `/reports/video` | Download the annotated MP4 |

Example session start:

```bash
curl -X POST http://localhost:8000/session/start \
  -H 'Content-Type: application/json' \
  -d '{"source":"storage/uploads/example.mp4","confidence_threshold":0.55,"confirmation_frames":5,"cooldown_seconds":45,"report_interval_minutes":10,"debug_window":false}'
```

## Runtime Output

Each session creates data under:

```text
backend/storage/sessions/<session_id>/
├── snapshots/   Violation JPEG snapshots
├── reports/     Interval and final JSON reports
└── video/       Annotated MP4 output
```

Uploads are stored under:

```text
backend/storage/uploads/
```

Generated sessions and uploads are excluded from Git.

## Configuration

Backend settings are loaded from `backend/.env` through `backend/config.py`. Important options:

- `MODEL_PATH`
- `DEVICE`
- `CONFIDENCE_THRESHOLD`
- `FRAME_SAMPLE_RATE`
- `IMG_SIZE`
- `CONFIRMATION_FRAMES`
- `COOLDOWN_SECONDS`
- `REPORT_INTERVAL_MINUTES`
- `SAVE_ANNOTATED_VIDEO`
- `STORAGE_BASE`

## Frontend Validation

```bash
cd /home/lsn/POCs/ppe-monitor-prod/frontend/ppe-frontend
npm run lint
npm run build
```

## GitHub

Generated and local-only data should not be committed:

- `backend/.venv/`
- `backend/.env`
- `backend/storage/uploads/*`
- `backend/storage/sessions/*`
- `frontend/ppe-frontend/node_modules/`
- `frontend/ppe-frontend/dist/`

The root `.gitignore` manages these exclusions and keeps the active model weight.
