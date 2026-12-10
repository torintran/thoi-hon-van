"""Unit tests cho trình cài đặt nhanh Agent Skills / Antigravity Plugin từ PyPI."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from thoi_hon_van.cli import main
from thoi_hon_van.installer import AVAILABLE_SKILLS, install_skills


class TestSkillInstaller(unittest.TestCase):
    def test_bundled_skills_synced_with_repo_root(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        bundled_root = repo_root / "src" / "thoi_hon_van" / "bundled_skills"

        self.assertEqual(
            (repo_root / "plugin.json").read_bytes(),
            (bundled_root / "plugin.json").read_bytes(),
            "plugin.json ở root và bundled_skills phải giống nhau từng byte.",
        )

        root_skill_files = sorted(
            p.relative_to(repo_root / "skills")
            for p in (repo_root / "skills").rglob("*")
            if p.is_file()
        )
        bundled_skill_files = sorted(
            p.relative_to(bundled_root / "skills")
            for p in (bundled_root / "skills").rglob("*")
            if p.is_file()
        )
        self.assertEqual(root_skill_files, bundled_skill_files)
        for rel in root_skill_files:
            self.assertEqual(
                (repo_root / "skills" / rel).read_bytes(),
                (bundled_root / "skills" / rel).read_bytes(),
                f"File skill không đồng bộ: {rel}",
            )

    def test_install_antigravity_global_plugin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp) / "home"
            result = install_skills("antigravity", home=fake_home)
            self.assertEqual(result["mode"], "plugin")
            plugin_dir = fake_home / ".gemini" / "config" / "plugins" / "thoi-hon-van"
            self.assertEqual(Path(result["destination"]), plugin_dir)
            self.assertTrue((plugin_dir / "plugin.json").is_file())
            for skill in AVAILABLE_SKILLS:
                self.assertTrue((plugin_dir / "skills" / skill / "SKILL.md").is_file())
            self.assertTrue(
                (plugin_dir / "skills" / "thoi-hon-van" / "references" / "ai-slop-vi.md").is_file()
            )

    def test_install_single_skill_workspace_and_clients(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_cwd = Path(tmp) / "project"
            res_ag = install_skills(
                "antigravity", workspace=True, skills=["thoi-hon-van"], cwd=fake_cwd
            )
            self.assertEqual(res_ag["mode"], "skills")
            self.assertTrue((fake_cwd / ".agents" / "skills" / "thoi-hon-van" / "SKILL.md").is_file())
            self.assertFalse((fake_cwd / ".agents" / "skills" / "voice-clone-vi").exists())

            res_cursor = install_skills("cursor", workspace=True, cwd=fake_cwd)
            self.assertEqual(res_cursor["mode"], "skills")
            self.assertTrue((fake_cwd / ".cursor" / "skills" / "kiem-dinh-van" / "SKILL.md").is_file())

            res_claude = install_skills("claude", workspace=True, cwd=fake_cwd)
            self.assertTrue((fake_cwd / ".claude" / "skills" / "khu-van-dich" / "SKILL.md").is_file())

    def test_cli_install_skill_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "custom-skills"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["install-skill", "antigravity", "--skill", "thoi-hon-van", "--dest", str(dest), "--json"])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["skills"], ["thoi-hon-van"])
            self.assertTrue((dest / "thoi-hon-van" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
