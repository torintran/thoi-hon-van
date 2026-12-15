"""Khóa đồng bộ giữa bản phát triển `skills/` và bản đóng gói `bundled_skills/`.

Skill trong `src/thoi_hon_van/bundled_skills/skills/` là bản được `thv install-skill`
sao chép ra máy người dùng. Nếu ai sửa `skills/` mà quên copy sang bundle, người cài
qua PyPI sẽ nhận bản cũ. Test này chặn đúng kiểu lỗi đó.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SOURCE = REPO_ROOT / "skills"
BUNDLED = REPO_ROOT / "src" / "thoi_hon_van" / "bundled_skills" / "skills"
PLUGIN_ROOT = REPO_ROOT / "plugin.json"
PLUGIN_BUNDLED = REPO_ROOT / "src" / "thoi_hon_van" / "bundled_skills" / "plugin.json"
# Bản cài cục bộ cho Claude Code, không bắt buộc phải có trong repo.
OPTIONAL_COPIES = (REPO_ROOT / ".claude" / "skills",)


def _skill_files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def _assert_trees_match(test: unittest.TestCase, source: dict[str, bytes], copy_root: Path) -> None:
    test.assertTrue(copy_root.is_dir(), f"Thiếu thư mục bản sao: {copy_root}")
    copied = _skill_files(copy_root)
    test.assertEqual(
        sorted(source),
        sorted(copied),
        f"Danh sách file lệch giữa skills/ và {copy_root}",
    )
    for name, content in source.items():
        test.assertEqual(content, copied[name], f"Nội dung lệch: {name} (so với {copy_root})")


class TestSkillSync(unittest.TestCase):
    def test_bundled_skills_match_source(self) -> None:
        source = _skill_files(SOURCE)
        self.assertTrue(source, "Không tìm thấy file nào trong skills/")
        _assert_trees_match(self, source, BUNDLED)

    def test_optional_local_copies_match_source(self) -> None:
        source = _skill_files(SOURCE)
        for copy_root in OPTIONAL_COPIES:
            if copy_root.is_dir():
                with self.subTest(copy=str(copy_root)):
                    _assert_trees_match(self, source, copy_root)

    def test_frontmatter_name_matches_folder(self) -> None:
        for skill_md in sorted(SOURCE.glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            match = re.search(r"(?m)^name:\s*(\S+)\s*$", text)
            self.assertIsNotNone(match, f"{skill_md} thiếu trường name trong frontmatter")
            self.assertEqual(match.group(1), skill_md.parent.name, f"name lệch thư mục: {skill_md}")

    def test_available_skills_match_folders(self) -> None:
        from thoi_hon_van.installer import AVAILABLE_SKILLS

        folders = {path.name for path in SOURCE.iterdir() if path.is_dir()}
        self.assertEqual(set(AVAILABLE_SKILLS), folders)

    def test_plugin_json_synced_and_valid(self) -> None:
        self.assertTrue(PLUGIN_ROOT.is_file(), "Thiếu plugin.json ở repo root")
        self.assertTrue(PLUGIN_BUNDLED.is_file(), "Thiếu bundled_skills/plugin.json")
        self.assertEqual(
            PLUGIN_ROOT.read_bytes(),
            PLUGIN_BUNDLED.read_bytes(),
            "plugin.json lệch giữa repo root và bundled_skills/",
        )
        data = json.loads(PLUGIN_ROOT.read_text(encoding="utf-8"))
        self.assertEqual(data.get("name"), "thoi-hon-van")
        self.assertTrue(data.get("version"))
        self.assertGreaterEqual(len(data.get("suggestedPrompts", [])), 4)

    def test_frontmatter_description_valid(self) -> None:
        for skill_md in sorted(SOURCE.glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            fm_match = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", text)
            self.assertIsNotNone(fm_match, f"{skill_md} thiếu YAML frontmatter")
            fm = fm_match.group(1)  # type: ignore[union-attr]
            desc_match = re.search(r"(?m)^description:\s*(.+)$", fm)
            self.assertIsNotNone(desc_match, f"{skill_md} thiếu trường description trong frontmatter")
            desc = desc_match.group(1).strip().strip("\"'")  # type: ignore[union-attr]
            self.assertGreater(len(desc), 10, f"{skill_md} description quá ngắn")
            self.assertLessEqual(len(desc), 1024, f"{skill_md} description vượt 1024 ký tự ({len(desc)})")


if __name__ == "__main__":
    unittest.main()
