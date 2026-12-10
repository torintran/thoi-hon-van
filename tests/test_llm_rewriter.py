"""Unit tests cho LLMClient và 2-pass Rewriter (mocked, không cần mạng)."""

from __future__ import annotations

import io
import json
import unittest
import urllib.error
from unittest import mock

from thoi_hon_van.llm import LLMClient, LLMConfig
from thoi_hon_van.rewriter import rewrite_text
from thoi_hon_van.voice import load_voice


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, *_args: object) -> None:
        return None


class _SequenceLLM:
    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        idx = min(self.calls, len(self._responses) - 1)
        self.calls += 1
        return self._responses[idx]


class TestLLMClient(unittest.TestCase):
    def test_gemini_uses_header_not_query_param(self) -> None:
        client = LLMClient(
            LLMConfig(
                provider="gemini",
                model="gemini-2.5-flash",
                api_key="SECRET_GEMINI_KEY_123",
                base_url="https://example.invalid/v1beta",
            )
        )
        captured: dict[str, object] = {}

        def fake_urlopen(req: object, timeout: int = 120) -> _FakeHTTPResponse:
            captured["url"] = getattr(req, "full_url")
            captured["headers"] = dict(getattr(req, "header_items")())
            return _FakeHTTPResponse({"candidates": [{"content": {"parts": [{"text": "Xin chào"}]}}]})

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            out = client.complete("sys", "user")

        self.assertEqual(out, "Xin chào")
        self.assertNotIn("SECRET_GEMINI_KEY_123", str(captured["url"]))
        self.assertNotIn("?key=", str(captured["url"]))
        headers_lower = {k.lower(): v for k, v in captured["headers"].items()}  # type: ignore[union-attr]
        self.assertEqual(headers_lower.get("x-goog-api-key"), "SECRET_GEMINI_KEY_123")

    def test_urlerror_strips_query_string_and_never_leaks_key(self) -> None:
        client = LLMClient(
            LLMConfig(
                provider="gemini",
                model="gemini-2.5-flash",
                api_key="SECRET_GEMINI_KEY_999",
                base_url="https://example.invalid/v1beta",
            )
        )
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("DNS failure")):
            with self.assertRaises(RuntimeError) as ctx:
                client._post_json(
                    "https://example.invalid/v1beta/models/x:generateContent?key=SECRET_GEMINI_KEY_999",
                    {"Content-Type": "application/json"},
                    {},
                )
        msg = str(ctx.exception)
        self.assertNotIn("SECRET_GEMINI_KEY_999", msg)
        self.assertNotIn("?key=", msg)
        self.assertIn("https://example.invalid/v1beta/models/x:generateContent", msg)

    def test_anthropic_uses_8192_max_tokens(self) -> None:
        client = LLMClient(
            LLMConfig(
                provider="anthropic",
                model="claude-3-5-sonnet-latest",
                api_key="SECRET_ANTHROPIC",
            )
        )
        captured_payload: dict[str, object] = {}

        def fake_urlopen(req: object, timeout: int = 120) -> _FakeHTTPResponse:
            captured_payload.update(json.loads(getattr(req, "data").decode("utf-8")))
            return _FakeHTTPResponse({"content": [{"type": "text", "text": "Bản viết lại"}]})

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            out = client.complete("sys", "user")

        self.assertEqual(out, "Bản viết lại")
        self.assertEqual(captured_payload.get("max_tokens"), 8192)


class TestRewriter(unittest.TestCase):
    def test_pass2_regression_is_rejected_and_pass1_kept(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        original = "Trong bối cảnh hiện nay, dự án tăng 45% nhờ công cụ này."
        # Pass 1 giữ đủ 45%, còn mùi AI (score > 15 để kích hoạt Pass 2)
        pass1 = (
            "Không thể phủ nhận rằng dự án tăng 45% và đóng vai trò then chốt. "
            "Đây không phải là công cụ đơn thuần — mà là giải pháp đáng thử."
        )
        # Pass 2 làm mất số 45% (fact regression)
        pass2_regressed = "Dự án tăng trưởng rất tốt nhờ giải pháp mới này."

        llm = _SequenceLLM([pass1, pass2_regressed])
        res = rewrite_text(original, profile, llm=llm, two_pass=True)  # type: ignore[arg-type]
        self.assertEqual(llm.calls, 2)
        self.assertEqual(res.passes_used, 2)
        self.assertEqual(res.rewritten, pass1)
        self.assertTrue(res.fact_check.passed)

    def test_pass2_score_regression_is_rejected(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        original = "Trong bối cảnh hiện nay, dự án tăng 45% nhờ công cụ này."
        pass1 = (
            "Không thể phủ nhận rằng dự án tăng 45% và đóng vai trò then chốt. "
            "Đây không phải là công cụ đơn thuần — mà là giải pháp đáng thử."
        )
        # Pass 2 giữ 45% nhưng thêm nhiều AI-slop hơn Pass 1
        pass2_worse_score = (
            "Chắc chắn rồi! Trong bối cảnh hiện nay, không thể phủ nhận rằng dự án tăng 45% "
            "và đóng vai trò then chốt. Đây không phải là công cụ đơn thuần — mà là kẻ thay đổi cuộc chơi."
        )

        llm = _SequenceLLM([pass1, pass2_worse_score])
        res = rewrite_text(original, profile, llm=llm, two_pass=True)  # type: ignore[arg-type]
        self.assertEqual(res.passes_used, 2)
        self.assertEqual(res.rewritten, pass1)

    def test_pass2_improvement_is_accepted(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        original = "Trong bối cảnh hiện nay, dự án tăng 45% nhờ công cụ này."
        pass1 = (
            "Không thể phủ nhận rằng dự án tăng 45% và đóng vai trò then chốt. "
            "Đây không phải là công cụ đơn thuần — mà là giải pháp đáng thử."
        )
        pass2_better = "Dự án tăng 45% nhờ dùng đúng công cụ này."

        llm = _SequenceLLM([pass1, pass2_better])
        res = rewrite_text(original, profile, llm=llm, two_pass=True)  # type: ignore[arg-type]
        self.assertEqual(res.passes_used, 2)
        self.assertEqual(res.rewritten, pass2_better)
        self.assertTrue(res.fact_check.passed)
        self.assertEqual(res.after_report.ai_slop_score, 0)


if __name__ == "__main__":
    unittest.main()
