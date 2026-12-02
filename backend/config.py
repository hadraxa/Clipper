"""Sab paths aur settings yahan se aayenge. Code mein kahin aur path hard-code nahi karna.
Data doosre drive par shift karna ho to sirf CLIPPER_DATA_DIR environment variable set karein."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("CLIPPER_DATA_DIR", BASE_DIR / "data")).resolve()

PROJECTS_DIR = DATA_DIR / "projects"
CLIPS_DIR = DATA_DIR / "clips"
EXPORTS_DIR = DATA_DIR / "exports"
MODELS_DIR = DATA_DIR / "models"
MUSIC_DIR = DATA_DIR / "music"
TEMP_DIR = DATA_DIR / "temp"
FONTS_DIR = DATA_DIR / "fonts"          # Urdu/Hindi fonts (.ttf) yahan rakhein
CAPTION_STYLES_FILE = BASE_DIR / "caption_styles.json"

# External tools
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "small")   # base = tez, small = behtar

# Models bhi data/ mein rahen (SSD par)
os.environ.setdefault("HF_HOME", str(MODELS_DIR))

ASPECTS = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}


def ensure_dirs() -> None:
    for d in (PROJECTS_DIR, CLIPS_DIR, EXPORTS_DIR, MODELS_DIR, MUSIC_DIR, TEMP_DIR, FONTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def project_dir(project_id: str) -> Path:
    return PROJECTS_DIR / project_id


def clip_dir(project_id: str, clip_no: int) -> Path:
    return CLIPS_DIR / project_id / f"clip_{int(clip_no):02d}"
