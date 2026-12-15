"""Đo độ chính xác của `thv lint` trên bộ mẫu evals/human và evals/ai (không cần thư viện ngoài).

Script chạy được trong CI: trả mã lỗi 1 nếu chấm oan người viết (false positive) hoặc
bỏ lọt văn AI (false negative) vượt ngưỡng cho phép. Nhờ vậy mỗi lần thêm/sửa luật
đều không thể âm thầm làm linter tệ đi.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from thoi_hon_van.linter import LintReport, lint_text  # noqa: E402


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _score_dir(folder: Path) -> list[tuple[str, LintReport]]:
    results: list[tuple[str, LintReport]] = []
    for path in sorted(folder.glob("*.md")) + sorted(folder.glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        results.append((path.name, lint_text(text)))
    return results


def _print_scores(
    title: str,
    rows: list[tuple[str, LintReport]],
    bad: set[str],
    *,
    verbose: bool = False,
    borderline: set[str] | None = None,
) -> None:
    print(f"\n{title}:")
    borderline = borderline or set()
    for name, report in rows:
        mark = "  <-- chấm oan/bỏ lọt" if name in bad else ""
        print(f"  {report.ai_slop_score:>3}  {name}{mark}")
        if verbose and (name in bad or name in borderline):
            cats = ", ".join(f"{k}={v}" for k, v in report.category_points.items()) or "(không có)"
            print(f"       raw={report.raw_points} | nhóm: {cats}")
            for f in report.findings[:4]:
                print(f"       • [{f.rule_id}] \"{f.matched_text}\"")
            for note in report.rhythm_notes[:3]:
                print(f"       • [rhythm] {note}")


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Đánh giá linter trên bộ mẫu người viết / AI viết.")
    parser.add_argument("--evals-dir", default=str(ROOT / "evals"))
    parser.add_argument("--threshold", type=int, default=35, help="Điểm lớn hơn ngưỡng này thì coi là AI.")
    parser.add_argument(
        "--max-false-pos",
        type=int,
        default=0,
        help="Số mẫu người viết bị chấm oan tối đa được phép (mặc định 0).",
    )
    parser.add_argument(
        "--max-false-neg",
        type=int,
        default=0,
        help="Số mẫu AI bị bỏ lọt tối đa được phép (mặc định 0).",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="In phân bổ điểm theo nhóm và lỗi chính cho mẫu sai hoặc sát ngưỡng.",
    )
    args = parser.parse_args()

    base = Path(args.evals_dir)
    human = _score_dir(base / "human")
    ai = _score_dir(base / "ai")
    if not human or not ai:
        print("Cần có file trong cả evals/human/ và evals/ai/.")
        return 2

    false_pos = [(n, r.ai_slop_score) for n, r in human if r.ai_slop_score > args.threshold]
    false_neg = [(n, r.ai_slop_score) for n, r in ai if r.ai_slop_score <= args.threshold]
    tp = len(ai) - len(false_neg)
    fp = len(false_pos)
    fn = len(false_neg)
    correct = (len(human) - fp) + tp
    total = len(human) + len(ai)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    human_max = max(r.ai_slop_score for _, r in human)
    ai_min = min(r.ai_slop_score for _, r in ai)
    margin = ai_min - human_max

    print(f"Ngưỡng: điểm > {args.threshold} = AI")
    print(f"Người viết: {len(human)} mẫu | điểm TB {sum(r.ai_slop_score for _, r in human) / len(human):.1f} "
          f"| cao nhất {human_max}")
    print(f"AI viết   : {len(ai)} mẫu | điểm TB {sum(r.ai_slop_score for _, r in ai) / len(ai):.1f} "
          f"| thấp nhất {ai_min}")
    print(
        f"Độ chính xác: {correct}/{total} ({correct / total:.0%}) | "
        f"Precision {precision:.2f} | Recall {recall:.2f} | F1 {f1:.2f} | Khoảng cách biên: {margin:+d}"
    )

    human_borderline = {n for n, r in human if r.ai_slop_score > 0}
    ai_borderline = {n for n, r in ai if r.ai_slop_score <= args.threshold + 5}
    _print_scores(
        "Chi tiết - người viết",
        human,
        {n for n, _ in false_pos},
        verbose=args.verbose,
        borderline=human_borderline,
    )
    _print_scores(
        "Chi tiết - AI viết",
        ai,
        {n for n, _ in false_neg},
        verbose=args.verbose,
        borderline=ai_borderline,
    )

    print(f"\nChấm oan người viết (false positive): {len(false_pos)}/{len(human)}")
    for name, score in false_pos:
        print(f"  - human/{name}: {score}")
    print(f"Bỏ lọt văn AI (false negative): {len(false_neg)}/{len(ai)}")
    for name, score in false_neg:
        print(f"  - ai/{name}: {score}")

    failed = len(false_pos) > args.max_false_pos or len(false_neg) > args.max_false_neg
    if failed:
        print(
            f"\n[FAIL] Vượt ngưỡng cho phép (false positive <= {args.max_false_pos}, "
            f"false negative <= {args.max_false_neg})."
        )
        return 1
    print("\n[OK] Linter nằm trong ngưỡng cho phép.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
