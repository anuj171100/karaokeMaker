Engine that takes lyrics and song mp3/mp4 as input

Output: Karaoke mp4 file, with animated lyrics as visuals and music as audio.

## Setup

**Prerequisites**

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) on your PATH (`brew install ffmpeg` on macOS)

**Install dependencies**

```bash
pip install -r requirements.txt
```

## Usage

Run everything from the project root:

```bash
python main.py [options]
```

### Quick start — YouTube to karaoke mp4

Downloads audio, separates vocals/instrumental, aligns lyrics, renders animation, and muxes the final video:

```bash
python main.py \
  --youtube "https://www.youtube.com/watch?v=VIDEO_ID" \
  --lyrics resources/lyrics/silsile.txt \
  --output resources/output/silsile_karaoke.mp4
```

If you omit `--lyrics`, the pipeline transcribes the vocals automatically.

### Local audio file

Pass a full mix (mp3, wav, or webm). Stems are separated automatically when outputting `.mp4`:

```bash
python main.py \
  --song path/to/song.mp3 \
  --lyrics resources/lyrics/ambarsariya.txt \
  --output resources/output/ambarsariya_karaoke.mp4
```

### Pre-separated stems

If you already have vocal and instrumental stems:

```bash
python main.py \
  --vocals resources/stems/my-track/vocals.wav \
  --instrumental resources/stems/my-track/instrumental.wav \
  --lyrics resources/lyrics/my-track.txt \
  --output resources/output/my-track_karaoke.mp4
```

### Alignment only (JSON output)

Produce word-timed lyrics JSON without rendering video:

```bash
python main.py \
  --vocals resources/stems/silsile/vocals.wav \
  --lyrics resources/lyrics/silsile.txt \
  --align-only \
  --output resources/output/silsile_synced.json
```

Or simply set the output extension to `.json`:

```bash
python main.py --song path/to/song.mp3 --lyrics path/to/lyrics.txt --output synced.json
```

### Step-by-step workflow

Run individual phases when you want to inspect or tweak intermediate results:

**1. Animate from existing aligned JSON**

```bash
python main.py \
  --animate-only \
  --output resources/output/silsile_synced.json \
  --animation-dir resources/output/animation_frames/silsile \
  --fps 30 \
  --visible-lines 1
```

**2. Render static frames from JSON**

```bash
python main.py \
  --render-only \
  --output resources/output/silsile_synced.json \
  --render-dir resources/output/frames/silsile
```

### Common options

| Flag | Description |
|------|-------------|
| `--language hi` | Language code for alignment (default: `hi`) |
| `--fps 30` | Frame rate for animation |
| `--visible-lines 1` | Number of lyric lines shown per frame |
| `--no-cache` | Re-run stem separation even if cached stems exist |
| `--output PATH` | Output path (`.json` for alignment, `.mp4` for full karaoke) |

### Output locations

By default, outputs are written under `resources/output/`. Separated stems are cached in `resources/stems/`, and downloaded YouTube audio is saved to `resources/songs/`.

---

## Architecture

Layered architecture

Modules:
1. Audio Maker Module:
    - Extract music from song audio.
    - Extract vocals from song audio.
2. Visual Maker Module:
    - Parse Lyrics Module
    - Lyrics Vocals Alignment Module (segment lyrics with start and end time)
    - JSON Lyrics to visual Module
    - Animation maker (highlight shifter, linear with sentence char size / time) (Layer 2)
