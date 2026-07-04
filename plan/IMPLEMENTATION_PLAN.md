# KaraokeMaker — Implementation Plan

This document maps the README modules to a concrete, phased implementation plan, building on the existing codebase.

## Current Baseline

You already have the middle of the **Visual Maker** chain:

```
parse_lyrics → force_align_audio → build_lyrics_json
```

That produces line-level timed JSON. The README's end goal — **karaoke mp4 (animated lyrics + music audio)** — still needs the Audio Maker layer, word-level timing, rendering, and muxing.

---

## Target Pipeline

```mermaid
flowchart LR
    subgraph inputs [Inputs]
        S[Song mp3/mp4]
        L[Lyrics txt]
    end

    subgraph audio [1. Audio Maker]
        A1[Extract vocals]
        A2[Extract instrumental]
    end

    subgraph visual [2. Visual Maker]
        V1[Parse lyrics]
        V2[Align lyrics to vocals]
        V3[Build timed JSON]
        V4[Render lyric frames]
        V5[Animate highlight]
    end

    subgraph output [Output]
        O[Karaoke mp4]
    end

    S --> A1
    S --> A2
    L --> V1
    A1 --> V2
    V1 --> V2
    V2 --> V3
    V3 --> V4
    V4 --> V5
    V5 --> O
    A2 --> O
```

---

## Proposed Project Structure

```
karaokeMaker/
├── main.py                      # orchestrator CLI
├── config.py                    # paths, fonts, colors, resolution
├── requirements.txt
│
├── audio/
│   ├── __init__.py
│   └── separator.py             # Module 1: music + vocals extraction
│
├── visual/
│   ├── __init__.py
│   ├── ingestion.py             # move from root (Parse Lyrics)
│   ├── alignment.py             # move from root (Alignment)
│   ├── json_builder.py          # move from root (JSON builder)
│   ├── renderer.py              # JSON → frames / video layer
│   └── animator.py              # highlight shifter logic
│
├── export/
│   ├── __init__.py
│   └── muxer.py                 # combine visual mp4 + instrumental audio
│
├── schemas/
│   └── lyrics_sync.schema.json  # contract between alignment & render
│
└── resources/
    ├── songs/
    ├── lyrics/
    ├── stems/                   # separated vocals + instrumental
    └── output/
```

Keep the refactor minimal at first: new modules can wrap existing root files until you're ready to move them.

---

## Module-by-Module Plan

### Module 1: Audio Maker

**README responsibility:** extract music and vocals from the source song.

| Step | Work | Suggested tool | Output |
|------|------|----------------|--------|
| 1.1 | Accept mp3/mp4 input | `ffmpeg` (demux audio if mp4) | `resources/stems/{track}/source.wav` |
| 1.2 | Separate stems | `spleeter` (2stems model) | `vocals.wav`, `accompaniment.wav` |
| 1.3 | Normalize format | `ffmpeg` | 44.1kHz stereo wav for downstream |


**Interface:**

```python
def separate_audio(source_path: str, output_dir: str) -> dict:
    return {
        "vocals": ".../vocals.wav",
        "instrumental": ".../instrumental.wav",
    }
```

**Acceptance criteria:**

- Given a full mix mp3, produce clean-ish vocals + instrumental stems.
- Vocals stem feeds alignment; instrumental feeds final karaoke audio.

**Notes:**

- Separation quality matters less for alignment than for final playback — instrumental is what users hear.
- Cache stems per song so re-runs skip separation.

---

### Module 2a: Parse Lyrics *(mostly done)*

**README responsibility:** read raw lyrics.

| Step | Work | Status |
|------|------|--------|
| 2a.1 | Read txt, preserve line breaks | Done in `ingestion.py` |
| 2a.2 | Return both formats | **Add:** line list + joined string |

**Enhancement (small but important):**

```python
def parse_lyrics(path) -> dict:
    return {
        "lines": ["line 1", "line 2", ...],   # for display
        "text": "line 1 line 2 ...",            # for aligner
    }
```

Line breaks define on-screen lyric blocks; the aligner still gets one string (or line-by-line segments if you switch strategies).

---

### Module 2b: Lyrics–Vocals Alignment *(partially done)*

**README responsibility:** segment lyrics with start/end times.

