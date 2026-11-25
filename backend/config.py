from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Model
    MODEL_PATH: str = "models/100-epochs-custom.pt"
    DEVICE: str = "cpu"  # "cuda" | "cpu" | "mps"

    # Inference
    CONFIDENCE_THRESHOLD: float = 0.60
    IOU_THRESHOLD: float = 0.45           # NMS IoU
    FRAME_SAMPLE_RATE: int = 5            # process every Kth frame
    IMG_SIZE: int = 640

    # PPE association
    PPE_ASSOCIATION_IOU: float = 0.20     # min overlap to link gear → person
    PPE_CONFIDENCE: float = 0.25          # lower than person threshold for gear on crops
    HELMET_ZONE_BOTTOM: float = 0.25      # helmet must be in top 25% of person height
    VEST_ZONE_TOP: float = 0.25           # vest zone starts below helmet zone
    VEST_ZONE_BOTTOM: float = 0.80        # vest zone ends at 80% of person height

    # Anti-spam
    CONFIRMATION_FRAMES: int = 5          # consecutive frames before alert fires
    COOLDOWN_SECONDS: int = 30            # per (track_id, violation_type) cooldown

    # Reporting
    REPORT_INTERVAL_MINUTES: int = 10
    STORAGE_BASE: Path = Path("storage")
    SNAPSHOT_QUALITY: int = 95            # JPEG quality
    SAVE_ANNOTATED_VIDEO: bool = True
    VIDEO_OUTPUT_DIRNAME: str = "video"
    VIDEO_FILENAME: str = "annotated.mp4"
    VIDEO_CODEC: str = "mp4v"

    # Classes (must match your trained model)
    CLASS_HELMET: int = 0
    CLASS_PERSON: int = 1
    CLASS_VEST: int = 2

    # Dev
    DEBUG_WINDOW: bool = True
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = str(Path(__file__).resolve().parent / ".env")


settings = Settings()

_BACKEND_DIR = Path(__file__).resolve().parent

if not Path(settings.MODEL_PATH).is_absolute():
    settings.MODEL_PATH = str(_BACKEND_DIR / settings.MODEL_PATH)

if not settings.STORAGE_BASE.is_absolute():
    settings.STORAGE_BASE = _BACKEND_DIR / settings.STORAGE_BASE
