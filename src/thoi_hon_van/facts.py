"""Fact-Preservation Guard — Kiểm tra bảo toàn dữ kiện giữa bản gốc và bản đã thổi hồn."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any

URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
FENCED_CODE_RE = re.compile(r"(?m)^(`{3,}|~{3,})[^\n]*\n([\s\S]*?)^\1[ \t]*$")
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{4}-\d{2}-\d{2})\b")
NUMBER_UNIT_RE = re.compile(
    r"(?<![A-Za-zÀ-ỹ0-9])"
    r"[-+]?\$?"
    r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*%|(?:\s*(?:triệu|tr|tỷ|nghìn|ngàn|k|m|b|ms|s|gb|mb|kb|usd|vnd|đ|đồng|giờ|phút|ngày|tháng|năm)\b))?",
    flags=re.IGNORECASE,
)

# Các phân số / tỷ lệ phổ biến dễ bị nhầm với ngày/tháng dạng D/M
COMMON_FRACTIONS: set[str] = {
    "1/2", "1/3", "2/3", "1/4", "3/4", "1/5", "2/5", "3/5", "4/5",
    "1/6", "5/6", "1/8", "3/8", "5/8", "7/8", "1/10", "9/10",
    "5/5", "10/10", "24/7",
}


@dataclass
class FactCheckResult:
    passed: bool
    missing_urls: list[str]
    missing_dates: list[str]
    missing_numbers: list[str]
    missing_code_tokens: list[str]
    added_numbers: list[str]
    missing_names: list[str] = field(default_factory=list)
    added_names: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_text(text: str) -> str:
    return unicodedata.normalize("NFC", text).lstrip("\ufeff")


def _extract_urls(text: str) -> set[str]:
    return {m.group(0).rstrip(".,;:!?") for m in URL_RE.finditer(text)}


def _extract_code_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for m in FENCED_CODE_RE.finditer(text):
        body = m.group(2).strip()
        if body:
            tokens.add(body)
    without_fenced = FENCED_CODE_RE.sub(" ", text)
    for m in INLINE_CODE_RE.finditer(without_fenced):
        token = m.group(1).strip()
        if token:
            tokens.add(token)
    return tokens


def _normalize_date_token(raw: str) -> str | None:
    """Chuẩn hóa ngày tháng (bỏ zero-padding) và loại bỏ phân số/tỷ lệ phổ biến."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        y, m, d = (int(part) for part in raw.split("-"))
        if 1 <= m <= 12 and 1 <= d <= 31:
            return f"{y:04d}-{m:02d}-{d:02d}"
        return None

    parts = re.split(r"[/-]", raw)
    if len(parts) == 3:
        d, m, y = int(parts[0]), int(parts[1]), int(parts[2])
        if 1 <= d <= 31 and 1 <= m <= 12:
            return f"{d}/{m}/{y}"
        return None

    if len(parts) == 2:
        a, b = int(parts[0]), int(parts[1])
        norm = f"{a}/{b}"
        if norm in COMMON_FRACTIONS:
            return None
        if 1 <= a <= 31 and 1 <= b <= 12:
            return norm
        return None

    return None


def _extract_dates_and_mask(text: str) -> tuple[set[str], str]:
    """Trích xuất tập ngày tháng chuẩn hóa và trả về văn bản đã ẩn các ngày hợp lệ."""
    dates: set[str] = set()

    def _repl(match: re.Match[str]) -> str:
        norm = _normalize_date_token(match.group(0))
        if norm is not None:
            dates.add(norm)
            return " "
        return match.group(0)

    masked = DATE_RE.sub(_repl, text)
    return dates, masked


def _normalize_number(token: str) -> str:
    norm = re.sub(r"\s+", " ", token.strip().lower())
    norm = re.sub(r"\s*%", "%", norm)
    return norm


def _extract_numbers(text_without_dates: str) -> set[str]:
    # Bỏ URL trước khi trích xuất số đứng độc lập
    cleaned = URL_RE.sub(" ", text_without_dates)
    return {_normalize_number(m.group(0)) for m in NUMBER_UNIT_RE.finditer(cleaned)}


# Chỗ trống để tác giả tự điền, ví dụ "[Thêm: ví dụ thật của bạn]", không phải dữ kiện.
PLACEHOLDER_RE = re.compile(r"\[(?:Thêm|Them|TODO)[^\]]*\]", re.IGNORECASE)
_NAME_WORD_RE = re.compile(r"[A-Za-zÀ-ỹ0-9]+(?:[-'.][A-Za-zÀ-ỹ0-9]+)*")
_SENTENCE_BREAK_RE = re.compile(r"[.!?:;\n…]\s*$")


