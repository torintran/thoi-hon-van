"""Unit tests cho Fact-Preservation Guard."""

from __future__ import annotations

import unicodedata
import unittest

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


if __name__ == "__main__":
    unittest.main()
