"""Deterministic AI-slop Linter & Stylometric Analyzer cho tiếng Việt."""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Any

from thoi_hon_van.patterns import (
    ADVICE_MARKER_RE,
    CATEGORY_LABELS,
    CONCRETE_TIME_MARKERS,
    FIRST_PERSON_RE,
    GENERIC_CONNECTOR_OPENERS,
    READER_PRONOUN_GROUPS,
    RULES,
    SELF_PRONOUN_GROUPS,
    VIETNAMESE_PARTICLES,
)

CODE_BLOCK_RE = re.compile(r"(?m)^(`{3,}|~{3,})[^\n]*\n[\s\S]*?^\1[ \t]*$|```[\s\S]*?```|~~~[\s\S]*?~~~")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://[^\s)\]>]+")
MARKDOWN_HEADING_RE = re.compile(r"(?m)^#{1,6}\s+")
WORD_RE = re.compile(r"[A-Za-zÀ-ỹà-ỹ0-9]+(?:[-'][A-Za-zÀ-ỹà-ỹ0-9]+)*")
ASCII_ENGLISH_WORD_RE = re.compile(r"\b[A-Za-z]{3,}\b")
VIETNAMESE_DIACRITIC_RE = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]")

# Âm tiết tiếng Việt không dấu (thanh ngang) theo âm vị học: Phụ âm đầu + Vần hợp lệ
_VI_SYLLABLE_RE = re.compile(
    r"^(?:ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdghklmnprstvx])?"
    r"(?:"
    r"oach|oanh|oang|oong|uych|uynh|uyen|uyet|uang|uong|ieng|"
    r"oai|oao|oay|oeo|oam|oan|oap|oat|oac|ooc|oen|oet|"
    r"uai|uao|uay|uan|uat|uac|uen|uet|uoi|uou|uon|uot|uoc|uya|uyu|uyn|uyt|"
    r"ieu|iem|ien|iep|iet|iec|yeu|yem|yen|yet|"
    r"ach|anh|ang|ech|enh|eng|ich|inh|ong|ung|"
    r"ai|ao|au|ay|am|an|ap|at|ac|eo|eu|em|en|ep|et|ec|"
    r"ia|iu|im|in|ip|it|oa|oe|oi|om|on|op|ot|oc|"
    r"ua|ue|ui|uo|uy|um|un|up|ut|uc|"
    r"a|e|i|o|u|y"
    r")$"
)

# Các từ tiếng Việt không dấu phổ biến (tránh đếm nhầm là từ tiếng Anh khi tính code-switching)
COMMON_UNACCENTED_VI: set[str] = {
    "anh", "ban", "bao", "bay", "ben", "can", "cao", "cay", "cha", "che", "chi", "cho",
    "chu", "con", "cua", "cung", "day", "dem", "den", "dep", "doi", "don", "duc", "dung",
    "duy", "gan", "ghi", "gia", "gio", "goi", "hai", "han", "hay", "hen", "het", "hieu",
    "hoa", "hoc", "hoi", "hom", "hon", "hung", "khi", "kho", "khong", "kieu", "kim", "kinh",
    "lam", "lan", "lao", "lay", "len", "lien", "linh", "loa", "loi", "lon", "luc", "luon",
    "mai", "man", "mat", "may", "minh", "moi", "mon", "mot", "mua", "muc", "muon", "nam",
    "nay", "nen", "neu", "ngay", "nghe", "nghi", "ngo", "nguoi", "nha", "nhan", "nhat",
    "nhe", "nhi", "nhieu", "nhin", "nho", "nhu", "nhung", "nhut", "noi", "non", "nuoc",
    "ong", "phai", "phan", "phat", "phi", "pho", "phu", "qua", "quan", "quay", "quen",
    "quoc", "quy", "rang", "rat", "roi", "rong", "rui", "sai", "san", "sang", "sao", "sau",
    "sen", "sinh", "song", "sua", "suy", "tai", "tam", "tan", "tang", "tao", "tap", "tat",
    "tay", "ten", "tha", "thai", "tham", "than", "thang", "thanh", "thao", "thay", "the",
    "them", "theo", "thi", "thich", "thieu", "thoi", "thon", "thong", "thu", "thua", "thuc",
    "thue", "thuy", "tien", "tieu", "tim", "tin", "tinh", "toi", "ton", "tong", "tot", "tra",
    "trai", "tram", "tran", "trang", "trao", "tre", "tren", "tri", "trong", "tru", "truc",
    "trung", "truoc", "tuoi", "tuy", "van", "vao", "vay", "ven", "viec", "vien", "viet",
    "vinh", "voi", "vua", "vui", "vung", "xam", "xanh", "xau", "xay", "xem", "xin", "xong",
    "xua", "xuat", "xung", "yeu",
    "chia", "khai", "lai", "mang", "nhanh", "nhau", "then", "vai", "vang",
}


