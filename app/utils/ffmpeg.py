"""FFmpeg utilities for merging audio/video and concatenating scenes."""

import subprocess
from pathlib import Path
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


def merge_audio_video(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
    pad_video: bool = True,
) -> bool:
    """
    Merge video and audio into a single file.
    
    Args:
        video_path: Input video file
        audio_path: Input audio file
        output_path: Output merged file
        pad_video: If True, pad/trim video to match audio duration
        
    Returns:
        True if successful
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if pad_video:
        # Get audio duration
        audio_duration = get_media_duration(audio_path)
        if audio_duration > 0:
            # Pad or trim video to match audio
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video_path),
                "-i", str(audio_path),
                "-filter_complex",
                f"[0:v]tpad=stop_mode=clone:stop_duration={audio_duration}[v];"
                f"[v][1:a]concat=n=1:v=1:a=1[outv][outa]",
                "-map", "[outv]", "-map", "[outa]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                "-shortest",
                str(output_path),
            ]
        else:
            # Fallback: simple merge
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video_path),
                "-i", str(audio_path),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                "-shortest",
                str(output_path),
            ]
    else:
        # Simple merge without padding
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            str(output_path),
        ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"FFmpeg merge failed: {result.stderr}")
        return False
    
    logger.info(f"Merged audio+video: {output_path}")
    return True


def concatenate_videos(
    video_paths: List[Path],
    output_path: Path,
    transition_duration: float = 0.0,
) -> bool:
    """
    Concatenate multiple videos into one.
    
    Args:
        video_paths: List of video files to concatenate
        output_path: Output file path
        transition_duration: Crossfade transition duration in seconds (0 = no transition)
        
    Returns:
        True if successful
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    if not video_paths:
        return False
    
    if len(video_paths) == 1:
        # Just copy single file
        import shutil
        shutil.copy2(video_paths[0], output_path)
        return True
    
    if transition_duration > 0:
        # Concatenate with crossfade transitions
        return _concatenate_with_transitions(video_paths, output_path, transition_duration)
    else:
        # Simple concat using filter_complex
        return _concatenate_simple(video_paths, output_path)


def _concatenate_simple(video_paths: List[Path], output_path: Path) -> bool:
    """Simple concatenation without transitions."""
    # Create concat file list
    concat_file = output_path.parent / "concat_list.txt"
    with open(concat_file, "w") as f:
        for vp in video_paths:
            f.write(f"file '{vp.resolve()}'\n")
    
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(output_path),
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    concat_file.unlink(missing_ok=True)
    
    if result.returncode != 0:
        logger.error(f"FFmpeg concat failed: {result.stderr}")
        # Try re-encoding concat
        return _concatenate_reencode(video_paths, output_path)
    
    logger.info(f"Concatenated videos: {output_path}")
    return True


def _concatenate_reencode(video_paths: List[Path], output_path: Path) -> bool:
    """Concatenate with re-encoding (more compatible)."""
    # Build filter complex
    filter_parts = []
    for i in range(len(video_paths)):
        filter_parts.append(f"[{i}:v][{i}:a]")
    filter_str = "".join(filter_parts) + f"concat=n={len(video_paths)}:v=1:a=1[outv][outa]"
    
    cmd = ["ffmpeg", "-y"]
    for vp in video_paths:
        cmd.extend(["-i", str(vp)])
    cmd.extend([
        "-filter_complex", filter_str,
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        str(output_path),
    ])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"FFmpeg reencode concat failed: {result.stderr}")
        return False
    
    logger.info(f"Concatenated (re-encoded): {output_path}")
    return True


def _concatenate_with_transitions(
    video_paths: List[Path],
    output_path: Path,
    transition_duration: float,
) -> bool:
    """Concatenate with crossfade transitions between clips."""
    # This is complex in ffmpeg; use a simpler approach:
    # 1. Add fade out to each clip except last
    # 2. Add fade in to each clip except first
    # 3. Overlay with offset
    
    # For now, fall back to simple concat
    logger.warning("Transitions not yet implemented, using simple concat")
    return _concatenate_simple(video_paths, output_path)


def burn_captions(
    video_path: Path,
    srt_path: Path,
    output_path: Path,
    font_size: int = 24,
    font_color: str = "white",
    outline_color: str = "black",
    outline_width: int = 2,
) -> bool:
    """
    Burn subtitles/captions into video.
    
    Args:
        video_path: Input video
        srt_path: Subtitle file (.srt)
        output_path: Output video with burned captions
        font_size: Subtitle font size
        font_color: Font color
        outline_color: Outline color
        outline_width: Outline width
        
    Returns:
        True if successful
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Escape SRT path for ffmpeg filter
    srt_escaped = str(srt_path.resolve()).replace("'", "'\\''").replace(":", "\\:")
    
    style = (
        f"Fontsize={font_size},"
        f"PrimaryColour=&H{font_color.lstrip('#')},"
        f"OutlineColour=&H{outline_color.lstrip('#')},"
        f"Outline={outline_width},"
        f"MarginV=20"
    )
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", f"subtitles='{srt_escaped}':force_style='{style}'",
        "-c:a", "copy",
        str(output_path),
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        logger.error(f"FFmpeg burn captions failed: {result.stderr}")
        return False
    
    logger.info(f"Burned captions: {output_path}")
    return True


def get_media_duration(media_path: Path) -> float:
    """Get duration of audio/video file in seconds."""
    try:
        result = subprocess.run([
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path)
        ], capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception:
        return 0.0


def trim_video(
    input_path: Path,
    output_path: Path,
    start_time: float,
    duration: float,
) -> bool:
    """Trim video to specified segment."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start_time),
        "-t", str(duration),
        "-i", str(input_path),
        "-c", "copy",
        str(output_path),
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def convert_to_mp4(input_path: Path, output_path: Path) -> bool:
    """Convert any video format to MP4 (H.264 + AAC)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(input_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0