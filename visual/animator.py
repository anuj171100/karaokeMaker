import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from visual.renderer import RenderConfig, render_lyric_frame, save_frame
from utils.config import OUTPUT_DIR, RENDER_FPS


@dataclass
class AnimatorConfig:
    fps: int = RENDER_FPS
    visible_lines: int = 2


def _load_lyrics_data(json_path: Path) -> list[dict[str, Any]]:
    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("lyrics_data", [])


def _line_end_time(line: dict[str, Any]) -> float:
    return float(line.get("end_timestamp", 0.0) or 0.0)


def _line_start_time(line: dict[str, Any]) -> float:
    return float(line.get("start_timestamp", 0.0) or 0.0)


def _find_active_line_index(lyrics_data: list[dict[str, Any]], timestamp: float) -> int:
    active_idx = 0
    for idx, line in enumerate(lyrics_data):
        start = _line_start_time(line)
        end = _line_end_time(line)
        if start <= timestamp <= end and end > start:
            return idx
        if start <= timestamp:
            active_idx = idx
    return active_idx


def _word_progress(line: dict[str, Any], timestamp: float) -> float:
    words = line.get("words", [])
    start = _line_start_time(line)
    end = _line_end_time(line)

    if not words or end <= start:
        if end <= start:
            return 0.0
        return max(0.0, min(1.0, (timestamp - start) / (end - start)))

    total_chars = sum(len(str(word.get("text", ""))) for word in words)
    if total_chars == 0:
        return max(0.0, min(1.0, (timestamp - start) / (end - start)))

    elapsed_chars = 0.0
    for word in words:
        word_text = str(word.get("text", ""))
        word_start = float(word.get("start", 0.0) or 0.0)
        word_end = float(word.get("end", 0.0) or 0.0)
        if timestamp < word_start:
            break
        if word_start <= timestamp <= word_end and word_end > word_start:
            progress_in_word = (timestamp - word_start) / (word_end - word_start)
            elapsed_chars += len(word_text) * progress_in_word
            return max(0.0, min(1.0, elapsed_chars / total_chars))
        elapsed_chars += len(word_text)

    return 1.0


def _split_line_text(line: dict[str, Any], timestamp: float) -> tuple[str, str]:
    text = str(line.get("text", ""))
    words = line.get("words", [])
    if not text:
        return "", ""
    if not words:
        progress = _word_progress(line, timestamp)
        split_at = int(len(text) * progress)
        return text[:split_at], text[split_at:]

    cursor = 0
    spoken_end = 0
    for word in words:
        word_text = str(word.get("text", ""))
        if not word_text:
            continue

        while cursor < len(text) and text[cursor].isspace():
            cursor += 1

        word_pos = text.find(word_text, cursor)
        if word_pos == -1:
            break

        word_start_idx = word_pos
        word_end_idx = word_pos + len(word_text)
        word_start = float(word.get("start", 0.0) or 0.0)
        word_end = float(word.get("end", 0.0) or 0.0)

        if timestamp >= word_end:
            spoken_end = word_end_idx
            cursor = word_end_idx
            continue
        if word_start <= timestamp <= word_end and word_end > word_start:
            progress_in_word = (timestamp - word_start) / (word_end - word_start)
            spoken_end = word_start_idx + int(len(word_text) * progress_in_word)
            break
        break

    return text[:spoken_end], text[spoken_end:]


def _frame_state_at_time(
    lyrics_data: list[dict[str, Any]], timestamp: float, config: AnimatorConfig
) -> dict[str, Any]:
    active_idx = _find_active_line_index(lyrics_data, timestamp)
    active_line = lyrics_data[active_idx] if lyrics_data else {}
    progress = _word_progress(active_line, timestamp)
    spoken_text, unspoken_text = _split_line_text(active_line, timestamp)

    visible_lines = [
        lyrics_data[i].get("text", "")
        for i in range(active_idx, min(active_idx + config.visible_lines, len(lyrics_data)))
    ]

    return {
        "visible_lines": visible_lines,
        "active_line_index": 0,
        "highlight_progress": progress,
        "spoken_text": spoken_text,
        "unspoken_text": unspoken_text,
    }


def _animation_duration(lyrics_data: list[dict[str, Any]]) -> float:
    if not lyrics_data:
        return 0.0
    return max(_line_end_time(line) for line in lyrics_data)


def render_animation_frames_from_json(
    json_path: Path,
    output_dir: Path,
    render_config: RenderConfig | None = None,
    animator_config: AnimatorConfig | None = None,
) -> list[Path]:
    lyrics_data = _load_lyrics_data(json_path)
    animator_config = animator_config or AnimatorConfig()
    render_config = render_config or RenderConfig()

    total_duration = _animation_duration(lyrics_data)
    if total_duration <= 0:
        raise ValueError("Aligned JSON must contain valid line timing for animation.")

    frame_count = int(total_duration * animator_config.fps) + 1
    saved_frames: list[Path] = []

    for frame_idx in range(frame_count):
        timestamp = frame_idx / animator_config.fps
        state = _frame_state_at_time(lyrics_data, timestamp, animator_config)
        image = render_lyric_frame(state, config=render_config)
        frame_name = f"anim_{frame_idx:05d}.png"
        frame_path = output_dir / frame_name
        save_frame(image, frame_path)
        saved_frames.append(frame_path)

    return saved_frames


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render animated lyric frames from an aligned JSON file."
    )
    parser.add_argument(
        "json_path",
        help="Path to aligned lyrics JSON (with lyrics_data timing).",
    )
    parser.add_argument(
        "--output-dir",
        help=(
            "Directory for animation frames "
            "(default: resources/output/animation_frames/{json_stem})"
        ),
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=RENDER_FPS,
        help=f"Animation frame rate (default: {RENDER_FPS}).",
    )
    parser.add_argument(
        "--visible-lines",
        type=int,
        default=2,
        help="Number of lyric lines visible per frame (default: 2).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Standalone CLI for testing animation against aligned JSON."""
    args = build_parser().parse_args(argv)

    json_path = Path(args.json_path)
    if not json_path.exists():
        print(f"❌ Aligned JSON file not found: {json_path}", file=sys.stderr)
        return 1

    output_dir = (
        Path(args.output_dir)
        if args.output_dir
        else OUTPUT_DIR / "animation_frames" / json_path.stem
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    animator_config = AnimatorConfig(fps=args.fps, visible_lines=args.visible_lines)

    try:
        saved_frames = render_animation_frames_from_json(
            json_path,
            output_dir,
            animator_config=animator_config,
        )
    except (ValueError, OSError) as e:
        print(f"❌ Animation failed: {e}", file=sys.stderr)
        return 1

    print(f"✅ Rendered {len(saved_frames)} animated lyric frames to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
