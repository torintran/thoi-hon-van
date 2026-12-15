"""CLI chính của Thổi Hồn Văn (`thv`)."""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

from thoi_hon_van import __version__
from thoi_hon_van.facts import check_facts, format_fact_report
from thoi_hon_van.installer import AVAILABLE_SKILLS, SUPPORTED_TARGETS, install_skills
from thoi_hon_van.linter import format_lint_report, lint_text
from thoi_hon_van.llm import LLMClient
from thoi_hon_van.rewriter import rewrite_text
from thoi_hon_van.voice import (
    extract_voice_profile,
    format_voice_markdown,
    list_voices,
    load_voice,
    save_voice_profile,
)


def _configure_utf8_stdio() -> None:
    """Đảm bảo đọc/in tiếng Việt không lỗi encoding trên Windows PowerShell/CMD."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except Exception:
                pass


def _read_input(path_arg: str) -> str:
    if path_arg == "-":
        return sys.stdin.read().lstrip("\ufeff")
    path = Path(path_arg)
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file: {path_arg}")
    return path.read_text(encoding="utf-8-sig").lstrip("\ufeff")


def _cmd_lint(args: argparse.Namespace) -> int:
    text = _read_input(args.file)
    report = lint_text(text)
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_lint_report(report))
    if args.max_score is not None and report.ai_slop_score > args.max_score:
        return 1
    return 0


def _cmd_check_facts(args: argparse.Namespace) -> int:
    if args.original == "-" and args.rewritten == "-":
        raise ValueError("Không thể đọc đồng thời cả bản gốc và bản mới từ stdin ('-').")
    orig = _read_input(args.original)
    new = _read_input(args.rewritten)
    result = check_facts(orig, new)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_fact_report(result))
    if not result.passed:
        return 1
    if args.strict and (result.warnings or result.added_names):
        return 1
    return 0


def _cmd_voice_list(args: argparse.Namespace) -> int:
    profiles = list_voices()
    if getattr(args, "json", False):
        print(json.dumps(profiles, ensure_ascii=False, indent=2))
        return 0
    if not profiles:
        print("Chưa có Voice Profile nào.")
        return 0
    print(f"{'ID':<24} {'LOẠI':<8} {'XƯNG HÔ':<24} MÔ TẢ")
    print("-" * 94)
    for p in profiles:
        pronoun = p.get("metrics", {}).get("pronoun_pair", "-")
        desc = p.get("description", "")
        if len(desc) > 52:
            desc = desc[:49] + "..."
        print(f"{p['id']:<24} {p.get('category', 'preset'):<8} {pronoun:<24} {desc}")
    return 0


def _cmd_voice_show(args: argparse.Namespace) -> int:
    profile = load_voice(args.name)
    if args.json:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        print(format_voice_markdown(profile))
    return 0


def _cmd_voice_extract(args: argparse.Namespace) -> int:
    texts: list[str] = []
    for f in args.files:
        p = Path(f)
        if p.is_dir():
            for child in sorted(p.glob("*.md")) + sorted(p.glob("*.txt")):
                texts.append(child.read_text(encoding="utf-8-sig").lstrip("\ufeff"))
        elif p.is_file():
            texts.append(p.read_text(encoding="utf-8-sig").lstrip("\ufeff"))
        else:
            raise FileNotFoundError(f"Không tìm thấy bài mẫu: {f}")

    llm = None
    if args.use_llm:
        llm = LLMClient.from_args(
            provider=args.provider,
            model=args.model,
            base_url=args.base_url,
        )

    profile = extract_voice_profile(
        texts=texts,
        profile_id=args.name,
        display_name=args.title or args.name,
        llm=llm,
    )
    out_dir = Path(args.out_dir) if args.out_dir else None
    json_path, md_path = save_voice_profile(profile, target_dir=out_dir)
    print(f"[OK] Đã tạo Voice Profile '{profile['id']}' từ {len(texts)} bài mẫu!")
    print(f"  - JSON : {json_path}")
    print(f"  - Xem  : {md_path}")
    print("\nTóm tắt dấu vân tay giọng văn:")
    m = profile["metrics"]
    print(
        f"  Nhịp câu: TB {m['avg_sentence_words']} từ (std {m['sentence_length_std']}), "
        f"câu ngắn {int(m['short_sentence_ratio'] * 100)}%, xưng hô: {m['pronoun_pair']}"
    )
    if not args.use_llm:
        print("  (Mẹo: thêm cờ --use-llm để AI phân tích sâu thêm persona, kiểu mở/kết bài và từ cửa miệng.)")
    return 0


def _cmd_rewrite(args: argparse.Namespace) -> int:
    text = _read_input(args.file)
    profile = load_voice(args.voice)
    llm = LLMClient.from_args(
        provider=args.provider,
        model=args.model,
        base_url=args.base_url,
    )
    result = rewrite_text(
        text=text,
        voice_profile=profile,
        llm=llm,
        two_pass=not args.fast,
        temperature=args.temperature,
        placeholders=args.placeholders,
    )

    if args.out:
        Path(args.out).write_text(result.rewritten + "\n", encoding="utf-8")
        print(f"[OK] Đã lưu bản thổi hồn vào: {args.out}", file=sys.stderr)
    else:
        print(result.rewritten)

    if args.show_report or args.out:
        print("\n" + "-" * 64, file=sys.stderr)
        print(
            f"Voice Profile : {profile.get('name')} ({profile.get('id')}) | "
            f"Số lượt biên tập: {result.passes_used}",
            file=sys.stderr,
        )
        print(
            f"Điểm AI-Slop  : {result.before_report.ai_slop_score}/100 -> "
            f"{result.after_report.ai_slop_score}/100 ({result.after_report.verdict})",
            file=sys.stderr,
        )
        print(format_fact_report(result.fact_check), file=sys.stderr)

    if args.show_diff:
        diff = difflib.unified_diff(
            result.original.splitlines(),
            result.rewritten.splitlines(),
            fromfile="ban-goc",
            tofile="thoi-hon",
            lineterm="",
        )
        print("\n--- DIFF ---", file=sys.stderr)
        for line in diff:
            print(line, file=sys.stderr)

    return 0


def _cmd_install_skill(args: argparse.Namespace) -> int:
    dest = Path(args.dest) if args.dest else None
    result = install_skills(
        args.target,
        workspace=args.workspace,
        skills=args.skill or None,
        dest=dest,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    mode_label = "Antigravity Plugin (trọn bộ)" if result["mode"] == "plugin" else "Agent Skills"
    print(f"[OK] Đã cài {mode_label} cho '{result['target']}'!")
    print(f"  - Thư mục : {result['destination']}")
    print(f"  - Skills  : {', '.join(result['skills'])} ({result['file_count']} files)")
    if result["target"] == "antigravity" and result["mode"] == "plugin":
        print("  - Antigravity sẽ tự nhận Plugin & 4 skills ngay ở turn tiếp theo (không cần restart).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="thv",
        description="Thổi Hồn Văn — Diệt AI-slop, khử văn dịch và cá nhân hóa giọng văn thuần Việt (Voice Clone).",
    )
    parser.add_argument("--version", action="version", version=f"thoi-hon-van {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # lint
    p_lint = sub.add_parser("lint", help="Quét và chấm điểm AI-slop, văn dịch, nhịp câu (chạy offline tức thì).")
    p_lint.add_argument("file", help="Đường dẫn file văn bản/markdown (hoặc '-' để đọc từ stdin).")
    p_lint.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON.")
    p_lint.add_argument("--max-score", type=int, default=None, help="Trả mã lỗi 1 nếu điểm AI-slop vượt ngưỡng này.")
    p_lint.set_defaults(func=_cmd_lint)

    # check-facts
    p_facts = sub.add_parser(
        "check-facts",
        help="Đối chiếu bảo toàn số liệu, ngày tháng, tên riêng, URL, code và cảnh báo đảo nghĩa/cấu trúc giữa 2 bản.",
    )
    p_facts.add_argument("original", help="File bản gốc.")
    p_facts.add_argument("rewritten", help="File bản đã biên tập.")
    p_facts.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON.")
    p_facts.add_argument(
        "--strict",
        action="store_true",
        help="Trả mã lỗi 1 nếu có cảnh báo mềm (đảo phủ định, đẩy khẳng định, mất cấu trúc) hoặc tên riêng mới.",
    )
    p_facts.set_defaults(func=_cmd_check_facts)

    # voice
    p_voice = sub.add_parser("voice", help="Quản lý và trích xuất Voice Profile (Voice Clone).")
    v_sub = p_voice.add_subparsers(dest="voice_cmd", required=True)

    p_vlist = v_sub.add_parser("list", help="Liệt kê các Voice Profile (presets + custom).")
    p_vlist.add_argument("--json", action="store_true", help="Xuất danh sách dạng JSON.")
    p_vlist.set_defaults(func=_cmd_voice_list)

    p_vshow = v_sub.add_parser("show", help="Xem chi tiết một Voice Profile.")
    p_vshow.add_argument("name", help="ID profile (vd: blog-tam-su) hoặc đường dẫn file .json.")
    p_vshow.add_argument("--json", action="store_true", help="Xuất nguyên bản JSON.")
    p_vshow.set_defaults(func=_cmd_voice_show)

    p_vext = v_sub.add_parser("extract", help="Trích xuất Voice DNA từ bài viết mẫu của bản thân.")
    p_vext.add_argument("--name", required=True, help="ID ngắn gọn cho profile mới (vd: minh-blog).")
    p_vext.add_argument("--title", default=None, help="Tên hiển thị cho profile.")
    p_vext.add_argument("files", nargs="+", help="Các file (.md/.txt) hoặc thư mục chứa bài viết mẫu.")
    p_vext.add_argument("--use-llm", action="store_true", help="Dùng LLM phân tích sâu thêm Voice DNA định tính.")
    p_vext.add_argument("--provider", default=None, help="gemini | openai | anthropic | ollama | openai-compatible")
    p_vext.add_argument("--model", default=None, help="Tên model LLM.")
    p_vext.add_argument("--base-url", default=None, help="Custom base URL (cho Ollama/LM Studio/proxy).")
    p_vext.add_argument("--out-dir", default=None, help="Thư mục lưu profile (mặc định: voices/custom).")
    p_vext.set_defaults(func=_cmd_voice_extract)

    # rewrite
    p_rw = sub.add_parser("rewrite", help="Thổi hồn văn tự động qua LLM theo Voice Profile đã chọn.")
    p_rw.add_argument("file", help="File văn bản/markdown cần thổi hồn (hoặc '-' cho stdin).")
    p_rw.add_argument(
        "--voice",
        default="tu-nhien-toi-gian",
        help="ID Voice Profile hoặc file .json (mặc định: tu-nhien-toi-gian).",
    )
    p_rw.add_argument("--provider", default=None, help="gemini | openai | anthropic | ollama | openai-compatible")
    p_rw.add_argument("--model", default=None, help="Tên model LLM.")
    p_rw.add_argument("--base-url", default=None, help="Custom base URL.")
    p_rw.add_argument("--temperature", type=float, default=0.7, help="Độ sáng tạo LLM (mặc định: 0.7).")
    p_rw.add_argument("--fast", action="store_true", help="Chỉ chạy 1 lượt (bỏ qua lượt tự phản biện).")
    p_rw.add_argument(
        "--placeholders",
        action="store_true",
        help="Đánh dấu [Thêm: …] ở chỗ bài cần ví dụ/trải nghiệm thật để bạn tự điền (mặc định: tắt, bài trả về đăng được ngay).",
    )
    p_rw.add_argument("--out", "-o", default=None, help="Lưu bản đã thổi hồn ra file.")
    p_rw.add_argument("--show-report", action="store_true", help="In báo cáo điểm AI-slop trước/sau và fact-check ra stderr.")
    p_rw.add_argument("--show-diff", action="store_true", help="In diff so sánh bản gốc và bản mới ra stderr.")
    p_rw.set_defaults(func=_cmd_rewrite)

    # install-skill
    p_inst = sub.add_parser(
        "install-skill",
        help="Cài nhanh Agent Skills / Antigravity Plugin trực tiếp từ gói PyPI (không cần git clone hay npx).",
    )
    p_inst.add_argument(
        "target",
        choices=list(SUPPORTED_TARGETS),
        help="Agent client đích: antigravity | claude | cursor | codex.",
    )
    p_inst.add_argument(
        "--skill",
        action="append",
        choices=list(AVAILABLE_SKILLS),
        help="Chỉ cài 1 hoặc vài skill cụ thể (mặc định cài đủ 4 skills; bỏ trống với antigravity sẽ cài dạng Plugin).",
    )
    p_inst.add_argument(
        "--workspace",
        action="store_true",
        help="Cài vào thư mục workspace hiện tại (.agents/skills, .claude/skills, .cursor/skills) thay vì global.",
    )
    p_inst.add_argument("--dest", default=None, help="Thư mục đích tùy chỉnh (ghi đè đường dẫn mặc định).")
    p_inst.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON.")
    p_inst.set_defaults(func=_cmd_install_skill)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1
