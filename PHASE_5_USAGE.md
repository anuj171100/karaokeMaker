# Phase 5: Export & Orchestration

## Overview

Phase 5 implements end-to-end karaoke mp4 export by orchestrating:
1. **Phase 1–2**: Lyrics alignment (vocals stem → timed JSON with word-level timing)
2. **Phase 3–4**: Animation (JSON → animated frame sequence with highlight sweep)
3. **Phase 5**: Muxing (frames + instrumental audio → final mp4)

This document covers the implementation, architecture, and usage.

---

## Architecture

### Module Structure

```
export/
├── __init__.py          # Package marker
└── muxer.py             # Muxing orchestration (frames + audio → mp4)

main.py                  # Updated with full pipeline orchestration
```

### Key Functions

#### `export.muxer.mux_karaoke()`

**Purpose**: End-to-end muxing orchestration.

```python
def mux_karaoke(
    frames_dir: Path,
    audio_path: Path,
    output_path: Path,
    fps: int = 30,
) -> Path:
    """Frames + audio → final mp4.
    
    Steps:
    1. Validate inputs (frames directory, audio file)
    2. Create silent video from frame sequence (ffmpeg)
    3. Mux video with instrumental audio (ffmpeg)
    4. Clean up intermediate files
    5. Return path to final mp4
    """
```

**Error Handling**: Raises `MuxerError` for all ffmpeg failures with diagnostic output.

---

### `main.py` Orchestration

The main pipeline now auto-detects output format:

```python
# Output as .json → align-only mode
python main.py --vocals v.wav --lyrics l.txt --output aligned.json

# Output as .mp4 → full pipeline (Phase 1–5)
python main.py --vocals v.wav --lyrics l.txt --instrumental i.wav --output karaoke.mp4
```

New function `run_full_pipeline()` chains all phases:

```python
def run_full_pipeline(
    song_path, lyrics_path, instrumental_path, output_path, 
    language, fps, visible_lines
) -> Path:
    """Phases 1–5: align → animate → mux → final mp4."""
    # Step 1: Align
    # Step 2: Animate
    # Step 3: Mux
    # Step 4: Return mp4 path
```

---

## Usage Examples

### Basic: Full Karaoke MP4

Generate a complete karaoke mp4 (audio + animated lyrics):

```bash
python main.py \
  --vocals resources/stems/silsile/vocals.wav \
  --lyrics resources/lyrics/silsile.txt \
  --instrumental resources/stems/silsile/instrumental.wav \
  --output output/silsile_karaoke.mp4 \
  --fps 30 \
  --visible-lines 1
```

**Output**: `output/silsile_karaoke.mp4` — ready to play with animated Hindi lyrics!

---

### Intermediate: Alignment → JSON (inspect before full export)

If you want to inspect or edit alignment before rendering:

```bash
python main.py \
  --vocals resources/stems/silsile/vocals.wav \
  --lyrics resources/lyrics/silsile.txt \
  --output output/synced.json \
  --language hi
```

**Output**: `output/synced.json` — word-level timed lyrics (valid for later --animate-only).

---

### Per-Phase: Modular Workflow

#### Phase 3–4 Only (animate existing JSON):

```bash
python main.py \
  --animate-only \
  --output output/synced.json \
  --animation-dir output/animation_frames/ \
  --fps 30 \
  --visible-lines 1
```

#### Phase 5 Only (mux pre-rendered frames):

Manual muxing (if you already have frames + audio):

```python
from pathlib import Path
from export.muxer import mux_karaoke

frames_dir = Path("output/animation_frames/silsile")
audio = Path("resources/stems/silsile/instrumental.wav")
output = Path("output/silsile_karaoke.mp4")

mux_karaoke(frames_dir, audio, output, fps=30)
```

---

## Implementation Details

### `export/muxer.py` Components

#### 1. **Input Validation** (`validate_inputs`)

```python
def validate_inputs(frames_dir, audio_path, fps):
    # Check frames directory exists
    # Check frame files (anim_00000.png, etc.)
    # Check audio file exists
    # Check fps > 0
```

**Error Messages**: Specific, actionable guidance for missing files.

---

#### 2. **Video Creation** (`create_video_from_frames`)

Uses ffmpeg to convert PNG sequence → mp4 (video-only):

```bash
ffmpeg -framerate 30 -i anim_%05d.png \
  -pix_fmt yuv420p -c:v libx264 -preset medium -crf 23 \
  video.mp4
```

**Settings**:
- `-framerate 30`: Input frame rate (syncs with animator fps)
- `-pix_fmt yuv420p`: H.264 standard (compatible with all players)
- `-preset medium`: Balance speed vs. quality
- `-crf 23`: Quality (0=best, 51=worst; 23 is sensible default)

---

