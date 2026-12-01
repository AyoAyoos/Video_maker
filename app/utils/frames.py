"""Extract key frames from rendered video for visual review."""

import subprocess
from pathlib import Path
from typing import List, Optional
import cv2
import numpy as np


def extract_key_frames(
    video_path: Path,
    output_dir: Path,
    num_frames: int = 5,
    max_dimension: int = 640,
) -> List[Path]:
    """
    Extract evenly spaced key frames from a video.
    
    Args:
        video_path: Path to input video
        output_dir: Directory to save frames
        num_frames: Number of frames to extract
        max_dimension: Max width/height for output frames
        
    Returns:
        List of paths to extracted frame images
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Get video info
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open video: {video_path}")
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    
    if total_frames == 0:
        raise ValueError("Video has no frames")
    
    # Calculate frame indices to extract (evenly spaced)
    indices = []
    if num_frames == 1:
        indices = [total_frames // 2]
    else:
        for i in range(num_frames):
            idx = int((i + 0.5) * total_frames / num_frames)
            indices.append(min(idx, total_frames - 1))
    
    # Extract frames using ffmpeg (faster than OpenCV for seeking)
    frame_paths = []
    for i, frame_idx in enumerate(indices):
        timestamp = frame_idx / fps if fps > 0 else 0
        output_path = output_dir / f"frame_{i:02d}.png"
        
        # Build ffmpeg command
        scale_filter = ""
        if width > max_dimension or height > max_dimension:
            scale_filter = f"scale='min({max_dimension},iw)':'min({max_dimension},ih)':force_original_aspect_ratio=decrease"
        
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(timestamp),
            "-i", str(video_path),
            "-frames:v", "1",
        ]
        if scale_filter:
            cmd.extend(["-vf", scale_filter])
        cmd.append(str(output_path))
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0 and output_path.exists():
            frame_paths.append(output_path)
        else:
            # Fallback to OpenCV
            fallback_path = _extract_frame_opencv(video_path, frame_idx, output_dir, i, max_dimension)
            if fallback_path:
                frame_paths.append(fallback_path)
    
    return frame_paths


def _extract_frame_opencv(
    video_path: Path,
    frame_idx: int,
    output_dir: Path,
    frame_num: int,
    max_dimension: int,
) -> Optional[Path]:
    """Fallback frame extraction using OpenCV."""
    try:
        cap = cv2.VideoCapture(str(video_path))
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return None
        
        # Resize if needed
        h, w = frame.shape[:2]
        if w > max_dimension or h > max_dimension:
            scale = max_dimension / max(w, h)
            new_w, new_h = int(w * scale), int(h * scale)
            frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        
        output_path = output_dir / f"frame_{frame_num:02d}.png"
        cv2.imwrite(str(output_path), frame)
        return output_path
    except Exception:
        return None


def get_video_duration(video_path: Path) -> float:
    """Get video duration in seconds using ffprobe."""
    try:
        result = subprocess.run([
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path)
        ], capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception:
        return 0.0


def get_video_info(video_path: Path) -> dict:
    """Get video metadata."""
    cap = cv2.VideoCapture(str(video_path))
    info = {
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "frame_count": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "duration": 0.0,
    }
    cap.release()
    
    if info["fps"] > 0:
        info["duration"] = info["frame_count"] / info["fps"]
    
    return info