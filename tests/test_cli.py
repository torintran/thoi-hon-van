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


if __name__ == "__main__":
    unittest.main()
