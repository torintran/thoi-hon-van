"""Đo độ chính xác của `thv lint` trên bộ mẫu evals/human và evals/ai (không cần thư viện ngoài)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from thoi_hon_van.linter import lint_text  # noqa: E402


def _score_dir(folder: Path) -> list[tuple[str, int]]:
    results: list[tuple[str, int]] = []
    for path in sorted(folder.glob("*.md")) + sorted(folder.glob("*.txt")):
        text = path.read_text(encoding="utf-8-sig")
        results.append((path.name, lint_text(text).ai_slop_score))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Đánh giá linter trên bộ mẫu người viết / AI viết.")
    parser.add_argument("--evals-dir", default=str(ROOT / "evals"))
    parser.add_argument("--threshold", type=int, default=35, help="Điểm lớn hơn ngưỡng này thì coi là AI.")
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
    print(f"Người viết: {len(human)} mẫu | điểm TB {sum(s for _, s in human) / len(human):.1f}")
    print(f"AI viết   : {len(ai)} mẫu | điểm TB {sum(s for _, s in ai) / len(ai):.1f}")
    print(f"Độ chính xác: {correct}/{total} ({correct / total:.0%})")
    print(f"Chấm oan người viết (false positive): {len(false_pos)}/{len(human)}")
    for name, score in false_pos:
        print(f"  - human/{name}: {score}")
    print(f"Bỏ lọt văn AI (false negative): {len(false_neg)}/{len(ai)}")
    for name, score in false_neg:
        print(f"  - ai/{name}: {score}")
    return 0 if not false_pos else 1


if __name__ == "__main__":
    raise SystemExit(main())
