"""Unit tests cho Voice Clone Engine."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from thoi_hon_van.linter import lint_text
from thoi_hon_van.voice import (
    compile_voice_prompt,
    extract_voice_profile,
    format_voice_markdown,
    list_voices,
    load_voice,
    save_voice_profile,
    validate_profile_id,
)


class _DummyLLM:
    def __init__(self, response: str) -> None:
        self._response = response

    def complete(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        return self._response


class TestVoiceClone(unittest.TestCase):
    def test_presets_load_cleanly_and_anchors_have_zero_slop(self) -> None:
        voices = list_voices()
        ids = {v["id"] for v in voices}
        expected = {
            "blog-tam-su",
            "chuyen-gia-thuc-chien",
            "ke-chuyen-cafe",
            "phan-tich-sau",
            "tu-nhien-toi-gian",
        }
        self.assertTrue(expected.issubset(ids))

        for preset_id in expected:
            profile = load_voice(preset_id)
            for anchor in profile.get("dna", {}).get("sample_anchors", []):
                report = lint_text(anchor)
                self.assertEqual(
                    report.ai_slop_score,
                    0,
                    f"Preset '{preset_id}' anchor has AI-slop score {report.ai_slop_score}: {anchor}",
                )

        profile = load_voice("blog-tam-su")
        prompt = compile_voice_prompt(profile)
        self.assertIn("Blog Tâm Sự Đời Thường", prompt)
        self.assertIn("mình / bạn", prompt)

    def test_presets_load_when_outside_repo_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            fake_home.mkdir()
            with (
                mock.patch("thoi_hon_van.voice.get_project_root", return_value=None),
                mock.patch("pathlib.Path.home", return_value=fake_home),
            ):
                voices = list_voices()
                ids = {v["id"] for v in voices}
                self.assertIn("tu-nhien-toi-gian", ids)
                self.assertIn("blog-tam-su", ids)
                loaded = load_voice("tu-nhien-toi-gian")
                self.assertEqual(loaded["id"], "tu-nhien-toi-gian")

    def test_extract_and_save_custom_profile(self) -> None:
        samples = [
            (
                "Hồi trước mình hay thức khuya viết blog. Thật ra không phải vì rảnh đâu, "
                "chỉ là ban đêm yên tĩnh nên đầu óc dễ tập trung hơn. "
                "Bạn có bao giờ thấy viết lúc 11 giờ đêm trôi hơn hẳn ban ngày không?\n\n"
                "Mình cứ mở một bản nhạc nhẹ, tắt hết thông báo rồi gõ một mạch chừng ba mươi phút. "
                "Xong xuôi đi ngủ, sáng mai dậy đọc lại sửa vài chữ là đăng được ngay."
            ),
            (
                "Nói thật là mình không thích mấy bài viết dài lê thê toàn chữ là chữ. "
                "Viết ngắn thôi, nhưng câu nào ra câu đó. "
                "Nếu một ý có thể nói trong mười chữ thì đừng cố kéo dài thành ba mươi chữ làm gì."
            ),
        ]
        profile = extract_voice_profile(samples, profile_id="test-author", display_name="Giọng Test")
        self.assertEqual(profile["id"], "test-author")
        self.assertIn("mình", profile["metrics"]["pronoun_pair"])
        self.assertGreaterEqual(len(profile["dna"]["sample_anchors"]), 1)

        with tempfile.TemporaryDirectory() as tmp:
            json_path, md_path = save_voice_profile(profile, target_dir=Path(tmp))
            self.assertTrue(json_path.is_file())
            self.assertTrue(md_path.is_file())
            reloaded = load_voice(str(json_path))
            self.assertEqual(reloaded["name"], "Giọng Test")

    def test_profile_id_validation_blocks_path_traversal(self) -> None:
        for bad_id in ("../../foo", "../bar", "a/b", "a\\b", "BadCaps", "has space", "", "a" * 65, "-lead-dash"):
            with self.assertRaises(ValueError):
                validate_profile_id(bad_id)
        self.assertEqual(validate_profile_id("minh_blog-01"), "minh_blog-01")

        with self.assertRaises(ValueError):
            extract_voice_profile(["Một câu mẫu ngắn gọn."], profile_id="../../evil")

        with self.assertRaises(ValueError):
            save_voice_profile({"id": "../../evil", "metrics": {}, "dna": {}})

    def test_llm_dna_json_error_and_type_coercion(self) -> None:
        bad_llm = _DummyLLM("{not valid json")
        with self.assertRaises(ValueError):
            extract_voice_profile(["Mình viết một đoạn ngắn gọn để thử nghiệm."], profile_id="ok-id", llm=bad_llm)  # type: ignore[arg-type]

        # LLM trả string thay vì list cho tone_keywords / signature_phrases
        string_fields_llm = _DummyLLM(
            '{"persona": "Gần gũi", "tone_keywords": "ấm áp, chân thật", '
            '"opening_style": "Vào thẳng", "closing_style": "Gọn", '
            '"signature_phrases": "thật ra, nói thẳng", "anti_patterns": "không rào đón"}'
        )
        profile = extract_voice_profile(
            ["Mình viết một đoạn ngắn gọn để thử nghiệm."],
            profile_id="coerced-id",
            llm=string_fields_llm,  # type: ignore[arg-type]
        )
        self.assertEqual(profile["dna"]["tone_keywords"], ["ấm áp", "chân thật"])
        self.assertEqual(profile["dna"]["signature_phrases"], ["thật ra", "nói thẳng"])
        self.assertEqual(profile["dna"]["anti_patterns"], ["không rào đón"])

    def test_empty_bom_only_sample_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            extract_voice_profile(["\ufeff   \n"], profile_id="empty-bom")

    def test_offline_signature_phrases_bmp_emoji_and_anchor_diversity(self) -> None:
        samples = [
            (
                "Thật ra mình thấy làm gọn vẫn hơn ✅. "
                "Thật ra nếu viết dài quá thì đọc mệt lắm. "
                "Nói chung cứ chạy thử rồi đo lại số liệu cho chắc ăn nhé!"
            ),
            (
                "Thật ra nhóm mình vừa đổi quy trình tuần trước ⚡. "
                "Mỗi sáng họp đứng mười phút, xong ai về việc nấy không lan man. "
                "Đỡ tốn hẳn một buổi chiều vô ích luôn."
            ),
        ]
        profile = extract_voice_profile(samples, profile_id="offline-rich", display_name="Offline Rich")
        self.assertTrue(profile["metrics"]["uses_emoji"])
        self.assertGreaterEqual(len(profile["dna"]["signature_phrases"]), 1)
        self.assertGreaterEqual(len(profile["dna"]["sample_anchors"]), 2)

    def test_craft_reference_examples_compliance(self) -> None:
        examples_dir = Path(__file__).resolve().parent.parent / "voices" / "examples"
        expected_ids = ("doi-thoai-kich-ban", "tan-van-quan-sat")
        for ex_id in expected_ids:
            json_path = examples_dir / f"{ex_id}.json"
            self.assertTrue(json_path.is_file(), f"Thiếu craft example: {json_path}")
            profile = load_voice(str(json_path))
            self.assertEqual(validate_profile_id(profile["id"]), ex_id)
            self.assertEqual(profile.get("category"), "example")

            # (a) Explicit craft-reference disclaimer & copyright-safe excerpt bounds
            disclaimer = str(profile.get("disclaimer", "")).strip()
            self.assertTrue(disclaimer, f"{ex_id} thiếu trường disclaimer")
            self.assertIn("100%", disclaimer)
            self.assertIn("bản quyền", disclaimer.lower())

            # (b) Strict anti-hallucination guardrails & valid render/compile
            anti_patterns = profile.get("dna", {}).get("anti_patterns", [])
            self.assertTrue(
                any("không bịa" in ap.lower() for ap in anti_patterns),
                f"{ex_id} thiếu anti-pattern cấm bịa dữ kiện",
            )
            self.assertIn(ex_id, format_voice_markdown(profile))
            self.assertTrue(len(compile_voice_prompt(profile)) > 200)

            # (c) Zero AI-slop regression & fair-use/craft-sample length bounds on all anchors
            anchors = profile.get("dna", {}).get("sample_anchors", [])
            self.assertGreaterEqual(len(anchors), 2)
            for idx, anchor in enumerate(anchors, 1):
                word_count = len(anchor.split())
                self.assertLessEqual(
                    word_count,
                    100,
                    f"{ex_id} anchor #{idx} quá dài ({word_count} từ > 100 từ)",
                )
                report = lint_text(anchor)
                self.assertEqual(
                    report.ai_slop_score,
                    0,
                    f"Craft example '{ex_id}' anchor #{idx} có AI-slop score {report.ai_slop_score}",
                )


if __name__ == "__main__":
    unittest.main()
