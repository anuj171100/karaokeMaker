import stable_whisper
import json
import os

# --- MODULE 1: INGESTION ---
def parse_lyrics(lyrics_file_path):
    """Reads the lyrics file and joins it into a single string for the aligner."""
    if not os.path.exists(lyrics_file_path):
        raise FileNotFoundError(f"Could not find {lyrics_file_path}")
        
    with open(lyrics_file_path, 'r', encoding='utf-8') as file:
        # stable-ts aligner expects a clean string of text
        lyrics_text = " ".join([line.strip() for line in file if line.strip()])
    return lyrics_text

# --- MODULE 2: ALIGNMENT ENGINE ---
def force_align_audio(audio_path, lyrics_text, language="hi"):
    """Uses stable-ts to force the text onto the audio track."""
    print(f"⏳ Loading stable-ts 'base' model...")
    # Load the model (can change to 'small' or 'medium' for better accuracy on songs)
    model = stable_whisper.load_model('base')
    
    print("🎙️ Forcing alignment... (This maps your exact text to the audio)")
    # This is the magic function that WhisperX lacked for pure text
    result = model.align(audio_path, lyrics_text, language=language)
    
    return result

# --- MODULE 3: JSON BUILDER ---
def build_lyrics_json(aligned_result, output_file="lyrics_sync.json"):
    """Parses the aligned segments into your strict JSON schema."""
    final_data = {
        "metadata": {
            "track_name": "Karaoke Track",
            "total_segments": len(aligned_result.segments)
        },
        "lyrics_data": []
    }
    
    for i, segment in enumerate(aligned_result.segments):
        # Extract the start/end times and round them to 2 decimals
        line_data = {
            "line_number": i + 1,
            "text": segment.text.strip(),
            "start_timestamp": round(segment.start, 2),
            "end_timestamp": round(segment.end, 2)
        }
        final_data["lyrics_data"].append(line_data)
        
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)
        
    print(f"✅ Success! Synced lyrics saved to {output_file}")


# --- MAIN EXECUTION ---
if __name__ == "__main__":
    AUDIO_FILE = "resources/vocals/silsile.mp3"     # Replace with your audio file
    LYRICS_FILE = "resources/lyrics/silsile.txt"  # Replace with your lyrics text file
    
    try:
        lyrics_string = parse_lyrics(LYRICS_FILE)
        aligned_data = force_align_audio(AUDIO_FILE, lyrics_string, language="hi")
        build_lyrics_json(aligned_data, "resources/lyrics/silsile.json")
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")