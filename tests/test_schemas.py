"""Tests for Pydantic schemas."""

import pytest
from app.llm.schemas import (
    Outline,
    ScenePlan,
    Storyboard,
    RenderResult,
    ReviewResult,
    FixResult,
)
from app.graph.state import SceneSpec, SceneArtifact


def test_outline_schema():
    """Test Outline schema validation."""
    outline = Outline(
        hook="What if every signal is spinning circles?",
        beats=[
            "Decomposing a drawing into rotating vectors",
            "The winding machine: finding the right speed",
            "From winding to the Fourier transform formula",
            "Why the inverse transform reconstructs the original",
        ],
        takeaway="The Fourier transform measures frequency content by winding signals around a circle.",
        estimated_scenes=4,
    )
    
    assert outline.hook.startswith("What if")
    assert len(outline.beats) == 4
    assert outline.estimated_scenes == 4


def test_outline_invalid_beats():
    """Test Outline rejects too few/many beats."""
    with pytest.raises(ValueError):
        Outline(
            hook="Test",
            beats=["only one beat"],  # min 4
            takeaway="Test",
            estimated_scenes=3,
        )
    
    with pytest.raises(ValueError):
        Outline(
            hook="Test",
            beats=["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "b9"],  # max 8
            takeaway="Test",
            estimated_scenes=3,
        )


def test_scene_plan_schema():
    """Test ScenePlan schema validation."""
    scene = ScenePlan(
        id=1,
        title="The Winding Machine",
        narration="Imagine winding a graph around a circle...",
        visual_description="1. Draw wave. 2. Show circle. 3. Animate winding.",
        duration_hint_sec=30,
    )
    
    assert scene.id == 1
    assert scene.duration_hint_sec == 30


def test_storyboard_schema():
    """Test Storyboard schema validation."""
    storyboard = Storyboard(
        scenes=[
            ScenePlan(id=1, title="Intro", narration="Hello", visual_description="Show title", duration_hint_sec=10),
            ScenePlan(id=2, title="Main", narration="Content", visual_description="Show content", duration_hint_sec=30),
            ScenePlan(id=3, title="Outro", narration="Bye", visual_description="Show end", duration_hint_sec=10),
        ]
    )
    
    assert len(storyboard.scenes) == 3


def test_render_result():
    """Test RenderResult schema."""
    success = RenderResult(ok=True, path="/path/to/video.mp4")
    assert success.ok
    assert success.path == "/path/to/video.mp4"
    
    failure = RenderResult(ok=False, error="Manim error: missing module")
    assert not failure.ok
    assert "Manim error" in failure.error


def test_review_result():
    """Test ReviewResult schema."""
    approved = ReviewResult(pass_review=True, notes="Approved", severity="none")
    assert approved.pass_review
    assert approved.severity == "none"
    
    failed = ReviewResult(pass_review=False, notes="Text overlapping", severity="critical")
    assert not failed.pass_review
    assert failed.severity == "critical"


def test_fix_result():
    """Test FixResult schema."""
    fix = FixResult(
        code="print('fixed')",
        explanation="Added missing import",
    )
    assert "fixed" in fix.code
    assert "import" in fix.explanation


def test_scene_spec():
    """Test SceneSpec model."""
    scene = SceneSpec(
        id=1,
        title="Test Scene",
        narration="Test narration",
        visual_description="Test visuals",
        duration_hint_sec=20,
    )
    
    assert scene.id == 1
    assert scene.title == "Test Scene"
    assert scene.narration == "Test narration"
    assert scene.visual_description == "Test visuals"
    assert scene.duration_hint_sec == 20


def test_scene_artifact():
    """Test SceneArtifact model."""
    artifact = SceneArtifact(scene_id=1)
    
    assert artifact.scene_id == 1
    assert artifact.code == ""
    assert artifact.status == "pending"
    assert artifact.attempts == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])