"""Unit tests cho Fact-Preservation Guard."""

from __future__ import annotations

import unicodedata
import unittest
from pathlib import Path

from thoi_hon_van.facts import check_facts


class TestFactGuard(unittest.TestCase):
    def test_facts_preserved_passes(self) -> None:
        orig = (
            "Ngày 12/05/2025, báo cáo tại https://example.com/report cho thấy 68% người dùng "
            "chạy lệnh `thv lint` giảm lỗi xuống còn 12 điểm."
        )
        rewritten = (
            "Hôm 12/05/2025, số liệu từ https://example.com/report ghi nhận tới 68% người dùng "
            "khi chạy `thv lint` đã kéo điểm AI-slop xuống còn 12 điểm."
        )
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed)
        self.assertEqual(res.missing_numbers, [])
        self.assertEqual(res.missing_urls, [])
        self.assertEqual(res.missing_dates, [])
        self.assertEqual(res.missing_code_tokens, [])

    def test_missing_facts_detected(self) -> None:
        orig = "Dự án đạt 45% tăng trưởng vào 2025-03-01, xem tại https://example.com/a với lệnh `thv rewrite`."
        rewritten = "Dự án tăng trưởng mạnh vào đầu năm, rất đáng chú ý."
        res = check_facts(orig, rewritten)
        self.assertFalse(res.passed)
        self.assertIn("45%", res.missing_numbers)
        self.assertIn("2025-03-01", res.missing_dates)
        self.assertIn("https://example.com/a", res.missing_urls)
        self.assertIn("thv rewrite", res.missing_code_tokens)

    def test_url_trailing_punctuation_stripped(self) -> None:
        orig = "Xem chi tiết tại https://example.com/guide."
        rewritten = "Bạn có thể đọc thêm ở https://example.com/guide, rất rõ ràng!"
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed)
        self.assertEqual(res.missing_urls, [])

    def test_numbers_thousands_signs_currency_units_and_percent_spacing(self) -> None:
        orig = "Chi phí 1.000.000 đồng (tức $50), doanh thu 50tr, giảm -10% còn 68 %."
        rewritten = "Mức giá 1.000.000 đồng (khoảng $50), thu về 50tr, tụt -10% xuống 68%."
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed)
        self.assertEqual(res.missing_numbers, [])

        # Đổi dấu -10% -> 10% hoặc bỏ $50 -> 50 phải bị phát hiện
        broken = "Mức giá 1.000.000 đồng (khoảng 50), thu về 50tr, tăng 10% lên 68%."
        res_broken = check_facts(orig, broken)
        self.assertFalse(res_broken.passed)
        self.assertIn("-10%", res_broken.missing_numbers)
        self.assertIn("$50", res_broken.missing_numbers)

    def test_dates_ignore_common_fractions_and_normalize_zero_padding(self) -> None:
        orig = "Ngày 05/03/2025, nhóm làm việc 24/7 và hoàn thành 1/2 kế hoạch với điểm 10/10."
        rewritten = "Hôm 5/3/2025, cả đội chạy 24/7, xong 1/2 mục tiêu và được chấm 10/10."
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed)
        self.assertEqual(res.missing_dates, [])

        # Bỏ 1/2 hoặc 24/7 không được báo thiếu ngày tháng
        no_frac = "Hôm 5/3/2025, cả đội chạy hết tốc lực để hoàn thành mục tiêu."
        res_no_frac = check_facts(orig, no_frac)
        self.assertEqual(res_no_frac.missing_dates, [])

    def test_fenced_code_block_preserved_or_flagged(self) -> None:
        orig = "Ví dụ:\n\n```bash\nthv lint bai-viet.md\n```\n"
        kept = "Chạy lệnh sau:\n\n```bash\nthv lint bai-viet.md\n```\n"
        dropped = "Chạy lệnh kiểm tra bài viết là xong."
        self.assertTrue(check_facts(orig, kept).passed)
        res_dropped = check_facts(orig, dropped)
        self.assertFalse(res_dropped.passed)
        self.assertIn("thv lint bai-viet.md", res_dropped.missing_code_tokens)

    def test_nfd_normalized_input(self) -> None:
        orig = unicodedata.normalize("NFD", "Chi phí khoảng 1.000.000 đồng cho 2 ngày.")
        rewritten = unicodedata.normalize("NFC", "Tốn chừng 1.000.000 đồng trong 2 ngày.")
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed)


