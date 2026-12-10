"""Danh mục quy tắc phát hiện AI-slop & văn dịch (translationese) đặc trưng tiếng Việt."""

from __future__ import annotations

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
    # --- 2. Cấu trúc câu máy móc (AI Cadence) ---
    PatternRule(
        id="cadence-not-just-but-also",
        category="ai_cadence",
        severity="high",
        weight=9,
        pattern=r"\bkhông chỉ\s+(?:là\s+)?[^.!?\n]{2,80}\bmà còn\s+(?:là\s+)?",
        message="Cấu trúc đối lập 'Không chỉ X, mà còn Y' đặc trưng của AI.",
        suggestion="Tách thành ý trực diện hoặc nối tự nhiên bằng 'vừa... vừa...', 'thậm chí', hoặc viết thẳng 2 vế.",
    ),
    PatternRule(
        id="cadence-not-x-but-y",
        category="ai_cadence",
        severity="high",
        weight=9,
        pattern=r"\bđây không phải là\b[^.!?\n]{2,70}(?:—|–|--|-|,)\s*mà\s+(?:chính\s+)?là\b",
        message="Cấu trúc 'Đây không phải là X — mà là Y' rất dễ lộ mùi AI.",
        suggestion="Nói thẳng nó là gì thay vì phủ định kịch tính rồi lật kèo.",
    ),
    PatternRule(
        id="cadence-textbook-conclusion",
        category="ai_cadence",
        severity="high",
        weight=9,
        pattern=r"(?:^|\n)\s*(?:tóm lại|nhìn chung|tổng kết lại|kết luận lại|qua những phân tích trên)\s*,",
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
        pattern=r"\bmột cách\s+(?:liền mạch|mượt mà|hiệu quả|toàn diện|dễ dàng|tối ưu|nhanh chóng|chuyên nghiệp)\b",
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
        pattern=r"(?m)(?:\A\s*dưới đây là\b|^\s*(?:chắc chắn rồi!?|tuyệt vời!?|một câu hỏi rất hay!?|đây là một chủ đề rất thú vị!?))",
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
    "đâu",
    "mà",
    "kìa",
    "ấy",
    "luôn",
    "hẳn là",
    "chẳng qua",
)

# Nhóm đại từ tự xưng phổ biến trong tiếng Việt
SELF_PRONOUN_GROUPS: dict[str, str] = {
    "mình": r"\bmình\b",
    "tôi": r"(?<!chúng )\btôi\b",
    "tui": r"\btui\b",
    "em": r"\bem\b",
    "chúng tôi": r"\bchúng tôi\b",
    "chúng ta": r"\bchúng ta\b",
}

READER_PRONOUN_GROUPS: dict[str, str] = {
    "bạn": r"(?<!các )(?<!mấy )\bbạn\b",
    "mấy bạn": r"\bmấy bạn\b",
    "các bạn": r"\bcác bạn\b",
    "anh chị": r"\banh\s*/?\s*chị\b",
    "mọi người": r"\bmọi người\b",
    "độc giả": r"\bđộc giả\b",
}
