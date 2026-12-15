"""Unit tests cho AI-slop Linter & Stylometric Analyzer."""

from __future__ import annotations

import unicodedata
import unittest

from thoi_hon_van.linter import analyze_metrics, lint_text, split_sentences
from thoi_hon_van.patterns import VIETNAMESE_PARTICLES


class TestVietnameseLinter(unittest.TestCase):
    def test_detects_heavy_ai_slop(self) -> None:
        ai_text = (
            "Chắc chắn rồi! Dưới đây là bài viết của bạn:\n\n"
            "Trong bối cảnh hiện nay, không thể phủ nhận rằng AI đóng vai trò then chốt. "
            "Đây không phải là công cụ đơn thuần — mà là kẻ thay đổi cuộc chơi. "
            "Nó không chỉ giúp bạn viết nhanh, mà còn nâng tầm trải nghiệm một cách liền mạch.\n\n"
            "Tóm lại, hãy nhớ rằng tương lai hứa hẹn nhiều điều thú vị! "
            "Hy vọng bài viết này mang lại nhiều giá trị cho bạn!"
        )
        report = lint_text(ai_text)
        self.assertGreaterEqual(report.ai_slop_score, 60)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertIn("bot-opening", rule_ids)
        self.assertIn("bot-closing", rule_ids)
        self.assertIn("ai-opener-context", rule_ids)
        self.assertIn("cadence-not-just-but-also", rule_ids)
        self.assertIn("cadence-textbook-conclusion", rule_ids)

    def test_natural_human_vietnamese_scores_low(self) -> None:
        human_text = (
            "Sáng nay trời mưa lất phất, mình pha ly cà phê phin rồi ngồi mở lại mấy bản nháp cũ. "
            "Đọc lại mấy bài viết hồi năm ngoái thấy hơi buồn cười.\n\n"
            "Hồi đó mình viết dài dòng lắm. Một ý đơn giản mà cứ vòng vo mãi không chịu vào thẳng chuyện. "
            "Giờ thì khác rồi. Cứ nghĩ sao viết vậy, miễn là người đọc hiểu ngay và thấy thật lòng."
        )
        report = lint_text(human_text)
        self.assertLessEqual(report.ai_slop_score, 15)
        self.assertEqual(report.metrics.dominant_self_pronoun, "mình")

    def test_ignores_code_blocks_tilde_fences_and_inline_code(self) -> None:
        text = (
            "Đoạn mẫu này chỉ chứa code:\n\n"
            "```text\n"
            "Trong bối cảnh hiện nay, không thể phủ nhận rằng tóm lại đây là AI slop.\n"
            "```\n\n"
            "~~~markdown\n"
            "Không chỉ giúp viết nhanh, mà còn nâng tầm trải nghiệm một cách liền mạch.\n"
            "~~~\n\n"
            "Mình tránh cụm `đóng vai trò then chốt` và `bức tranh toàn cảnh` khi viết."
        )
        report = lint_text(text)
        self.assertEqual(len(report.findings), 0)

    def test_pure_vietnamese_not_misclassified_as_english_code_switching(self) -> None:
        pure_vi = (
            "Trong bối cảnh hiện nay, nhiều người mang nhau ra chia việc thật nhanh để khai thác "
            "vai trò then chốt và vang danh khắp nơi mà không ngại đi lại nhiều lần."
        )
        metrics = analyze_metrics(pure_vi)
        self.assertEqual(metrics.code_switching_level, "none")
        self.assertEqual(metrics.code_switching_ratio, 0.0)

        mixed_vi = (
            "Mình dùng workflow mới để review prompt, deploy pipeline, và kiểm tra feedback "
            "trên server production mỗi sprint."
        )
        mixed_metrics = analyze_metrics(mixed_vi)
        self.assertIn(mixed_metrics.code_switching_level, ("moderate", "heavy"))

    def test_nfd_and_bom_inputs_still_trigger_rules(self) -> None:
        raw = "\ufeffChắc chắn rồi!\nTrong bối cảnh hiện nay, công cụ này đóng vai trò then chốt."
        nfd_text = unicodedata.normalize("NFD", raw)
        report = lint_text(nfd_text)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertIn("bot-opening", rule_ids)
        self.assertIn("ai-opener-context", rule_ids)
        self.assertIn("ai-pivotal-role", rule_ids)

    def test_mid_article_duoi_day_la_not_flagged_as_bot_opening(self) -> None:
        mid_doc = "Mình vừa thử xong quy trình mới.\n\nDưới đây là 3 bước cụ thể để bạn áp dụng."
        report = lint_text(mid_doc)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertNotIn("bot-opening", rule_ids)

        start_doc = "Dưới đây là bài viết theo yêu cầu của bạn:\n\nNội dung chính."
        report_start = lint_text(start_doc)
        self.assertIn("bot-opening", {f.rule_id for f in report_start.findings})

    def test_pronoun_overlap_and_endash_and_unique_particles(self) -> None:
        text = (
            "Chúng tôi đã thử cách này nhiều lần. Chúng tôi thấy ổn. "
            "Các bạn và mấy bạn có thể thử ngay."
        )
        metrics = analyze_metrics(text)
        self.assertNotIn("tôi", metrics.self_pronoun_counts)
        self.assertEqual(metrics.self_pronoun_counts.get("chúng tôi"), 2)
        self.assertNotIn("bạn", metrics.reader_pronoun_counts)
        self.assertEqual(metrics.reader_pronoun_counts.get("các bạn"), 1)
        self.assertEqual(metrics.reader_pronoun_counts.get("mấy bạn"), 1)

        endash_text = "Đây không phải là công cụ đơn thuần – mà là cách làm mới."
        report = lint_text(endash_text)
        self.assertIn("cadence-not-x-but-y", {f.rule_id for f in report.findings})

        self.assertEqual(len(VIETNAMESE_PARTICLES), len(set(VIETNAMESE_PARTICLES)))


