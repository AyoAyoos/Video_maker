"""Voiceover node: generate TTS audio for each scene."""

from pathlib import Path
from app.graph.state import VideoState, SceneSpec, SceneArtifact
from app.tts.engine import tts_engine
from app.utils.logging import get_logger

logger = get_logger(__name__)


def voiceover_node(state: VideoState) -> VideoState:
    """
    Generate TTS audio for approved scenes.
    
    Input: state.artifacts with status="approved", state.scenes with narration
    Output: state.artifacts updated with audio_path
    """
    logger.info("Generating voiceover audio...")
    
    artifacts = state["artifacts"]
    scenes = {s.id: s for s in state["scenes"]}
    run_dir = Path(state["run_dir"])
    audio_dir = run_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    
    for scene_id, artifact in artifacts.items():
        if artifact["status"] not in ("approved", "rendered"):
            logger.debug(f"Scene {scene_id}: Not approved/rendered, skipping voiceover")
            continue
        
        if artifact["audio_path"]:
            logger.debug(f"Scene {scene_id}: Audio already generated, skipping")
            continue
        
        scene = scenes.get(scene_id)
        if not scene:
            logger.error(f"Scene {scene_id}: No scene spec found")
            continue
        
        logger.info(f"Generating voiceover for scene {scene_id}...")
        
        audio_path = audio_dir / f"scene_{int(scene_id):02d}.wav"
        
        success = tts_engine.synthesize(
            text=scene.narration,
            output_path=audio_path,
        )
        
        if success:
            artifact["audio_path"] = str(audio_path)
            # Measure audio duration for sync
            duration = tts_engine.get_audio_duration(audio_path)
            artifact["audio_duration"] = duration
            logger.info(f"Scene {scene_id} audio generated: {audio_path} ({duration:.1f}s)")
        else:
            artifact["status"] = "failed"
            artifact["last_error"] = "TTS synthesis failed"
            logger.error(f"Scene {scene_id}: TTS synthesis failed")
    
    state["artifacts"] = artifacts
    return state