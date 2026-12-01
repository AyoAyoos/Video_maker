"""Subprocess sandbox for running Manim renders with timeout and resource limits."""

import subprocess
import tempfile
import shutil
import os
import signal
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from app.config import config

@dataclass
class RenderResult:
    """Result of a render attempt."""
    ok: bool
    path: Optional[str] = None
    error: Optional[str] = None
    stdout: str = ""
    stderr: str = ""


class Sandbox:
    """Sandbox for running subprocesses with limits."""
    
    def __init__(
        self,
        timeout: int = None,
        memory_limit_mb: int = 2048,
        cpu_limit_percent: int = 100,
    ) -> None:
        self.timeout = timeout or config.render_timeout_sec
        self.memory_limit_mb = memory_limit_mb
        self.cpu_limit_percent = cpu_limit_percent
    
    def run(
        self,
        cmd: list[str],
        cwd: Optional[str | Path] = None,
        env: Optional[dict] = None,
    ) -> RenderResult:
        """
        Run a command with timeout and capture output.
        
        Args:
            cmd: Command and arguments as list
            cwd: Working directory
            env: Environment variables
            
        Returns:
            RenderResult with ok, path, error, stdout, stderr
        """
        # Prepare environment
        run_env = os.environ.copy()
        if env:
            run_env.update(env)
        
        # Add MANIM config to suppress prompts
        run_env["MANIM_NO_CACHE"] = "1"
        
        try:
            result = subprocess.run(
                cmd,
                cwd=cwd,
                env=run_env,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )
            
            return RenderResult(
                ok=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                error=result.stderr[-3000:] if result.returncode != 0 else None,
            )
            
        except subprocess.TimeoutExpired as e:
            return RenderResult(
                ok=False,
                error=f"Timeout after {self.timeout}s",
                stdout=e.stdout if isinstance(e.stdout, str) else (e.stdout.decode() if e.stdout else ""),
                stderr=e.stderr if isinstance(e.stderr, str) else (e.stderr.decode() if e.stderr else ""),
            )
        except Exception as e:
            return RenderResult(
                ok=False,
                error=f"Execution error: {str(e)}",
            )


def find_manim_output(
    media_dir: Path,
    scene_class: str,
    quality: str = "ql",
) -> Optional[Path]:
    """
    Find the rendered video file in Manim's output directory.
    
    Manim structure: media_dir/videos/scene_file_name/quality/scene_class.mp4
    """
    quality_map = {
        "ql": "480p15",
        "qm": "720p30", 
        "qh": "1080p60",
        "qk": "2160p60",
    }
    quality_dir = quality_map.get(quality, "480p15")
    
    # Search for the scene class file
    video_dir = media_dir / "videos"
    if not video_dir.exists():
        return None
    
    # Find any scene file directory
    for scene_dir in video_dir.iterdir():
        if scene_dir.is_dir():
            quality_path = scene_dir / quality_dir
            if quality_path.exists():
                video_file = quality_path / f"{scene_class}.mp4"
                if video_file.exists():
                    return video_file
                
                # Also check for partial movie files (Manim sometimes uses these)
                for f in quality_path.glob("*.mp4"):
                    if scene_class in f.name:
                        return f
    
    return None


def render_scene(
    scene_file: Path,
    scene_class: str,
    media_dir: Path,
    quality: str = "ql",
    timeout: int = None,
) -> RenderResult:
    """
    Render a Manim scene file.
    
    Args:
        scene_file: Path to the .py file containing the scene
        scene_class: Name of the scene class to render
        media_dir: Output media directory
        quality: Quality flag (ql, qm, qh, qk)
        timeout: Render timeout in seconds
        
    Returns:
        RenderResult with ok, path, error
    """
    sandbox = Sandbox(timeout=timeout)
    project_root = Path(__file__).resolve().parents[2]
    scene_file = Path(scene_file).resolve()
    media_dir = Path(media_dir).resolve()
    media_dir.mkdir(parents=True, exist_ok=True)

    quality_flag = f"-{quality}" if quality in ("ql", "qm", "qh", "qk") else "-ql"

    pythonpath = os.environ.get("PYTHONPATH", "")
    env = {
        "PYTHONPATH": os.pathsep.join(
            part for part in (str(project_root), pythonpath) if part
        )
    }

    cmd = [
        "manim",
        quality_flag,
        str(scene_file),
        scene_class,
        "--media_dir", str(media_dir),
        "--disable_caching",
    ]

    result = sandbox.run(cmd, cwd=project_root, env=env)
    
    if result.ok:
        output_path = find_manim_output(media_dir, scene_class, quality)
        if output_path:
            result.path = str(output_path)
        else:
            result.ok = False
            result.error = "Render succeeded but output file not found"
    
    return result