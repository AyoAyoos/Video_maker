"""Configuration settings for the Manim Video Agent."""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    # Gemini is used for voiceover only; NVIDIA handles planning/coding.
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model_speech: str = os.getenv("GEMINI_MODEL_SPEECH", "gemini-3.8-flash-tts")
    # gemini_model_text: str = os.getenv("GEMINI_MODEL_TEXT", "gemini-3.8-flash")
    # gemini_model_fast: str = os.getenv("GEMINI_MODEL_FAST", "gemini-3.5-flash-lite")

    # --- Ollama (disabled) ---
    # ollama_host: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    # ollama_model_text: str = os.getenv("OLLAMA_MODEL_TEXT", "qwen2.5:3b-instruct")
    # ollama_model_fast: str = os.getenv("OLLAMA_MODEL_FAST", "qwen2.5:3b-instruct")

    nvidia_api_key: str = os.getenv("NVIDIA_API_KEY", "")
    nvidia_base_url: str = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    nvidia_model: str = os.getenv(
        "NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b"
    )

    # Retry Limits
    max_fix_attempts: int = int(os.getenv("MAX_FIX_ATTEMPTS", "4"))
    max_review_attempts: int = int(os.getenv("MAX_REVIEW_ATTEMPTS", "2"))

    # Quality Settings
    preview_quality: str = os.getenv("PREVIEW_QUALITY", "ql")  # 480p15
    final_quality: str = os.getenv("FINAL_QUALITY", "qh")      # 1080p60

    # Timeouts
    render_timeout_sec: int = int(os.getenv("RENDER_TIMEOUT_SEC", "120"))

    # Directories
    workspace_root: str = "workspace"

    def override_preview_quality(self, quality: str) -> str:
        """Set the preview quality for this process and return the previous value."""
        previous = self.preview_quality
        object.__setattr__(self, "preview_quality", quality)
        return previous

    def validate(self) -> None:
        """Validate required configuration."""
        if not self.nvidia_api_key:
            raise ValueError(
                "NVIDIA_API_KEY is required. Put your NVIDIA NIM key in .env "
                "(the secret starts with nvapi-, not the key ID)."
            )


# Global config instance
config = Config()
