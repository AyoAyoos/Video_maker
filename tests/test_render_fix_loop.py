"""Tests for the render-fix loop logic."""

import pytest
from app.graph.state import VideoState, SceneSpec
from app.graph.nodes.routing import route_after_render, route_after_review, should_continue_render, should_continue_review
from app.config import config


@pytest.fixture
def sample_state():
    """Create a sample video state for testing."""
    scene = SceneSpec(
        id=1,
        title="Test Scene",
        narration="Test narration",
        visual_description="Test visual",
        duration_hint_sec=10,
    )
    
    # Artifacts are plain dicts at runtime, matching the shape the
    # storyboarder creates and every node mutates in place.
    artifact = {
        "scene_id": 1,
        "code": "print('test')",
        "render_path": None,
        "audio_path": None,
        "attempts": 0,
        "review_attempts": 0,
        "last_error": None,
        "status": "coded",
    }
    
    return VideoState(
        topic="Test topic",
        run_dir="/tmp/test_run",
        outline={"hook": "test", "beats": [], "takeaway": "test", "estimated_scenes": 1},
        scenes=[scene],
        artifacts={1: artifact},
        final_video=None,
    )


def test_route_after_render_success(sample_state):
    """Test routing after successful render."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "rendered"
    artifact["render_path"] = "/tmp/video.mp4"
    
    route = route_after_render(sample_state)
    assert route == "reviewer"


def test_route_after_render_needs_fix(sample_state):
    """Test routing to fixer when render fails."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["last_error"] = "Manim error"
    artifact["attempts"] = 1
    
    route = route_after_render(sample_state)
    assert route == "fixer"


def test_route_after_render_max_attempts(sample_state):
    """Test routing to voiceover when max fix attempts reached."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["last_error"] = "Manim error"
    artifact["attempts"] = config.max_fix_attempts
    
    route = route_after_render(sample_state)
    assert route == "voiceover"


def test_route_after_render_no_scenes_rendered(sample_state):
    """Test routing when no scenes rendered at all."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "coded"  # Never rendered
    
    route = route_after_render(sample_state)
    assert route == "voiceover"


def test_route_after_review_approved(sample_state):
    """Test routing after review approval."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "approved"
    
    route = route_after_review(sample_state)
    assert route == "voiceover"


def test_route_after_review_needs_recoding(sample_state):
    """Test routing back to coder after failed review."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["last_error"] = "Review failed: text overlapping"
    artifact["review_attempts"] = 1
    
    route = route_after_review(sample_state)
    assert route == "coder"


def test_route_after_review_max_attempts(sample_state):
    """Test routing to voiceover after max review attempts."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["last_error"] = "Review failed"
    artifact["review_attempts"] = config.max_review_attempts
    
    route = route_after_review(sample_state)
    assert route == "voiceover"


def test_should_continue_render(sample_state):
    """Test render continuation check."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["attempts"] = 1
    
    assert should_continue_render(sample_state) is True
    
    artifact["attempts"] = config.max_fix_attempts
    assert should_continue_render(sample_state) is False


def test_should_continue_review(sample_state):
    """Test review continuation check."""
    artifact = sample_state["artifacts"][1]
    artifact["status"] = "failed"
    artifact["last_error"] = "Review failed"
    artifact["review_attempts"] = 1
    
    assert should_continue_review(sample_state) is True
    
    artifact["review_attempts"] = config.max_review_attempts
    assert should_continue_review(sample_state) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])