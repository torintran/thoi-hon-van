"""Multi-LLM Client (zero dependencies) hỗ trợ Gemini, OpenAI, Anthropic và Ollama / OpenAI-compatible."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-5-5",
    "ollama": "qwen2.5:7b",
}


@dataclass
class LLMConfig:
    provider: str
    model: str
    api_key: str | None = None
    base_url: str | None = None
    timeout: int = 120


def detect_provider() -> str:
    """Tự động chọn provider dựa trên biến môi trường sẵn có, fallback sang ollama."""
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "ollama"


class LLMClient:
    """Client thống nhất cho Cloud API và Local LLM dùng urllib chuẩn của Python."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    @classmethod
    def from_args(
        cls,
        provider: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: int = 120,
    ) -> "LLMClient":
        resolved_provider = (provider or detect_provider()).lower()
        if resolved_provider not in ("gemini", "openai", "anthropic", "ollama", "openai-compatible"):
            raise ValueError(
                f"Provider '{resolved_provider}' không hỗ trợ. Chọn một trong: gemini, openai, anthropic, ollama, openai-compatible."
            )

        if resolved_provider == "gemini":
            key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        elif resolved_provider in ("openai", "openai-compatible"):
            key = api_key or os.environ.get("OPENAI_API_KEY")
        elif resolved_provider == "anthropic":
            key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        else:
            key = api_key or os.environ.get("OLLAMA_API_KEY") or "ollama"

        # Tên model đổi rất nhanh: cho phép ghi đè bằng biến môi trường THV_MODEL thay vì phải sửa code.
        resolved_model = model or os.environ.get("THV_MODEL") or DEFAULT_MODELS.get(resolved_provider, "gpt-4o-mini")
        return cls(
            LLMConfig(
                provider=resolved_provider,
                model=resolved_model,
                api_key=key,
                base_url=base_url,
                timeout=timeout,
            )
        )

    @staticmethod
    def _sanitize_url(url: str) -> str:
        """Gỡ bỏ query string và fragment khỏi URL trước khi ghi log lỗi."""
        parts = urllib.parse.urlsplit(url)
        return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

    def _post_json(self, url: str, headers: dict[str, str], payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Lỗi HTTP {exc.code} từ {self.config.provider}: {detail[:400]}") from exc
        except urllib.error.URLError as exc:
            safe_url = self._sanitize_url(url)
            raise RuntimeError(
                f"Không kết nối được tới {self.config.provider} ({safe_url}): {exc.reason}"
            ) from exc

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        p = self.config.provider
        if p == "gemini":
            return self._complete_gemini(system_prompt, user_prompt, temperature)
        if p == "anthropic":
            return self._complete_anthropic(system_prompt, user_prompt, temperature)
        # openai, ollama, openai-compatible đều dùng chuẩn Chat Completions
        return self._complete_openai_compatible(system_prompt, user_prompt, temperature)

    def _complete_gemini(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        if not self.config.api_key:
            raise RuntimeError("Thiếu GEMINI_API_KEY (hoặc GOOGLE_API_KEY) để gọi Gemini API.")
        base = (self.config.base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        url = f"{base}/models/{self.config.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.config.api_key,
        }
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        data = self._post_json(url, headers, payload)
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"Gemini không trả về nội dung: {data}")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(part.get("text", "") for part in parts).strip()

    def _complete_anthropic(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        if not self.config.api_key:
            raise RuntimeError("Thiếu ANTHROPIC_API_KEY để gọi Claude API.")
        base = (self.config.base_url or "https://api.anthropic.com/v1").rstrip("/")
        url = f"{base}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.config.api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": self.config.model,
            "max_tokens": 8192,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        data = self._post_json(url, headers, payload)
        blocks = data.get("content") or []
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()

    def _complete_openai_compatible(self, system_prompt: str, user_prompt: str, temperature: float) -> str:
        if self.config.provider == "ollama":
            base = (self.config.base_url or os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434/v1").rstrip("/")
        else:
            base = (self.config.base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
            if self.config.provider == "openai" and not self.config.api_key:
                raise RuntimeError("Thiếu OPENAI_API_KEY để gọi OpenAI API.")

        url = f"{base}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"

        payload = {
            "model": self.config.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = self._post_json(url, headers, payload)
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"{self.config.provider} không trả về choices: {data}")
        return (choices[0].get("message", {}).get("content") or "").strip()
