"""Download audio from YouTube (or other yt-dlp supported URLs)."""

from __future__ import annotations

from pathlib import Path

import yt_dlp

from utils.config import SONGS_DIR


class DownloadError(Exception):
    """Raised when audio download fails."""


def download_audio(yt_url: str, output_dir: Path | None = None) -> Path:
    """Download audio from a YouTube URL as mp3 and return the local file path.

    Downloads are cached by video id under ``resources/songs/{id}.mp3``.
    """
    dest = output_dir or SONGS_DIR
    dest.mkdir(parents=True, exist_ok=True)

    base_opts = {
        "format": "bestaudio/best",
        "retries": 3,
        "geo_bypass": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(base_opts) as ydl:
            info = ydl.extract_info(yt_url, download=False)
    except Exception as e:
        raise DownloadError(f"Failed to resolve YouTube URL: {yt_url}\n{e}") from e

    if info is None:
        raise DownloadError(f"No metadata returned for URL: {yt_url}")

    video_id = info.get("id")
    if not video_id:
        raise DownloadError(f"Could not determine video id for URL: {yt_url}")

    cached = dest / f"{video_id}.mp3"
    if cached.exists():
        print(f"ℹ️  Using cached download: {cached}")
        return cached

    title = info.get("title", video_id)
    print(f"📍 Downloading audio: {title}")

    ydl_opts = {
        **base_opts,
        "outtmpl": str(dest / "%(id)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(yt_url, download=True)
    except Exception as e:
        raise DownloadError(f"Failed to download audio from: {yt_url}\n{e}") from e

    if not cached.exists():
        raise DownloadError(
            f"Download finished but expected file was not found: {cached}"
        )

    print(f"✅ Downloaded audio to {cached}")
    return cached
