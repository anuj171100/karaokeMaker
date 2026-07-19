from pathlib import Path


def parse_lyrics(lyrics_file_path: str | Path) -> dict:
    """Read raw lyrics and return both display lines and aligner text."""
    path = Path(lyrics_file_path)
    if not path.exists():
        raise FileNotFoundError(f"Could not find {path}")
    if path.is_dir():
        raise IsADirectoryError(f"Lyrics path is a directory, expected a file: {path}")

    with path.open("r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    return {
        "lines": lines,
        "text": " ".join(lines),
    }
