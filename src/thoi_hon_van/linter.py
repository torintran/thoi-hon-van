"""Deterministic AI-slop Linter & Stylometric Analyzer cho tiếng Việt."""

from __future__ import annotations

import math
import re
import unicodedata
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any

from thoi_hon_van.patterns import (
    CATEGORY_LABELS,
    COMPILED_ADVICE_MARKER_RE,
    COMPILED_CONCRETE_TIME_RE,
    COMPILED_FIRST_PERSON_RE,
    COMPILED_READER_PRONOUN_GROUPS,
    COMPILED_RULES,
    COMPILED_SELF_PRONOUN_GROUPS,
    CONNECTOR_OPENER_RE,
    PARTICLES_RE,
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


# Danh từ hóa kiểu văn dịch: "sự phát triển", "trong việc áp dụng", "nhằm mục đích".
# Loại trừ "thật sự", "thực sự" và các danh từ ghép đời thường ("sự thật", "sự cố", "sự nghiệp"...).
_NOMINALIZATION_RE = re.compile(
    r"(?<!thật )(?<!thực )\bsự\s+(?!(?:thật|việc|kiện|sai|khác|cố|nghiệp|đời|tình|thể)\b)[a-zà-ỹ]+\b"
    r"|\b(?:của việc|trong việc|thông qua việc|nhằm mục đích|với mục đích|mang tính chất)\b",
    re.IGNORECASE,
)
# Bị động kiểu Tây (formal passive). Không đếm "được" khả năng ("gõ được hai dòng")
# hay "bị áp lực" — đó là tiếng Việt tự nhiên.
_PASSIVE_RE = re.compile(
    r"\b(?:được|bị)\s+(?:thiết kế|thực hiện|triển khai|xây dựng|cải thiện|tối ưu|đảm bảo|"
    r"đánh giá|xem là|coi là|ghi nhận|chứng minh|sử dụng|áp dụng|quản lý|kiểm soát|"
    r"loại bỏ|giới hạn|ảnh hưởng|thay đổi|định hình|lượng hóa)\b",
    re.IGNORECASE,
)
_LIST_LINE_RE = re.compile(r"(?m)^\s*(?:[-*+•]|\d{1,2}[.)])\s+\S")
_BOLD_LABEL_BULLET_RE = re.compile(r"(?m)^\s*[-*+•]\s+\*\*[^*\n]{2,50}\*\*")
_PAREN_RE = re.compile(r"\([^()\n]{4,120}\)")
_DIALOGUE_DASH_RE = re.compile(r"(?m)^\s*—\s+")
_ABBR_DOT_RE = re.compile(
    r"\b(?:TP|TS|PGS|GS|ThS|BS|KS|Mr|Mrs|Ms|Dr|Prof|St|No|Fig|vd)\.",
    re.IGNORECASE,
)
_VV_ABBR_RE = re.compile(r"\bv\.v\.", re.IGNORECASE)
_DECIMAL_DOT_RE = re.compile(r"(?<=\d)\.(?=\d)")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_SENT_PREFIX_RE = re.compile(r"^(?:[-*+•>]\s+|\d{1,2}[.)]\s+)+")
_PARA_SPLIT_RE = re.compile(r"\n\s*\n+")
_HEADING_ONLY_RE = re.compile(r"#{1,6}\s+[^\n]+")


def _per_100(count: int, word_count: int) -> float:
    return round(count / word_count * 100, 1) if word_count else 0.0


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
    # Tín hiệu văn dịch / văn máy: danh từ hóa, bị động, lạm dụng danh sách
    nominalization_count: int = 0
    nominalization_per_100: float = 0.0
    passive_count: int = 0
    passive_per_100: float = 0.0
    list_item_count: int = 0
    list_line_ratio: float = 0.0
    bold_label_bullet_count: int = 0
    # Chỉ số tham khảo (0 điểm phạt): độ đa dạng từ vựng (Root TTR) & biến thiên độ dài đoạn (từ)
    root_ttr: float = 0.0
    paragraph_length_std: float = 0.0


@dataclass
class LintReport:
    ai_slop_score: int
    verdict: str
    findings: list[LintFinding]
    metrics: StyleMetrics
    rhythm_notes: list[str]
    # Điểm thô trước khi nén thang + điểm theo từng nhóm, để giải thích con số cuối.
    raw_points: int = 0
    category_points: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ai_slop_score": self.ai_slop_score,
            "raw_points": self.raw_points,
            "verdict": self.verdict,
            "findings": [asdict(f) for f in self.findings],
            "metrics": asdict(self.metrics),
            "rhythm_notes": self.rhythm_notes,
            "category_points": self.category_points,
        }


