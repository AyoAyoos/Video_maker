"""Reviewer node: visual review of rendered frames."""

from pathlib import Path
from app.graph.state import VideoState, SceneSpec, SceneArtifact
from app.llm.client import get_llm_client
from app.llm.schemas import ReviewResult
from app.utils.frames import extract_key_frames
from app.config import config
from app.utils.logging import get_logger

logger = get_logger(__name__)


def load_prompt(name: str) -> str:
    """Load prompt from file."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def reviewer_node(state: VideoState) -> VideoState:
    """
    Review rendered frames against storyboard.
    
    Input: state.artifacts with render_path, state.scenes
    Output: state.artifacts updated with status="approved" or "failed"
    """
    logger.info("Reviewing rendered scenes...")
    
    artifacts = state["artifacts"]
    scenes = {s.id: s for s in state["scenes"]}
    run_dir = Path(state["run_dir"])
    frames_dir = run_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    
    prompt_template = load_prompt("reviewer")
    
    for scene_id, artifact in artifacts.items():
        if artifact["status"] != "rendered":
            continue
        
        if not artifact["render_path"]:
            logger.warning(f"Scene {scene_id}: No render path to review")
            continue
        
        scene = scenes.get(scene_id)
        if not scene:
            logger.error(f"Scene {scene_id}: No scene spec found")
            continue
        
        # Skip if already approved
        if artifact["status"] == "approved":
            logger.debug(f"Scene {scene_id} already approved, skipping")
            continue
        
        # Check review attempts
        review_attempts = artifact.get("review_attempts", 0)
        if review_attempts >= config.max_review_attempts:
            logger.warning(f"Scene {scene_id}: Max review attempts reached, approving anyway")
            artifact["status"] = "approved"
            continue
        
        logger.info(f"Reviewing scene {scene_id} (attempt {review_attempts + 1}/{config.max_review_attempts})")
        
        # Extract key frames
        video_path = Path(artifact["render_path"])
        scene_frames_dir = frames_dir / f"scene_{scene_id:02d}"
        
        try:
            frame_paths = extract_key_frames(
                video_path=video_path,
                output_dir=scene_frames_dir,
                num_frames=5,
            )
            
            if not frame_paths:
                logger.warning(f"Scene {scene_id}: No frames extracted")
                artifact["status"] = "failed"
                artifact["last_error"] = "Frame extraction failed"
                continue
            
            # Build review prompt
            prompt = f"""{prompt_template}

Scene Specification:
- ID: {scene.id}
- Title: {scene.title}
- Narration: {scene.narration}
- Visual Description: {scene.visual_description}
- Duration Hint: {scene.duration_hint_sec} seconds

Review the {len(frame_paths)} sampled frames from the rendered video.
Frames are provided as images."""
            
            # Call vision model
            review_result = get_llm_client().generate_with_vision(
                prompt=prompt,
                image_paths=[str(p) for p in frame_paths],
                schema=ReviewResult,
                model=config.nvidia_model,
                temperature=0.1,
            )
            
            # Update artifact with review results
            artifact["review_attempts"] = review_attempts + 1
            artifact["last_review_notes"] = review_result.notes
            artifact["last_review_severity"] = review_result.severity
            
            if review_result.pass_review:
                artifact["status"] = "approved"
                logger.info(f"Scene {scene_id} approved: {review_result.notes}")
            else:
                artifact["status"] = "failed"
                artifact["last_error"] = f"Review failed: {review_result.notes}"
                logger.warning(f"Scene {scene_id} failed review: {review_result.notes} (severity: {review_result.severity})")
            
        except Exception as e:
            logger.error(f"Reviewer failed for scene {scene_id}: {e}")
            artifact["status"] = "failed"
            artifact["last_error"] = f"Reviewer error: {str(e)}"
    
    state["artifacts"] = artifacts
    return state