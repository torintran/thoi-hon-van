"""Trình cài đặt nhanh Agent Skills & Antigravity Plugin trực tiếp từ gói PyPI."""

from __future__ import annotations

import shutil
from importlib import resources
from pathlib import Path
from typing import Iterable

AVAILABLE_SKILLS: tuple[str, ...] = (
    "thoi-hon-van",
    "voice-clone-vi",
    "khu-van-dich",
    "kiem-dinh-van",
)

SUPPORTED_TARGETS: tuple[str, ...] = (
    "antigravity",
    "claude",
    "cursor",
    "codex",
)


def _copy_traversable(src: resources.abc.Traversable, dst: Path) -> list[Path]:
    """Sao chép đệ quy tài nguyên đóng gói trong wheel ra thư mục đích."""
    written: list[Path] = []
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        for child in src.iterdir():
            if child.name == "__pycache__" or child.name.endswith(".pyc"):
                continue
            written.extend(_copy_traversable(child, dst / child.name))
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
        written.append(dst)
    return written


def resolve_install_paths(
    target: str,
    *,
    workspace: bool = False,
    skills: Iterable[str] | None = None,
    home: Path | None = None,
    cwd: Path | None = None,
    dest: Path | None = None,
) -> tuple[str, Path, list[str]]:
    """Xác định chế độ cài ('plugin' | 'skills'), thư mục đích và danh sách skill."""
    norm_target = target.strip().lower()
    if norm_target not in SUPPORTED_TARGETS:
        raise ValueError(
            f"Target '{target}' không hỗ trợ. Chọn một trong: {', '.join(SUPPORTED_TARGETS)}."
        )

    selected = list(skills) if skills else list(AVAILABLE_SKILLS)
    unknown = [s for s in selected if s not in AVAILABLE_SKILLS]
    if unknown:
        raise ValueError(
            f"Skill không tồn tại: {', '.join(unknown)}. Các skill hiện có: {', '.join(AVAILABLE_SKILLS)}."
        )

    home_dir = home or Path.home()
    work_dir = cwd or Path.cwd()

    # Với Antigravity global trọn bộ -> cài dạng Plugin chuẩn (~/.gemini/config/plugins/thoi-hon-van)
    if norm_target == "antigravity" and not workspace and not skills and dest is None:
        return "plugin", home_dir / ".gemini" / "config" / "plugins" / "thoi-hon-van", selected

    if dest is not None:
        return "skills", dest, selected

    if norm_target == "antigravity":
        base = (work_dir / ".agents" / "skills") if workspace else (home_dir / ".gemini" / "config" / "skills")
    elif norm_target == "claude":
        base = (work_dir / ".claude" / "skills") if workspace else (home_dir / ".claude" / "skills")
    elif norm_target == "cursor":
        base = (work_dir / ".cursor" / "skills") if workspace else (home_dir / ".cursor" / "skills")
    else:  # codex
        base = (work_dir / ".agents" / "skills") if workspace else (home_dir / ".agents" / "skills")

    return "skills", base, selected


def install_skills(
    target: str,
    *,
    workspace: bool = False,
    skills: Iterable[str] | None = None,
    home: Path | None = None,
    cwd: Path | None = None,
    dest: Path | None = None,
) -> dict[str, object]:
    """Cài đặt Agent Skills hoặc Antigravity Plugin từ dữ liệu đóng gói sẵn trong package."""
    mode, target_dir, selected = resolve_install_paths(
        target,
        workspace=workspace,
        skills=skills,
        home=home,
        cwd=cwd,
        dest=dest,
    )

    bundle_root = resources.files("thoi_hon_van.bundled_skills")
    skills_root = bundle_root.joinpath("skills")
    installed_files: list[Path] = []

    if mode == "plugin":
        target_dir.mkdir(parents=True, exist_ok=True)
        plugin_json = bundle_root.joinpath("plugin.json")
        installed_files.extend(_copy_traversable(plugin_json, target_dir / "plugin.json"))
        plugin_skills_dir = target_dir / "skills"
        for skill_name in selected:
            skill_dst = plugin_skills_dir / skill_name
            if skill_dst.exists():
                shutil.rmtree(skill_dst)
            installed_files.extend(_copy_traversable(skills_root.joinpath(skill_name), skill_dst))
    else:
        target_dir.mkdir(parents=True, exist_ok=True)
        for skill_name in selected:
            skill_dst = target_dir / skill_name
            if skill_dst.exists():
                shutil.rmtree(skill_dst)
            installed_files.extend(_copy_traversable(skills_root.joinpath(skill_name), skill_dst))

    return {
        "target": target.strip().lower(),
        "mode": mode,
        "destination": str(target_dir),
        "skills": selected,
        "file_count": len(installed_files),
    }
