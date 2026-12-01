"""Renderer node: run Manim to render scene."""

from pathlib import Path
from app.graph.state import VideoState, SceneArtifact
from app.utils.sandbox import render_scene
from app.config import config
from app.utils.logging import get_logger

logger = get_logger(__name__)


def renderer_node(state: VideoState) -> VideoState:
    """
    Render each scene using Manim.
    
    Input: state.artifacts with code, state.run_dir
    Output: state.artifacts updated with render_path or error
    """
    logger.info("Rendering scenes...")
    
    artifacts = state["artifacts"]
    run_dir = Path(state["run_dir"])
    media_dir = run_dir / "media"
    renders_dir = run_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    
    quality = config.preview_quality
    
    for scene_id, artifact in artifacts.items():
        if artifact["status"] not in ("coded", "failed"):
            continue
        
        # Skip if already rendered successfully
        if artifact["status"] == "rendered" and artifact["render_path"]:
            logger.debug(f"Scene {scene_id} already rendered, skipping")
            continue
        
        scene_file = Path(state["run_dir"]).resolve() / "scenes" / f"scene_{int(scene_id):02d}.py"
        if not scene_file.exists():
            artifact["status"] = "failed"
            artifact["last_error"] = f"Scene file not found: {scene_file}"
            logger.error(f"Scene {scene_id}: {artifact['last_error']}")
            continue
        
        # Determine scene class name
        scene_class = f"Scene_{scene_id:02d}"
        
        logger.info(f"Rendering scene {scene_id} with quality {quality}...")
        
        result = render_scene(
            scene_file=scene_file,
            scene_class=scene_class,
            media_dir=media_dir,
            quality=quality,
            timeout=config.render_timeout_sec,
        )
        
        artifact["attempts"] += 1
        
        if result.ok and result.path:
            artifact["render_path"] = result.path
            artifact["status"] = "rendered"
            artifact["last_error"] = None
            logger.info(f"Scene {scene_id} rendered successfully: {result.path}")
        else:
            artifact["status"] = "failed"
            artifact["last_error"] = result.error or "Unknown render error"
            logger.warning(f"Scene {scene_id} render failed (attempt {artifact['attempts']}): {artifact['last_error']}")
    
    state["artifacts"] = artifacts
    return state