class TestPhase3LinterUpgrades(unittest.TestCase):
    def test_new_high_precision_rules(self) -> None:
        text = (
            "Dự án này đặt nền móng cho giai đoạn mới và mang ý nghĩa chiến lược. "
            "Tưởng chừng như đơn giản nhưng thực chất rất phức tạp. "
            "Hệ thống được thiết kế bởi đội ngũ kỹ sư, từ đó giúp cải thiện tốc độ một cách đáng kể. "
            "Đây là bài toán không phải là kỹ thuật — mà là con người."
        )
        report = lint_text(text)
        rule_ids = {f.rule_id for f in report.findings}
        self.assertIn("ai-framing-cliche", rule_ids)
        self.assertIn("cadence-contrast-formula", rule_ids)
        self.assertIn("trans-passive-by", rule_ids)
        self.assertIn("trans-calque-connector", rule_ids)
        self.assertIn("trans-seamlessly", rule_ids)
        self.assertIn("cadence-not-x-but-y", rule_ids)

    def test_cv_normalized_burstiness_protects_concise_dialogue(self) -> None:
        dialogue = (
            "Anh đọc báo cáo chưa?\n\n"
            "Đọc rồi. Trang ba sai hai số.\n\n"
            "Sai chỗ nào? Tối qua tôi vừa đối chiếu lại xong.\n\n"
            "Chỗ tổng chi quý hai. Cộng lại đi, lệch mười hai triệu."
        )
        report = lint_text(dialogue)
        self.assertLessEqual(report.ai_slop_score, 15)
        self.assertFalse(any("Nhịp câu hơi phẳng" in n for n in report.rhythm_notes))

    def test_line_initial_dialogue_dashes_exempt_from_emdash_penalty(self) -> None:
        script = (
            "— Anh gửi bản nháp chưa?\n"
            "— Gửi hồi sáng rồi.\n"
            "— Nhóm kỹ thuật phản hồi sao?\n"
            "— Họ bảo cắt bớt hai đoạn mở đầu đi cho gọn.\n"
            "— Ừ, cắt ngay đi cho kịp chiều nay."
        )
        report = lint_text(script)
        self.assertEqual(report.metrics.em_dash_count, 0)
        self.assertEqual(len(report.findings), 0)
        self.assertLessEqual(report.ai_slop_score, 15)

    def test_nominalization_exclusions_and_reflexive_minh_zero_fp(self) -> None:
        text = (
            "Tôi thực sự thích cách xử lý sự cố hôm qua. "
            "Tôi tự mình kiểm tra log một mình suốt hai tiếng, làm hết mình để cứu bản thân mình khỏi mất dữ liệu. "
            "Sự nghiệp kỹ sư đôi khi gặp mấy sự đời éo le vậy đó."
        )
        report = lint_text(text)
        self.assertEqual(report.metrics.nominalization_count, 0)
        self.assertNotIn("mình", report.metrics.self_pronoun_counts)
        self.assertFalse(any("Nhảy đại từ" in n for n in report.rhythm_notes))
        self.assertEqual(report.ai_slop_score, 0)

    def test_split_sentences_semver_abbreviations_and_unicode_ellipsis(self) -> None:
        text = "Bản 0.2.0 do TS. Minh và PGS. Lan ở TP. HCM thử nghiệm, v.v. đều chạy ổn. Chờ chút… xong rồi!"
        sents = split_sentences(text)
        self.assertEqual(len(sents), 2)
        self.assertIn("0.2.0", sents[0])
        self.assertIn("v.v.", sents[0])
        metrics = analyze_metrics(text)
        self.assertEqual(metrics.ellipsis_count, 1)

    def test_urls_masked_and_informational_metrics_exposed(self) -> None:
        text = (
            "Mình đọc bài ở https://example.com/trong-boi-canh-hien-nay/dong-vai-tro-then-chot sáng nay.\n\n"
            "Bài viết ngắn gọn, chỉ có đúng ba ví dụ thực tế từ xưởng in."
        )
        report = lint_text(text)
        self.assertEqual(len(report.findings), 0)
        self.assertGreater(report.metrics.root_ttr, 0.0)
        self.assertGreaterEqual(report.metrics.paragraph_length_std, 0.0)

    def test_human_observational_essay_scores_low(self) -> None:
        essay = (
            "Buổi sáng ở con hẻm nhỏ bắt đầu bằng tiếng kéo cửa sắt từ tiệm tạp hóa đầu dãy, "
            "rồi mới tới tiếng xe máy nổ giòn ngoài mặt đường lớn. "
            "Người bán hàng bày mấy rổ rau ra trước hiên, xếp ngay ngắn như mọi ngày. "
            "Nhịp sống ở đây chậm vậy thôi.\n\n"
            "Mấy cuốn sổ cũ nằm im trên giá sách suốt ba năm liền, tới hôm qua mình tình cờ mở lại "
            "thì vẫn nhận ra nét chữ vội của năm 2021. Có những thứ ghi ngắn gọn lại là đủ nhớ."
        )
        report = lint_text(essay)
        self.assertEqual(len(report.findings), 0)
        self.assertLessEqual(report.ai_slop_score, 15)


if __name__ == "__main__":
    unittest.main()
