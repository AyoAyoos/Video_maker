"""Planner node: topic -> lesson outline."""

from pathlib import Path
from app.graph.state import VideoState
from app.llm.client import get_llm_client
from app.llm.schemas import Outline
from app.utils.logging import get_logger

logger = get_logger(__name__)


def load_prompt(name: str) -> str:
    """Load prompt from file."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def planner_node(state: VideoState) -> VideoState:
    """
    Generate lesson outline from topic.
    
    Input: state.topic
    Output: state.outline, state.scenes (empty list for storyboarder)
    """
    logger.info(f"Planning video for topic: {state['topic']}")
    
    prompt_template = load_prompt("planner")
    
    prompt = f"""{prompt_template}

Topic: {state['topic']}

Generate a SHORT lesson outline as JSON with exactly 3 estimated_scenes and 4 beats."""
    
    try:
        outline = get_llm_client().generate_structured(prompt, Outline)
        state["outline"] = outline.model_dump()
        state["scenes"] = []  # Will be populated by storyboarder
        logger.info(f"Outline generated: {len(outline.beats)} beats, ~{outline.estimated_scenes} scenes")
    except Exception as e:
        logger.error(f"Planner failed: {e}")
        raise
    
    return state