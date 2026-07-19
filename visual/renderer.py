from dataclasses import dataclass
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
    RENDER_FONT_NAME,
    RENDER_FONT_PATH,
    RENDER_FONT_SIZE,
)


@dataclass
class RenderConfig:
    canvas_width: int = RENDER_CANVAS_WIDTH
    canvas_height: int = RENDER_CANVAS_HEIGHT
    bg_color: str = RENDER_BG_COLOR
    font_name: str = RENDER_FONT_NAME
    font_path: str | Path | None = RENDER_FONT_PATH
    font_size: int = RENDER_FONT_SIZE
    color_inactive: str = RENDER_COLOR_INACTIVE
    color_active: str = RENDER_COLOR_ACTIVE
    color_highlight: str = RENDER_COLOR_HIGHLIGHT
    line_spacing_ratio: float = 1.4

    def load_font(self) -> ImageFont.FreeTypeFont:
        if self.font_path:
            try:
                return ImageFont.truetype(str(self.font_path), self.font_size)
            except Exception:
                pass

        try:
            return ImageFont.truetype(self.font_name, self.font_size)
        except Exception:
            return ImageFont.load_default()


def _draw_centered_text(draw: ImageDraw.Draw, text: str, font: ImageFont.FreeTypeFont, x: int, y: int, fill: str):
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    draw.text((x - text_w / 2, y - text_h / 2), text, font=font, fill=fill)


def render_lyric_frame(
    state: dict[str, Any],
    config: RenderConfig | None = None,
) -> Image.Image:
    """Render a single karaoke lyric frame.

    Args:
        state: {
            "visible_lines": ["line 1", "line 2"],
            "active_line_index": 0,
            "highlight_progress": 0.0,
        }
    """
    config = config or RenderConfig()
    image = Image.new("RGB", (config.canvas_width, config.canvas_height), config.bg_color)
    draw = ImageDraw.Draw(image)
    font = config.load_font()

    line_spacing = int(config.font_size * config.line_spacing_ratio)
    center_x = config.canvas_width // 2
    base_y = config.canvas_height // 2 - (len(state["visible_lines"]) - 1) * line_spacing // 2

    for idx, line in enumerate(state["visible_lines"]):
        y = base_y + idx * line_spacing
        if idx == state["active_line_index"]:
            draw.text((center_x, y), line, font=font, fill=config.color_inactive, anchor="mm")
            progress_width = _get_text_width(line, font) * state["highlight_progress"]
            highlight_mask = Image.new("RGBA", (config.canvas_width, config.canvas_height), (0, 0, 0, 0))
            mask_draw = ImageDraw.Draw(highlight_mask)
            mask_draw.rectangle(
                [
                    (center_x - _get_text_width(line, font) / 2, y - config.font_size / 2),
                    (center_x - _get_text_width(line, font) / 2 + progress_width, y + config.font_size / 2),
                ],
                fill=config.color_highlight,
            )
            image = Image.alpha_composite(image.convert("RGBA"), highlight_mask).convert("RGB")
            draw.text((center_x, y), line, font=font, fill=config.color_active, anchor="mm")
        else:
            _draw_centered_text(draw, line, font, center_x, y, fill=config.color_inactive)

    return image


def _get_text_width(text: str, font: ImageFont.FreeTypeFont) -> int:
    return font.getbbox(text)[2] - font.getbbox(text)[0]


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
        state = {
            "visible_lines": [line.get("text", "")],
            "active_line_index": 0,
            "highlight_progress": 0.0,
        }
        image = render_lyric_frame(state, config=config)
        frame_name = f"frame_{idx:03d}_line_{line.get('line_number', idx):03d}.png"
        frame_path = output_dir / frame_name
        save_frame(image, frame_path)
        saved_frames.append(frame_path)

    return saved_frames