| Step | Work | Status |
|------|------|--------|
| 2b.1 | Force-align lyrics to vocals | Done via `stable-ts` |
| 2b.2 | Line-level timestamps | Done in `json_builder.py` |
| 2b.3 | **Word-level timestamps** | **Missing — required for highlight animation** |
| 2b.4 | Map aligned segments back to original line breaks | **Missing** |

**Critical gap:** README mentions a highlight that shifts through characters over time. That needs **word- or char-level** timing, not just line start/end.

**Enhancement:**

```python
def force_align_audio(audio_path, lyrics_text, language="hi") -> AlignedResult:
    # stable-ts returns segment.words with start/end per word
    ...
```

**JSON schema extension:**

```json
{
  "line_number": 1,
  "text": "tum hi ho",
  "start_timestamp": 12.40,
  "end_timestamp": 15.80,
  "words": [
    { "text": "tum", "start": 12.40, "end": 13.10 },
    { "text": "hi",  "start": 13.10, "end": 13.80 },
    { "text": "ho",  "start": 13.80, "end": 15.80 }
  ]
}
```

**Acceptance criteria:**

- Every displayed line has start/end.
- Every word in a line has start/end within that line.
- Hindi/devanagari text preserved (`ensure_ascii=False` — already handled).

---

### Module 2c: JSON Lyrics → Visual

**README responsibility:** turn timed JSON into visual representation.

This is the bridge from data to pixels. Split into two sub-steps:

| Step | Work | Tooling |
|------|------|---------|
| 2c.1 | Layout engine: position lines on screen | `Pillow` or `opencv-python` |
| 2c.2 | Style system: font, size, color, shadow | config-driven |
| 2c.3 | Per-frame state: which line is active, highlight position | consumed by animator |

**Interface:**

```python
def render_lyric_frame(state: LyricFrameState, canvas_size=(1920, 1080)) -> Image:
    """
    state = {
      "visible_lines": [...],      # e.g. current + next line
      "active_line_index": 0,
      "highlight_progress": 0.62,  # 0.0–1.0 through active line
    }
    """
```

**Visual rules to decide early:**

- How many lines visible at once (1, 2, or rolling window)?
- Centered vs bottom-third (standard karaoke)?
- Inactive line color vs active line color?

**Acceptance criteria:**

- Static frame for a given timestamp looks correct (no animation yet).
- Text fits within safe margins; long lines wrap predictably.

---

### Module 2d: Animation Maker (Layer 2)

**README responsibility:** highlight shifter, linear with sentence char size / time.

This is the karaoke sweep effect.

| Step | Work |
|------|------|
| 2d.1 | Compute highlight progress from word timestamps |
| 2d.2 | Render partial fill / color shift across active line |
| 2d.3 | Generate frame sequence or direct video writer |

**Highlight algorithm (word-based, recommended):**

```python
def highlight_progress_at(t: float, words: list) -> float:
    # find active word at time t
    # progress = cumulative chars before active word + partial within word
    total_chars = sum(len(w["text"]) for w in words)
    ...
    return progress  # 0.0 to 1.0
```

**Char-linear fallback** (if word alignment is noisy):

```python
progress = (t - line_start) / (line_end - line_start)
highlight_index = int(progress * len(line_text))
```

**Rendering approach (pick one):**

| Approach | Pros | Cons |
|----------|------|------|
| **A. Frame loop → ffmpeg** | Simple, full control | Slower, large temp disk use |
| **B. OpenCV `VideoWriter`** | Fast enough for 1080p | Less typographic control |
| **C. MoviePy + Pillow** | Good for prototyping | Heavier dependency |

**Recommendation:** Start with **Pillow frames + ffmpeg** (`libx264`, 30fps). Good balance for Hindi text rendering.

**Acceptance criteria:**

- Highlight moves smoothly through the active line in sync with vocals.
- No drift vs JSON timestamps over a full song.

---

### Final Export: Mux Audio + Video

Not named in README but required for the stated output.

| Step | Work |
|------|------|
| E.1 | Write silent lyric video from animator |
| E.2 | Mux with instrumental track | `ffmpeg -i video.mp4 -i instrumental.wav -c:v copy -c:a aac` |
| E.3 | Trim/pad to match shorter stream |

**Interface:**

```python
def mux_karaoke(video_path: str, audio_path: str, output_path: str) -> str
```

---

## Phased Delivery

### Phase 0 — Foundation (completed)

