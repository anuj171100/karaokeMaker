from alignment import force_align_audio
from ingestion import parse_lyrics
from json_builder import build_lyrics_json

if __name__ == "__main__":
    AUDIO_FILE = "resources/vocals/silsile.mp3"
    LYRICS_FILE = "resources/lyrics/silsile.txt"

    try:
        lyrics_string = parse_lyrics(LYRICS_FILE)
        aligned_data = force_align_audio(AUDIO_FILE, lyrics_string, language="hi")
        build_lyrics_json(aligned_data, "resources/lyrics/silsile.json")
    except Exception as e:
        print(f"❌ Pipeline failed: {e}")
