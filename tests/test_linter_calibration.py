"""Test hiệu chuẩn linter: tín hiệu 'chất liệu', cap theo luật, nén thang điểm, bộ eval."""

from __future__ import annotations

import unittest
from pathlib import Path

from thoi_hon_van.linter import _compress_score, lint_text
from thoi_hon_van.patterns import RULES

REPO_ROOT = Path(__file__).resolve().parent.parent

# Văn rỗng kiểu AI đời mới: sạch từ sáo nhưng toàn câu chung chung, chỉ có đại từ ngôi thứ nhất.
EMPTY_FIRST_PERSON = (
    "Mình tin rằng viết blog là cách tốt để phát triển bản thân. "
    "Mình thấy nó giúp sắp xếp suy nghĩ rõ ràng hơn. "
    "Mình cho rằng đó là cách để hiểu mình hơn. "
    "Mình nghĩ mọi người đều có thể làm được. "
    "Mình thấy điều đó thật đáng để thử."
)


class TestConcreteMaterialSignal(unittest.TestCase):
    def test_first_person_alone_is_not_concrete(self) -> None:
        report = lint_text(EMPTY_FIRST_PERSON)
        self.assertLess(report.metrics.concrete_sentence_ratio, 0.25)
        self.assertTrue(any("Văn rỗng" in note for note in report.rhythm_notes))
        self.assertGreater(report.ai_slop_score, 15)

    def test_first_person_with_real_experience_is_concrete(self) -> None:
        text = (
            "Mình đã thử ba cách khác nhau. Mình đọc lại log lần nữa. "
            "Mình sửa xong thì chạy ổn. Mình viết lại đoạn đó vào sổ tay. "
            "Mình dùng cách thứ ba."
        )
        report = lint_text(text)
        self.assertGreaterEqual(report.metrics.concrete_sentence_ratio, 0.6)


class TestScoreCalibration(unittest.TestCase):
    def test_rule_contribution_is_capped(self) -> None:
        # 4 câu, dưới ngưỡng kiểm tra nhịp điệu (5 câu) nên chỉ có điểm từ luật regex.
        text = "Công cụ này đóng vai trò then chốt. " * 4
        report = lint_text(text)
        rule = next(r for r in RULES if r.id == "ai-pivotal-role")
        self.assertEqual(report.raw_points, rule.weight * 2)
        self.assertGreaterEqual(sum(1 for f in report.findings if f.rule_id == rule.id), 4)

    def test_heavily_slopped_text_does_not_saturate_at_100(self) -> None:
        text = (REPO_ROOT / "examples" / "sample_ai_slop.md").read_text(encoding="utf-8")
        report = lint_text(text)
        self.assertGreater(report.raw_points, 50)
        self.assertLess(report.ai_slop_score, 100)
        self.assertEqual(report.ai_slop_score, _compress_score(report.raw_points))

    def test_compression_is_monotonic_and_bounded(self) -> None:
        scores = [_compress_score(points) for points in (0, 20, 50, 80, 120, 300, 1000)]
        self.assertEqual(scores[0], 0)
        self.assertEqual(scores[2], 50)
        self.assertEqual(scores, sorted(scores))
        self.assertTrue(all(score < 100 for score in scores))

    def test_category_points_explain_raw_score(self) -> None:
        report = lint_text(EMPTY_FIRST_PERSON)
        self.assertAlmostEqual(sum(report.category_points.values()), report.raw_points, delta=1)


class TestEvalCorpus(unittest.TestCase):
    """Khóa chất lượng: corpus người viết phải nằm dưới ngưỡng, corpus AI phải vượt ngưỡng."""

    def test_human_samples_are_not_flagged(self) -> None:
        for path in sorted((REPO_ROOT / "evals" / "human").glob("*.md")):
            report = lint_text(path.read_text(encoding="utf-8-sig"))
            self.assertLessEqual(report.ai_slop_score, 35, f"Chấm oan người viết: {path.name}")

    def test_ai_samples_are_flagged(self) -> None:
        for path in sorted((REPO_ROOT / "evals" / "ai").glob("*.md")):
            report = lint_text(path.read_text(encoding="utf-8-sig"))
            self.assertGreater(report.ai_slop_score, 35, f"Bỏ lọt văn AI: {path.name}")


class TestTranslationeseSignals(unittest.TestCase):
    """Tín hiệu danh từ hóa / bị động / lạm dụng danh sách vốn trước đây bị bỏ sót."""

    DENSE_NOMINALIZATION = (
        "Sự phát triển của thị trường trong việc áp dụng công nghệ nhằm mục đích tối ưu chi phí "
        "vận hành của doanh nghiệp. Việc thực hiện chuyển đổi số được thiết kế để mang lại sự thuận "
        "tiện tối ưu cho người dùng."
    )

    def test_nominalization_chain_is_flagged(self) -> None:
        report = lint_text(self.DENSE_NOMINALIZATION)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertIn("trans-nominalization-chain", rule_ids)
        self.assertIn("trans-purpose-formal", rule_ids)
        self.assertGreaterEqual(report.ai_slop_score, 20)

    def test_translationese_metrics_are_exposed(self) -> None:
        report = lint_text(self.DENSE_NOMINALIZATION)
        self.assertGreaterEqual(report.metrics.nominalization_count, 3)
        self.assertGreater(report.metrics.nominalization_per_100, 0)
        self.assertGreater(report.metrics.passive_count, 0)
        self.assertIn("translationese", report.category_points)

    def test_casual_vietnamese_passive_is_not_counted(self) -> None:
        # "gõ được hai dòng", "bị áp lực", "được rồi" là tiếng Việt tự nhiên, không phải bị động Tây.
        report = lint_text("Gõ được hai dòng. Bị áp lực quá. Được rồi, mai làm tiếp. Chạy được rồi.")
        self.assertEqual(report.metrics.passive_count, 0)

    def test_bold_label_list_metric(self) -> None:
        text = (
            "Mở đầu một đoạn văn bình thường cho đủ ngữ cảnh trước khi vào danh sách.\n\n"
            "- **Cá nhân hóa:** làm theo nhu cầu.\n"
            "- **Đo lường:** dùng số liệu.\n"
            "- **Tối ưu:** bỏ thứ thừa.\n"
            "- **Lặp lại:** giữ nhịp đều.\n"
            "- **Kiểm tra:** xem lại cuối tuần.\n"
        )
        report = lint_text(text)
        self.assertGreaterEqual(report.metrics.list_item_count, 5)
        self.assertGreaterEqual(report.metrics.list_line_ratio, 0.4)
        self.assertGreaterEqual(report.metrics.bold_label_bullet_count, 3)

    def test_mang_tinh_chat_is_not_double_counted(self) -> None:
        report = lint_text("Quy định này mang tính chất tham khảo.")
        matched = [f.rule_id for f in report.findings if "mang tính chất" in f.matched_text.lower()]
        self.assertEqual(matched, ["trans-purpose-formal"])


if __name__ == "__main__":
    unittest.main()