- `requirements.txt` with core dependencies (`stable-ts`, `demucs` or `audio-separator`, `Pillow`, `ffmpeg-python`)
- `config.py` and CLI args in `main.py`
- JSON schema defined with word-level fields

### Phase 1 — Audio Maker (✅ completed)

**Status:** Pre-separated vocals via `--vocals` flag working.

- `audio/separator.py` provides helper functions for cached stem paths
- `main.py` accepts `--vocals` and `--instrumental` arguments
- Tested: `python main.py --vocals vocals.wav --lyrics resources/lyrics/silsile.txt --output output.json --align-only` ✅
- Output: aligned JSON with word-level timing + 17 segments

**Next:** Phase 2 upgrades the alignment to preserve original lyric line structure.

### Phase 2 — Alignment upgrade (✅ implemented, needs testing)

**Status:** Line-structure preservation code complete.

- Added `build_lyrics_json_with_line_structure()` to `json_builder.py` that maps aligned segments to original lyric lines
- Uses `SequenceMatcher` to intelligently match aligned segments to original lines
- `main.py` now calls the new function automatically (Phase 2 active)
- Implementation: Groups word-level timing by original line, preserving display structure

**Next:** Test on silsile and move to Phase 3 (visual rendering).

### Phase 3 — Static visual render (2–3 days)

- Implement `visual/renderer.py`
- Render one frame per line timestamp (no highlight yet)
- Verify Hindi font rendering (bundle a Devanagari-capable font)

### Phase 4 — Animation (3–4 days)

- Implement `visual/animator.py` with highlight shifter
- Generate full lyric video at 30fps
- Tune colors, font size, line layout

### Phase 5 — Export & orchestration (1–2 days)

- Implement `export/muxer.py`
- Single command: `python main.py --song X --lyrics Y --output Z.mp4`
- End-to-end test on one song

### Phase 6 — Polish (ongoing)

- Batch processing
- Preview mode (30s clip)
- Manual timestamp correction UI (optional)
- GPU acceleration for separation/alignment

---

## Suggested `main.py` Orchestration

```python
def run_pipeline(song_path, lyrics_path, output_path, language="hi"):
    stems = separate_audio(song_path, output_dir)
    parsed = parse_lyrics(lyrics_path)
    aligned = force_align_audio(stems["vocals"], parsed["text"], language)
    json_path = build_lyrics_json(aligned, parsed["lines"])
    video_path = animate_lyrics(json_path)
    mux_karaoke(video_path, stems["instrumental"], output_path)
```

---

## Key Decisions to Make Before Phase 3

1. **Line display:** one line at a time vs two-line rolling window?
2. **Highlight style:** left-to-right color fill vs underline vs background wipe?
3. **Resolution:** 1080p default?
4. **Font:** which Devanagari font for Hindi (e.g. Noto Sans Devanagari)?
5. **Alignment granularity:** word-level (preferred) vs char-linear fallback?

---

## Dependencies (starter `requirements.txt`)

```
stable-ts
torch
Pillow
ffmpeg-python
opencv-python            # optional, for VideoWriter path
```

System dependency: **ffmpeg** installed on PATH.


---

## Risk Notes

| Risk | Mitigation |
|------|------------|
| Hindi word alignment errors | Allow manual JSON edit; char-linear fallback |
| Stem separation artifacts | Use instrumental only for output; vocals only for alignment |
| Long songs = many frames | Render at 30fps; consider 720p for dev |
| stable-ts loads model each run | Cache model singleton in `alignment.py` |

---

## Summary Mapping

| README module | Implementation | Phase |
|---------------|----------------|-------|
| Extract music | `audio/separator.py` → instrumental stem | 1 |
| Extract vocals | `audio/separator.py` → vocals stem | 1 |
| Parse Lyrics | `visual/ingestion.py` (+ line list) | 0 |
| Lyrics–Vocals Alignment | `visual/alignment.py` (+ word timing) | 2 |
| JSON Lyrics to visual | `visual/renderer.py` | 3 |
| Animation maker | `visual/animator.py` | 4 |
| *(implicit)* Final mp4 | `export/muxer.py` | 5 |

The highest-leverage next step is **Phase 1 + Phase 2 together**: auto-generate vocals from any song, then extend JSON to word-level timing so the animation module has something precise to drive the highlight.
