"""Storyboarder node: outline -> scene specifications."""

from pathlib import Path
from app.graph.state import VideoState, SceneSpec
from app.llm.client import get_llm_client
from app.llm.schemas import Storyboard
from app.utils.logging import get_logger

logger = get_logger(__name__)


def load_prompt(name: str) -> str:
    """Load prompt from file."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def storyboarder_node(state: VideoState) -> VideoState:
    """
    Generate detailed scene specifications from outline.
    
    Input: state.topic, state.outline
    Output: state.scenes (list of SceneSpec)
    """
    logger.info("Generating storyboard...")
    
    outline = state["outline"]
    if not outline:
        raise ValueError("No outline available for storyboarder")
    
    prompt_template = load_prompt("storyboarder")
    
    prompt = f"""{prompt_template}

Topic: {state['topic']}

Outline:
- Hook: {outline.get('hook', '')}
- Beats: {outline.get('beats', [])}
- Takeaway: {outline.get('takeaway', '')}
- Estimated scenes: {outline.get('estimated_scenes', 4)}

Generate the storyboard as JSON with exactly 3 short scenes."""
    
    try:
        storyboard = get_llm_client().generate_structured(prompt, Storyboard)
        
        # Convert to SceneSpec objects
        scenes = []
        for scene_plan in storyboard.scenes:
            scene = SceneSpec(
                id=scene_plan.id,
                title=scene_plan.title,
                narration=scene_plan.narration,
                visual_description=scene_plan.visual_description,
                duration_hint_sec=scene_plan.duration_hint_sec,
            )
            scenes.append(scene)
        
        state["scenes"] = scenes
        
        # Initialize artifacts for each scene
        artifacts = {}
        for scene in scenes:
            artifacts[scene.id] = {
                "scene_id": scene.id,
                "code": "",
                "render_path": None,
                "audio_path": None,
                "attempts": 0,
                "last_error": None,
                "status": "pending",
            }
        state["artifacts"] = artifacts
        
        logger.info(f"Storyboard generated: {len(scenes)} scenes")
        for s in scenes:
            logger.debug(f"  Scene {s.id}: {s.title} (~{s.duration_hint_sec}s)")
            
    except Exception as e:
        logger.error(f"Storyboarder failed: {e}")
        raise
    
    return state