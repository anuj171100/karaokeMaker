"""Muxer module: combine lyric video + instrumental audio into final karaoke mp4.

Phase 5 responsibility: render silent lyric video, then mux with instrumental track.
"""

import subprocess
from pathlib import Path
from typing import Optional


class MuxerError(Exception):
    """Raised when muxing fails."""
    pass


def validate_inputs(
    frames_dir: Path,
    audio_path: Path,
    fps: int,
) -> None:
    """Validate that frames directory and audio file exist and are valid."""
    if not frames_dir.exists():
        raise FileNotFoundError(f"Frames directory not found: {frames_dir}")
    
    frame_files = sorted(frames_dir.glob("anim_*.png"))
    if not frame_files:
        raise FileNotFoundError(f"No animation frames found in {frames_dir}")
    
    if not audio_path.exists():
        raise FileNotFoundError(f"Instrumental audio file not found: {audio_path}")
    
    if fps <= 0:
        raise ValueError(f"FPS must be positive, got {fps}")


def create_video_from_frames(
    frames_dir: Path,
    output_video: Path,
    fps: int,
) -> Path:
    """Convert frame sequence into silent video using ffmpeg.
    
    Args:
        frames_dir: Directory containing anim_00000.png, anim_00001.png, etc.
        output_video: Output .mp4 file path
        fps: Frame rate in frames per second
    
    Returns:
        Path to created video file
    
    Raises:
        MuxerError: If ffmpeg fails
    """
    output_video.parent.mkdir(parents=True, exist_ok=True)
    
    # Use ffmpeg to create video from frame sequence
    # -pattern_type glob: treat input as glob pattern
    # -r fps: input frame rate
    # -pix_fmt yuv420p: compatible pixel format for most players
    # -c:v libx264: h.264 codec
    # -preset medium: balance speed vs quality
    frame_pattern = frames_dir / "anim_%05d.png"
    
    cmd = [
        "ffmpeg",
        "-y",  # overwrite output file
        "-framerate", str(fps),
        "-i", str(frame_pattern),
        "-pix_fmt", "yuv420p",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",  # quality (0=best, 51=worst; 23 is good default)
        str(output_video),
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise MuxerError(
            f"Failed to create video from frames.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error: {e.stderr}"
        ) from e
    except FileNotFoundError:
        raise MuxerError(
            "ffmpeg not found. Install via: brew install ffmpeg (macOS) "
            "or apt install ffmpeg (Ubuntu)"
        ) from None
    
    return output_video


def mux_video_and_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
) -> Path:
    """Combine video (video track only) with audio (audio track only) into final mp4.
    
    Args:
        video_path: Silent video file (.mp4)
        audio_path: Instrumental audio file (.wav, .mp3, etc.)
        output_path: Output karaoke mp4 file path
    
    Returns:
        Path to final karaoke mp4
    
    Raises:
        MuxerError: If ffmpeg fails
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Use ffmpeg to mux: copy video stream, encode audio, ensure sync
    # -i video: input video (has video, no audio)
    # -i audio: input audio
    # -c:v copy: copy video stream without re-encoding (fast)
    # -c:a aac: encode audio as AAC (widely compatible)
    # -shortest: trim to shortest stream
    cmd = [
        "ffmpeg",
        "-y",  # overwrite output file
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c:v", "copy",  # reuse video codec (no re-encode)
        "-c:a", "aac",   # encode audio as AAC
        "-shortest",     # trim to shorter stream
        str(output_path),
    ]
    
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise MuxerError(
            f"Failed to mux video and audio.\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error: {e.stderr}"
        ) from e
    except FileNotFoundError:
        raise MuxerError(
            "ffmpeg not found. Install via: brew install ffmpeg (macOS) "
            "or apt install ffmpeg (Ubuntu)"
        ) from None
    
    return output_path


def mux_karaoke(
    frames_dir: Path,
    audio_path: Path,
    output_path: Path,
    fps: int = 30,
) -> Path:
    """End-to-end muxing: frames → video → mux with audio → final mp4.
    
    Orchestrates the full muxing pipeline:
    1. Validate inputs (frames directory, audio file)
    2. Create silent video from frame sequence
    3. Mux video with instrumental audio
    4. Return path to final karaoke mp4
    
    Args:
        frames_dir: Directory containing rendered animation frames (anim_00000.png, etc.)
        audio_path: Path to instrumental audio file
        output_path: Path where final karaoke mp4 should be saved
        fps: Frame rate for video (default 30)
    
    Returns:
        Path to final karaoke mp4 file
    
    Raises:
        MuxerError: If any step fails
        FileNotFoundError: If inputs don't exist
        ValueError: If parameters are invalid
    
    Example:
        >>> frames_dir = Path("resources/output/animation_frames/silsile")
        >>> audio = Path("resources/stems/silsile/instrumental.wav")
        >>> output = Path("output/silsile_karaoke.mp4")
        >>> final_mp4 = mux_karaoke(frames_dir, audio, output, fps=30)
    """
    # Validate all inputs upfront
    validate_inputs(frames_dir, audio_path, fps)
    
    # Create intermediate video file (silent, video-only)
    video_path = output_path.parent / f"{output_path.stem}_video.mp4"
    create_video_from_frames(frames_dir, video_path, fps)
    
    # Mux video + audio into final output
    final_path = mux_video_and_audio(video_path, audio_path, output_path)
    
    # Clean up intermediate video file
    video_path.unlink(missing_ok=True)
    
    return final_path
