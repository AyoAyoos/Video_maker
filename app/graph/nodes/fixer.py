"""Fixer node: fix Manim code based on render errors."""

from pathlib import Path
from app.graph.state import VideoState, SceneSpec, SceneArtifact
from app.llm.client import get_llm_client
from app.llm.schemas import FixResult
from app.config import config
from app.utils.logging import get_logger

logger = get_logger(__name__)


def load_prompt(name: str) -> str:
    """Load prompt from file."""
    prompt_path = Path(__file__).parent.parent.parent / "prompts" / f"{name}.md"
    return prompt_path.read_text(encoding="utf-8")


def load_cheatsheet() -> str:
    """Load Manim cheatsheet."""
    cheatsheet_path = Path(__file__).parent.parent.parent / "manim_kit" / "cheatsheet.md"
    return cheatsheet_path.read_text(encoding="utf-8")


def fixer_node(state: VideoState) -> VideoState:
    """
    Fix failed scene code using error traceback.
    
    Input: state.artifacts with failed scenes, state.scenes
    Output: state.artifacts with fixed code, status="coded"
    """
    logger.info("Fixing failed scenes...")
    
    artifacts = state["artifacts"]
    scenes = {s.id: s for s in state["scenes"]}
    run_dir = Path(state["run_dir"])
    scenes_dir = run_dir / "scenes"
    
    cheatsheet = load_cheatsheet()
    prompt_template = load_prompt("fixer")
    
    for scene_id, artifact in artifacts.items():
        if artifact["status"] != "failed":
            continue
        
        if artifact["attempts"] >= config.max_fix_attempts:
            logger.warning(f"Scene {scene_id}: Max fix attempts reached, marking as permanently failed")
            continue
        
        scene = scenes.get(scene_id)
        if not scene:
            logger.error(f"Scene {scene_id}: No scene spec found")
            continue
        
        logger.info(f"Fixing scene {scene_id} (attempt {artifact['attempts'] + 1}/{config.max_fix_attempts})")
        
        prompt = f"""{prompt_template}

Scene Specification:
- ID: {scene.id}
- Title: {scene.title}
- Narration: {scene.narration}
- Visual Description: {scene.visual_description}
- Duration Hint: {scene.duration_hint_sec} seconds

Current Code:
```python
{artifact['code']}
```

Error Traceback (last 3000 chars):
{artifact['last_error']}

Manim Cheatsheet (verified patterns):
{cheatsheet}

Return the FULL corrected Python file only."""
        
        try:
            fix_result = get_llm_client().generate_structured(
                prompt, 
                FixResult, 
                model=config.nvidia_model,
                temperature=0.2,
            )
            
            # Save fixed code
            fixed_code = fix_result.code.strip()
            if fixed_code.startswith("```python"):
                fixed_code = fixed_code[9:]
            if fixed_code.startswith("```"):
                fixed_code = fixed_code[3:]
            if fixed_code.endswith("```"):
                fixed_code = fixed_code[:-3]
            fixed_code = fixed_code.strip()
            
            scene_file = scenes_dir / f"scene_{int(scene_id):02d}.py"
            scene_file.write_text(fixed_code, encoding="utf-8")
            
            # Update artifact
            artifact["code"] = fixed_code
            artifact["status"] = "coded"
            artifact["last_error"] = None
            
            logger.info(f"Scene {scene_id} fixed: {fix_result.explanation}")
            
        except Exception as e:
            logger.error(f"Fixer failed for scene {scene_id}: {e}")
            artifact["last_error"] = f"Fixer error: {str(e)}"
    
    state["artifacts"] = artifacts
    return state