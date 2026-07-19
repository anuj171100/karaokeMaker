"""Integration tests for main.py using songs from resources/."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAIN = PROJECT_ROOT / "main.py"
OUTPUT_DIR = PROJECT_ROOT / "resources" / "output"


def _prompt_path(label: str, *, optional: bool = False) -> Path | None:
    while True:
        raw = input(f"Enter the {label} (leave blank to skip): ").strip()
        if not raw:
            if optional:
                return None
            print(f"  {label} cannot be empty.")
            continue
        path = Path(raw).expanduser()
        if not path.exists():
            print(f"  Path not found: {path}")
            continue
        if path.is_dir():
            print(f"  Expected a file, got a directory: {path}")
            continue
        return path


def prompt_test_paths() -> tuple[Path, Path | None]:
    return _prompt_path("song path"), _prompt_path("lyrics path", optional=True)


class TestMainPipeline(unittest.TestCase):
    """Run main.py against user-provided song and optional lyrics files."""

    song_path: Path
    lyrics_path: Path | None

    @classmethod
    def setUpClass(cls):
        if not hasattr(cls, "song_path") or not hasattr(cls, "lyrics_path"):
            cls.song_path, cls.lyrics_path = prompt_test_paths()
        if not cls.song_path.exists():
            raise unittest.SkipTest(f"Test song not found: {cls.song_path}")
        if cls.lyrics_path and not cls.lyrics_path.exists():
            raise unittest.SkipTest(f"Test lyrics not found: {cls.lyrics_path}")

    def test_align_only_produces_synced_json(self):
        track_stem = self.lyrics_path.stem if self.lyrics_path else self.song_path.stem
        output_path = OUTPUT_DIR / f"test_{track_stem}_synced.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            sys.executable,
            str(MAIN),
            "--song",
            str(self.song_path),
            "--output",
            str(output_path),
            "--align-only",
            "--language",
            "hi",
        ]
        if self.lyrics_path:
            cmd.extend(["--lyrics", str(self.lyrics_path)])

        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=600,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertTrue(output_path.exists(), "Expected aligned JSON output file")

        data = json.loads(output_path.read_text(encoding="utf-8"))
        self.assertIn("metadata", data)
        self.assertIn("lyrics_data", data)
        self.assertGreater(len(data["lyrics_data"]), 0)

        first_line = data["lyrics_data"][0]
        self.assertIn("text", first_line)
        self.assertIn("start_timestamp", first_line)
        self.assertIn("end_timestamp", first_line)
        self.assertIn("words", first_line)


if __name__ == "__main__":
    TestMainPipeline.song_path, TestMainPipeline.lyrics_path = prompt_test_paths()
    unittest.main()
