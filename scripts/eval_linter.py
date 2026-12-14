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

from thoi_hon_van.linter import lint_text  # noqa: E402


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _score_dir(folder: Path) -> list[tuple[str, int]]:
    results: list[tuple[str, int]] = []
    for path in sorted(folder.glob("*.md")) + sorted(folder.glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        results.append((path.name, lint_text(text).ai_slop_score))
    return results


def _print_scores(title: str, rows: list[tuple[str, int]], bad: set[str]) -> None:
    print(f"\n{title}:")
    for name, score in rows:
        mark = "  <-- chấm oan/bỏ lọt" if name in bad else ""
        print(f"  {score:>3}  {name}{mark}")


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
    args = parser.parse_args()

    base = Path(args.evals_dir)
    human = _score_dir(base / "human")
    ai = _score_dir(base / "ai")
    if not human or not ai:
        print("Cần có file trong cả evals/human/ và evals/ai/.")
        return 2

    false_pos = [(n, s) for n, s in human if s > args.threshold]
    false_neg = [(n, s) for n, s in ai if s <= args.threshold]
    correct = len(human) - len(false_pos) + len(ai) - len(false_neg)
    total = len(human) + len(ai)

    print(f"Ngưỡng: điểm > {args.threshold} = AI")
    print(f"Người viết: {len(human)} mẫu | điểm TB {sum(s for _, s in human) / len(human):.1f} "
          f"| cao nhất {max(s for _, s in human)}")
    print(f"AI viết   : {len(ai)} mẫu | điểm TB {sum(s for _, s in ai) / len(ai):.1f} "
          f"| thấp nhất {min(s for _, s in ai)}")
    print(f"Độ chính xác: {correct}/{total} ({correct / total:.0%})")

    _print_scores("Chi tiết - người viết", human, {n for n, _ in false_pos})
    _print_scores("Chi tiết - AI viết", ai, {n for n, _ in false_neg})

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
