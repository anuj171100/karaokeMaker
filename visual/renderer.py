from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from utils.config import (
    RENDER_BG_COLOR,
    RENDER_CANVAS_HEIGHT,
    RENDER_CANVAS_WIDTH,
    RENDER_COLOR_ACTIVE,
    RENDER_COLOR_HIGHLIGHT,
    RENDER_COLOR_INACTIVE,
    RENDER_COLOR_SPOKEN,
    RENDER_COLOR_SPOKEN_STROKE,
    RENDER_COLOR_UNSPOKEN,
    RENDER_FONT_NAME,
    RENDER_FONT_PATH,
    RENDER_FONT_SIZE,
    RENDER_SPOKEN_STROKE_WIDTH,
)

_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)


@dataclass
class RenderConfig:
    canvas_width: int = RENDER_CANVAS_WIDTH
    canvas_height: int = RENDER_CANVAS_HEIGHT
    bg_color: str = RENDER_BG_COLOR
    font_name: str = RENDER_FONT_NAME
    font_path: str | Path | None = RENDER_FONT_PATH
    font_size: int = RENDER_FONT_SIZE
    color_unspoken: str = RENDER_COLOR_UNSPOKEN
    color_spoken: str = RENDER_COLOR_SPOKEN
    color_spoken_stroke: str = RENDER_COLOR_SPOKEN_STROKE
    spoken_stroke_width: int = RENDER_SPOKEN_STROKE_WIDTH
    color_inactive: str = RENDER_COLOR_INACTIVE
    color_active: str = RENDER_COLOR_ACTIVE
    color_highlight: str = RENDER_COLOR_HIGHLIGHT
    line_spacing_ratio: float = 1.4
    font_candidates: tuple[str | Path, ...] = field(default_factory=lambda: _FONT_CANDIDATES)

    def load_font(self) -> ImageFont.FreeTypeFont:
        candidates: list[str | Path] = []
        if self.font_path:
            candidates.append(self.font_path)
        candidates.extend(self.font_candidates)
        candidates.append(self.font_name)

        for candidate in candidates:
            path = Path(candidate)
            if path.is_file():
                try:
                    return ImageFont.truetype(str(path), self.font_size)
                except OSError:
                    continue
            try:
                return ImageFont.truetype(str(candidate), self.font_size)
            except OSError:
                continue

        raise RuntimeError(
            "No usable font found. Install a system font or set RENDER_FONT_PATH in utils/config.py."
        )


def _get_text_width(text: str, font: ImageFont.FreeTypeFont) -> float:
    if not text:
        return 0.0
    return font.getlength(text)


def _draw_karaoke_line(
    draw: ImageDraw.ImageDraw,
    center_x: int,
    y: int,
    spoken: str,
    unspoken: str,
    font: ImageFont.FreeTypeFont,
    config: RenderConfig,
) -> None:
    spoken = spoken or ""
    unspoken = unspoken or ""
    full_text = spoken + unspoken
    if not full_text:
        return

    full_width = _get_text_width(full_text, font)
    x = center_x - full_width / 2

    if spoken:
        draw.text(
            (x, y),
            spoken,
            font=font,
            fill=config.color_spoken,
            anchor="lm",
            stroke_width=config.spoken_stroke_width,
            stroke_fill=config.color_spoken_stroke,
        )
        x += _get_text_width(spoken, font)

    if unspoken:
        draw.text(
            (x, y),
            unspoken,
            font=font,
            fill=config.color_unspoken,
            anchor="lm",
        )


def _draw_karaoke_line_smooth(
    image: Image.Image,
    center_x: float,
    y: float,
    text: str,
    progress: float,
    font: ImageFont.FreeTypeFont,
    config: RenderConfig,
) -> None:
    if not text:
        return

    progress = max(0.0, min(1.0, progress))
    full_width = _get_text_width(text, font)
    x = center_x - full_width / 2

    draw = ImageDraw.Draw(image)
    draw.text((x, y), text, font=font, fill=config.color_unspoken, anchor="lm")

    if progress <= 0:
        return

    highlight_width = full_width * progress
    bbox = font.getbbox(text)
    text_height = bbox[3] - bbox[1]
    pad = config.spoken_stroke_width + 4

    layer_w = int(full_width + pad * 2) + 1
    layer_h = int(text_height + pad * 2) + 1
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    layer_draw = ImageDraw.Draw(layer)
    layer_draw.text(
        (pad, layer_h / 2),
        text,
        font=font,
        fill=config.color_spoken,
        anchor="lm",
        stroke_width=config.spoken_stroke_width,
        stroke_fill=config.color_spoken_stroke,
    )

    clip_w = min(int(highlight_width + pad + 0.5), layer_w)
    if clip_w <= 0:
        return

    clipped = layer.crop((0, 0, clip_w, layer_h))
    paste_x = int(x - pad)
    paste_y = int(y - layer_h / 2)
    image.paste(clipped, (paste_x, paste_y), clipped)


def render_lyric_frame(
    state: dict[str, Any],
    config: RenderConfig | None = None,
) -> Image.Image:
    """Render a single karaoke lyric frame.

    Args:
        state: {
            "visible_lines": ["line 1", "line 2"],
            "active_line_index": 0,
            "highlight_progress": 0.0,        # preferred for animation (smooth pixel sweep)
            "spoken_text": "Paas aane ",      # optional, discrete split (static previews)
            "unspoken_text": "ko mere",       # optional, discrete split (static previews)
        }
    """
    config = config or RenderConfig()
    image = Image.new("RGB", (config.canvas_width, config.canvas_height), config.bg_color)
    draw = ImageDraw.Draw(image)
    font = config.load_font()

    visible_lines = state.get("visible_lines", [])
    active_idx = state.get("active_line_index", 0)
    line_spacing = int(config.font_size * config.line_spacing_ratio)
    center_x = config.canvas_width // 2
    base_y = config.canvas_height // 2 - (len(visible_lines) - 1) * line_spacing // 2

    for idx, line in enumerate(visible_lines):
        y = base_y + idx * line_spacing
        if idx == active_idx:
            spoken = state.get("spoken_text")
            unspoken = state.get("unspoken_text")
            if spoken is not None or unspoken is not None:
                _draw_karaoke_line(draw, center_x, y, spoken or "", unspoken or "", font, config)
            else:
                _draw_karaoke_line_smooth(
                    image, center_x, y, line, state.get("highlight_progress", 0.0), font, config
                )
        else:
            draw.text((center_x, y), line, font=font, fill=config.color_inactive, anchor="mm")

    return image


def save_frame(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")


def render_lyrics_frames_from_json(
    json_path: Path,
    output_dir: Path,
    config: RenderConfig | None = None,
) -> list[Path]:
    """Render one static frame per original lyric line."""
    import json

    with json_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    lyrics_data = data.get("lyrics_data", [])
    saved_frames: list[Path] = []
    config = config or RenderConfig()

    for idx, line in enumerate(lyrics_data, start=1):
        line_text = line.get("text", "")
        state = {
            "visible_lines": [line_text],
            "active_line_index": 0,
            "highlight_progress": 0.0,
            "spoken_text": "",
            "unspoken_text": line_text,
        }
        image = render_lyric_frame(state, config=config)
        frame_name = f"frame_{idx:03d}_line_{line.get('line_number', idx):03d}.png"
        frame_path = output_dir / frame_name
        save_frame(image, frame_path)
        saved_frames.append(frame_path)

    return saved_frames
