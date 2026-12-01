"""Shared state definitions for the video generation workflow."""

from typing import TypedDict, Literal
from pydantic import BaseModel, Field


class SceneSpec(BaseModel):
    """Specification for a single scene in the video."""
    id: int = Field(ge=1, description="Scene number (1-indexed)")
    title: str = Field(min_length=1, description="Brief title for the scene")
    narration: str = Field(min_length=1, description="Text to be spoken in this scene")
    visual_description: str = Field(min_length=1, description="Step-by-step description of what appears on screen")
    duration_hint_sec: int = Field(ge=5, le=120, description="Estimated duration in seconds")


class SceneArtifact(BaseModel):
    """Reference shape of a scene artifact.

    This model documents the keys a scene artifact carries. At runtime
    artifacts are kept as plain mutable dicts inside ``VideoState``
    (they are created by the storyboarder and updated in place by the
    coder, renderer, fixer, reviewer, voiceover and assembler nodes),
    so the graph state is annotated with ``dict[int, dict]``.
    """
    scene_id: int
    code: str = Field(default="", description="Generated Manim Python code")
    render_path: str | None = Field(default=None, description="Path to rendered video file")
    audio_path: str | None = Field(default=None, description="Path to generated audio file")
    attempts: int = Field(default=0, ge=0, description="Number of render attempts")
    last_error: str | None = Field(default=None, description="Last error message if failed")
    status: Literal["pending", "coded", "rendered", "failed", "approved"] = Field(
        default="pending", description="Current status of this scene"
    )
    # Additional fields for tracking (not in model schema but used at runtime)
    review_attempts: int = Field(default=0, ge=0, description="Number of review attempts")
    audio_duration: float = Field(default=0.0, description="Audio duration in seconds")
    last_review_notes: str | None = Field(default=None, description="Notes from last review")
    last_review_severity: str | None = Field(default=None, description="Severity from last review")


class VideoState(TypedDict):
    """Global state shared across all workflow nodes."""
    topic: str
    run_dir: str
    outline: dict | None
    scenes: list[SceneSpec]
    # Artifacts are plain dicts at runtime - see the SceneArtifact docstring.
    artifacts: dict[int, dict]
    final_video: str | None