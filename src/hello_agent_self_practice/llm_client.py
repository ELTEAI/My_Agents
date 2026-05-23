"""OpenAI-compatible LLM client."""

from __future__ import annotations

from typing import Dict, List, Optional

from .config import Settings


class LLMClient:
    """Small wrapper around an OpenAI-compatible chat completion endpoint."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or Settings.from_env()
        self.settings.validate_llm()

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "The openai package is required. Install dependencies with `pip install -r requirements.txt`."
            ) from exc

        self.client = OpenAI(
            api_key=self.settings.api_key,
            base_url=self.settings.base_url,
            timeout=self.settings.llm_timeout,
        )

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.0) -> str:
        response = self.client.chat.completions.create(
            model=self.settings.model_id,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

