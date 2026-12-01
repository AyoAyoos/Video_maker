"""Routing functions for workflow conditional edges."""

from app.graph.state import VideoState
from app.config import config


def _status(artifact: dict) -> str:
    """Read the status of a scene artifact (stored as a plain dict in state)."""
    return artifact.get("status", "pending")


def _attempts(artifact: dict) -> int:
    return artifact.get("attempts", 0) or 0


def _review_attempts(artifact: dict) -> int:
    return artifact.get("review_attempts", 0) or 0


def should_continue_render(state: VideoState) -> bool:
    """Check if any scene needs fixing (has failed and attempts < max)."""
    return any(
        _status(a) == "failed" and _attempts(a) < config.max_fix_attempts
        for a in state["artifacts"].values()
    )


def should_continue_review(state: VideoState) -> bool:
    """Check if any scene needs re-coding after review."""
    for artifact in state["artifacts"].values():
        if _status(artifact) != "failed":
            continue
        if "review" in str(artifact.get("last_error") or "").lower():
            if _review_attempts(artifact) < config.max_review_attempts:
                return True
    return False


def route_after_render(state: VideoState) -> str:
    """Route after renderer: fixer (retry), reviewer (review), or voiceover (skip)."""
    artifacts = state["artifacts"]

    for artifact in artifacts.values():
        if _status(artifact) == "failed" and _attempts(artifact) < config.max_fix_attempts:
            return "fixer"

    if any(_status(a) == "rendered" for a in artifacts.values()):
        return "reviewer"

    # All scenes failed permanently, skip to voiceover (it handles this gracefully)
    return "voiceover"


def route_after_review(state: VideoState) -> str:
    """Route after reviewer: coder (needs re-code), or voiceover."""
    for artifact in state["artifacts"].values():
        if _status(artifact) != "failed":
            continue
        if _review_attempts(artifact) >= config.max_review_attempts:
            continue
        last_error = str(artifact.get("last_error") or "").lower()
        if "review" in last_error:
            return "coder"

    return "voiceover"
