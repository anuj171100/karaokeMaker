import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .renderer import RenderConfig, render_lyric_frame, save_frame
from utils.config import RENDER_FPS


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


def _frame_state_at_time(
    lyrics_data: list[dict[str, Any]], timestamp: float, config: AnimatorConfig
) -> dict[str, Any]:
    active_idx = _find_active_line_index(lyrics_data, timestamp)
    active_line = lyrics_data[active_idx] if lyrics_data else {}
    progress = _word_progress(active_line, timestamp)

    visible_lines = [
        lyrics_data[i].get("text", "")
        for i in range(active_idx, min(active_idx + config.visible_lines, len(lyrics_data)))
    ]

    return {
        "visible_lines": visible_lines,
        "active_line_index": 0,
        "highlight_progress": progress,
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