def strip_non_prose(text: str) -> str:
    """Loại bỏ code block, inline code và URL để đo văn xuôi chính xác."""
    cleaned = CODE_BLOCK_RE.sub("", text)
    cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    cleaned = URL_RE.sub(" ", cleaned)
    return cleaned


def _split_sentences_from_prose(prose: str) -> list[str]:
    """Tách câu từ văn xuôi đã chuẩn hóa và loại code/URL."""
    cleaned = MARKDOWN_HEADING_RE.sub("", prose)
    # Bảo vệ dấu ba chấm (ASCII & Unicode), viết tắt phổ biến và số thập phân / semver (0.2.0)
    protected = cleaned.replace("...", "<<<ELLIPSIS>>>").replace("…", "<<<UELLIPSIS>>>")
    protected = _VV_ABBR_RE.sub("v<<<DOT>>>v<<<DOT>>>", protected)
    protected = _ABBR_DOT_RE.sub(lambda m: m.group(0)[:-1] + "<<<DOT>>>", protected)
    protected = _DECIMAL_DOT_RE.sub("<<<DOT>>>", protected)
    raw_chunks = _SENT_SPLIT_RE.split(protected)
    sentences: list[str] = []
    for chunk in raw_chunks:
        s = (
            chunk.replace("<<<ELLIPSIS>>>", "...")
            .replace("<<<UELLIPSIS>>>", "…")
            .replace("<<<DOT>>>", ".")
            .strip()
        )
        s = _SENT_PREFIX_RE.sub("", s).strip()
        if len(WORD_RE.findall(s)) >= 2:
            sentences.append(s)
    return sentences


def split_sentences(text: str) -> list[str]:
    """Tách câu tiếng Việt cơ bản, tránh cắt nhầm số thập phân, semver, viết tắt và dấu ba chấm."""
    text = _normalize_text(text)
    prose = strip_non_prose(text)
    return _split_sentences_from_prose(prose)


def split_paragraphs(text: str) -> list[str]:
    """Tách đoạn văn bỏ qua code block và tiêu đề thuần."""
    text = _normalize_text(text)
    prose = CODE_BLOCK_RE.sub("", text)
    blocks = [b.strip() for b in _PARA_SPLIT_RE.split(prose) if b.strip()]
    paragraphs = [b for b in blocks if not _HEADING_ONLY_RE.fullmatch(b)]
    return paragraphs


def _newline_offsets(text: str) -> list[int]:
    """Vị trí mọi ký tự xuống dòng để tra cứu số dòng trong O(log L)."""
    return [idx for idx, ch in enumerate(text) if ch == "\n"]


def _line_number_at(text: str, index: int, offsets: list[int] | None = None) -> int:
    if offsets is not None:
        return bisect_right(offsets, index - 1) + 1
    return text.count("\n", 0, index) + 1


def _mask_code_blocks_preserving_lines(text: str) -> str:
    """Thay nội dung code block, inline code và URL bằng khoảng trắng nhưng giữ nguyên số dòng."""
    def _repl(match: re.Match[str]) -> str:
        block = match.group(0)
        return re.sub(r"[^\n]", " ", block)

    masked = CODE_BLOCK_RE.sub(_repl, text)
    masked = INLINE_CODE_RE.sub(_repl, masked)
    return URL_RE.sub(_repl, masked)


