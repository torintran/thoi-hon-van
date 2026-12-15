"""Unit tests cho CLI `thv`."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from thoi_hon_van.cli import build_parser, main


class TestCLI(unittest.TestCase):
    def test_rewrite_default_voice_is_tu_nhien_toi_gian(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["rewrite", "input.md"])
        self.assertEqual(args.voice, "tu-nhien-toi-gian")

    def test_lint_bom_file_and_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bom_file = Path(tmp) / "bom.md"
            bom_file.write_bytes("\ufeffChắc chắn rồi!\nTrong bối cảnh hiện nay, rất tốt.".encode("utf-8"))

            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(["lint", str(bom_file), "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(out.getvalue())
            rule_ids = {f["rule_id"] for f in payload["findings"]}
            self.assertIn("bot-opening", rule_ids)

        # Empty BOM file -> 0 paragraphs
        with tempfile.TemporaryDirectory() as tmp:
            empty_bom = Path(tmp) / "empty_bom.md"
            empty_bom.write_bytes("\ufeff".encode("utf-8"))
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(["lint", str(empty_bom), "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["metrics"]["paragraph_count"], 0)

        # Stdin with BOM
        out = io.StringIO()
        with mock.patch("sys.stdin", io.StringIO("\ufeffChắc chắn rồi! Đây là bài mẫu.")), redirect_stdout(out):
            rc = main(["lint", "-", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out.getvalue())
        self.assertIn("bot-opening", {f["rule_id"] for f in payload["findings"]})

    def test_check_facts_rejects_double_stdin(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = main(["check-facts", "-", "-"])
        self.assertEqual(rc, 1)
        self.assertIn("stdin", err.getvalue().lower())

    def test_voice_list_formats_cleanly(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = main(["voice", "list"])
        self.assertEqual(rc, 0)
        output = out.getvalue()
        self.assertIn("tu-nhien-toi-gian", output)
        self.assertIn("giữ theo văn bản gốc", output)

    def test_voice_list_json_and_show(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = main(["voice", "list", "--json"])
        self.assertEqual(rc, 0)
        profiles = json.loads(out.getvalue())
        self.assertIsInstance(profiles, list)
        self.assertIn("tu-nhien-toi-gian", {p["id"] for p in profiles})

        out_show = io.StringIO()
        with redirect_stdout(out_show):
            rc_show = main(["voice", "show", "tu-nhien-toi-gian", "--json"])
        self.assertEqual(rc_show, 0)
        shown = json.loads(out_show.getvalue())
        self.assertEqual(shown["id"], "tu-nhien-toi-gian")

        example_path = Path(__file__).resolve().parent.parent / "voices" / "examples" / "doi-thoai-kich-ban.json"
        out_ex = io.StringIO()
        with redirect_stdout(out_ex):
            rc_ex = main(["voice", "show", str(example_path)])
        self.assertEqual(rc_ex, 0)
        self.assertIn("doi-thoai-kich-ban", out_ex.getvalue())

    def test_lint_max_score_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            slop_file = Path(tmp) / "slop.md"
            slop_file.write_text(
                "Chắc chắn rồi! Trong bối cảnh hiện nay, không thể phủ nhận rằng AI đóng vai trò then chốt.",
                encoding="utf-8",
            )
            out = io.StringIO()
            with redirect_stdout(out):
                rc_fail = main(["lint", str(slop_file), "--max-score", "10", "--json"])
            self.assertEqual(rc_fail, 1)

            out_ok = io.StringIO()
            with redirect_stdout(out_ok):
                rc_ok = main(["lint", str(slop_file), "--max-score", "99", "--json"])
            self.assertEqual(rc_ok, 0)

    def test_check_facts_strict_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orig = Path(tmp) / "orig.md"
            new = Path(tmp) / "new.md"
            orig.write_text("Sản phẩm không hỗ trợ Windows.", encoding="utf-8")
            new.write_text("Sản phẩm hỗ trợ Windows.", encoding="utf-8")

            out = io.StringIO()
            with redirect_stdout(out):
                rc_normal = main(["check-facts", str(orig), str(new), "--json"])
            self.assertEqual(rc_normal, 0)
            payload = json.loads(out.getvalue())
            self.assertTrue(payload["passed"])
            self.assertTrue(payload["warnings"])

            out_strict = io.StringIO()
            with redirect_stdout(out_strict):
                rc_strict = main(["check-facts", str(orig), str(new), "--strict", "--json"])
            self.assertEqual(rc_strict, 1)


if __name__ == "__main__":
    unittest.main()
