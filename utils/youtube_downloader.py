from pathlib import Path

import yt_dlp
from yt_dlp.postprocessor import FFmpegPostProcessor

FFmpegPostProcessor._ffmpeg_location.set("/Users/vanshaj/work/karaokeMaker/env/lib/python3.12/site-packages/ffmpeg")

SONGS_DIR = Path(__file__).resolve().parent.parent / "resources" / "songs"


def download_audio(yt_url):
    """Download audio from a YouTube (or other supported) URL as mp3."""
    SONGS_DIR.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(SONGS_DIR / "%(title)s.%(ext)s"),
        "retries": 3,
        "geo_bypass": True,
        "ffmpeg_location": "/Users/vanshaj/work/karaokeMaker/env/lib/python3.12/site-packages/ffmpeg",
        # "postprocessors": [{
        #     "key": "FFmpegExtractAudio",
        #     "preferredcodec": "mp3",
        #     "preferredquality": "192",
        # }],
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([yt_url])

def main():
    yt_url = "https://youtu.be/5Eqb_-j3FDA?list=RD5Eqb_-j3FDA"
    download_audio(yt_url)


if __name__ == "__main__":
    main()