def _analyze_metrics_internal(text: str) -> tuple[StyleMetrics, list[str]]:
    """Đo đạc chỉ số stylometric và trả kèm danh sách câu đã tách để tái sử dụng."""
    text = _normalize_text(text)
    prose = strip_non_prose(text)
    words = WORD_RE.findall(prose)
    word_count = len(words)

    sentences = _split_sentences_from_prose(prose)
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
        para_sent_counts: list[int] = []
        para_word_counts: list[int] = []
        for p in paragraphs:
            p_prose = URL_RE.sub(" ", INLINE_CODE_RE.sub(" ", p))
            para_sent_counts.append(max(1, len(_split_sentences_from_prose(p_prose))))
            para_word_counts.append(len(WORD_RE.findall(p_prose)))
        avg_para_sent = sum(para_sent_counts) / paragraph_count
        avg_para_words = sum(para_word_counts) / paragraph_count
        para_word_var = sum((n - avg_para_words) ** 2 for n in para_word_counts) / paragraph_count
        para_length_std = math.sqrt(para_word_var)
    else:
        avg_para_sent = 0.0
        para_length_std = 0.0

    lower_prose = prose.lower()
    root_ttr = round(len({w.lower() for w in words}) / math.sqrt(word_count), 2) if word_count > 0 else 0.0

    # Đếm tiểu từ tình thái (1 regex dài-trước-ngắn-sau để không đếm trùng "hẳn là" và "hẳn")
    particle_count = len(PARTICLES_RE.findall(lower_prose))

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
        if not _is_likely_vietnamese_ascii(w.lower())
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
        label: len(pat.findall(lower_prose))
        for label, pat in COMPILED_SELF_PRONOUN_GROUPS.items()
    }
    self_counts = {k: v for k, v in self_counts.items() if v > 0}
    dominant_self = max(self_counts, key=lambda k: self_counts[k]) if self_counts else "không rõ"

    reader_counts = {
        label: len(pat.findall(lower_prose))
        for label, pat in COMPILED_READER_PRONOUN_GROUPS.items()
    }
    reader_counts = {k: v for k, v in reader_counts.items() if v > 0}
    dominant_reader = max(reader_counts, key=lambda k: reader_counts[k]) if reader_counts else "không rõ"

    # Tín hiệu văn dịch / văn máy
    nominalization_count = len(_NOMINALIZATION_RE.findall(prose))
    passive_count = len(_PASSIVE_RE.findall(prose))
    list_item_count = len(_LIST_LINE_RE.findall(prose))
    bold_label_bullet_count = len(_BOLD_LABEL_BULLET_RE.findall(prose))
    non_empty_lines = [line for line in prose.splitlines() if line.strip()]
    list_line_ratio = round(list_item_count / len(non_empty_lines), 2) if non_empty_lines else 0.0

    # Miễn gạch ngang đầu dòng hội thoại tiếng Việt ("— Anh đi đâu đấy?") khỏi em_dash_count
    non_dialogue_prose = _DIALOGUE_DASH_RE.sub("", prose)

    metrics = StyleMetrics(
        word_count=word_count,
        sentence_count=sentence_count,
        paragraph_count=paragraph_count,
        avg_sentence_words=round(avg_sent, 1),
        sentence_length_std=round(std_sent, 1),
        short_sentence_ratio=round(short_ratio, 2),
        avg_paragraph_sentences=round(avg_para_sent, 1),
        em_dash_count=non_dialogue_prose.count("—"),
        ellipsis_count=prose.count("...") + prose.count("…"),
        exclamation_count=prose.count("!"),
        question_count=prose.count("?"),
        parenthetical_count=len(_PAREN_RE.findall(prose)),
        particle_count=particle_count,
        particle_density=particle_density,
        code_switching_ratio=round(cs_ratio, 3),
        code_switching_level=cs_level,
        dominant_self_pronoun=dominant_self,
        dominant_reader_pronoun=dominant_reader,
        self_pronoun_counts=self_counts,
        reader_pronoun_counts=reader_counts,
        nominalization_count=nominalization_count,
        nominalization_per_100=_per_100(nominalization_count, word_count),
        passive_count=passive_count,
        passive_per_100=_per_100(passive_count, word_count),
        list_item_count=list_item_count,
        list_line_ratio=list_line_ratio,
        bold_label_bullet_count=bold_label_bullet_count,
        root_ttr=root_ttr,
        paragraph_length_std=round(para_length_std, 1),
    )
    return metrics, sentences


def analyze_metrics(text: str) -> StyleMetrics:
    """Đo đạc chỉ số stylometric của văn bản tiếng Việt."""
    metrics, _ = _analyze_metrics_internal(text)
    return metrics


_QUOTE_RE = re.compile(r"[“”\"«»]")
_DIGIT_RE = re.compile(r"\d")

# Mỗi luật chỉ cộng tối đa 2 lần: lặp 10 lần cùng một cụm không được đẩy điểm vô hạn.
MAX_MATCHES_PER_RULE = 2
# Dưới ngưỡng này giữ nguyên điểm thô; trên ngưỡng thì nén dần để thang 0–100
# vẫn phân biệt được "khá nặng" với "rất nặng" (trước đây mọi bài đều bão hòa 100).
SATURATION_KNEE = 50


def _compress_score(raw_points: int) -> int:
    if raw_points <= SATURATION_KNEE:
        return raw_points
    return SATURATION_KNEE + round(
        (100 - SATURATION_KNEE) * (raw_points - SATURATION_KNEE) / raw_points
    )