def _normalize_text(text: str) -> str:
    return unicodedata.normalize("NFC", text).lstrip("\ufeff")


def _is_likely_vietnamese_ascii(word_lower: str) -> bool:
    return word_lower in COMMON_UNACCENTED_VI or bool(_VI_SYLLABLE_RE.fullmatch(word_lower))


@dataclass
class LintFinding:
    rule_id: str
    category: str
    severity: str
    line: int
    matched_text: str
    message: str
    suggestion: str


@dataclass
class StyleMetrics:
    word_count: int
    sentence_count: int
    paragraph_count: int
    avg_sentence_words: float
    sentence_length_std: float
    short_sentence_ratio: float
    avg_paragraph_sentences: float
    em_dash_count: int
    ellipsis_count: int
    exclamation_count: int
    question_count: int
    parenthetical_count: int
    particle_count: int
    particle_density: str  # "none" | "low" | "medium" | "high"
    code_switching_ratio: float
    code_switching_level: str  # "none" | "light" | "moderate" | "heavy"
    dominant_self_pronoun: str
    dominant_reader_pronoun: str
    self_pronoun_counts: dict[str, int] = field(default_factory=dict)
    reader_pronoun_counts: dict[str, int] = field(default_factory=dict)
    # Tín hiệu "văn rỗng": tỷ lệ câu có chất liệu cụ thể, tỷ lệ câu khuyên chung, mở câu lặp khuôn
    concrete_sentence_ratio: float = 0.0
    advice_sentence_ratio: float = 0.0
    connector_opener_count: int = 0
    top_opener: str = ""
    top_opener_count: int = 0


@dataclass
class LintReport:
    ai_slop_score: int
    verdict: str
    findings: list[LintFinding]
    metrics: StyleMetrics
    rhythm_notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ai_slop_score": self.ai_slop_score,
            "verdict": self.verdict,
            "findings": [asdict(f) for f in self.findings],
            "metrics": asdict(self.metrics),
            "rhythm_notes": self.rhythm_notes,
        }


def strip_non_prose(text: str) -> str:
    """Loại bỏ code block, inline code và URL để đo văn xuôi chính xác."""
    cleaned = CODE_BLOCK_RE.sub("", text)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    cleaned = URL_RE.sub(" ", cleaned)
    return cleaned


def split_sentences(text: str) -> list[str]:
    """Tách câu tiếng Việt cơ bản, tránh cắt nhầm số thập phân và dấu ba chấm."""
    text = _normalize_text(text)
    prose = strip_non_prose(text)
    prose = MARKDOWN_HEADING_RE.sub("", prose)
    # Bảo vệ dấu ba chấm và số thập phân
    protected = prose.replace("...", "<<<ELLIPSIS>>>")
    protected = re.sub(r"(\d)\.(\d)", r"\1<<<DOT>>>\2", protected)
    raw_chunks = re.split(r"(?<=[.!?])\s+|\n+", protected)
    sentences: list[str] = []
    for chunk in raw_chunks:
        s = chunk.replace("<<<ELLIPSIS>>>", "...").replace("<<<DOT>>>", ".").strip()
        s = re.sub(r"^[-*•]\s+", "", s).strip()
        if len(WORD_RE.findall(s)) >= 2:
            sentences.append(s)
    return sentences


