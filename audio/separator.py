"""Audio separator module for Phase 1.

For now, this module handles pre-separated vocal/instrumental stems.
Future: integrate a modern separator tool (ffmpeg-based or similar).
"""

from pathlib import Path

from config import STEMS_DIR


def cached_stem_paths(source_path: str) -> dict:
    """Return the expected cache paths for a given source audio file."""
    source = Path(source_path)
    stem_dir = STEMS_DIR / source.stem
    return {
        "vocals": str(stem_dir / "vocals.wav"),
        "instrumental": str(stem_dir / "instrumental.wav"),
        "cache_dir": stem_dir,
    }


def validate_stems(vocals_path: str, instrumental_path: str) -> dict:
    """Validate that both stem files exist and return them as a dict."""
    v_path = Path(vocals_path)
    i_path = Path(instrumental_path)

    if not v_path.exists():
        raise FileNotFoundError(f"Vocals file not found: {v_path}")
    if not i_path.exists():
        raise FileNotFoundError(f"Instrumental file not found: {i_path}")

    return {
        "vocals": str(v_path),
        "instrumental": str(i_path),
    }