# Số đếm viết bằng chữ cũng là chi tiết cụ thể ("nửa tiếng", "ba dòng", "năm ngày").
_WORD_NUMBER_RE = re.compile(
    r"\b(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|vài|dăm|mấy|nửa)\s+"
    r"(?:lần|ngày|tuần|tháng|năm|tiếng|phút|giờ|dòng|trang|người|cách|bài|chữ|km|cân)\b"
)

# Ngôi thứ nhất chỉ là "chất liệu" khi đi kèm hành động/trải nghiệm cụ thể.
# "Mình tin rằng...", "Mình nghĩ rằng..." là văn rỗng, không phải chất liệu.
_FIRST_PERSON_EXPERIENCE_RE = re.compile(
    r"\b(?:đã|từng|vừa|mới)\s+"
    r"(?:thử|làm|viết|đọc|chạy|gặp|mua|sửa|dùng|học|nghỉ|đi|ăn|uống|xem|đo|đếm|bỏ|nộp|gọi|hỏi)\b"
    r"|\b(?:thử|dùng|đọc|viết|làm|chạy|sửa|cài|xem|mở|gọi|hỏi)\s+(?:lại|xong|rồi)\b"
)

# Số thứ tự cũng là chi tiết cụ thể ("cách thứ ba", "lần thứ hai").
_ORDINAL_RE = re.compile(r"\bthứ\s+(?:nhất|hai|ba|tư|năm|sáu|bảy|tám|chín|mười)\b")
_CLAUSE_BREAK_CHARS = frozenset(":;!?\"“‘([—–")


def _has_mid_sentence_proper_noun(sentence: str) -> bool:
    """Có từ viết hoa ở giữa câu (tên người, nơi chốn, sản phẩm) hay không.

    Bỏ qua từ đầu câu và từ ngay sau dấu mở mệnh đề/trích dẫn (: " — () để tránh chấm nhầm.
    """
    prev_end = 0
    for idx, match in enumerate(WORD_RE.finditer(sentence)):
        word = match.group(0)
        if idx > 0:
            gap = sentence[prev_end : match.start()]
            if not any(ch in _CLAUSE_BREAK_CHARS for ch in gap):
                if (word[:1].isupper() and not word.isupper()) or (
                    len(word) >= 2 and word.isupper() and word.isalpha()
                ):
                    return True
        prev_end = match.end()
    return False


def _is_concrete_sentence(sentence: str) -> bool:
    lower = sentence.lower()
    if _DIGIT_RE.search(sentence) or _QUOTE_RE.search(sentence):
        return True
    if _WORD_NUMBER_RE.search(lower):
        return True
    if _ORDINAL_RE.search(lower):
        return True
    if COMPILED_CONCRETE_TIME_RE.search(lower):
        return True
    if _has_mid_sentence_proper_noun(sentence):
        return True
    # Chỉ có đại từ ngôi thứ nhất là chưa đủ: cần thêm dấu hiệu trải nghiệm thật.
    return bool(COMPILED_FIRST_PERSON_RE.search(lower) and _FIRST_PERSON_EXPERIENCE_RE.search(lower))


