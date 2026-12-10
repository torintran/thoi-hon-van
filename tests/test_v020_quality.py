"""Test cho các cải tiến v0.2.0: phát hiện văn rỗng, giảm chấm oan, chống bịa dữ kiện."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from thoi_hon_van.facts import check_facts
from thoi_hon_van.linter import lint_text
from thoi_hon_van.rewriter import rewrite_text
from thoi_hon_van.voice import load_voice

REPO_ROOT = Path(__file__).resolve().parent.parent

EMPTY_AI_TEXT = (
    "Viết blog là một hoạt động mang tính chất chia sẻ kiến thức và kinh nghiệm cá nhân. "
    "Người viết cần xác định rõ đối tượng độc giả mục tiêu trước khi bắt đầu. "
    "Nội dung bài viết nên được tổ chức theo một cấu trúc logic và dễ theo dõi. "
    "Việc lựa chọn chủ đề phù hợp sẽ giúp thu hút sự quan tâm của người đọc. "
    "Ngoài ra, người viết cũng cần chú ý đến cách trình bày và hình ảnh minh họa. "
    "Điều này góp phần nâng cao chất lượng tổng thể của bài viết. "
    "Cuối cùng, việc duy trì tần suất đăng bài đều đặn là yếu tố quan trọng."
)

HUMAN_TEXT = (
    "Hôm qua mình thức tới 2 giờ sáng để sửa con bug đó. Mình không chỉ mệt mà còn cáu. "
    "Sáng ra uống ly cà phê đen, đọc lại log thì thấy lỗi nằm ở đúng một dấu phẩy. "
    "Thật ra cũng buồn cười. Đội mình đã thử ba cách, cách thứ ba mới chạy."
)


class _SequenceLLM:
    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls = 0
        self.prompts: list[str] = []

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        self.prompts.append(user_prompt)
        idx = min(self.calls, len(self._responses) - 1)
        self.calls += 1
        return self._responses[idx]


class TestEmptyProseDetection(unittest.TestCase):
    def test_clean_but_empty_ai_text_is_flagged(self) -> None:
        report = lint_text(EMPTY_AI_TEXT)
        self.assertGreater(report.ai_slop_score, 35)
        self.assertLess(report.metrics.concrete_sentence_ratio, 0.25)
        self.assertTrue(any("Văn rỗng" in n for n in report.rhythm_notes))

    def test_concrete_human_text_scores_low(self) -> None:
        report = lint_text(HUMAN_TEXT)
        self.assertLessEqual(report.ai_slop_score, 15)
        # "không chỉ mệt mà còn cáu" là câu nói thường, không phải cấu trúc AI
        self.assertNotIn("cadence-not-just-but-also", {f.rule_id for f in report.findings})

    def test_mid_paragraph_textbook_conclusion_detected(self) -> None:
        text = "Máy chạy êm. Pin dùng được cả ngày. Nhìn chung, đây là lựa chọn đáng cân nhắc."
        self.assertIn("cadence-textbook-conclusion", {f.rule_id for f in lint_text(text).findings})

    def test_mid_document_exclamation_not_bot_opening(self) -> None:
        text = "Mình chạy thử lại lần nữa.\nTuyệt vời! Lần này qua hết test."
        self.assertNotIn("bot-opening", {f.rule_id for f in lint_text(text).findings})


class TestFabricationGuard(unittest.TestCase):
    def test_added_numbers_fail(self) -> None:
        res = check_facts("Viết blog giúp bạn nghĩ rõ hơn.", "Viết blog mỗi tuần 2 bài giúp bạn nghĩ rõ hơn 50%.")
        self.assertFalse(res.passed)
        self.assertIn("50%", res.added_numbers)

    def test_missing_and_added_names(self) -> None:
        orig = "Tuần trước mình gặp anh Nguyễn Văn Nam ở Hà Nội để bàn về Notion, GitHub Actions."
        new = "Tuần trước mình gặp anh Nam ở Hà Nội, bàn chuyện Notion và GitHub Actions với chị Lan."
        res = check_facts(orig, new)
        self.assertFalse(res.passed)
        self.assertIn("Nguyễn Văn Nam", res.missing_names)
        self.assertIn("Lan", res.added_names)

    def test_placeholders_are_not_facts(self) -> None:
        orig = "Viết blog giúp ích cho sự nghiệp."
        new = "Viết blog giúp ích cho sự nghiệp. [Thêm: một lần bài viết giúp bạn có khách]"
        res = check_facts(orig, new)
        self.assertTrue(res.passed)
        self.assertEqual(res.added_names, [])


class TestCriticPass(unittest.TestCase):
    def test_second_pass_runs_even_when_linter_is_clean(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        original = "Dự án tăng 45% nhờ công cụ này."
        clean_pass1 = "Dự án tăng 45% nhờ dùng đúng công cụ."
        llm = _SequenceLLM([clean_pass1, clean_pass1])
        res = rewrite_text(original, profile, llm=llm, two_pass=True)  # type: ignore[arg-type]
        self.assertEqual(llm.calls, 2)
        self.assertEqual(res.passes_used, 2)
        self.assertIn("BẢN GỐC", llm.prompts[1])

    def test_fabricated_pass_is_not_preferred(self) -> None:
        profile = load_voice("tu-nhien-toi-gian")
        original = "Dự án tăng 45% nhờ công cụ này."
        honest = "Dự án tăng 45% nhờ dùng đúng công cụ."
        fabricated = "Hồi năm 2023 team mình dùng thử 3 tháng, dự án tăng 45% nhờ công cụ."
        llm = _SequenceLLM([honest, fabricated])
        res = rewrite_text(original, profile, llm=llm, two_pass=True)  # type: ignore[arg-type]
        self.assertEqual(res.rewritten, honest)


class _CapturingLLM(_SequenceLLM):
    def __init__(self, responses: list[str]) -> None:
        super().__init__(responses)
        self.systems: list[str] = []

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        self.systems.append(system_prompt)
        return super().complete(system_prompt, user_prompt, temperature)


class TestPlaceholderMode(unittest.TestCase):
    def test_placeholders_off_by_default(self) -> None:
        llm = _CapturingLLM(["Dự án tăng 45% nhờ công cụ này."])
        rewrite_text("Dự án tăng 45% nhờ công cụ này.", load_voice("tu-nhien-toi-gian"), llm=llm, two_pass=False)  # type: ignore[arg-type]
        self.assertNotIn("[Thêm:", llm.systems[0])

    def test_placeholders_opt_in(self) -> None:
        llm = _CapturingLLM(["Dự án tăng 45% nhờ công cụ này."])
        rewrite_text(  # type: ignore[arg-type]
            "Dự án tăng 45% nhờ công cụ này.", load_voice("tu-nhien-toi-gian"), llm=llm, two_pass=False, placeholders=True
        )
        self.assertIn("CHẾ ĐỘ ĐÁNH DẤU", llm.systems[0])


class TestPresetsSynced(unittest.TestCase):
    def test_repo_presets_match_packaged_presets(self) -> None:
        repo_dir = REPO_ROOT / "voices" / "presets"
        pkg_dir = REPO_ROOT / "src" / "thoi_hon_van" / "presets"
        repo_files = sorted(p.name for p in repo_dir.glob("*.json"))
        self.assertEqual(repo_files, sorted(p.name for p in pkg_dir.glob("*.json")))
        for name in repo_files:
            self.assertEqual(
                json.loads((repo_dir / name).read_text(encoding="utf-8")),
                json.loads((pkg_dir / name).read_text(encoding="utf-8")),
                f"Preset {name} không đồng bộ giữa voices/presets và src/thoi_hon_van/presets",
            )


if __name__ == "__main__":
    unittest.main()