def _extract_names(text: str) -> set[str]:
    """Trích tên riêng: chuỗi từ viết hoa nằm giữa câu (không tính từ đầu câu vốn luôn viết hoa)."""
    cleaned = FENCED_CODE_RE.sub(" ", text)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    cleaned = URL_RE.sub(" ", cleaned)
    cleaned = PLACEHOLDER_RE.sub(". ", cleaned)
    names: set[str] = set()
    current: list[str] = []
    prev_end = 0
    for match in _NAME_WORD_RE.finditer(cleaned):
        word = match.group(0)
        before = cleaned[: match.start()]
        stripped = before.rstrip()
        at_sentence_start = (
            not stripped
            or bool(_SENTENCE_BREAK_RE.search(before))
            or stripped.endswith(("-", "*", "#", ">", "\"", "“", "(", "[", "|"))
        )
        is_cap = word[:1].isupper()
        joins_previous = bool(current) and cleaned[prev_end : match.start()] in (" ", "")
        if is_cap and not at_sentence_start and (not current or joins_previous):
            current.append(word)
        else:
            if current:
                names.add(" ".join(current))
            current = [word] if is_cap and not at_sentence_start else []
        prev_end = match.end()
    if current:
        names.add(" ".join(current))
    return {n for n in names if len(n) >= 2}


def check_facts(original: str, rewritten: str) -> FactCheckResult:
    """So sánh các thực thể quan trọng giữa bản gốc và bản viết lại."""
    orig_norm = _normalize_text(original)
    new_norm = _normalize_text(rewritten)

    orig_urls = _extract_urls(orig_norm)
    new_urls = _extract_urls(new_norm)
    missing_urls = sorted(orig_urls - new_urls)

    orig_dates, orig_no_dates = _extract_dates_and_mask(orig_norm)
    new_dates, new_no_dates = _extract_dates_and_mask(new_norm)
    missing_dates = sorted(orig_dates - new_dates)

    orig_code = _extract_code_tokens(orig_norm)
    new_code = _extract_code_tokens(new_norm)
    missing_code = sorted(orig_code - new_code)

    orig_nums = _extract_numbers(orig_no_dates)
    new_nums = _extract_numbers(new_no_dates)
    missing_numbers = sorted(orig_nums - new_nums)
    added_numbers = sorted(new_nums - orig_nums)

    new_lower = new_norm.lower()
    orig_lower = orig_norm.lower()
    missing_names = sorted(n for n in _extract_names(orig_norm) if n.lower() not in new_lower)
    added_names = sorted(n for n in _extract_names(new_norm) if n.lower() not in orig_lower)

    # Số liệu mới xuất hiện cũng tính là trượt: đó là dấu hiệu bịa dữ kiện điển hình khi "thổi hồn".
    passed = not (missing_urls or missing_dates or missing_code or missing_numbers or added_numbers or missing_names)
    return FactCheckResult(
        passed=passed,
        missing_urls=missing_urls,
        missing_dates=missing_dates,
        missing_numbers=missing_numbers,
        missing_code_tokens=missing_code,
        added_numbers=added_numbers,
        missing_names=missing_names,
        added_names=added_names,
    )


def format_fact_report(result: FactCheckResult) -> str:
    lines: list[str] = []
    status = "ĐẠT (bảo toàn tốt dữ kiện)" if result.passed else "CẢNH BÁO (có dữ kiện bị thiếu/đổi)"
    lines.append(f"Kiểm tra bảo toàn dữ kiện: {status}")
    if result.missing_urls:
        lines.append(f"  - Thiếu URL: {', '.join(result.missing_urls)}")
    if result.missing_dates:
        lines.append(f"  - Thiếu ngày tháng: {', '.join(result.missing_dates)}")
    if result.missing_code_tokens:
        lines.append(f"  - Thiếu code/lệnh: {', '.join(result.missing_code_tokens)}")
    if result.missing_numbers:
        lines.append(f"  - Thiếu số liệu: {', '.join(result.missing_numbers)}")
    if result.missing_names:
        lines.append(f"  - Thiếu tên riêng: {', '.join(result.missing_names)}")
    if result.added_numbers:
        lines.append(f"  - Số liệu mới xuất hiện (có thể là bịa, cần xem lại): {', '.join(result.added_numbers)}")
    if result.added_names:
        lines.append(f"  - Tên riêng mới xuất hiện (cần xem lại): {', '.join(result.added_names)}")
    return "\n".join(lines)