class TestNumberNormalization(unittest.TestCase):
    """Cùng một con số viết kiểu khác nhau không được báo là mất dữ kiện."""

    def test_thousands_separator_equals_plain_digits(self) -> None:
        res = check_facts("Doanh thu đạt 1.000.000 đồng.", "Doanh thu đạt 1000000 đồng.")
        self.assertTrue(res.passed, res.missing_numbers + res.added_numbers)

    def test_decimal_comma_equals_decimal_dot(self) -> None:
        res = check_facts("Giá 3,5 triệu đồng.", "Giá 3.5 triệu đồng.")
        self.assertTrue(res.passed, res.missing_numbers + res.added_numbers)

    def test_multiplier_unit_equals_expanded_value(self) -> None:
        for orig, new in (
            ("Giá 1,5 triệu đồng.", "Giá 1.500.000 đồng."),
            ("Giá 1,5TR đồng.", "Giá 1.500.000 đồng."),
            ("Có 2 triệu người.", "Có 2.000.000 người."),
            ("Doanh thu 50tr.", "Doanh thu 50.000.000."),
            ("Doanh thu 2 tỉ.", "Doanh thu 2 tỷ."),
        ):
            res = check_facts(orig, new)
            self.assertTrue(res.passed, f"{orig} -> {new}: {res.missing_numbers} {res.added_numbers}")

    def test_leading_zero_three_decimals_is_not_thousands(self) -> None:
        res = check_facts("Sai số 0.005.", "Sai số 5.")
        self.assertFalse(res.passed)
        self.assertIn("0.005", res.missing_numbers)

    def test_newline_resets_sentence_start_for_names(self) -> None:
        res = check_facts("# Tổng quan\nChúng tôi làm việc này.", "# Tổng quan\nHọ làm việc này.")
        self.assertEqual(res.missing_names, [])
        self.assertEqual(res.added_names, [])

    def test_real_change_still_detected(self) -> None:
        res = check_facts("Doanh thu 1.000.000 đồng.", "Doanh thu 900.000 đồng.")
        self.assertFalse(res.passed)
        self.assertEqual(res.missing_numbers, ["1.000.000 đồng"])
        self.assertEqual(res.added_numbers, ["900.000 đồng"])

    def test_currency_symbol_is_not_dropped_silently(self) -> None:
        res = check_facts("Giá $50.", "Giá 50.")
        self.assertFalse(res.passed)
        self.assertIn("$50", res.missing_numbers)


class TestSoftWarnings(unittest.TestCase):
    """Cảnh báo mềm: không chặn nhưng phải nêu ra để người viết tự kiểm tra."""

    def test_negation_dropped_warns(self) -> None:
        res = check_facts("Sản phẩm không hỗ trợ Windows.", "Sản phẩm hỗ trợ Windows.")
        self.assertTrue(res.passed)
        self.assertTrue(any("phủ định" in w for w in res.warnings))

    def test_negation_idiom_does_not_warn(self) -> None:
        res = check_facts(
            "Không thể phủ nhận rằng công cụ này nhanh.",
            "Công cụ này nhanh thật.",
        )
        self.assertEqual(res.warnings, [])

    def test_certainty_escalation_warns(self) -> None:
        res = check_facts("Có thể tăng 10%.", "Chắc chắn tăng 10%.")
        self.assertTrue(res.passed)
        self.assertTrue(any("khẳng định" in w for w in res.warnings))

    def test_dropped_list_and_headings_warn(self) -> None:
        res = check_facts("Gồm:\n- A\n- B\n- C", "Gồm A, B và C.")
        self.assertTrue(any("gạch đầu dòng" in w for w in res.warnings))
        res = check_facts("## Một\n\n## Hai\n\nnội dung", "Một hai nội dung")
        self.assertTrue(any("tiêu đề" in w for w in res.warnings))

    def test_code_comments_do_not_trigger_heading_warning(self) -> None:
        orig = "Ví dụ:\n```python\n# bước 1\n# bước 2\nprint(1)\n```"
        new = "Ví dụ:\n```python\n# bước 1\n# bước 2\nprint(1)\n```"
        self.assertEqual(check_facts(orig, new).warnings, [])
        # Kể cả khi đổi comment trong code không phải heading Markdown
        orig_with_headings = "# Mục 1\n```bash\n# comment 1\n# comment 2\necho ok\n```"
        new_without_code_comments = "# Mục 1\n```bash\necho ok\n```"
        self.assertFalse(any("tiêu đề" in w for w in check_facts(orig_with_headings, new_without_code_comments).warnings))

    def test_faithful_rewrite_has_no_warnings(self) -> None:
        res = check_facts(
            "Ngày 12/05/2025, báo cáo cho thấy 68% người dùng giảm lỗi.",
            "Hôm 12/05/2025, báo cáo ghi nhận 68% người dùng đã giảm lỗi.",
        )
        self.assertEqual(res.warnings, [])

    def test_added_negation_warns(self) -> None:
        res = check_facts("Sản phẩm hỗ trợ Windows.", "Sản phẩm không hỗ trợ Windows.")
        self.assertTrue(res.passed)
        self.assertTrue(any("phủ định" in w for w in res.warnings))

    def test_anchor_aligned_canceling_polarity_flip_warns(self) -> None:
        orig = "Redis không hỗ trợ transaction phức tạp. PostgreSQL hỗ trợ ACID đầy đủ."
        flipped = "Redis hỗ trợ transaction phức tạp. PostgreSQL không hỗ trợ ACID đầy đủ."
        res = check_facts(orig, flipped)
        self.assertTrue(res.passed)
        self.assertTrue(any("đảo cực" in w.lower() or "phủ định" in w.lower() for w in res.warnings))

    def test_stripped_hedging_or_added_certainty_warns(self) -> None:
        res = check_facts("Cách này có thể giảm khoảng 10% thời gian.", "Cách này giảm 10% thời gian.")
        self.assertTrue(res.passed)
        self.assertTrue(any("khẳng định" in w or "rào đón" in w for w in res.warnings))


