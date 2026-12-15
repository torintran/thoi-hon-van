"""Fact-Preservation Guard — Kiểm tra bảo toàn dữ kiện giữa bản gốc và bản đã thổi hồn."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
FENCED_CODE_RE = re.compile(r"(?m)^(`{3,}|~{3,})[^\n]*\n([\s\S]*?)^\1[ \t]*$")
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{4}-\d{2}-\d{2})\b")
NUMBER_UNIT_RE = re.compile(
    r"(?<![A-Za-zÀ-ỹ0-9])"
    r"[-+]?\$?"
    r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*[%$]|(?:\s*(?:triệu|trđ|tr|tỷ|tỉ|nghìn|ngàn|k|m|b|ms|giây|s|tb|gb|mb|kb|usd|vnd|đồng|đ|giờ|h|phút|min|p|ngày|tuần|tháng|năm|km|cm|mm|kg)\b))?",
    flags=re.IGNORECASE,
)
_RANGE_DASH_RE = re.compile(r"(?<=\d)\s*[-–]\s*(?=\d)")
_MARKDOWN_EMPHASIS_RE = re.compile(r"(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1")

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
    # Cảnh báo mềm: không chặn (passed) nhưng cần người viết xem lại.
    warnings: list[str] = field(default_factory=list)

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
            if len(parts[2]) == 4:
                return f"{y:04d}-{m:02d}-{d:02d}"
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
    norm = re.sub(r"\s*\$", "$", norm)
    return norm


# Đơn vị quy đổi được sang giá trị tuyệt đối: "1,5 triệu" == "1.500.000".
_UNIT_MULTIPLIERS: dict[str, int] = {
    "triệu": 10**6,
    "tr": 10**6,
    "tỷ": 10**9,
    "tỉ": 10**9,
    "nghìn": 10**3,
    "ngàn": 10**3,
    "k": 10**3,
}
# Hệ số m/b chỉ quy đổi thành triệu/tỷ khi đi kèm tiền tệ ($5m, 5m usd, 5b vnd)
# để không nhầm "5m" (5 mét) thành 5.000.000.
_CURRENCY_SCALE_MULTIPLIERS: dict[str, int] = {
    "m": 10**6,
    "b": 10**9,
}
# Đơn vị đồng nghĩa, gộp về một nhãn chung để không báo oan khi đổi cách viết.
_UNIT_ALIASES: dict[str, str] = {
    "đ": "vnd",
    "đồng": "vnd",
    "vnd": "vnd",
    "$": "usd",
    "usd": "usd",
    "giây": "s",
    "s": "s",
    "p": "phút",
    "min": "phút",
    "phút": "phút",
    "h": "giờ",
    "giờ": "giờ",
}
_NUMBER_PIECES_RE = re.compile(r"(?P<sign>[-+]?)(?P<currency>\$?)(?P<core>\d[\d.,]*)(?P<unit>.*)")

# Sau "triệu/tỷ/nghìn/m/b" thường còn đơn vị tiền đi kèm ("1,5 triệu đồng", "5m usd").
# Chỉ gắn các đơn vị mà NUMBER_UNIT_RE cũng nhận, để hai kiểu viết ra cùng một khóa.
_TRAILING_UNIT_RE = re.compile(r"\s*(đồng|vnd|đ|usd|\$)(?:\b|(?=\s|$|[.,;:!?)]))", re.IGNORECASE)


def _split_unit(unit: str, has_currency_prefix: bool = False) -> tuple[int, str]:
    """Tách đơn vị thành (hệ số quy đổi, nhãn đơn vị còn lại)."""
    if unit == "trđ":
        return 10**6, "vnd"
    for name in sorted(_UNIT_MULTIPLIERS, key=len, reverse=True):
        if unit.startswith(name):
            rest = unit[len(name) :]
            return _UNIT_MULTIPLIERS[name], _UNIT_ALIASES.get(rest, rest)
    for name, mult in _CURRENCY_SCALE_MULTIPLIERS.items():
        if unit.startswith(name):
            rest = unit[len(name) :]
            rest_alias = _UNIT_ALIASES.get(rest, rest)
            if has_currency_prefix or rest_alias in ("usd", "vnd"):
                return mult, rest_alias
    return 1, _UNIT_ALIASES.get(unit, unit)


def _parse_numeric_core(core: str) -> Decimal | None:
    """Đọc phần chữ số, tự phân biệt dấu hàng nghìn và dấu thập phân.

    Hỗ trợ cả kiểu Việt (1.000.000 / 3,5) lẫn kiểu Anh (1,000,000 / 3.5) để cùng
    một con số viết hai kiểu không bị coi là "mất dữ kiện".
    """
    has_dot = "." in core
    has_comma = "," in core
    try:
        if has_dot and has_comma:
            if core.rfind(".") > core.rfind(","):
                core = core.replace(",", "")
            else:
                core = core.replace(".", "").replace(",", ".")
        elif has_dot or has_comma:
            sep = "." if has_dot else ","
            parts = core.split(sep)
            tail = parts[1:]
            # Một dấu ngăn cách, nhóm cuối đúng 3 chữ số (và phần nguyên khác 0) -> dấu hàng nghìn (1.000 / 1,000).
            # Tránh nhầm số thập phân bắt đầu bằng 0 như 0.005 thành 5.
            if len(tail) > 1 or (parts[0] != "0" and all(len(part) == 3 for part in tail)):
                core = "".join(parts)
            else:
                core = f"{parts[0]}.{tail[0]}"
        return Decimal(core)
    except (InvalidOperation, ValueError, IndexError):
        return None


def _format_decimal(value: Decimal) -> str:
    """In số thập phân không dùng ký hiệu mũ (1E+6 -> 1000000)."""
    text = format(value.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _canonical_number(token: str) -> str:
    """Khóa so sánh cho một con số: giá trị + đơn vị, đã quy đổi đơn vị đồng nghĩa."""
    compact = re.sub(r"\s+", "", token.strip().lower())
    match = _NUMBER_PIECES_RE.fullmatch(compact)
    if not match:
        return compact
    value = _parse_numeric_core(match.group("core"))
    if value is None:
        return compact
    if match.group("sign") == "-":
        value = -value
    has_currency = bool(match.group("currency"))
    multiplier, unit = _split_unit(match.group("unit"), has_currency_prefix=has_currency)
    value *= multiplier
    if has_currency:
        unit = "usd" if not unit or unit == "usd" else f"usd{unit}"
    return f"{_format_decimal(value)}|{unit}"


def _extract_numbers(text_without_dates: str) -> dict[str, str]:
    """Trả về {khóa chuẩn hóa: cách viết gốc} để so sánh mà vẫn báo cáo dễ đọc."""
    # Bỏ URL và tách dấu gạch nối khoảng số ("5 - 10 ngày") để không hiểu nhầm thành số âm (-10)
    cleaned = URL_RE.sub(" ", text_without_dates)
    cleaned = _RANGE_DASH_RE.sub(" đến ", cleaned)
    numbers: dict[str, str] = {}
    for match in NUMBER_UNIT_RE.finditer(cleaned):
        token = match.group(0)
        pieces = _NUMBER_PIECES_RE.fullmatch(re.sub(r"\s+", "", token.lower()))
        unit_part = pieces.group("unit") if pieces else ""
        if pieces and (unit_part in _UNIT_MULTIPLIERS or unit_part in _CURRENCY_SCALE_MULTIPLIERS):
            trailing = _TRAILING_UNIT_RE.match(cleaned, match.end())
            if trailing:
                token = f"{token} {trailing.group(1)}"
        display = _normalize_number(token)
        numbers.setdefault(_canonical_number(token), display)
    return numbers


# Chỗ trống để tác giả tự điền, ví dụ "[Thêm: ví dụ thật của bạn]", không phải dữ kiện.
PLACEHOLDER_RE = re.compile(r"\[(?:Thêm|Them|TODO)[^\]]*\]", re.IGNORECASE)
_NAME_WORD_RE = re.compile(r"[A-Za-zÀ-ỹ0-9]+(?:[-'.][A-Za-zÀ-ỹ0-9]+)*")


# --- Cảnh báo mềm: đổi cấu trúc / đổi mức độ khẳng định / đảo cực phủ định ---
_NEGATION_RE = re.compile(r"\b(?:không|chưa|chẳng|chả|đừng|chớ)\b", re.IGNORECASE)
# Thành ngữ / câu hỏi tu từ có "không" nhưng không phải phủ định dữ kiện; bỏ qua để không báo oan.
_NEGATION_IDIOMS: tuple[str, ...] = (
    "không thể phủ nhận",
    "không thể chối cãi",
    "không ngừng",
    "không chỉ",
    "không những",
    "không kém",
    "không sao",
    "không có gì",
    "không ít",
    "đúng không",
    "phải không",
    "hay không",
    "nếu không thì",
)
_HEDGE_RE = re.compile(
    r"\b(?:có thể|có lẽ|có khả năng|ước tính|ước chừng|khoảng chừng|khoảng|chừng|"
    r"tương đối|phần nào|hình như|dường như|theo tôi|theo mình)\b",
    re.IGNORECASE,
)
_CERTAINTY_RE = re.compile(
    r"\b(?:chắc chắn|chắc hẳn|chắc là|hoàn toàn|tuyệt đối|luôn luôn|100%|không thể sai)\b",
    re.IGNORECASE,
)
_LIST_ITEM_RE = re.compile(r"(?m)^\s*(?:[-*+•]|\d{1,2}[.)])\s+\S")
_HEADING_RE = re.compile(r"(?m)^#{1,6}\s+\S")
_SIMPLE_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def _count_markers(text: str, pattern: re.Pattern[str], ignore: tuple[str, ...] = ()) -> int:
    lowered = text.lower()
    for phrase in ignore:
        lowered = lowered.replace(phrase, " ")
    return len(pattern.findall(lowered))


def _sentence_anchors(sentence: str) -> dict[str, str]:
    """Trích các neo dữ kiện (số chuẩn hóa, tên riêng, inline code) trong một câu."""
    anchors: dict[str, str] = {}
    for m in INLINE_CODE_RE.finditer(sentence):
        tok = m.group(1).strip()
        if tok:
            anchors.setdefault(f"code:{tok}", f"`{tok}`")
    prose = URL_RE.sub(" ", INLINE_CODE_RE.sub(" ", sentence))
    _, no_dates = _extract_dates_and_mask(prose)
    for key, display in _extract_numbers(no_dates).items():
        anchors.setdefault(f"num:{key}", display)
    for name in _extract_names(prose):
        anchors.setdefault(f"name:{name.lower()}", name)
    return anchors


def _detect_anchor_polarity_flips(orig_prose: str, new_prose: str) -> list[str]:
    """Phát hiện đảo cực phủ định/khẳng định ở cấp câu dựa trên neo dữ kiện duy nhất.

    Bắt được cả trường hợp đảo ngược bù trừ giữa 2 câu (tổng số từ phủ định toàn bài không đổi).
    """
    orig_sents = [s.strip() for s in _SIMPLE_SENT_SPLIT_RE.split(orig_prose) if s.strip()]
    new_sents = [s.strip() for s in _SIMPLE_SENT_SPLIT_RE.split(new_prose) if s.strip()]

    def _index_anchors(sents: list[str]) -> tuple[dict[str, list[bool]], dict[str, str]]:
        anchor_pols: dict[str, list[bool]] = {}
        anchor_labels: dict[str, str] = {}
        for sent in sents:
            has_neg = _count_markers(sent, _NEGATION_RE, _NEGATION_IDIOMS) > 0
            for key, label in _sentence_anchors(sent).items():
                anchor_pols.setdefault(key, []).append(has_neg)
                anchor_labels.setdefault(key, label)
        return anchor_pols, anchor_labels

    orig_pols, orig_labels = _index_anchors(orig_sents)
    new_pols, _ = _index_anchors(new_sents)

    flipped_labels: list[str] = []
    for key, o_list in orig_pols.items():
        n_list = new_pols.get(key)
        if n_list is None or len(o_list) != 1 or len(n_list) != 1:
            continue
        if o_list[0] != n_list[0]:
            flipped_labels.append(orig_labels[key])

    if not flipped_labels:
        return []
    sample = ", ".join(sorted(set(flipped_labels))[:5])
    return [
        f"Nghi đảo nghĩa phủ định/khẳng định ở câu chứa dữ kiện: {sample}. "
        "Kiểm tra lại câu gốc xem ý phủ định có bị đảo chiều không."
    ]


def _collect_warnings(original: str, rewritten: str) -> list[str]:
    warnings: list[str] = []
    # Bỏ khối code để comment (# ...) hay ký tự '-' trong code không bị đếm nhầm là tiêu đề/danh sách.
    orig_prose = FENCED_CODE_RE.sub(" ", original)
    new_prose = FENCED_CODE_RE.sub(" ", rewritten)

    orig_neg = _count_markers(orig_prose, _NEGATION_RE, _NEGATION_IDIOMS)
    new_neg = _count_markers(new_prose, _NEGATION_RE, _NEGATION_IDIOMS)
    if new_neg < orig_neg:
        warnings.append(
            f"Số chỗ phủ định giảm ({orig_neg} -> {new_neg}). Kiểm tra xem có vô tình đảo nghĩa câu gốc không."
        )
    elif new_neg > orig_neg:
        warnings.append(
            f"Số chỗ phủ định tăng ({orig_neg} -> {new_neg}). Kiểm tra xem có vô tình đảo câu khẳng định thành phủ định không."
        )

    warnings.extend(_detect_anchor_polarity_flips(orig_prose, new_prose))

    orig_hedge = _count_markers(orig_prose, _HEDGE_RE)
    new_hedge = _count_markers(new_prose, _HEDGE_RE)
    orig_certain = _count_markers(orig_prose, _CERTAINTY_RE)
    new_certain = _count_markers(new_prose, _CERTAINTY_RE)
    if new_hedge < orig_hedge and new_certain > orig_certain:
        warnings.append(
            f"Mức độ khẳng định bị đẩy lên: bản gốc có {orig_hedge} chỗ rào đón "
            f"(\"có thể\", \"khoảng\"...), bản mới còn {new_hedge} và thêm {new_certain - orig_certain} "
            "chỗ khẳng định tuyệt đối. Giữ đúng độ chắc chắn của bản gốc."
        )
    elif orig_hedge >= 2 and new_hedge == 0:
        warnings.append(
            f"Mất toàn bộ từ rào đón ({orig_hedge} -> 0). Kiểm tra xem câu mới có khẳng định quá chắc so với bản gốc không."
        )
    elif new_certain > orig_certain:
        warnings.append(
            f"Thêm {new_certain - orig_certain} từ khẳng định tuyệt đối (\"chắc chắn\", \"hoàn toàn\", \"100%\"...). "
            "Giữ đúng mức độ chắc chắn của bản gốc."
        )

    orig_items = len(_LIST_ITEM_RE.findall(orig_prose))
    new_items = len(_LIST_ITEM_RE.findall(new_prose))
    if orig_items >= 3 and new_items < orig_items:
        warnings.append(
            f"Mất gạch đầu dòng: bản gốc có {orig_items} mục, bản mới còn {new_items}. "
            "Nếu không chủ ý gộp thành đoạn, hãy giữ đủ danh sách."
        )

    orig_headings = len(_HEADING_RE.findall(orig_prose))
    new_headings = len(_HEADING_RE.findall(new_prose))
    if orig_headings >= 2 and new_headings < orig_headings:
        warnings.append(
            f"Mất tiêu đề mục: bản gốc có {orig_headings}, bản mới còn {new_headings}. "
            "Giữ nguyên cấu trúc phân cấp của bài."
        )

    return warnings


def _extract_names(text: str) -> set[str]:
    """Trích tên riêng: chuỗi từ viết hoa nằm giữa câu (không tính từ đầu câu vốn luôn viết hoa).

    Gỡ dấu nhấn mạnh Markdown (**Python**, *React*) trước khi quét để không bỏ sót tên riêng in đậm,
    và duyệt một lượt O(n).
    """
    cleaned = FENCED_CODE_RE.sub(" ", text)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    cleaned = URL_RE.sub(" ", cleaned)
    cleaned = PLACEHOLDER_RE.sub(". ", cleaned)
    cleaned = _MARKDOWN_EMPHASIS_RE.sub(r"\2", cleaned)
    names: set[str] = set()
    current: list[str] = []
    prev_end = 0
    last_significant = ""
    for match in _NAME_WORD_RE.finditer(cleaned):
        gap = cleaned[prev_end : match.start()]
        for char in gap:
            if char == "\n" or not char.isspace():
                last_significant = char
        word = match.group(0)
        at_sentence_start = (
            last_significant == ""
            or last_significant in ".!?:;\n…"
            or last_significant in "-#>\"“([|"
        )
        is_cap = word[:1].isupper()
        joins_previous = bool(current) and gap in (" ", "")
        if is_cap and not at_sentence_start and (not current or joins_previous):
            current.append(word)
        else:
            if current:
                names.add(" ".join(current))
            current = [word] if is_cap and not at_sentence_start else []
        prev_end = match.end()
        last_significant = word[-1]
    if current:
        names.add(" ".join(current))
    return {n for n in names if len(n) >= 2}


def _contains_whole_name(name_lower: str, text_lower: str) -> bool:
    """Kiểm tra tên riêng xuất hiện nguyên từ (tránh 'An' khớp nhầm vào 'an toàn')."""
    return bool(re.search(rf"(?<![A-Za-zÀ-ỹ0-9]){re.escape(name_lower)}(?![A-Za-zÀ-ỹ0-9])", text_lower))


def _strip_code_and_urls(text: str) -> str:
    """Loại bỏ code block, inline code và URL để tách sạch dữ kiện văn xuôi."""
    cleaned = FENCED_CODE_RE.sub(" ", text)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    return URL_RE.sub(" ", cleaned)


def check_facts(original: str, rewritten: str) -> FactCheckResult:
    """So sánh các thực thể quan trọng giữa bản gốc và bản viết lại."""
    orig_norm = _normalize_text(original)
    new_norm = _normalize_text(rewritten)

    orig_urls = _extract_urls(orig_norm)
    new_urls = _extract_urls(new_norm)
    missing_urls = sorted(orig_urls - new_urls)

    orig_code = _extract_code_tokens(orig_norm)
    new_code = _extract_code_tokens(new_norm)
    missing_code = sorted(orig_code - new_code)

    # Mask code & URL trước khi trích xuất ngày tháng và số liệu văn xuôi
    orig_prose = _strip_code_and_urls(orig_norm)
    new_prose = _strip_code_and_urls(new_norm)

    orig_dates, orig_no_dates = _extract_dates_and_mask(orig_prose)
    new_dates, new_no_dates = _extract_dates_and_mask(new_prose)
    missing_dates = sorted(orig_dates - new_dates)

    orig_nums = _extract_numbers(orig_no_dates)
    new_nums = _extract_numbers(new_no_dates)
    missing_numbers = sorted(orig_nums[key] for key in orig_nums.keys() - new_nums.keys())
    added_numbers = sorted(new_nums[key] for key in new_nums.keys() - orig_nums.keys())

    new_lower = new_norm.lower()
    orig_lower = orig_norm.lower()
    missing_names = sorted(n for n in _extract_names(orig_norm) if not _contains_whole_name(n.lower(), new_lower))
    added_names = sorted(n for n in _extract_names(new_norm) if not _contains_whole_name(n.lower(), orig_lower))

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
        warnings=_collect_warnings(orig_norm, new_norm),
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
    if result.warnings:
        lines.append("  Cảnh báo mềm (không chặn, nhưng nên xem lại):")
        for warning in result.warnings:
            lines.append(f"    • {warning}")
    return "\n".join(lines)