def split_paragraphs(text: str) -> list[str]:
    """Tách đoạn văn bỏ qua code block và tiêu đề thuần."""
    text = _normalize_text(text)
    prose = CODE_BLOCK_RE.sub("", text)
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", prose) if b.strip()]
    paragraphs = [b for b in blocks if not re.fullmatch(r"#{1,6}\s+[^\n]+", b)]
    return paragraphs


def _line_number_at(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _mask_code_blocks_preserving_lines(text: str) -> str:
    """Thay nội dung code block và inline code bằng khoảng trắng nhưng giữ nguyên số dòng."""
    def _repl(match: re.Match[str]) -> str:
        block = match.group(0)
        return re.sub(r"[^\n]", " ", block)

    masked = CODE_BLOCK_RE.sub(_repl, text)
    return INLINE_CODE_RE.sub(_repl, masked)


def analyze_metrics(text: str) -> StyleMetrics:
    """Đo đạc chỉ số stylometric của văn bản tiếng Việt."""
    text = _normalize_text(text)
    prose = strip_non_prose(text)
    words = WORD_RE.findall(prose)
    word_count = len(words)

    sentences = split_sentences(text)
    sentence_count = len(sentences)
    sent_lengths = [len(WORD_RE.findall(s)) for s in sentences]

    if sent_lengths:
        avg_sent = sum(sent_lengths) / len(sent_lengths)
        variance = sum((n - avg_sent) ** 2 for n in sent_lengths) / len(sent_lengths)
        std_sent = math.sqrt(variance)
        short_ratio = sum(1 for n in sent_lengths if n <= 10) / len(sent_lengths)
    else:
        avg_sent = 0.0
        std_sent = 0.0
        short_ratio = 0.0

    paragraphs = split_paragraphs(text)
    paragraph_count = len(paragraphs)
    if paragraph_count > 0:
        para_sent_counts = [max(1, len(split_sentences(p))) for p in paragraphs]
        avg_para_sent = sum(para_sent_counts) / paragraph_count
    else:
        avg_para_sent = 0.0

    lower_prose = prose.lower()

    # Đếm tiểu từ tình thái
    particle_count = 0
    for p in VIETNAMESE_PARTICLES:
        particle_count += len(re.findall(rf"\b{re.escape(p)}\b", lower_prose))

    particles_per_100 = (particle_count / word_count * 100) if word_count > 0 else 0.0
    if particles_per_100 < 0.4:
        particle_density = "none"
    elif particles_per_100 < 1.5:
        particle_density = "low"
    elif particles_per_100 < 3.5:
        particle_density = "medium"
    else:
        particle_density = "high"

    # Ước lượng tỷ lệ từ mượn tiếng Anh (code-switching)
    ascii_words = [
        w.lower()
        for w in ASCII_ENGLISH_WORD_RE.findall(prose)
        if not VIETNAMESE_DIACRITIC_RE.search(w) and not _is_likely_vietnamese_ascii(w.lower())
    ]
    cs_ratio = (len(ascii_words) / word_count) if word_count > 0 else 0.0
    if cs_ratio < 0.008:
        cs_level = "none"
    elif cs_ratio < 0.03:
        cs_level = "light"
    elif cs_ratio < 0.08:
        cs_level = "moderate"
    else:
        cs_level = "heavy"

    # Đại từ nhân xưng
    self_counts = {
        label: len(re.findall(pat, lower_prose))
        for label, pat in SELF_PRONOUN_GROUPS.items()
    }
    self_counts = {k: v for k, v in self_counts.items() if v > 0}
    dominant_self = max(self_counts, key=self_counts.get) if self_counts else "không rõ"

    reader_counts = {
        label: len(re.findall(pat, lower_prose))
        for label, pat in READER_PRONOUN_GROUPS.items()
    }
    reader_counts = {k: v for k, v in reader_counts.items() if v > 0}
    dominant_reader = max(reader_counts, key=reader_counts.get) if reader_counts else "không rõ"

    return StyleMetrics(
        word_count=word_count,
        sentence_count=sentence_count,
        paragraph_count=paragraph_count,
        avg_sentence_words=round(avg_sent, 1),
        sentence_length_std=round(std_sent, 1),
        short_sentence_ratio=round(short_ratio, 2),
        avg_paragraph_sentences=round(avg_para_sent, 1),
        em_dash_count=prose.count("—"),
        ellipsis_count=prose.count("..."),
        exclamation_count=prose.count("!"),
        question_count=prose.count("?"),
        parenthetical_count=len(re.findall(r"\([^()\n]{4,120}\)", prose)),
        particle_count=particle_count,
        particle_density=particle_density,
        code_switching_ratio=round(cs_ratio, 3),
        code_switching_level=cs_level,
        dominant_self_pronoun=dominant_self,
        dominant_reader_pronoun=dominant_reader,
        self_pronoun_counts=self_counts,
        reader_pronoun_counts=reader_counts,
    )


_QUOTE_RE = re.compile(r"[“”\"«»]")
_DIGIT_RE = re.compile(r"\d")


def _has_mid_sentence_proper_noun(sentence: str) -> bool:
    """Có từ viết hoa ở giữa câu (tên người, nơi chốn, sản phẩm) hay không."""
    words = WORD_RE.findall(sentence)
    for prev, word in zip(words, words[1:]):
        if word[:1].isupper() and not word.isupper() or (len(word) >= 2 and word.isupper() and word.isalpha()):
            return True
    return False


def _is_concrete_sentence(sentence: str) -> bool:
    lower = sentence.lower()
    if _DIGIT_RE.search(sentence) or _QUOTE_RE.search(sentence):
        return True
    if re.search(FIRST_PERSON_RE, lower):
        return True
    if any(marker in lower for marker in CONCRETE_TIME_MARKERS):
        return True
    return _has_mid_sentence_proper_noun(sentence)


def _emptiness_signals(sentences: list[str]) -> dict[str, Any]:
    n = len(sentences)
    if n == 0:
        return {"concrete": 0.0, "advice": 0.0, "connectors": 0, "top_opener": "", "top_opener_count": 0}
    lowers = [s.lower().lstrip("\"“'([ ") for s in sentences]
    concrete = sum(1 for s in sentences if _is_concrete_sentence(s)) / n
    advice = sum(1 for s in lowers if re.search(ADVICE_MARKER_RE, s)) / n
    connectors = sum(
        1 for s in lowers if any(re.match(rf"{re.escape(c)}\b", s) for c in GENERIC_CONNECTOR_OPENERS)
    )
    openers: dict[str, int] = {}
    for s in lowers:
        first_two = " ".join(WORD_RE.findall(s)[:2])
        if first_two:
            openers[first_two] = openers.get(first_two, 0) + 1
    top = max(openers, key=openers.get) if openers else ""
    return {
        "concrete": round(concrete, 2),
        "advice": round(advice, 2),
        "connectors": connectors,
        "top_opener": top,
        "top_opener_count": openers.get(top, 0),
    }


def lint_text(text: str) -> LintReport:
    """Chạy toàn bộ bộ quy tắc AI-slop + phân tích nhịp điệu trên văn bản tiếng Việt."""
    text = _normalize_text(text)
    masked = _mask_code_blocks_preserving_lines(text)
    findings: list[LintFinding] = []
    score = 0

    for rule in RULES:
        for match in re.finditer(rule.pattern, masked, flags=re.IGNORECASE):
            findings.append(
                LintFinding(
                    rule_id=rule.id,
                    category=rule.category,
                    severity=rule.severity,
                    line=_line_number_at(text, match.start()),
                    matched_text=match.group(0).strip(),
                    message=rule.message,
                    suggestion=rule.suggestion,
                )
            )
            score += rule.weight

    metrics = analyze_metrics(text)
    rhythm_notes: list[str] = []

    sentences = split_sentences(text)
    signals = _emptiness_signals(sentences)
    metrics.concrete_sentence_ratio = signals["concrete"]
    metrics.advice_sentence_ratio = signals["advice"]
    metrics.connector_opener_count = signals["connectors"]
    metrics.top_opener = signals["top_opener"]
    metrics.top_opener_count = signals["top_opener_count"]

    # Văn rỗng: không có từ sáo nào vẫn lộ mùi máy vì thiếu chất liệu cụ thể
    if metrics.sentence_count >= 5:
        if metrics.concrete_sentence_ratio < 0.25:
            score += 12
            rhythm_notes.append(
                f"Văn rỗng: chỉ {int(metrics.concrete_sentence_ratio * 100)}% câu có chi tiết cụ thể "
                "(con số, tên, trải nghiệm, mốc thời gian). Cần ví dụ thật; nếu không có, "
                "viết gọn lại thay vì bịa."
            )
        if metrics.advice_sentence_ratio >= 0.5:
            score += 8
            rhythm_notes.append(
                f"{int(metrics.advice_sentence_ratio * 100)}% câu là lời khuyên chung (cần/nên/hãy/phải), "
                "giọng lên lớp kiểu văn mẫu."
            )
        if metrics.connector_opener_count >= 3 and metrics.connector_opener_count / metrics.sentence_count >= 0.25:
            score += 8
            rhythm_notes.append(
                f"{metrics.connector_opener_count} câu mở bằng từ nối khuôn mẫu (Ngoài ra, Bên cạnh đó, "
                "Điều này, Cuối cùng...), đọc như bài liệt kê."
            )
        if metrics.top_opener_count >= 3 and metrics.top_opener_count / metrics.sentence_count >= 0.3:
            score += 5
            rhythm_notes.append(
                f"{metrics.top_opener_count} câu cùng mở đầu bằng \"{metrics.top_opener}…\". Nên đổi cách vào câu."
            )

    # Kiểm tra nhịp điệu phẳng lì (Low Burstiness) trên văn bản đủ dài
    if metrics.sentence_count >= 5:
        if metrics.sentence_length_std < 3.5:
            score += 8
            rhythm_notes.append(
                f"Nhịp câu hơi phẳng (độ lệch chuẩn {metrics.sentence_length_std} từ). "
                "Nên xen kẽ câu ngắn 5–9 từ với câu dài hơn để tạo nhịp thở."
            )
        if metrics.short_sentence_ratio < 0.1 and metrics.avg_sentence_words > 18:
            score += 6
            rhythm_notes.append(
                f"Câu trung bình khá dài ({metrics.avg_sentence_words} từ) và gần như không có câu ngắn dứt khoát."
            )

    # Kiểm tra lạm dụng dấu gạch ngang dài
    if metrics.word_count >= 80 and metrics.em_dash_count >= 3:
        score += min(10, metrics.em_dash_count * 2)
        rhythm_notes.append(
            f"Dùng nhiều dấu gạch ngang dài '—' ({metrics.em_dash_count} lần) — dấu hiệu quen thuộc của ChatGPT."
        )

    # Kiểm tra nhảy đại từ tự xưng (ví dụ vừa 'mình' vừa 'tôi')
    if "mình" in metrics.self_pronoun_counts and "tôi" in metrics.self_pronoun_counts:
        if metrics.self_pronoun_counts["mình"] >= 2 and metrics.self_pronoun_counts["tôi"] >= 2:
            score += 5
            rhythm_notes.append(
                f"Nhảy đại từ tự xưng giữa 'mình' ({metrics.self_pronoun_counts['mình']} lần) "
                f"và 'tôi' ({metrics.self_pronoun_counts['tôi']} lần). Nên thống nhất một cách xưng hô."
            )

    # Chuẩn hóa điểm theo độ dài (bài rất dài có thể lặp 1-2 cụm nhẹ mà không quá nặng)
    if metrics.word_count > 600:
        length_factor = math.sqrt(600 / metrics.word_count)
        score = int(round(score * max(0.65, length_factor)))

    score = max(0, min(100, score))

    if score <= 15:
        verdict = "Rất tự nhiên — đọc như người viết thật"
    elif score <= 35:
        verdict = "Khá tự nhiên — chỉ còn vài vết sượng nhẹ"
    elif score <= 60:
        verdict = "Khá rõ mùi AI / văn dịch — nên thổi hồn lại"
    else:
        verdict = "Sặc mùi AI-slop — cần viết lại cấu trúc"

    findings.sort(key=lambda f: (f.line, -{"high": 3, "medium": 2, "low": 1}[f.severity]))
    return LintReport(
        ai_slop_score=score,
        verdict=verdict,
        findings=findings,
        metrics=metrics,
        rhythm_notes=rhythm_notes,
    )


def format_lint_report(report: LintReport) -> str:
    """Định dạng báo cáo kiểm định dễ đọc cho terminal."""
    lines: list[str] = []
    lines.append("=" * 64)
    lines.append(f"THỔI HỒN VĂN — BÁO CÁO KIỂM ĐỊNH AI-SLOP")
    lines.append("=" * 64)
    lines.append(f"Điểm AI-Slop : {report.ai_slop_score}/100 ({report.verdict})")
    m = report.metrics
    lines.append(
        f"Thống kê     : {m.word_count} từ | {m.sentence_count} câu | {m.paragraph_count} đoạn"
    )
    lines.append(
        f"Nhịp câu     : TB {m.avg_sentence_words} từ/câu | Biến thiên (std) {m.sentence_length_std} | "
        f"Tỷ lệ câu ngắn {int(m.short_sentence_ratio * 100)}%"
    )
    lines.append(
        f"Giọng & Từ   : Xưng hô ({m.dominant_self_pronoun} / {m.dominant_reader_pronoun}) | "
        f"Tiểu từ tình thái: {m.particle_density} | Xen tiếng Anh: {m.code_switching_level}"
    )

    lines.append(
        f"Chất liệu    : {int(m.concrete_sentence_ratio * 100)}% câu có chi tiết cụ thể | "
        f"{int(m.advice_sentence_ratio * 100)}% câu khuyên chung | "
        f"{m.connector_opener_count} câu mở bằng từ nối khuôn mẫu"
    )

    if report.rhythm_notes:
        lines.append("\n[!] Lưu ý về nhịp điệu & nhất quán:")
        for note in report.rhythm_notes:
            lines.append(f"  - {note}")

    if report.findings:
        lines.append(f"\n[!] Phát hiện {len(report.findings)} vết AI-slop / văn dịch:")
        for f in report.findings:
            cat_label = CATEGORY_LABELS.get(f.category, f.category)
            sev = f.severity.upper()
            snippet = f.matched_text.replace("\n", " ")
            if len(snippet) > 70:
                snippet = snippet[:67] + "..."
            lines.append(f"  • Dòng {f.line} [{sev}] ({cat_label})")
            lines.append(f"    Trích : \"{snippet}\"")
            lines.append(f"    Vấn đề: {f.message}")
            lines.append(f"    Gợi ý : {f.suggestion}")
    else:
        lines.append("\n[OK] Không phát hiện mẫu AI-slop hay văn dịch rõ rệt nào.")

    lines.append("=" * 64)
    return "\n".join(lines)