class TestPhase3FactUpgrades(unittest.TestCase):
    def test_code_and_url_numbers_dates_are_masked(self) -> None:
        orig = "Xem https://example.com/2025-03-05/v2 và chạy `timeout=30` trên bản mới."
        rewritten = "Đọc https://example.com/2025-03-05/v2 rồi chạy lệnh `timeout=30`."
        res = check_facts(orig, rewritten)
        self.assertTrue(res.passed, res.to_dict())

    def test_iso_and_dmy_dates_unify(self) -> None:
        res = check_facts("Bản phát hành ngày 2025-03-05.", "Bản phát hành hôm 05/03/2025.")
        self.assertTrue(res.passed, res.missing_dates)
        self.assertEqual(res.missing_dates, [])

    def test_currency_time_trd_and_range_hyphen(self) -> None:
        for orig, new in (
            ("Giá 100$.", "Giá $100."),
            ("Độ trễ 5s.", "Độ trễ 5 giây."),
            ("Họp 10p.", "Họp 10 phút."),
            ("Chạy 2h.", "Chạy 2 giờ."),
            ("Chi phí 1,5trđ.", "Chi phí 1.500.000 đồng."),
            ("Giao hàng trong 5 - 10 ngày.", "Giao hàng khoảng 5 - 10 ngày."),
        ):
            res = check_facts(orig, new)
            self.assertTrue(res.passed, f"{orig} -> {new}: {res.missing_numbers} / {res.added_numbers}")

    def test_bold_markdown_proper_noun_and_whole_word_matching(self) -> None:
        orig = "Nhóm dùng **Python** và **Redis** cho dịch vụ này."
        dropped = "Nhóm dùng **Redis** cho dịch vụ này."
        res = check_facts(orig, dropped)
        self.assertFalse(res.passed)
        self.assertIn("Python", res.missing_names)

        # Whole-word matching: "Lan" không được khớp nhầm vào "lạnh" (substring trong từ khác)
        orig_lan = "Hôm qua tôi gặp Lan ở quán cà phê."
        new_cold = "Hôm qua trời rất lạnh ở quán cà phê."
        res_lan = check_facts(orig_lan, new_cold)
        self.assertFalse(res_lan.passed)
        self.assertIn("Lan", res_lan.missing_names)


class TestFactCheckPerformance(unittest.TestCase):
    def test_large_document_is_linear_enough(self) -> None:
        """Bản cũ là O(n²) trong _extract_names: 32 KB mất hơn 1 giây."""
        import time

        from thoi_hon_van.facts import check_facts as check

        root = Path(__file__).resolve().parent.parent
        sample = (root / "examples" / "sample_ai_slop.md").read_text(encoding="utf-8")
        big = sample * 30
        start = time.perf_counter()
        check(big, big)
        elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 0.6, f"check_facts quá chậm trên văn bản lớn: {elapsed:.2f}s")


if __name__ == "__main__":
    unittest.main()
