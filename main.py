import argparse
import sys
from pathlib import Path

from config import DEFAULT_LANGUAGE, LYRICS_DIR, OUTPUT_DIR, STEMS_DIR, VOCALS_DIR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="KaraokeMaker — generate synced lyrics and karaoke video from a song."
    )
    parser.add_argument(
        "--song",
        help="Path to source audio (full mix or vocals stem until Phase 1 separation is wired).",
    )
    parser.add_argument(
        "--vocals",
        help="Path to vocals stem (if already separated; overrides --song).",
    )
    parser.add_argument(
        "--instrumental",
        help="Path to instrumental stem (optional; for final muxing in later phases).",
    )
    parser.add_argument(
        "--lyrics",
        help="Path to raw lyrics text file.",
    )
    parser.add_argument(
        "--output",
        help="Output path for synced lyrics JSON or final karaoke mp4.",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="Render static lyric frames from an existing aligned JSON file.",
    )
    parser.add_argument(
        "--render-dir",
        help="Directory to save rendered lyric frames when using --render-only.",
    )
    parser.add_argument(
        "--animate-only",
        action="store_true",
        help="Render animated lyric frames from an existing aligned JSON file.",
    )
    parser.add_argument(
        "--animation-dir",
        help="Directory to save animated lyric frames when using --animate-only.",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Frame rate for animated lyric rendering.",
    )
    parser.add_argument(
        "--visible-lines",
        type=int,
        default=1,
        help="Number of lyric lines visible in each animated frame.",
    )
    parser.add_argument(
        "--language",
        default=DEFAULT_LANGUAGE,
        help=f"Alignment language code (default: {DEFAULT_LANGUAGE}).",
    )
    parser.add_argument(
        "--align-only",
        action="store_true",
        help="Run lyrics alignment and JSON export only (default until later phases).",
    )
    return parser


def resolve_paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    """Resolve CLI paths, handling both full-mix and pre-separated stems."""
    if args.vocals:
        song = Path(args.vocals)
    else:
        song = Path(args.song) if args.song else VOCALS_DIR / "silsile.mp3"

    lyrics = Path(args.lyrics) if args.lyrics else LYRICS_DIR / "silsile.txt"
    output = (
        Path(args.output)
        if args.output
        else OUTPUT_DIR / f"{lyrics.stem}.json"
    )
    return song, lyrics, output


def resolve_render_path(args: argparse.Namespace) -> Path:
    """Resolve the JSON path used for render-only mode."""
    if not args.output:
        raise ValueError("--output is required when using --render-only.")
    return Path(args.output)


def run_align_pipeline(
    song_path: Path, lyrics_path: Path, output_path: Path, language: str
) -> Path:
    """Parse lyrics, force-align to audio, and write timed JSON with line structure (Phase 2)."""
    from alignment import force_align_audio
    from ingestion import parse_lyrics
    from json_builder import build_lyrics_json_with_line_structure

    parsed = parse_lyrics(lyrics_path)
    aligned = force_align_audio(str(song_path), parsed["text"], language=language)
    build_lyrics_json_with_line_structure(
        aligned,
        parsed["lines"],
        str(output_path),
        track_name=lyrics_path.stem
    )
    return output_path


def run_render_only(json_path: Path, render_dir: Path | None) -> Path:
    from visual.renderer import render_lyrics_frames_from_json

    if not json_path.exists():
        raise FileNotFoundError(f"Aligned JSON file not found: {json_path}")

    output_dir = render_dir if render_dir else OUTPUT_DIR / "frames" / json_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)
    saved_frames = render_lyrics_frames_from_json(json_path, output_dir)
    print(f"✅ Rendered {len(saved_frames)} lyric frames to {output_dir}")
    return output_dir


def run_animate_only(
    json_path: Path,
    animation_dir: Path | None,
    fps: int,
    visible_lines: int,
) -> Path:
    from visual.animator import render_animation_frames_from_json, AnimatorConfig

    if not json_path.exists():
        raise FileNotFoundError(f"Aligned JSON file not found: {json_path}")

    output_dir = animation_dir if animation_dir else OUTPUT_DIR / "animation_frames" / json_path.stem
    output_dir.mkdir(parents=True, exist_ok=True)

    animator_config = AnimatorConfig(fps=fps, visible_lines=visible_lines)
    saved_frames = render_animation_frames_from_json(
        json_path, output_dir, animator_config=animator_config
    )
    print(f"✅ Rendered {len(saved_frames)} animated lyric frames to {output_dir}")
    return output_dir


def run_pipeline(args: argparse.Namespace) -> None:
    if args.align_only and args.render_only:
        raise ValueError("--align-only and --render-only cannot be used together.")
    if args.align_only and args.animate_only:
        raise ValueError("--align-only and --animate-only cannot be used together.")
    if args.render_only and args.animate_only:
        raise ValueError("--render-only and --animate-only cannot be used together.")

    if args.render_only:
        json_path = resolve_render_path(args)
        run_render_only(json_path, Path(args.render_dir) if args.render_dir else None)
        return
    if args.animate_only:
        json_path = resolve_render_path(args)
        run_animate_only(
            json_path,
            Path(args.animation_dir) if args.animation_dir else None,
            args.fps,
            args.visible_lines,
        )
        return

    song_path, lyrics_path, output_path = resolve_paths(args)

    if not song_path.exists():
        raise FileNotFoundError(f"Song/audio file not found: {song_path}")
    if not lyrics_path.exists():
        raise FileNotFoundError(f"Lyrics file not found: {lyrics_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Phase 1+ default: align lyrics to vocals and export JSON
    if args.align_only or output_path.suffix.lower() == ".json":
        result = run_align_pipeline(song_path, lyrics_path, output_path, args.language)
        print(f"✅ Synced lyrics saved to {result}")
        return

    raise NotImplementedError(
        "Full karaoke mp4 export is planned for Phase 5. "
        "Use --align-only or an .json output path for now."
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        run_pipeline(args)
    except Exception as e:
        print(f"❌ Pipeline failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
