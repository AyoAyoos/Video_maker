"""NVIDIA NIM (OpenAI-compatible) LLM client."""

import base64
import json
import logging
import mimetypes
import time
from pathlib import Path
from typing import Any, Type, TypeVar

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from app.config import config

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _extract_json(text: str) -> Any:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()
        elif "```" in cleaned:
            cleaned = cleaned.rsplit("```", 1)[0].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise json.JSONDecodeError("No JSON object found", cleaned, 0)
    return json.loads(cleaned[start : end + 1])


def _image_data_url(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    mime = mime or "image/png"
    data = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


class NvidiaClient:
    """NVIDIA integrate API via the OpenAI SDK."""

    def __init__(self) -> None:
        if not config.nvidia_api_key:
            raise ValueError("NVIDIA_API_KEY not configured")
        self.client = OpenAI(
            base_url=config.nvidia_base_url,
            api_key=config.nvidia_api_key,
        )
        self.model = config.nvidia_model

    def _chat(
        self,
        messages: list[dict[str, Any]],
        temperature: float,
        max_tokens: int,
        json_mode: bool = False,
        enable_thinking: bool = False,
    ) -> str:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": 0.95,
            "max_tokens": max_tokens,
            "stream": True,
            "extra_body": {
                "chat_template_kwargs": {"enable_thinking": enable_thinking},
            },
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        logger.info(f"Waiting on NVIDIA {self.model} (streaming)...")
        started = time.time()
        last_log = started
        pieces: list[str] = []
        completion = self.client.chat.completions.create(**kwargs)
        for chunk in completion:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            text = getattr(delta, "content", None)
            if text:
                pieces.append(text)
            now = time.time()
            if now - last_log >= 5:
                logger.info(
                    f"NVIDIA still generating... {len(''.join(pieces))} chars after {now - started:.0f}s"
                )
                last_log = now
        result = "".join(pieces)
        logger.info(
            f"NVIDIA {self.model} responded in {time.time() - started:.1f}s ({len(result)} chars)"
        )
        return result

    def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        model: str | None = None,
        temperature: float = 0.3,
        max_retries: int = 3,
    ) -> T:
        full_prompt = f"{prompt}\n\nReturn ONLY valid JSON. No markdown."
        last_error = None
        for attempt in range(max_retries):
            try:
                text = self._chat(
                    [{"role": "user", "content": full_prompt}],
                    temperature=temperature,
                    max_tokens=2048,
                    json_mode=True,
                    enable_thinking=False,
                )
                if not text.strip():
                    raise ValueError("Empty response from model")
                return schema.model_validate(_extract_json(text))
            except (json.JSONDecodeError, ValidationError, ValueError) as e:
                last_error = e
                logger.warning(
                    f"Structured output parse failed (attempt {attempt + 1}/{max_retries}): {e}"
                )
        raise RuntimeError(
            f"Failed to get valid structured output after {max_retries} attempts: {last_error}"
        )

    def generate_text(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float = 0.3,
    ) -> str:
        return self._chat(
            [{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=4096,
            enable_thinking=False,
        )

    def generate_with_vision(
        self,
        prompt: str,
        image_paths: list[str],
        schema: Type[T] | None = None,
        model: str | None = None,
        temperature: float = 0.2,
    ) -> T | str:
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for path in image_paths[:6]:
            content.append({
                "type": "image_url",
                "image_url": {"url": _image_data_url(path)},
            })
        if schema:
            content[0]["text"] = prompt + "\n\nReturn ONLY valid JSON. No markdown."
        text = self._chat(
            [{"role": "user", "content": content}],
            temperature=temperature,
            max_tokens=1024,
            json_mode=schema is not None,
            enable_thinking=False,
        )
        if schema:
            if not text.strip():
                raise ValueError("Empty response from vision model")
            return schema.model_validate(_extract_json(text))
        return text


GeminiClient = NvidiaClient
OllamaClient = NvidiaClient

_llm_client = None


def get_llm_client() -> NvidiaClient:
    """Get or create the global LLM client."""
    global _llm_client
    if _llm_client is None:
        _llm_client = NvidiaClient()
    return _llm_client
