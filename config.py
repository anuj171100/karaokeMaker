from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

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

# Visual defaults (used from Phase 3 onward)
CANVAS_WIDTH = 1920
CANVAS_HEIGHT = 1080
FPS = 30

FONT_PATH = PROJECT_ROOT / "resources" / "fonts" / "NotoSansDevanagari-Regular.ttf"
FONT_SIZE = 64

COLOR_INACTIVE = "#AAAAAA"
COLOR_ACTIVE = "#FFFFFF"
COLOR_HIGHLIGHT = "#FFD700"

# Alignment
DEFAULT_LANGUAGE = "hi"
STABLE_TS_MODEL = "base"

# Audio separation (Phase 1 — currently using pre-separated stems)
SAMPLE_RATE = 44100
