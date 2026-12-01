"""Assembler node: merge audio/video and concatenate scenes into final video."""

from pathlib import Path
from app.graph.state import VideoState, SceneArtifact
from app.utils.ffmpeg import (
    merge_audio_video,
    concatenate_videos,
    get_media_duration,
)
from app.config import config
from app.utils.logging import get_logger

logger = get_logger(__name__)


def assembler_node(state: VideoState) -> VideoState:
    """
    Merge audio+video per scene, then concatenate all scenes.
    
    Input: state.artifacts with render_path and audio_path
    Output: state.final_video path
    """
    logger.info("Assembling final video...")
    
    artifacts = state["artifacts"]
    run_dir = Path(state["run_dir"])
    final_dir = run_dir / "final"
    final_dir.mkdir(parents=True, exist_ok=True)
    
    # Step 1: Merge audio+video for each approved scene
    merged_scene_paths = []
    
    for scene_id in sorted(artifacts.keys()):
        artifact = artifacts[scene_id]
        
        if artifact["status"] != "approved":
            logger.warning(f"Scene {scene_id}: Not approved, skipping in final assembly")
            continue
        
        if not artifact["render_path"] or not artifact["audio_path"]:
            logger.warning(f"Scene {scene_id}: Missing render or audio path, skipping")
            continue
        
        video_path = Path(artifact["render_path"])
        audio_path = Path(artifact["audio_path"])
        merged_path = final_dir / f"scene_{scene_id:02d}_merged.mp4"
        
        logger.info(f"Merging audio+video for scene {scene_id}...")
        
        success = merge_audio_video(
            video_path=video_path,
            audio_path=audio_path,
            output_path=merged_path,
            pad_video=True,  # Pad/trim video to match audio duration
        )
        
        if success:
            merged_scene_paths.append(merged_path)
            logger.info(f"Scene {scene_id} merged: {merged_path}")
        else:
            logger.error(f"Scene {scene_id}: Merge failed, skipping")
    
    if not merged_scene_paths:
        logger.error("No scenes to assemble!")
        state["final_video"] = None
        return state
    
    # Step 2: Concatenate all merged scenes
    final_video_path = final_dir / "final.mp4"
    
    logger.info(f"Concatenating {len(merged_scene_paths)} scenes...")
    
    success = concatenate_videos(
        video_paths=merged_scene_paths,
        output_path=final_video_path,
        transition_duration=0.0,  # No transitions for now
    )
    
    if success:
        state["final_video"] = str(final_video_path)
        duration = get_media_duration(final_video_path)
        logger.info(f"Final video created: {final_video_path} ({duration:.1f}s)")
    else:
        logger.error("Final concatenation failed")
        state["final_video"] = None
    
    return state