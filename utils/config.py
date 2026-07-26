from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Resource paths
RESOURCES_DIR = PROJECT_ROOT / "resources"
SONGS_DIR = RESOURCES_DIR / "songs"
LYRICS_DIR = RESOURCES_DIR / "lyrics"
STEMS_DIR = RESOURCES_DIR / "stems"
OUTPUT_DIR = RESOURCES_DIR / "output"

# Legacy path (used until Phase 1 wires stem separation)
VOCALS_DIR = RESOURCES_DIR / "vocals"

# JSON schema contract between alignment and render
LYRICS_SYNC_SCHEMA = PROJECT_ROOT / "schemas" / "lyrics_sync.schema.json"

# Visual render defaults (used from Phase 3 onward)
RENDER_CANVAS_WIDTH = 1920
RENDER_CANVAS_HEIGHT = 1080
RENDER_FPS = 30
RENDER_BG_COLOR = "#121212"
RENDER_FONT_NAME = "DejaVuSans.ttf"
RENDER_FONT_PATH = None
RENDER_FONT_SIZE = 80
RENDER_COLOR_UNSPOKEN = "#4DA3FF"
RENDER_COLOR_SPOKEN = "#FFFFFF"
RENDER_COLOR_SPOKEN_STROKE = "#FFD700"
RENDER_SPOKEN_STROKE_WIDTH = 3
RENDER_COLOR_INACTIVE = "#6E8AAE"
RENDER_COLOR_ACTIVE = RENDER_COLOR_SPOKEN
RENDER_COLOR_HIGHLIGHT = RENDER_COLOR_SPOKEN_STROKE

# Alignment
DEFAULT_LANGUAGE = "hi"
STABLE_TS_MODEL = "base"

# Audio separation (Phase 1)
SAMPLE_RATE = 44100
SUPPORTED_AUDIO_INPUTS = {".mp3", ".webm", ".wav"}
SEPARATION_MODEL = "htdemucs"
SEPARATION_DEVICE = None  # None = auto-detect (cuda / mps / cpu)
