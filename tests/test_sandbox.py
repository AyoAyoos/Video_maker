"""Tests for sandbox utilities."""

import pytest
import tempfile
import sys
from pathlib import Path
from app.utils.sandbox import Sandbox, RenderResult, find_manim_output


def test_sandbox_run_success():
    """Test sandbox runs a successful command."""
    sandbox = Sandbox(timeout=10)
    # Use platform-appropriate command
    if sys.platform == "win32":
        result = sandbox.run(["cmd", "/c", "echo", "hello"])
    else:
        result = sandbox.run(["echo", "hello"])
    
    assert result.ok
    assert "hello" in result.stdout
    assert result.error is None


def test_sandbox_run_failure():
    """Test sandbox captures failed command."""
    sandbox = Sandbox(timeout=10)
    if sys.platform == "win32":
        result = sandbox.run(["cmd", "/c", "exit", "1"])
    else:
        result = sandbox.run(["false"])  # Command that returns non-zero
    
    assert not result.ok
    assert result.error is not None


def test_sandbox_timeout():
    """Test sandbox respects timeout."""
    sandbox = Sandbox(timeout=1)
    if sys.platform == "win32":
        # Use a command that actually waits on Windows
        result = sandbox.run(["cmd", "/c", "ping", "-n", "6", "127.0.0.1"])
    else:
        result = sandbox.run(["sleep", "5"])
    
    assert not result.ok
    assert "Timeout" in result.error


def test_find_manim_output_not_found():
    """Test find_manim_output returns None for non-existent path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        media_dir = Path(tmpdir) / "media"
        media_dir.mkdir()
        
        result = find_manim_output(media_dir, "NonExistentScene")
        assert result is None


def test_sandbox_render_result_dataclass():
    """Test RenderResult dataclass."""
    result = RenderResult(ok=True, path="/test.mp4", stdout="out", stderr="err")
    
    assert result.ok
    assert result.path == "/test.mp4"
    assert result.stdout == "out"
    assert result.stderr == "err"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])