#### 3. **Audio Muxing** (`mux_video_and_audio`)

Combines silent video + instrumental audio into final mp4:

```bash
ffmpeg -i video.mp4 -i instrumental.wav \
  -c:v copy -c:a aac -shortest \
  karaoke.mp4
```

**Settings**:
- `-c:v copy`: Skip re-encoding video (fast, preserves quality)
- `-c:a aac`: Encode audio as AAC (widely compatible)
- `-shortest`: Trim to shorter stream (handles sync mismatches)

---

### Error Handling

All errors inherit from `MuxerError` with diagnostic output:

```python
try:
    mux_karaoke(frames_dir, audio_path, output_path)
except MuxerError as e:
    print(e)  # "Failed to create video from frames. Command: ffmpeg ... Error: ..."
except FileNotFoundError as e:
    print(e)  # "Frames directory not found: ..."
```

---

## Maintainability & Testing

### Code Organization

- **Single Responsibility**: Each function does one thing
  - `validate_inputs`: Validation only
  - `create_video_from_frames`: Frame→video only
  - `mux_video_and_audio`: Video+audio→mp4 only
  - `mux_karaoke`: Orchestration only (chains the above)

- **Testability**: Functions accept Path objects, no hidden state
- **Documentation**: Comprehensive docstrings with examples and error cases

### Key Decisions

1. **Intermediate file cleanup**: Video-only mp4 deleted after muxing (saves disk space)
2. **FFmpeg dependency**: No wrapper libraries; direct subprocess calls for transparency
3. **Quality defaults**: CRF 23 is good for 1080p karaoke (balance quality/size)

---

## Common Issues & Solutions

### Issue: "ffmpeg not found"

**Cause**: FFmpeg not installed or not on PATH.

**Solution**:
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Verify
which ffmpeg
```

---

### Issue: "No animation frames found in..."

**Cause**: Animator didn't run, or output directory is wrong.

**Solution**:
1. Ensure `--animate-only` mode ran successfully first
2. Check frame directory has `anim_00000.png`, etc.

```bash
ls -la resources/output/animation_frames/silsile/ | head -20
```

---

### Issue: Audio/video desync

**Cause**: Frame rate mismatch (animator fps ≠ muxer fps).

**Solution**: Ensure `--fps` is consistent across commands:

```bash
# Must match
python main.py --animate-only --fps 30  # ← animator fps
mux_karaoke(..., fps=30)                 # ← muxer fps
```

---

### Issue: Large mp4 size

**Cause**: Encoder quality too high, or frame resolution high.

**Solution**: Adjust quality/resolution in config.py:

```python
# Lower quality (faster, smaller file)
RENDER_CANVAS_WIDTH = 1280   # was 1920
RENDER_CANVAS_HEIGHT = 720   # was 1080
# In mux_karaoke: fps=15 for slower motion
```

---

## Dependencies

Phase 5 requires:
- **ffmpeg** (system package; used via subprocess)
- Python 3.10+ (type hints with `Path | None`)

No new Python packages needed (subprocess is stdlib).

---

## Future Enhancements

1. **GPU Encoding**: Use NVIDIA NVENC / AMD VCE for faster muxing
   ```bash
   -c:v hevc_nvenc  # NVIDIA
   -c:v hevc_amf    # AMD
   ```

2. **Bitrate Control**: Instead of CRF, allow explicit bitrate:
   ```python
   # Add param: bitrate="5000k" for 5 Mbps
   ```

3. **Audio Normalization**: Prevent clipping when mixing
   ```bash
   -filter:a "volume=0.9"
   ```

4. **Batch Processing**: Process multiple songs in parallel

5. **Preview Mode**: Generate 30s clip for preview before full export

---

## Testing Checklist

- [ ] Full pipeline (align → animate → mux) produces valid mp4
- [ ] Audio and video sync (play in VLC, check lip-sync)
- [ ] Highlight animation smooth (no jitter, correct timing)
- [ ] Hindi/Devanagari text renders correctly
- [ ] Long songs don't run out of memory (1hr+ duration)
- [ ] Error messages are actionable (user can fix issues)

---

## Summary

Phase 5 completes the karaoke pipeline by:
- **Cleanly separating concerns**: muxer.py handles only video/audio combining
- **Maintaining compatibility**: Works with existing Phase 1–4 outputs
- **Providing clear error messages**: Users know what went wrong and how to fix it
- **Keeping maintainability**: Small, focused functions with docstrings

The full pipeline is now ready for end-to-end testing! 🎉

---

**Next Steps**:
1. Test full pipeline on silsile (or another test song)
2. Verify audio/video sync, highlight animation, text rendering
3. Document any issues in Phase 6 (polish)
4. Add batch processing, preview mode, manual timestamp editing as needed
