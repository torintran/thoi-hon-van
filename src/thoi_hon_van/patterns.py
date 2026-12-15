"""Danh mục quy tắc phát hiện AI-slop & văn dịch (translationese) đặc trưng tiếng Việt."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PatternRule:
    id: str
    category: str
    severity: str  # "high" | "medium" | "low"
    weight: int
    pattern: str
    message: str
    suggestion: str


CATEGORY_LABELS: dict[str, str] = {
    "ai_vocab": "Từ vựng 'nhựa' & Hán-Việt sáo rỗng",
    "ai_cadence": "Cấu trúc câu máy móc (AI Cadence)",
    "translationese": "Văn dịch (Translationese)",
    "formatting": "Định dạng sặc mùi ChatGPT",
    "chatbot_leftover": "Tàn dư Chatbot & lấy lòng",
    "rhythm": "Nhịp điệu & nhất quán giọng văn",
}

RULES: tuple[PatternRule, ...] = (
    # --- 1. Từ vựng "nhựa" & Hán-Việt sáo rỗng ---
    PatternRule(
        id="ai-opener-context",
        category="ai_vocab",
        severity="high",
        weight=10,
        pattern=r"\b(?:trong bối cảnh|trong kỷ nguyên|trong thời đại|trong thế giới)\b[^.!?\n]{0,45}\b(?:hiện nay|ngày nay|4\.0|số hóa|phát triển như vũ bão|không ngừng biến đổi|đầy biến động)\b",
        message="Mở đầu rào đón sáo rỗng kiểu AI.",
        suggestion="Xóa hẳn câu rào đón, đi thẳng vào tình huống hoặc luận điểm chính.",
    ),
    PatternRule(
        id="ai-undeniable",
        category="ai_vocab",
        severity="medium",
        weight=6,
        pattern=r"\b(?:không thể phủ nhận rằng|không thể chối cãi rằng|điều không thể phủ nhận là|có thể thấy rõ ràng rằng)\b",
        message="Cụm rào đón thừa thãi thường thấy ở LLM.",
        suggestion="Bỏ cụm dẫn, khẳng định thẳng điều bạn muốn nói.",
    ),
    PatternRule(
        id="ai-pivotal-role",
        category="ai_vocab",
        severity="medium",
        weight=6,
        pattern=r"\bđóng vai trò\s+(?:then chốt|vô cùng quan trọng|cực kỳ quan trọng|không thể thiếu|trung tâm|cốt lõi)\b",
        message="Cụm 'đóng vai trò then chốt/quan trọng' chung chung, thiếu sức nặng.",
        suggestion="Nêu rõ đối tượng đó làm được việc gì cụ thể thay vì dán nhãn 'then chốt'.",
    ),
    PatternRule(
        id="ai-new-chapter",
        category="ai_vocab",
        severity="high",
        weight=8,
        pattern=r"\b(?:mở ra một chương mới|mở ra kỷ nguyên mới|bước ngoặt lịch sử|tạo nên một cuộc cách mạng)\b",
        message="Phóng đại kịch tính giả tạo kiểu AI.",
        suggestion="Mô tả đúng mức độ thay đổi thực tế thay vì thổi phồng.",
    ),
    PatternRule(
        id="ai-big-picture",
        category="ai_vocab",
        severity="medium",
        weight=5,
        pattern=r"\b(?:bức tranh toàn cảnh|toàn cảnh bức tranh)\b",
        message="Cụm 'bức tranh toàn cảnh' sáo rỗng (dịch từ big picture/landscape).",
        suggestion="Dùng 'nhìn rộng ra', 'góc nhìn tổng thể' hoặc bỏ đi.",
    ),
    PatternRule(
        id="ai-elevate-optimize",
        category="ai_vocab",
        severity="medium",
        weight=6,
        pattern=r"\b(?:nâng tầm trải nghiệm|tối ưu hóa toàn diện|khai phá tiềm năng|giải phóng sức mạnh|bứt phá giới hạn)\b",
        message="Ngôn từ quảng cáo công nghiệp, sáo rỗng.",
        suggestion="Nói bằng lợi ích thực tế: 'dùng sướng hơn', 'đỡ tốn công hơn', 'làm nhanh hơn'.",
    ),
    PatternRule(
        id="ai-inspiring-journey",
        category="ai_vocab",
        severity="medium",
        weight=6,
        pattern=r"\b(?:hành trình đầy cảm hứng|hành trình khám phá bản thân|chuyến hành trình đáng nhớ)\b",
        message="Cụm cảm thán kiểu truyền thông sáo rỗng.",
        suggestion="Kể chi tiết thật thay vì tự dán nhãn 'đầy cảm hứng'.",
    ),
    PatternRule(
        id="ai-highlight-notable",
        category="ai_vocab",
        severity="low",
        weight=4,
        pattern=r"\b(?:điểm nhấn đáng chú ý|yếu tố then chốt|chìa khóa vàng|công cụ đắc lực|người bạn đồng hành đắc lực)\b",
        message="Từ vựng khuôn mẫu thường lặp trong văn bản AI.",
        suggestion="Thay bằng cách diễn đạt cụ thể, sát ngữ cảnh đời thường.",
    ),
    PatternRule(
        id="ai-generic-abstract",
        category="ai_vocab",
        severity="low",
        weight=4,
        pattern=r"\b(?:góp phần (?:nâng cao|thúc đẩy|cải thiện|tạo nên)|yếu tố (?:quan trọng|quyết định|cốt lõi)|có ý nghĩa (?:to lớn|vô cùng quan trọng|đặc biệt quan trọng)|đóng góp tích cực|nâng cao chất lượng|đóng vai trò quan trọng)\b",
        message="Cụm khái quát rỗng nghĩa, nói mà không chỉ ra được điều gì cụ thể.",
        suggestion="Nói rõ cái gì tốt lên, tốt lên bao nhiêu, nhờ đâu; không có thì cắt câu.",
    ),
    PatternRule(
        id="ai-one-of-the-most",
        category="ai_vocab",
        severity="medium",
        weight=5,
        pattern=r"\blà một trong những\b[^.!?\n]{2,50}?\b(?:quan trọng|phổ biến|hiệu quả|cần thiết|nổi bật|hàng đầu) nhất\b",
        message="Câu mở kiểu 'X là một trong những ... quan trọng nhất' rất quen thuộc ở văn AI.",
        suggestion="Nói thẳng vì sao X đáng quan tâm, bằng một ví dụ hay con số cụ thể.",
    ),
    PatternRule(
        id="ai-framing-cliche",
        category="ai_vocab",
        severity="medium",
        weight=5,
        pattern=r"\b(?:đặt nền móng cho|mang ý nghĩa chiến lược|đánh thức tiềm năng|tạo giá trị bền vững|cần phải nhấn mạnh rằng|điều quan trọng cần lưu ý là|đáng chú ý là)\b",
        message="Cụm rào đón / nâng tầm sáo rỗng kiểu bài viết AI.",
        suggestion="Xóa cụm rào đón, nêu thẳng nội dung hoặc hệ quả thực tế.",
    ),
    # --- 2. Cấu trúc câu máy móc (AI Cadence) ---
    PatternRule(
        id="cadence-not-just-but-also",
        category="ai_cadence",
        severity="high",
        weight=9,
        # Vế X tối thiểu 12 ký tự để không bắt oan câu nói thường ngày ("không chỉ mệt mà còn cáu").
        pattern=r"\bkhông chỉ\s+(?:là\s+)?[^.!?\n]{12,80}\bmà còn\s+(?:là\s+)?",
        message="Cấu trúc đối lập 'Không chỉ X, mà còn Y' đặc trưng của AI.",
        suggestion="Tách thành ý trực diện hoặc nối tự nhiên bằng 'vừa... vừa...', 'thậm chí', hoặc viết thẳng 2 vế.",
    ),
    PatternRule(
        id="cadence-not-x-but-y",
        category="ai_cadence",
        severity="high",
        weight=9,
        pattern=r"\bkhông phải (?:chỉ )?là\b[^.!?\n]{2,65}(?:—|–|--|,)\s*mà\s+(?:chính\s+|còn\s+)?là\b",
        message="Cấu trúc 'không phải là X — mà là Y' rất dễ lộ mùi AI.",
        suggestion="Nói thẳng nó là gì thay vì phủ định kịch tính rồi lật kèo.",
    ),
    PatternRule(
        id="cadence-contrast-formula",
        category="ai_cadence",
        severity="medium",
        weight=6,
        pattern=r"\btưởng chừng như\b[^.!?\n]{3,60}\bnhưng thực chất\b|\bdù\b[^.!?\n]{3,50}\bđi chăng nữa\s*,?\s*thì\b",
        message="Cấu trúc đối lập khuôn mẫu kiểu bài luận AI.",
        suggestion="Viết thẳng ý chính theo lối tự nhiên thay vì dùng khung 'tưởng chừng như... nhưng thực chất...'.",
    ),
    PatternRule(
        id="cadence-textbook-conclusion",
        category="ai_cadence",
        severity="high",
        weight=9,
        pattern=r"(?:^|\n|(?<=[.!?] ))\s*(?:tóm lại|nhìn chung|tổng kết lại|kết luận lại|qua những phân tích trên)\s*,",
        message="Mở đoạn kết kiểu văn mẫu / sách giáo khoa.",
        suggestion="Bỏ cụm 'Tóm lại/Nhìn chung', kết trực tiếp bằng suy nghĩ đọng lại hoặc câu hỏi mở.",
    ),
    PatternRule(
        id="cadence-preachy-ending",
        category="ai_cadence",
        severity="high",
        weight=8,
        pattern=r"\b(?:hãy nhớ rằng|đừng quên rằng|tương lai hứa hẹn|hãy cùng nhau|chúng ta hãy cùng)\b",
        message="Giọng kết bài dạy đời hoặc hô hào kiểu AI.",
        suggestion="Bỏ giọng lên lớp; chia sẻ góc nhìn cá nhân hoặc dừng gọn khi hết ý.",
    ),
    PatternRule(
        id="cadence-rule-of-three",
        category="ai_cadence",
        severity="low",
        weight=4,
        pattern=r"\b(?:nhanh chóng|hiệu quả|bền vững|linh hoạt|toàn diện|chuyên nghiệp|minh bạch|sáng tạo|mạnh mẽ|vượt trội)\s*,\s*(?:nhanh chóng|hiệu quả|bền vững|linh hoạt|toàn diện|chuyên nghiệp|minh bạch|sáng tạo|mạnh mẽ|vượt trội)\s+(?:và|lẫn)\s+(?:nhanh chóng|hiệu quả|bền vững|linh hoạt|toàn diện|chuyên nghiệp|minh bạch|sáng tạo|mạnh mẽ|vượt trội)\b",
        message="Bộ ba tính từ sáo rỗng ép buộc (Rule of Three).",
        suggestion="Chọn 1 ý đắt nhất và chứng minh bằng ví dụ cụ thể.",
    ),
    # --- 3. Văn dịch (Translationese) ---
    PatternRule(
        id="trans-delve-into",
        category="translationese",
        severity="high",
        weight=8,
        pattern=r"\b(?:đào sâu vào|đi sâu vào khám phá|cùng khám phá sâu hơn)\b",
        message="Văn dịch sát chữ từ 'delve into / dive deep'.",
        suggestion="Thay bằng 'xem kỹ', 'bóc tách', 'mổ xẻ', hoặc vào thẳng nội dung.",
    ),
    PatternRule(
        id="trans-seamlessly",
        category="translationese",
        severity="medium",
        weight=6,
        pattern=r"\bmột cách\s+(?:liền mạch|mượt mà|hiệu quả|toàn diện|dễ dàng|tối ưu|nhanh chóng|chuyên nghiệp|đáng kể|rõ rệt|sâu sắc|tinh tế|linh hoạt|bền vững|tối đa|trực quan|nhất quán|trân trọng)\b",
        message="Lạm dụng 'một cách + tính từ' (dịch đuôi -ly từ tiếng Anh).",
        suggestion="Bỏ 'một cách', dùng trực tiếp động từ/tính từ gọn gàng (vd: 'chạy mượt', 'làm gọn').",
    ),
    PatternRule(
        id="trans-game-changer",
        category="translationese",
        severity="medium",
        weight=6,
        pattern=r"\b(?:thay đổi cuộc chơi|kẻ thay đổi cuộc chơi|tấm thảm dệt nên|tạo ra tiếng vang|cộng hưởng sâu sắc|minh chứng rõ nét cho)\b",
        message="Thành ngữ dịch sát chữ từ tiếng Anh (game-changer, tapestry, resonate, testament).",
        suggestion="Diễn đạt lại bằng hình ảnh hoặc lời nói quen thuộc của người Việt.",
    ),
    PatternRule(
        id="trans-nominalization",
        category="translationese",
        severity="medium",
        weight=6,
        pattern=r"\b(?:sự thực hiện của việc|việc sử dụng của|tiến hành thực hiện việc|thực hiện việc|mang lại sự cải thiện đáng kể)\b",
        message="Danh từ hóa nặng nề kiểu văn dịch.",
        suggestion="Đổi thẳng sang động từ chủ động (vd: 'làm', 'dùng', 'giúp tốt hơn hẳn').",
    ),
    PatternRule(
        id="trans-passive-designed",
        category="translationese",
        severity="medium",
        weight=5,
        pattern=r"\b(?:được thiết kế để mang lại|được xem là một trong những|được coi là một trong những|được đánh giá là một trong những)\b",
        message="Câu bị động rập khuôn từ tiếng Anh ('is designed to', 'is considered one of the').",
        suggestion="Chuyển sang câu chủ động hoặc nói thẳng bản chất.",
    ),
    PatternRule(
        id="trans-last-not-least",
        category="translationese",
        severity="medium",
        weight=6,
        pattern=r"\b(?:cuối cùng nhưng không kém phần quan trọng|ở cuối ngày|từ góc độ của|trên cùng một trang)\b",
        message="Cụm nối dịch nguyên xi từ tiếng Anh.",
        suggestion="Thay bằng 'và một chuyện nữa cũng rất đáng nói', 'suy cho cùng', 'nhìn từ phía...'.",
    ),
    PatternRule(
        id="trans-nominalization-chain",
        category="translationese",
        severity="medium",
        weight=6,
        # "Sự phát triển của thị trường trong việc áp dụng công nghệ..." — chuỗi danh từ hóa
        # mà từng cụm riêng lẻ không đủ để bắt.
        pattern=r"\b(?:sự|việc)\s+[^.!?\n]{2,40}?\s+(?:của việc|trong việc|thông qua việc|nhằm mục đích|với mục đích)\b",
        message="Chuỗi danh từ hóa chồng nhau ('sự ... trong việc ...') — cấu trúc câu bị bóp nghẹt.",
        suggestion="Tách thành câu chủ động: ai làm gì, để làm gì.",
    ),
    PatternRule(
        id="trans-passive-by",
        category="translationese",
        severity="medium",
        weight=6,
        pattern=r"\bđược\s+(?:tạo ra|thực hiện|triển khai|phát triển|hỗ trợ|thúc đẩy|vận hành|xây dựng|thiết kế)\s+bởi\b",
        message="Câu bị động gắn tác nhân ('được ... bởi ...') dịch sát từ 'is X-ed by'.",
        suggestion="Đưa chủ thể lên đầu câu thành câu chủ động (vd: 'Đội kỹ sư xây dựng...' thay vì 'Được xây dựng bởi đội kỹ sư').",
    ),
    PatternRule(
        id="trans-calque-connector",
        category="translationese",
        severity="low",
        weight=4,
        pattern=r"\b(?:làm cho nó trở nên|khiến nó trở nên|từ đó (?:giúp|tạo ra|mang lại)|thông qua việc)\b",
        message="Cụm nối/động từ dịch sát cấu trúc tiếng Anh ('make it become', 'thereby helping', 'through the act of').",
        suggestion="Viết gọn theo khẩu ngữ Việt (vd: 'giúp ... hơn', 'nhờ vậy', 'bằng cách ...').",
    ),
    PatternRule(
        id="trans-purpose-formal",
        category="translationese",
        severity="low",
        weight=4,
        pattern=r"\b(?:nhằm mục đích|với mục đích|mang tính chất)\b",
        message="Cụm 'nhằm mục đích / mang tính chất' trang trọng hóa thừa (dịch 'for the purpose of').",
        suggestion="Dùng 'để', 'nhằm', hoặc viết thẳng hành động.",
    ),
    # --- 4. Định dạng sặc mùi ChatGPT ---
    PatternRule(
        id="fmt-emdash-overuse",
        category="formatting",
        severity="medium",
        weight=5,
        pattern=r"—[^—\n]{3,80}—",
        message="Dùng cặp dấu gạch ngang dài (—) chen giữa câu kiểu ChatGPT.",
        suggestion="Thay bằng dấu phẩy, ngoặc đơn hoặc tách thành câu ngắn.",
    ),
    PatternRule(
        id="fmt-bold-leadin-bullet",
        category="formatting",
        severity="low",
        weight=3,
        pattern=r"(?m)^\s*[-*•]\s+\*\*[^*\n]{2,50}:?\*\*\s*:?",
        message="Gạch đầu dòng in đậm tiêu đề kiểu danh sách mẫu của AI.",
        suggestion="Nếu viết blog/kể chuyện, hãy gộp thành đoạn văn tự nhiên thay vì liệt kê hàng loạt.",
    ),
    PatternRule(
        id="fmt-emoji-bullet",
        category="formatting",
        severity="medium",
        weight=5,
        pattern=r"(?m)^\s*(?:[-*]\s+)?[🚀✨💡🔥📌🎯✅⚡🌟📈]+",
        message="Emoji trang trí đầu dòng máy móc kiểu bài post AI.",
        suggestion="Xóa emoji đầu dòng trừ khi đó thực sự là thói quen trong Voice Profile.",
    ),
    # --- 5. Tàn dư Chatbot & lấy lòng ---
    PatternRule(
        id="bot-opening",
        category="chatbot_leftover",
        severity="high",
        weight=15,
        # Chỉ xét đầu văn bản: "Tuyệt vời!" giữa bài là cảm thán bình thường của người viết.
        pattern=r"\A\s*(?:dưới đây là\b|chắc chắn rồi!?|tuyệt vời!|một câu hỏi rất hay!?|đây là một chủ đề rất thú vị!?)",
        message="Còn sót câu mở đầu kiểu trợ lý ảo (chatbot).",
        suggestion="Xóa hoàn toàn câu mở đầu của chatbot.",
    ),
    PatternRule(
        id="bot-closing",
        category="chatbot_leftover",
        severity="high",
        weight=15,
        pattern=r"\b(?:hy vọng bài viết này (?:hữu ích|mang lại nhiều giá trị)|nếu bạn cần (?:chỉnh sửa|hỗ trợ|giúp đỡ) thêm|đừng ngần ngại (?:cho tôi biết|liên hệ))\b",
        message="Còn sót câu kết lấy lòng kiểu chatbot.",
        suggestion="Xóa hoàn toàn câu kết của chatbot.",
    ),
)

# Tiểu từ tình thái & khẩu ngữ đặc trưng tiếng Việt tự nhiên
VIETNAMESE_PARTICLES: tuple[str, ...] = (
    "thật ra",
    "thực ra",
    "nói thật",
    "nói thẳng",
    "cơ mà",
    "thành ra",
    "rốt cuộc",
    "hóa ra",
    "té ra",
    "nhé",
    "nha",
    "đấy",
    "chứ",
    "nhỉ",
    "hẳn",
    "kìa",
    "hẳn là",
    "chẳng qua",
)

# Nhóm đại từ tự xưng phổ biến trong tiếng Việt
SELF_PRONOUN_GROUPS: dict[str, str] = {
    "mình": r"(?<!tự )(?<!một )(?<!hết )(?<!bản thân )(?<!riêng )\bmình\b(?!\s+mẩy\b)",
    "tôi": r"(?<!chúng )\btôi\b",
    "tui": r"\btui\b",
    "em": r"(?<!anh )(?<!chị )\bem\b",
    "chúng tôi": r"\bchúng tôi\b",
    "chúng ta": r"\bchúng ta\b",
}

READER_PRONOUN_GROUPS: dict[str, str] = {
    "bạn": r"(?<!các )(?<!mấy )\bbạn\b(?!\s+(?:bè|thân|học|cùng))",
    "mấy bạn": r"\bmấy bạn\b",
    "các bạn": r"\bcác bạn\b",
    "anh chị": r"\banh\s*/?\s*chị\b",
    "mọi người": r"\bmọi người\b",
    "độc giả": r"\bđộc giả\b",
}

# Từ nối mở câu kiểu liệt kê bài luận — một hai lần là bình thường, nối tiếp nhau là dấu hiệu văn máy
GENERIC_CONNECTOR_OPENERS: tuple[str, ...] = (
    "ngoài ra",
    "bên cạnh đó",
    "điều này",
    "có thể nói",
    "cuối cùng",
    "thêm vào đó",
    "hơn nữa",
    "đặc biệt là",
    "không những thế",
    "từ đó",
    "nhờ vậy",
    "do đó",
    "mặt khác",
    "hơn thế nữa",
    "không chỉ vậy",
    "trước tiên",
    "thứ nhất",
    "thứ hai",
    "do vậy",
)

# Câu khuyên chung chung (giọng hướng dẫn / lên lớp)
ADVICE_MARKER_RE = r"\b(?:cần|nên|hãy|phải)\b"

# Mốc thời gian / tình huống cụ thể giúp câu có "chất liệu"
CONCRETE_TIME_MARKERS: tuple[str, ...] = (
    "hôm qua", "hôm nay", "hôm trước", "hôm đó", "hôm nọ", "sáng nay", "tối qua", "tối nay", "chiều nay",
    "tuần trước", "tuần này", "tháng trước", "tháng này", "năm ngoái", "năm nay", "hồi đó", "hồi trước", "hồi mới",
    "lần đầu", "lần trước", "lần đó", "có hôm", "có lần", "đợt đó", "đợt trước", "dạo này", "mới đây",
)

FIRST_PERSON_RE = r"\b(?:mình|tôi|tui|tớ|chúng tôi|bọn mình|team mình|đội mình)\b"

# --- Pre-compiled regexes để tránh biên dịch lại trong vòng lặp nóng ---
COMPILED_RULES: tuple[tuple[PatternRule, re.Pattern[str]], ...] = tuple(
    (rule, re.compile(rule.pattern, flags=re.IGNORECASE)) for rule in RULES
)

# Sắp xếp dài trước ngắn sau để "hẳn là" khớp trọn cụm thay vì đếm trùng với "hẳn".
PARTICLES_RE: re.Pattern[str] = re.compile(
    r"\b(?:" + "|".join(re.escape(p) for p in sorted(VIETNAMESE_PARTICLES, key=len, reverse=True)) + r")\b"
)
COMPILED_SELF_PRONOUN_GROUPS: dict[str, re.Pattern[str]] = {
    label: re.compile(pat) for label, pat in SELF_PRONOUN_GROUPS.items()
}
COMPILED_READER_PRONOUN_GROUPS: dict[str, re.Pattern[str]] = {
    label: re.compile(pat) for label, pat in READER_PRONOUN_GROUPS.items()
}
CONNECTOR_OPENER_RE: re.Pattern[str] = re.compile(
    r"^(?:" + "|".join(re.escape(c) for c in sorted(GENERIC_CONNECTOR_OPENERS, key=len, reverse=True)) + r")\b"
)
COMPILED_ADVICE_MARKER_RE: re.Pattern[str] = re.compile(ADVICE_MARKER_RE)
COMPILED_CONCRETE_TIME_RE: re.Pattern[str] = re.compile(
    r"\b(?:" + "|".join(re.escape(m) for m in sorted(CONCRETE_TIME_MARKERS, key=len, reverse=True)) + r")\b"
)
COMPILED_FIRST_PERSON_RE: re.Pattern[str] = re.compile(FIRST_PERSON_RE)

