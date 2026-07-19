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
RENDER_FONT_SIZE = 64
RENDER_COLOR_INACTIVE = "#AAAAAA"
RENDER_COLOR_ACTIVE = "#FFFFFF"
RENDER_COLOR_HIGHLIGHT = "#FFD700"

# Alignment
DEFAULT_LANGUAGE = "hi"
STABLE_TS_MODEL = "base"

# Audio separation (Phase 1)
SAMPLE_RATE = 44100
SUPPORTED_AUDIO_INPUTS = {".mp3", ".webm", ".wav"}
SEPARATION_MODEL = "htdemucs"
SEPARATION_DEVICE = None  # None = auto-detect (cuda / mps / cpu)
