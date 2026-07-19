import argparse
import sys
from pathlib import Path
from utils.config import DEFAULT_LANGUAGE, OUTPUT_DIR, VOCALS_DIR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="KaraokeMaker — generate synced lyrics and karaoke video from a song."
    )
    parser.add_argument(
        "--youtube",
        help="YouTube URL — downloads audio, separates stems, and runs the pipeline.",
    )
    parser.add_argument(
        "--song",
        help="Path to source audio (full mix; stems are separated automatically for mp4).",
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
        help="Path to raw lyrics text file (optional; transcribes audio when omitted).",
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
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Re-run stem separation even when cached vocals/instrumental exist.",
    )
    return parser


def resolve_output_path(args: argparse.Namespace, track_stem: str) -> Path:
    """Resolve the output JSON or mp4 path from CLI args."""
    if args.output:
        return Path(args.output)
    if args.align_only:
        return OUTPUT_DIR / f"{track_stem}.json"
    if args.youtube:
        return OUTPUT_DIR / f"{track_stem}_karaoke.mp4"
    return OUTPUT_DIR / f"{track_stem}.json"


def resolve_vocals_and_instrumental(
    args: argparse.Namespace,
    *,
    need_instrumental: bool,
) -> tuple[Path, Path | None]:
    """Resolve vocals (for alignment) and optional instrumental (for mp4 muxing)."""
    from audio.separator import separate_audio
    from utils.youtube_downloader import download_audio

    if args.youtube and args.song:
        raise ValueError("Use only one of --youtube and --song.")

    if args.vocals:
        vocals = Path(args.vocals)
        if args.instrumental:
            return vocals, Path(args.instrumental)
        if need_instrumental:
            _, instrumental = resolve_stems_for_output(
                vocals,
                vocals,
                args.instrumental,
            )
            return vocals, instrumental
        return vocals, None

    if args.youtube:
        source = download_audio(args.youtube)
        stems = separate_audio(str(source), force=args.no_cache)
        vocals = Path(stems["vocals"])
        instrumental = Path(stems["instrumental"]) if need_instrumental else None
        return vocals, instrumental

    if args.song:
        source = Path(args.song)
        if not source.exists():
            raise FileNotFoundError(f"Song/audio file not found: {source}")
        if need_instrumental:
            stems = separate_audio(str(source), force=args.no_cache)
            return Path(stems["vocals"]), Path(stems["instrumental"])
        return source, None

    vocals = VOCALS_DIR / "silsile.mp3"
    if need_instrumental:
        _, instrumental = resolve_stems_for_output(vocals, vocals, args.instrumental)
        return vocals, instrumental
    return vocals, None


def resolve_stems_for_output(
    song_path: Path,
    vocals_path: Path,
    instrumental_path: str | None,
) -> tuple[Path, Path]:
    """Resolve vocal and instrumental stems for final karaoke mp4.
    
    If --instrumental is provided, use it directly.
    Otherwise, look for stems in the standard cache location.
    
    Returns:
        (vocals_path, instrumental_path) as resolved Paths
    
    Raises:
        FileNotFoundError: If either stem is missing
    """
    from audio.separator import cached_stem_paths
    
    # If instrumental provided explicitly, use it and assume vocals are the input
    if instrumental_path:
        return vocals_path, Path(instrumental_path)
    
    # Otherwise, look for cached stems from the vocals (or song) file
    stem_info = cached_stem_paths(str(vocals_path))
    instrumental = Path(stem_info["instrumental"])
    
    if not instrumental.exists():
        raise FileNotFoundError(
            f"Instrumental stem not found: {instrumental}\n"
            f"Phase 5 requires both vocals (for alignment) and instrumental (for final mix).\n"
            f"Provide via: --instrumental /path/to/instrumental.wav"
        )
    
    return vocals_path, instrumental


def resolve_render_path(args: argparse.Namespace) -> Path:
    """Resolve the JSON path used for render-only mode."""
    if not args.output:
        raise ValueError("--output is required when using --render-only.")
    return Path(args.output)


def run_align_pipeline(
    song_path: Path, lyrics_path: Path | None, output_path: Path, language: str
) -> Path:
    """Align or transcribe audio and write timed JSON."""
    from utils.alignment import force_align_audio
    from utils.ingestion import parse_lyrics
    from utils.json_builder import build_lyrics_json, build_lyrics_json_with_line_structure

    if lyrics_path:
        parsed = parse_lyrics(lyrics_path)
        aligned = force_align_audio(str(song_path), parsed["text"], language=language)
        build_lyrics_json_with_line_structure(
            aligned,
            parsed["lines"],
            str(output_path),
            track_name=lyrics_path.stem,
        )
    else:
        print("ℹ️  No lyrics file provided — transcribing audio.")
        aligned = force_align_audio(str(song_path), None, language=language)
        build_lyrics_json(aligned, str(output_path), track_name=song_path.stem)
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


