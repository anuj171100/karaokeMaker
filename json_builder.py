import json


def build_lyrics_json(aligned_result, output_file="lyrics_sync.json"):
    """Parses the aligned segments into your strict JSON schema."""
    final_data = {
        "metadata": {
            "track_name": "Karaoke Track",
            "total_segments": len(aligned_result.segments),
        },
        "lyrics_data": [],
    }

    for i, segment in enumerate(aligned_result.segments):
        line_data = {
            "line_number": i + 1,
            "text": segment.text.strip(),
            "start_timestamp": round(segment.start, 2),
            "end_timestamp": round(segment.end, 2),
        }
        final_data["lyrics_data"].append(line_data)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"✅ Success! Synced lyrics saved to {output_file}")
