import json


def build_lyrics_json(
    aligned_result,
    output_file="lyrics_sync.json",
    track_name: str = "Karaoke Track",
):
    """Parse aligned segments into the lyrics_sync JSON schema."""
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
