"""Coder node: scene spec -> Manim code."""

from pathlib import Path
from app.graph.state import VideoState, SceneSpec, SceneArtifact
from app.llm.client import get_llm_client
from app.utils.logging import get_logger

logger = get_logger(__name__)


def load_prompt(name: str) -> str:
    """Load prompt from file."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def coder_node(state: VideoState) -> VideoState:
    """
    Generate Manim code for each scene.
    
    Input: state.scenes (list of SceneSpec), state.artifacts
    Output: state.artifacts updated with code and status="coded"
    """
    logger.info("Generating Manim code for scenes...")
    
    scenes = state["scenes"]
    artifacts = state["artifacts"]
    run_dir = Path(state["run_dir"]).resolve()
    scenes_dir = run_dir / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    
    prompt_template = load_prompt("coder")
    
    for scene in scenes:
        artifact = artifacts.get(scene.id)
        if not artifact:
            artifact = {"scene_id": scene.id, "code": "", "render_path": None, "audio_path": None, "attempts": 0, "last_error": None, "status": "pending"}
            artifacts[scene.id] = artifact
        
        # Skip if already coded and no error
        if artifact["status"] == "coded" and not artifact["last_error"]:
            logger.debug(f"Scene {scene.id} already coded, skipping")
            continue
        
        logger.info(f"Coding scene {scene.id}: {scene.title}")
        
        prompt = f"""{prompt_template}

Scene Specification:
- ID: {scene.id}
- Title: {scene.title}
- Narration: {scene.narration}
- Visual Description: {scene.visual_description}
- Duration Hint: {scene.duration_hint_sec} seconds

Return only the complete Python file for class Scene_{scene.id:02d}."""
        
        try:
            # Use text generation for code (more flexible than structured)
            code = get_llm_client().generate_text(prompt, temperature=0.2)
            
            # Clean up code (remove markdown if present)
            code = code.strip()
            if code.startswith("```python"):
                code = code[9:]
            if code.startswith("```"):
                code = code[3:]
            if code.endswith("```"):
                code = code[:-3]
            code = code.strip()
            
            # Validate basic structure
            if "class Scene_" not in code and "class Scene" not in code:
                logger.warning(f"Scene {scene.id}: No Scene class found in generated code")
            
            if "BaseExplainerScene" not in code:
                logger.warning(f"Scene {scene.id}: Not using BaseExplainerScene")
            
            # Save code to file
            scene_file = scenes_dir / f"scene_{int(scene.id):02d}.py"
            scene_file.write_text(code, encoding="utf-8")
            
            # Update artifact
            artifact["code"] = code
            artifact["status"] = "coded"
            artifact["attempts"] += 1
            artifact["last_error"] = None
            
            logger.debug(f"Scene {scene.id} coded and saved to {scene_file}")
            
        except Exception as e:
            logger.error(f"Coder failed for scene {scene.id}: {e}")
            artifact["status"] = "failed"
            artifact["last_error"] = str(e)
            raise
    
    state["artifacts"] = artifacts
    return state