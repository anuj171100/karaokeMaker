import json
from difflib import SequenceMatcher


def _normalize_word(word: str) -> str:
    return word.strip().lower().rstrip(".,!?;:'\"")


def _flatten_aligned_words(aligned_segments: list) -> list[dict]:
    words = []
    for seg_idx, seg in enumerate(aligned_segments):
        if getattr(seg, "words", None):
            for word in seg.words:
                text = word.word.strip()
                if text:
                    words.append(
                        {
                            "text": text,
                            "start": word.start,
                            "end": word.end,
                            "seg_idx": seg_idx,
                        }
                    )
    return words


def _find_line_word_match(
    original_line: str,
    aligned_words: list[dict],
    start_idx: int = 0,
    *,
    match_threshold: float = 0.7,
) -> tuple[int, int]:
    """Find a forward contiguous span of aligned words matching a lyric line.

    Returns: (start_word_idx, end_word_idx) or (-1, -1) if not found.
    """
    original_tokens = [_normalize_word(word) for word in original_line.split()]
    if not original_tokens:
        return -1, -1

    target_len = len(original_tokens)
    max_window = target_len + 2
    best_match_ratio = 0
    best_start = -1
    best_end = -1

    for win_start in range(start_idx, len(aligned_words)):
        win_limit = min(win_start + max_window, len(aligned_words))
        for win_end in range(win_start, win_limit):
            window_tokens = [
                _normalize_word(aligned_words[i]["text"])
                for i in range(win_start, win_end + 1)
            ]
            matcher = SequenceMatcher(None, original_tokens, window_tokens)
            ratio = matcher.ratio()

            if ratio > best_match_ratio:
                best_match_ratio = ratio
                best_start = win_start
                best_end = win_end

    if best_match_ratio >= match_threshold:
        return best_start, best_end
    return -1, -1


def build_lyrics_json_with_line_structure(
    aligned_result,
    original_lyrics_lines: list[str],
    output_file="lyrics_sync.json",
    track_name: str = "Karaoke Track",
):
    """Build JSON preserving original lyric line structure (Phase 2)."""
    final_data = {
        "metadata": {
            "track_name": track_name,
            "total_lines": len(original_lyrics_lines),
        },
        "lyrics_data": [],
    }

    aligned_segments = list(aligned_result.segments)
    aligned_words = _flatten_aligned_words(aligned_segments)
    cursor = 0
    matched_lines = 0

    for line_number, original_line in enumerate(original_lyrics_lines, 1):
        start_idx, end_idx = _find_line_word_match(
            original_line, aligned_words, cursor
        )

        if start_idx == -1:
            line_data = {
                "line_number": line_number,
                "text": original_line.strip(),
                "start_timestamp": None,
                "end_timestamp": None,
                "words": [],
            }
        else:
            matched_words = aligned_words[start_idx : end_idx + 1]
            words = [
                {
                    "text": word["text"],
                    "start": round(word["start"], 2),
                    "end": round(word["end"], 2),
                }
                for word in matched_words
            ]
            line_data = {
                "line_number": line_number,
                "text": original_line.strip(),
                "start_timestamp": round(matched_words[0]["start"], 2),
                "end_timestamp": round(matched_words[-1]["end"], 2),
                "words": words,
            }
            cursor = end_idx + 1
            matched_lines += 1

        final_data["lyrics_data"].append(line_data)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"✅ Success! Line-structured lyrics saved to {output_file}")
    unmatched_lines = len(original_lyrics_lines) - matched_lines
    if unmatched_lines:
        print(f"⚠️  Note: {unmatched_lines} lines not matched to aligned words")
    if cursor < len(aligned_words):
        print(f"⚠️  Note: {len(aligned_words) - cursor} aligned words not assigned to lines")


def build_lyrics_json(
    aligned_result,
    output_file="lyrics_sync.json",
    track_name: str = "Karaoke Track",
):
    """Parse aligned segments into the lyrics_sync JSON schema (segment-based, Phase 1)."""
    final_data = {
        "metadata": {
            "track_name": track_name,
            "total_segments": len(aligned_result.segments),
        },
        "lyrics_data": [],
    }

    for i, segment in enumerate(aligned_result.segments):
        words = []
        if getattr(segment, "words", None):
            for word in segment.words:
                word_text = word.word.strip()
                if word_text:
                    words.append(
                        {
                            "text": word_text,
                            "start": round(word.start, 2),
                            "end": round(word.end, 2),
                        }
                    )

        line_data = {
            "line_number": i + 1,
            "text": segment.text.strip(),
            "start_timestamp": round(segment.start, 2),
            "end_timestamp": round(segment.end, 2),
            "words": words,
        }
        final_data["lyrics_data"].append(line_data)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"✅ Success! Synced lyrics saved to {output_file}")
