"""Unit tests cho LLMClient và 2-pass Rewriter (mocked, không cần mạng)."""

from __future__ import annotations

import io
import json
import unittest
import urllib.error
from unittest import mock

from thoi_hon_van.llm import LLMClient, LLMConfig
from thoi_hon_van.rewriter import rewrite_text, sanitize_llm_output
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


class TestOutputSanitizer(unittest.TestCase):
    def test_strips_markdown_fence(self) -> None:
        raw = "```markdown\nDự án tăng 45% nhờ dùng đúng công cụ.\n```"
        self.assertEqual(sanitize_llm_output(raw), "Dự án tăng 45% nhờ dùng đúng công cụ.")

    def test_strips_assistant_prefix(self) -> None:
        raw = "Dưới đây là bài viết đã được biên tập:\n\nDự án tăng 45% nhờ dùng đúng công cụ."
        self.assertEqual(sanitize_llm_output(raw), "Dự án tăng 45% nhờ dùng đúng công cụ.")

    def test_strips_assistant_prefix_and_markdown_fence_together(self) -> None:
        raw = "Dưới đây là bản biên tập:\n\n```markdown\nDự án tăng 45% nhờ dùng đúng công cụ.\n```"
        self.assertEqual(sanitize_llm_output(raw), "Dự án tăng 45% nhờ dùng đúng công cụ.")

    def test_keeps_plain_text_untouched(self) -> None:
        raw = "Dự án tăng 45% nhờ dùng đúng công cụ."
        self.assertEqual(sanitize_llm_output(raw), raw)

    def test_rewrite_result_is_sanitized(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        llm = _SequenceLLM(["```markdown\nDự án tăng 45% nhờ dùng đúng công cụ.\n```"])
        res = rewrite_text("Dự án tăng 45% nhờ công cụ này.", profile, llm=llm, two_pass=False)  # type: ignore[arg-type]
        self.assertEqual(res.rewritten, "Dự án tăng 45% nhờ dùng đúng công cụ.")

    def test_empty_llm_output_raises(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        with self.assertRaises(RuntimeError):
            rewrite_text("Dự án tăng 45% nhờ công cụ này.", profile, llm=_SequenceLLM([""]), two_pass=False)  # type: ignore[arg-type]


class _TempCapturingLLM(_SequenceLLM):
    def __init__(self, responses: list[str]) -> None:
        super().__init__(responses)
        self.temperatures: list[float] = []

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        self.temperatures.append(temperature)
        return super().complete(system_prompt, user_prompt, temperature)


class TestCriticTemperature(unittest.TestCase):
    def test_second_pass_never_increases_temperature(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        llm = _TempCapturingLLM(
            [
                "Dự án tăng 45% nhờ công cụ này.",
                "Dự án tăng 45% nhờ dùng đúng công cụ.",
            ]
        )
        rewrite_text(  # type: ignore[arg-type]
            "Dự án tăng 45% nhờ công cụ này.", profile, llm=llm, two_pass=True, temperature=0.1
        )
        self.assertEqual(len(llm.temperatures), 2)
        self.assertLessEqual(llm.temperatures[1], llm.temperatures[0])
        self.assertEqual(llm.temperatures[1], 0.0)


if __name__ == "__main__":
    unittest.main()
