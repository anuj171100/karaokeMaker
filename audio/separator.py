"""Audio separator module — split full mix into vocals + instrumental stems."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from utils.config import (
    SAMPLE_RATE,
    SEPARATION_DEVICE,
    SEPARATION_MODEL,
    STEMS_DIR,
    SUPPORTED_AUDIO_INPUTS,
)


class SeparationError(Exception):
    """Raised when stem separation fails."""


def cached_stem_paths(source_path: str) -> dict[str, str]:
    """Return the expected cache paths for a given source audio file."""
    source = Path(source_path)
    stem_dir = STEMS_DIR / source.stem
    return {
        "vocals": str(stem_dir / "vocals.wav"),
        "instrumental": str(stem_dir / "instrumental.wav"),
        "cache_dir": str(stem_dir),
    }


def validate_stems(vocals_path: str, instrumental_path: str) -> dict[str, str]:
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


def stems_exist(source_path: str) -> bool:
    """Return True when cached vocals and instrumental stems are both present."""
    paths = cached_stem_paths(source_path)
    return Path(paths["vocals"]).exists() and Path(paths["instrumental"]).exists()


def _validate_source(source: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(f"Source audio file not found: {source}")
    if source.suffix.lower() not in SUPPORTED_AUDIO_INPUTS:
        supported = ", ".join(sorted(SUPPORTED_AUDIO_INPUTS))
        raise ValueError(
            f"Unsupported audio format: {source.suffix}\n"
            f"Supported formats: {supported}"
        )


def _resolve_device() -> str:
    if SEPARATION_DEVICE:
        return SEPARATION_DEVICE
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if torch.backends.mps.is_available():
            return "mps"
    except ImportError:
        pass
    return "cpu"


def _normalize_audio(source: Path, output_wav: Path) -> Path:
    """Decode input audio to 44.1 kHz stereo WAV via ffmpeg."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(source),
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "2",
        str(output_wav),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise SeparationError(
            f"Failed to decode audio with ffmpeg.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error: {e.stderr}"
        ) from e
    except FileNotFoundError:
        raise SeparationError(
            "ffmpeg not found. Install via: brew install ffmpeg (macOS) "
            "or apt install ffmpeg (Ubuntu)"
        ) from None
    return output_wav


def _run_demucs(source_wav: Path, output_dir: Path, device: str) -> tuple[Path, Path]:
    """Run Demucs 2-stem separation and return (vocals, instrumental) paths."""
    output_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        "-m",
        "demucs",
        "--two-stems",
        "vocals",
        "-n",
        SEPARATION_MODEL,
        "-d",
        device,
        "-o",
        str(output_dir),
        str(source_wav),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise SeparationError(
            f"Demucs separation failed.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error: {e.stderr or e.stdout}"
        ) from e
    except FileNotFoundError:
        raise SeparationError(
            "demucs not found. Install via: pip install demucs"
        ) from None

    stem_dir = output_dir / SEPARATION_MODEL / source_wav.stem
    vocals = stem_dir / "vocals.wav"
    instrumental = stem_dir / "no_vocals.wav"

    if not vocals.exists() or not instrumental.exists():
        raise SeparationError(
            f"Demucs finished but expected stems were not found in {stem_dir}"
        )
    return vocals, instrumental


def separate_audio(
    source_path: str,
    *,
    force: bool = False,
    output_dir: str | None = None,
) -> dict[str, str]:
    """Split a full-mix audio file into vocals and instrumental WAV stems.

    Supports .mp3, .webm, and .wav inputs. Outputs are cached under
    resources/stems/{track_stem}/ by default.
    """
    source = Path(source_path).resolve()
    _validate_source(source)

    if output_dir:
        cache_dir = Path(output_dir)
        paths = {
            "vocals": str(cache_dir / "vocals.wav"),
            "instrumental": str(cache_dir / "instrumental.wav"),
            "cache_dir": str(cache_dir),
        }
    else:
        paths = cached_stem_paths(str(source))
        cache_dir = Path(paths["cache_dir"])

    vocals_path = Path(paths["vocals"])
    instrumental_path = Path(paths["instrumental"])

    if not force and vocals_path.exists() and instrumental_path.exists():
        print(f"ℹ️  Using cached stems in {cache_dir}")
        return paths

    cache_dir.mkdir(parents=True, exist_ok=True)
    device = _resolve_device()
    print(f"📍 Separating {source.name} with {SEPARATION_MODEL} on {device}...")

    with tempfile.TemporaryDirectory(prefix="karaoke-sep-") as tmp:
        work_dir = Path(tmp)
        normalized = work_dir / f"{source.stem}.wav"
        demucs_out = work_dir / "demucs"

        _normalize_audio(source, normalized)
        raw_vocals, raw_instrumental = _run_demucs(normalized, demucs_out, device)

        shutil.copy2(raw_vocals, vocals_path)
        shutil.copy2(raw_instrumental, instrumental_path)

    print(f"✅ Vocals saved to {vocals_path}")
    print(f"✅ Instrumental saved to {instrumental_path}")
    return paths


def build_parser() -> argparse.ArgumentParser:
    supported = ", ".join(sorted(SUPPORTED_AUDIO_INPUTS))
    parser = argparse.ArgumentParser(
        description=(
            "Separate a full-mix audio file into vocals and instrumental WAV stems."
        )
    )
    parser.add_argument(
        "source",
        help=f"Path to input audio ({supported})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run separation even when cached stems exist",
    )
    parser.add_argument(
        "--output-dir",
        help="Directory for vocals.wav and instrumental.wav (default: resources/stems/{stem})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Standalone CLI for testing stem separation."""
    args = build_parser().parse_args(argv)

    try:
        result = separate_audio(
            args.source,
            force=args.force,
            output_dir=args.output_dir,
        )
    except KeyboardInterrupt:
        print("\n⚠️  Separation interrupted by user.", file=sys.stderr)
        return 130
    except (SeparationError, FileNotFoundError, ValueError) as e:
        print(f"❌ Separation failed: {e}", file=sys.stderr)
        return 1

    print(f"📁 Cache dir: {result['cache_dir']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
