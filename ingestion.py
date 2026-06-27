import os


def parse_lyrics(lyrics_file_path):
    """Reads the lyrics file and joins it into a single string for the aligner."""
    if not os.path.exists(lyrics_file_path):
        raise FileNotFoundError(f"Could not find {lyrics_file_path}")

    with open(lyrics_file_path, "r", encoding="utf-8") as file:
        # stable-ts aligner expects a clean string of text
        lyrics_text = " ".join([line.strip() for line in file if line.strip()])
    return lyrics_text
