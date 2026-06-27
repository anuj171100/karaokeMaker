import json
from difflib import SequenceMatcher


def _find_line_match(original_line: str, aligned_segments: list) -> tuple[int, int]:
    """Find which aligned segments correspond to an original lyric line.
    
    Returns: (start_segment_idx, end_segment_idx) or (-1, -1) if not found
    """
    original_words = original_line.split()
    best_match_ratio = 0
    best_start = -1
    best_end = -1
    
    # Try to find a contiguous span of segments that best matches the original line
    for start_idx in range(len(aligned_segments)):
        for end_idx in range(start_idx, min(start_idx + 5, len(aligned_segments))):
            combined_text = " ".join(seg.text.strip() for seg in aligned_segments[start_idx:end_idx+1])
            combined_words = combined_text.split()
            
            # Use sequence matching to find similarity
            matcher = SequenceMatcher(None, original_words, combined_words)
            ratio = matcher.ratio()
            
            if ratio > best_match_ratio:
                best_match_ratio = ratio
                best_start = start_idx
                best_end = end_idx
    
    if best_match_ratio > 0.7:  # threshold for matching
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
    used_segments = set()
    
    for line_number, original_line in enumerate(original_lyrics_lines, 1):
        start_idx, end_idx = _find_line_match(original_line, aligned_segments)
        
        if start_idx == -1:
            # Fallback: if no match found, create an entry with no timing
            line_data = {
                "line_number": line_number,
                "text": original_line.strip(),
                "start_timestamp": None,
                "end_timestamp": None,
                "words": [],
            }
        else:
            # Gather all words from the matched segments
            original_words_set = set(original_line.split())
            words = []
            start_time = None
            end_time = None
            
            for seg_idx in range(start_idx, end_idx + 1):
                seg = aligned_segments[seg_idx]
                used_segments.add(seg_idx)
                
                if start_time is None:
                    start_time = seg.start
                end_time = seg.end
                
                if getattr(seg, "words", None):
                    for word in seg.words:
                        word_text = word.word.strip()
                        # Only include words that belong to this line
                        if word_text and any(word_text.lower() in line_word.lower() or line_word.lower() in word_text.lower() for line_word in original_words_set):
                            words.append(
                                {
                                    "text": word_text,
                                    "start": round(word.start, 2),
                                    "end": round(word.end, 2),
                                }
                            )
            
            line_data = {
                "line_number": line_number,
                "text": original_line.strip(),
                "start_timestamp": round(start_time, 2) if start_time else None,
                "end_timestamp": round(end_time, 2) if end_time else None,
                "words": words,
            }
        
        final_data["lyrics_data"].append(line_data)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Success! Line-structured lyrics saved to {output_file}")
    if len(used_segments) < len(aligned_segments):
        print(f"⚠️  Note: {len(aligned_segments) - len(used_segments)} segments not matched to original lines")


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
