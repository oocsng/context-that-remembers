"""Client HTTP tương thích OpenAI — dùng cho cả backend cục bộ lẫn API ngoài.

Dùng chung một lớp vì Ollama / LM Studio / llama.cpp server / mlx_lm.server và
DeepSeek… đều nói cùng giao thức POST {base}/chat/completions.
"""
from __future__ import annotations

import os

import requests

from ..mt.translate_api import normalize_api_base


class BackendError(RuntimeError):
    """Lỗi gọi backend — kèm reason để router quyết định escalate/huỷ."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}"[:300])
        self.reason = reason
        self.detail = detail


class OpenAICompatBackend:
    def __init__(self, name: str, base: str, key: str, model: str,
                 timeout_s: float = 90.0) -> None:
        self.name = name
        self.base = normalize_api_base(base)
        self.key = key
        self.model = model
        self.timeout_s = timeout_s

    def chat(self, messages: list[dict], temperature: float = 0.3,
             model: str | None = None, response_format: dict | None = None,
             max_tokens: int | None = None) -> str:
        """Gửi messages, trả về chuỗi content của choices[0].message."""
        body = {"model": model or self.model,
                "temperature": temperature,
                "messages": messages}
        # OpenRouter-only field; same switch as ApiTranslator (reasoning on is about 3x slower per page)
        if "openrouter.ai" in self.base and os.environ.get("MVP_API_REASONING", "off") != "on":
            body["reasoning"] = {"enabled": False}
        if response_format is not None:
            body["response_format"] = response_format
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        try:
            resp = requests.post(
                f"{self.base}/chat/completions",
                headers={"Authorization": f"Bearer {self.key}"},
                json=body,
                timeout=self.timeout_s,
            )
        except requests.exceptions.Timeout as e:
            raise BackendError("timeout", str(e)) from e
        except requests.exceptions.ConnectionError as e:
            raise BackendError("unreachable", str(e)) from e
        except requests.exceptions.RequestException as e:
            raise BackendError("request_error", str(e)) from e
        if resp.status_code != 200:
            raise BackendError(f"http_{resp.status_code}", resp.text[:200])
        try:
            content = resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, ValueError) as e:
            raise BackendError("bad_response", str(e)) from e
        if not isinstance(content, str):  # null content would crash the quality gate instead of escalating
            raise BackendError("bad_response", f"content {content!r}")
        return content

    def __repr__(self) -> str:  # pragma: no cover - chỉ để log dễ đọc
        return f"<{type(self).__name__} {self.name} model={self.model} base={self.base}>"