def run_full_pipeline(
    song_path: Path,
    lyrics_path: Path | None,
    instrumental_path: Path | None,
    output_path: Path,
    language: str,
    fps: int,
    visible_lines: int,
) -> Path:
    """Full karaoke mp4 pipeline: align → animate → mux (Phase 1–5).
    
    Orchestrates the complete workflow:
    1. Parse lyrics and force-align to vocals (Phase 1–2) → JSON
    2. Render animated frames from JSON (Phase 3–4) → PNG sequence
    3. Mux frames + instrumental audio (Phase 5) → final mp4
    
    Args:
        song_path: Path to vocals stem (used for alignment)
        lyrics_path: Path to raw lyrics text file
        instrumental_path: Path to instrumental audio (for final mix)
        output_path: Path where final karaoke mp4 should be saved
        language: Language code for alignment (e.g., "hi" for Hindi)
        fps: Frame rate for animation (default 30)
        visible_lines: Number of lyric lines visible per frame (default 1)
    
    Returns:
        Path to final karaoke mp4 file
    
    Raises:
        FileNotFoundError: If inputs don't exist
        ValueError: If parameters are invalid
    """
    track_stem = lyrics_path.stem if lyrics_path else song_path.stem

    # Step 1: Align lyrics to vocals → produce timed JSON
    print(f"📍 Phase 1–2: Aligning lyrics to vocals...")
    json_path = OUTPUT_DIR / f"{track_stem}_synced.json"
    run_align_pipeline(song_path, lyrics_path, json_path, language)

    # Step 2: Animate lyrics from JSON → produce frame sequence
    print(f"📍 Phase 3–4: Rendering animated frames...")
    animation_dir = OUTPUT_DIR / "animation_frames" / track_stem
    run_animate_only(json_path, animation_dir, fps, visible_lines)
    
    # Step 3: Mux frames + instrumental audio → produce final mp4
    print(f"📍 Phase 5: Muxing video and audio...")
    from export.muxer import mux_karaoke

    _, instrumental = resolve_stems_for_output(
        song_path,
        song_path,
        str(instrumental_path) if instrumental_path else None,
    )

    final_mp4 = mux_karaoke(animation_dir, instrumental, output_path, fps=fps)
    print(f"✅ Karaoke mp4 saved to {final_mp4}")

    return final_mp4


def run_pipeline(args: argparse.Namespace) -> None:
    """Main orchestrator: route to appropriate pipeline based on CLI args."""
    # Validate mutually exclusive modes
    count = sum([
        args.align_only,
        args.render_only,
        args.animate_only,
    ])
    if count > 1:
        raise ValueError(
            "Only one of --align-only, --render-only, or --animate-only can be used."
        )

    # Handle render-only mode (static frames from existing JSON)
    if args.render_only:
        json_path = resolve_render_path(args)
        run_render_only(json_path, Path(args.render_dir) if args.render_dir else None)
        return
    
    # Handle animate-only mode (animated frames from existing JSON)
    if args.animate_only:
        json_path = resolve_render_path(args)
        run_animate_only(
            json_path,
            Path(args.animation_dir) if args.animation_dir else None,
            args.fps,
            args.visible_lines,
        )
        return

    lyrics_path = Path(args.lyrics) if args.lyrics else None
    if lyrics_path and not lyrics_path.exists():
        raise FileNotFoundError(f"Lyrics file not found: {lyrics_path}")

    default_stem = (
        lyrics_path.stem
        if lyrics_path
        else "karaoke" if args.youtube or args.song else "silsile"
    )
    output_path = resolve_output_path(args, default_stem)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Detect output format and route to appropriate pipeline
    output_suffix = output_path.suffix.lower()
    need_instrumental = output_suffix == ".mp4"
    vocals_path, instrumental_path = resolve_vocals_and_instrumental(
        args,
        need_instrumental=need_instrumental,
    )

    if not vocals_path.exists():
        raise FileNotFoundError(f"Vocals/audio file not found: {vocals_path}")

    # JSON output → align-only mode
    if args.align_only or output_suffix == ".json":
        result = run_align_pipeline(
            vocals_path, lyrics_path, output_path, args.language
        )
        print(f"✅ Synced lyrics saved to {result}")
        return

    # MP4 output → full pipeline (Phase 1–5)
    if output_suffix == ".mp4":
        run_full_pipeline(
            vocals_path,
            lyrics_path,
            instrumental_path,
            output_path,
            args.language,
            args.fps,
            args.visible_lines,
        )
        return
    
    # Unsupported output format
    raise ValueError(
        f"Unsupported output format: {output_suffix}\n"
        f"Supported: .json (alignment only), .mp4 (full pipeline)"
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        run_pipeline(args)
    except KeyboardInterrupt:
        print("\n⚠️  Pipeline interrupted by user.", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"❌ Pipeline failed: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