def _emptiness_signals(sentences: list[str]) -> dict[str, Any]:
    n = len(sentences)
    if n == 0:
        return {"concrete": 0.0, "advice": 0.0, "connectors": 0, "top_opener": "", "top_opener_count": 0}
    lowers = [s.lower().lstrip("\"“'([ ") for s in sentences]
    concrete = sum(1 for s in sentences if _is_concrete_sentence(s)) / n
    advice = sum(1 for s in lowers if COMPILED_ADVICE_MARKER_RE.search(s)) / n
    connectors = sum(1 for s in lowers if CONNECTOR_OPENER_RE.match(s))
    openers: dict[str, int] = {}
    for s in lowers:
        first_two = " ".join(WORD_RE.findall(s)[:2])
        if first_two:
            openers[first_two] = openers.get(first_two, 0) + 1
    top = max(openers, key=lambda k: openers[k]) if openers else ""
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
    line_offsets = _newline_offsets(text)
    findings: list[LintFinding] = []
    raw_points = 0
    category_points: dict[str, int] = defaultdict(int)
    match_counts: Counter[str] = Counter()

    def _add(points: int, category: str = "rhythm") -> None:
        nonlocal raw_points
        raw_points += points
        category_points[category] += points

    for rule, compiled in COMPILED_RULES:
        for match in compiled.finditer(masked):
            findings.append(
                LintFinding(
                    rule_id=rule.id,
                    category=rule.category,
                    severity=rule.severity,
                    line=_line_number_at(text, match.start(), line_offsets),
                    matched_text=match.group(0).strip(),
                    message=rule.message,
                    suggestion=rule.suggestion,
                )
            )
            match_counts[rule.id] += 1
            if match_counts[rule.id] <= MAX_MATCHES_PER_RULE:
                _add(rule.weight, rule.category)

    metrics, sentences = _analyze_metrics_internal(text)
    rhythm_notes: list[str] = []

    signals = _emptiness_signals(sentences)
    metrics.concrete_sentence_ratio = signals["concrete"]
    metrics.advice_sentence_ratio = signals["advice"]
    metrics.connector_opener_count = signals["connectors"]
    metrics.top_opener = signals["top_opener"]
    metrics.top_opener_count = signals["top_opener_count"]

    # Văn rỗng: không có từ sáo nào vẫn lộ mùi máy vì thiếu chất liệu cụ thể
    if metrics.sentence_count >= 5:
        if metrics.concrete_sentence_ratio < 0.25:
            _add(12)
            rhythm_notes.append(
                f"Văn rỗng: chỉ {int(metrics.concrete_sentence_ratio * 100)}% câu có chi tiết cụ thể "
                "(con số, tên, trải nghiệm, mốc thời gian). Cần ví dụ thật; nếu không có, "
                "viết gọn lại thay vì bịa."
            )
        if metrics.advice_sentence_ratio >= 0.5:
            _add(8)
            rhythm_notes.append(
                f"{int(metrics.advice_sentence_ratio * 100)}% câu là lời khuyên chung (cần/nên/hãy/phải), "
                "giọng lên lớp kiểu văn mẫu."
            )
        if metrics.connector_opener_count >= 3 and metrics.connector_opener_count / metrics.sentence_count >= 0.25:
            _add(8)
            rhythm_notes.append(
                f"{metrics.connector_opener_count} câu mở bằng từ nối khuôn mẫu (Ngoài ra, Bên cạnh đó, "
                "Điều này, Cuối cùng...), đọc như bài liệt kê."
            )
        if metrics.top_opener_count >= 3 and metrics.top_opener_count / metrics.sentence_count >= 0.3:
            _add(5)
            rhythm_notes.append(
                f"{metrics.top_opener_count} câu cùng mở đầu bằng \"{metrics.top_opener}…\". Nên đổi cách vào câu."
            )

    # Kiểm tra nhịp điệu phẳng lì (Low Burstiness) — chuẩn hóa theo CV = std / avg
    # để không phạt oan hội thoại ngắn có nhịp biến thiên (vd avg 8, std 3.2 -> CV 0.40),
    # trong khi vẫn bắt câu đều tăm tắp (CV < 0.22) hoặc câu dài thiếu biến thiên (avg >= 12, std < 3.5).
    if metrics.sentence_count >= 5 and metrics.avg_sentence_words > 0:
        cv = metrics.sentence_length_std / metrics.avg_sentence_words
        if cv < 0.22 or (metrics.avg_sentence_words >= 12.0 and metrics.sentence_length_std < 3.5):
            _add(8)
            rhythm_notes.append(
                f"Nhịp câu hơi phẳng (độ lệch chuẩn {metrics.sentence_length_std} từ, CV {cv:.2f}). "
                "Nên xen kẽ câu ngắn 5–9 từ với câu dài hơn để tạo nhịp thở."
            )
        if metrics.short_sentence_ratio < 0.1 and metrics.avg_sentence_words > 18:
            _add(6)
            rhythm_notes.append(
                f"Câu trung bình khá dài ({metrics.avg_sentence_words} từ) và gần như không có câu ngắn dứt khoát."
            )

    # Kiểm tra lạm dụng dấu gạch ngang dài (trừ số dấu đã bị fmt-emdash-overuse tính điểm để tránh phạt kép)
    already_counted_dashes = 2 * min(match_counts["fmt-emdash-overuse"], MAX_MATCHES_PER_RULE)
    remaining_em_dashes = metrics.em_dash_count - already_counted_dashes
    if metrics.word_count >= 80 and remaining_em_dashes >= 3:
        _add(min(10, remaining_em_dashes * 2), "formatting")
        rhythm_notes.append(
            f"Dùng nhiều dấu gạch ngang dài '—' ({metrics.em_dash_count} lần) — dấu hiệu quen thuộc của ChatGPT."
        )

    # Kiểm tra nhảy đại từ tự xưng (ví dụ vừa 'mình' vừa 'tôi')
    if "mình" in metrics.self_pronoun_counts and "tôi" in metrics.self_pronoun_counts:
        if metrics.self_pronoun_counts["mình"] >= 2 and metrics.self_pronoun_counts["tôi"] >= 2:
            _add(5)
            rhythm_notes.append(
                f"Nhảy đại từ tự xưng giữa 'mình' ({metrics.self_pronoun_counts['mình']} lần) "
                f"và 'tôi' ({metrics.self_pronoun_counts['tôi']} lần). Nên thống nhất một cách xưng hô."
            )

    # Văn dịch: danh từ hóa và bị động kiểu Tây — chấm theo mật độ, không theo 1 lần xuất hiện
    if metrics.word_count >= 30:
        if metrics.nominalization_count >= 4 and metrics.nominalization_per_100 >= 3.0:
            _add(8, "translationese")
            rhythm_notes.append(
                f"Danh từ hóa dày ({metrics.nominalization_count} cụm 'sự/việc...' trên "
                f"{metrics.word_count} từ). Chuyển sang động từ chủ động: ai làm gì."
            )
        elif metrics.nominalization_count >= 2 and metrics.nominalization_per_100 >= 1.5:
            _add(4, "translationese")
            rhythm_notes.append(
                f"Có {metrics.nominalization_count} cụm danh từ hóa ('sự phát triển', 'trong việc áp dụng'...). "
                "Nên đổi bớt sang động từ."
            )
        if metrics.passive_count >= 2 and metrics.passive_per_100 >= 1.5:
            _add(5, "translationese")
            rhythm_notes.append(
                f"Câu bị động dày ({metrics.passive_count} cụm 'được/bị + động từ'). "
                "Nói rõ ai làm, thay vì 'được thực hiện'."
            )
        # Chỉ cộng thêm phạt mật độ danh sách khi chưa bị fmt-bold-leadin-bullet phạt đủ 2 lần
        if (
            metrics.list_line_ratio >= 0.4
            and metrics.bold_label_bullet_count >= 3
            and match_counts["fmt-bold-leadin-bullet"] < MAX_MATCHES_PER_RULE
        ):
            _add(4, "formatting")
            rhythm_notes.append(
                f"{metrics.bold_label_bullet_count} gạch đầu dòng in đậm nhãn kiểu danh sách mẫu của AI. "
                "Cân nhắc gộp thành đoạn văn nếu bài không cần liệt kê."
            )

    # Chuẩn hóa điểm theo độ dài (bài rất dài có thể lặp 1-2 cụm nhẹ mà không quá nặng)
    if metrics.word_count > 600:
        length_factor = max(0.65, math.sqrt(600 / metrics.word_count))
        raw_points = int(round(raw_points * length_factor))
        for key in list(category_points):
            category_points[key] = int(round(category_points[key] * length_factor))

    raw_points = max(0, raw_points)
    score = _compress_score(raw_points)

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
        raw_points=raw_points,
        category_points=dict(sorted(category_points.items(), key=lambda kv: -kv[1])),
    )


def format_lint_report(report: LintReport) -> str:
    """Định dạng báo cáo kiểm định dễ đọc cho terminal."""
    lines: list[str] = []
    lines.append("=" * 64)
    lines.append("THỔI HỒN VĂN — BÁO CÁO KIỂM ĐỊNH AI-SLOP")
    lines.append("=" * 64)
    lines.append(f"Điểm AI-Slop : {report.ai_slop_score}/100 ({report.verdict})")
    if report.raw_points and report.raw_points != report.ai_slop_score:
        lines.append(f"Điểm thô     : {report.raw_points} (đã nén thang để phân biệt mức nặng)")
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
    lines.append(
        f"Văn dịch     : {m.nominalization_count} cụm danh từ hóa ({m.nominalization_per_100}/100 từ) | "
        f"{m.passive_count} cụm bị động ({m.passive_per_100}/100 từ) | "
        f"{m.list_item_count} gạch đầu dòng"
    )

    if report.category_points:
        lines.append("\n[!] Phân bổ điểm theo nhóm (điểm thô):")
        for cat, pts in report.category_points.items():
            lines.append(f"  - {CATEGORY_LABELS.get(cat, cat)}: {pts}")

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
