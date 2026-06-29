"""Ollama LLM client — sync and async wrappers with streaming support."""

from __future__ import annotations

import json
import time
from typing import Any, Generator

import httpx
from loguru import logger

from src.utils.config import get


class OllamaClient:
    """Wrapper around the Ollama REST API for local LLM inference."""

    def __init__(
        self,
        host: str | None = None,
        model: str | None = None,
        timeout: int | None = None,
    ):
        self.host = (host or get("llm.host", "http://localhost:11434")).rstrip("/")
        self.model = model or get("llm.model", "mistral")
        self.timeout = timeout or get("llm.timeout", 120)
        self.temperature: float = get("llm.temperature", 0.3)
        self.max_retries: int = get("llm.max_retries", 3)
        self.retry_delay: int = get("llm.retry_delay", 2)

    # ── Health ────────────────────────────────────────────────────

    def is_available(self) -> bool:
        """Check if Ollama server is reachable."""
        try:
            resp = httpx.get(f"{self.host}/api/tags", timeout=5)
            return resp.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False

    def list_models(self) -> list[str]:
        """List available models on the Ollama server."""
        try:
            resp = httpx.get(f"{self.host}/api/tags", timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except (httpx.ConnectError, httpx.TimeoutException):
            pass
        return []

    # ── Sync Chat ─────────────────────────────────────────────────

    def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> str:
        """Send a chat request and return the full response text.

        Retries on transient failures with exponential backoff.
        """
        model = model or self.model
        temp = temperature if temperature is not None else self.temperature

        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": model,
            "messages": full_messages,
            "stream": False,
            "options": {"temperature": temp},
        }

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = httpx.post(
                    f"{self.host}/api/chat",
                    json=payload,
                    timeout=self.timeout,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("message", {}).get("content", "")
                logger.warning("Ollama returned status {}: {}", resp.status_code, resp.text[:200])
            except (httpx.ConnectError, httpx.TimeoutException, httpx.ReadTimeout) as e:
                last_error = e
                logger.warning("Ollama attempt {}/{} failed: {}", attempt, self.max_retries, e)

            if attempt < self.max_retries:
                time.sleep(self.retry_delay * attempt)

        logger.error("Ollama chat failed after {} retries", self.max_retries)
        if last_error:
            raise ConnectionError(f"Cannot reach Ollama at {self.host}: {last_error}")
        raise ConnectionError(f"Ollama returned non-200 status")

    # ── Streaming Chat ────────────────────────────────────────────

    def chat_stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        system_prompt: str | None = None,
    ) -> Generator[str, None, None]:
        """Stream chat response token by token."""
        model = model or self.model

        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        payload = {
            "model": model,
            "messages": full_messages,
            "stream": True,
            "options": {"temperature": self.temperature},
        }

        try:
            with httpx.stream(
                "POST",
                f"{self.host}/api/chat",
                json=payload,
                timeout=self.timeout,
            ) as resp:
                for line in resp.iter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
                            if data.get("done", False):
                                return
                        except json.JSONDecodeError:
                            continue
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            logger.error("Ollama stream failed: {}", e)
            raise ConnectionError(f"Cannot stream from Ollama: {e}")

    # ── Convenience ───────────────────────────────────────────────

    def ask(self, question: str, system_prompt: str | None = None) -> str:
        """Simple single-question interface."""
        return self.chat(
            [{"role": "user", "content": question}],
            system_prompt=system_prompt,
        )

    def classify(self, prompt: str, model: str | None = None) -> str:
        """Use the classification model for structured output."""
        classification_model = model or get("llm.classification_model", self.model)
        return self.chat(
            [{"role": "user", "content": prompt}],
            model=classification_model,
            temperature=0.1,  # Low temp for deterministic classification
        )
