"""Pipeline Thổi Hồn Văn 2 lượt (Draft + Self-Critique & Fact-Check)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from thoi_hon_van.facts import FactCheckResult, check_facts
from thoi_hon_van.linter import LintReport, lint_text
from thoi_hon_van.llm import LLMClient
from thoi_hon_van.voice import compile_voice_prompt

CORE_EDITOR_PROMPT = """Bạn là biên tập viên tiếng Việt kỳ cựu của dự án Thổi Hồn Văn.
Nhiệm vụ: Viết lại văn bản đầu vào sao cho THUẦN VIỆT, CÓ HỒN, TỰ NHIÊN như người thật viết — diệt sạch mùi AI-slop và văn dịch (translationese).

QUY TẮC BẮT BUỘC:
1. Bảo toàn 100% dữ kiện gốc: mọi con số, %, ngày tháng, tên riêng, URL, code/lệnh trong backticks và luận điểm cốt lõi KHÔNG được làm mất hay bịa thêm.
2. Diệt tận gốc:
   - Cụm nhựa: "trong bối cảnh hiện nay", "không thể phủ nhận", "đóng vai trò then chốt", "mở ra một chương mới", "nâng tầm trải nghiệm", "bức tranh toàn cảnh", "một cách liền mạch".
   - Cấu trúc máy móc: "Không chỉ X, mà còn Y", "Đây không phải là X — mà là Y", bộ ba tính từ sáo rỗng, mở bài rào đón, kết bài "Tóm lại / Nhìn chung / Hãy nhớ rằng / Tương lai hứa hẹn".
   - Văn dịch: danh từ hóa nặng nề, câu bị động kiểu Tây, "đào sâu vào", "thay đổi cuộc chơi", "một cách + tính từ".
   - Định dạng kiểu ChatGPT: hạn chế tối đa gạch ngang dài (—), chuyển các danh sách in đậm hàng loạt thành đoạn văn mượt mà nếu phù hợp.
   - Tàn dư chatbot: không bao giờ thêm "Chắc chắn rồi", "Dưới đây là...", "Hy vọng hữu ích...".
3. Tạo nhịp điệu người thật (burstiness): xen kẽ câu ngắn dứt khoát (5-10 từ) với câu dài giải thích ý.
4. Không để văn rỗng: cắt câu khuyên chung chung không mang thông tin, bỏ chuỗi từ nối khuôn mẫu ("Ngoài ra", "Bên cạnh đó", "Điều này góp phần...").
5. KHÔNG BỊA CHẤT LIỆU: không tự chế giai thoại ngôi thứ nhất, con số, tần suất, tên người/sản phẩm hay trích dẫn mà bản gốc không có. Thiếu chất liệu thì viết gọn lại cho thật, không lấp bằng chi tiết tự chế.
6. ĐỪNG THỔI QUÁ TAY: giữ nguyên cấu trúc tiêu đề/danh sách (trừ khi cần bỏ nhãn in đậm thừa), giữ đúng cực phủ định (không/chưa/chẳng), điều kiện (nếu/khi) và mức độ khẳng định gốc (không biến "có thể/khoảng" thành "chắc chắn/100%").
7. Không thay một từ sáo bằng một từ sáo khác; viết lại cả câu theo cách người Việt nói thật.
8. CHỈ xuất ra văn bản đã biên tập hoàn chỉnh, không giải thích, không mở đầu/kết thúc kiểu trợ lý.
"""

# Chỉ bật khi người dùng muốn được đánh dấu chỗ cần chất liệu thật (cờ --placeholders).
PLACEHOLDER_MODE_PROMPT = """CHẾ ĐỘ ĐÁNH DẤU CHỖ THIẾU (người dùng đã bật): ở những chỗ bài cần một ví dụ, con số hay trải nghiệm thật mà bản gốc không có, chèn [Thêm: gợi ý ngắn về chất liệu cần điền], tối đa 3 chỗ cho cả bài. Đây là chỗ để tác giả tự điền, KHÔNG được tự điền thay."""

CRITIC_INSTRUCTIONS = """Đọc bản nháp như một biên tập viên khó tính rồi sửa thành bản cuối:
- Tìm 3 câu nghe giả nhất (giọng máy, sáo, chung chung, đọc to thấy sượng) và viết lại đúng các câu đó.
- Xóa câu nào bỏ đi mà người đọc không mất thông tin.
- So với BẢN GỐC: chi tiết nào bản nháp có mà bản gốc không có (giai thoại, con số, tần suất, tên, trích dẫn) thì xóa.
- Khôi phục mọi dữ kiện gốc bị thiếu, giữ nguyên phủ định/điều kiện, mức độ khẳng định và cấu trúc tiêu đề/danh sách gốc.
- Giữ đúng Voice Profile. Chỉ trả về bản cuối cùng."""

# Model hay bọc bài trong ```markdown hoặc thêm câu rào đón dù đã dặn "chỉ trả văn bản".
_FENCED_OUTPUT_RE = re.compile(
    r"\A```[ \t]*(?:markdown|md|text|vietnamese|vi)?[ \t]*\r?\n([\s\S]*?)\r?\n```[ \t]*\Z",
    re.IGNORECASE,
)
_ASSISTANT_PREFIX_RE = re.compile(
    r"\A\s*(?:"
    r"dưới đây là\s+(?:bài viết|bản|đoạn|nội dung)[^\n:]{0,80}:"
    r"|bản\s+(?:đã\s+)?(?:biên tập|thổi hồn|hoàn chỉnh)[^\n:]{0,40}:"
    r")\s*\n+",
    re.IGNORECASE,
)


def sanitize_llm_output(text: str) -> str:
    """Gỡ markdown fence và câu rào đón mà model tự thêm vào đầu ra."""
    out = (text or "").replace("\r\n", "\n").strip()
    if not out:
        return ""
    out = _ASSISTANT_PREFIX_RE.sub("", out, count=1).strip()
    fenced = _FENCED_OUTPUT_RE.match(out)
    if fenced:
        out = fenced.group(1).strip()
        out = _ASSISTANT_PREFIX_RE.sub("", out, count=1).strip()
    return out


@dataclass
class RewriteResult:
    original: str
    rewritten: str
    before_report: LintReport
    after_report: LintReport
    fact_check: FactCheckResult
    passes_used: int


def _summarize_findings(report: LintReport) -> str:
    if not report.findings and not report.rhythm_notes:
        return "Không có lỗi rõ rệt, chỉ cần làm câu chữ mượt và đúng giọng mục tiêu hơn."
    lines: list[str] = []
    for f in report.findings[:12]:
        lines.append(f'- Dòng {f.line}: "{f.matched_text}" -> {f.message} ({f.suggestion})')
    for note in report.rhythm_notes:
        lines.append(f"- Nhịp điệu: {note}")
    return "\n".join(lines)


def rewrite_text(
    text: str,
    voice_profile: dict[str, Any],
    llm: LLMClient,
    two_pass: bool = True,
    temperature: float = 0.7,
    placeholders: bool = False,
) -> RewriteResult:
    """Chạy pipeline Thổi Hồn Văn (1 hoặc 2 lượt) có kiểm định AI-slop & bảo toàn dữ kiện."""
    before_report = lint_text(text)
    voice_instructions = compile_voice_prompt(voice_profile)
    system_prompt = f"{CORE_EDITOR_PROMPT}\n\n{voice_instructions}"
    if placeholders:
        system_prompt += f"\n\n{PLACEHOLDER_MODE_PROMPT}"

    audit_summary = _summarize_findings(before_report)
    user_prompt_pass1 = (
        f"Các vết AI-slop & nhịp điệu cần gỡ bỏ trong bản gốc (điểm AI-slop hiện tại: {before_report.ai_slop_score}/100):\n"
        f"{audit_summary}\n\n"
        f"VĂN BẢN GỐC CẦN THỔI HỒN:\n---\n{text}\n---"
    )

    draft = sanitize_llm_output(
        llm.complete(system_prompt=system_prompt, user_prompt=user_prompt_pass1, temperature=temperature)
    )
    if not draft:
        raise RuntimeError(
            "LLM trả về nội dung rỗng sau khi làm sạch. Kiểm tra lại provider/model rồi thử lại."
        )
    passes_used = 1

    after_report = lint_text(draft)
    fact_result = check_facts(text, draft)

    # Lượt 2: tự phản biện như người đọc khó tính. Luôn chạy khi bật two_pass, vì bản nháp
    # có điểm linter thấp vẫn có thể rỗng, sượng hoặc chứa chi tiết bịa mà regex không thấy.
    if two_pass:
        issues: list[str] = []
        if after_report.ai_slop_score > 15:
            issues.append(
                f"Bản nháp vẫn còn mùi AI (điểm {after_report.ai_slop_score}/100):\n"
                + _summarize_findings(after_report)
            )
        if not fact_result.passed:
            if fact_result.missing_numbers:
                issues.append(f"Bị thiếu số liệu gốc: {', '.join(fact_result.missing_numbers)}")
            if fact_result.missing_dates:
                issues.append(f"Bị thiếu ngày tháng gốc: {', '.join(fact_result.missing_dates)}")
            if fact_result.missing_urls:
                issues.append(f"Bị thiếu URL gốc: {', '.join(fact_result.missing_urls)}")
            if fact_result.missing_code_tokens:
                issues.append(f"Bị thiếu code/lệnh gốc: {', '.join(fact_result.missing_code_tokens)}")
            if fact_result.missing_names:
                issues.append(f"Bị thiếu tên riêng gốc: {', '.join(fact_result.missing_names)}")
            if fact_result.added_numbers:
                issues.append(f"Số liệu KHÔNG có trong bản gốc (nghi bịa, phải xóa): {', '.join(fact_result.added_numbers)}")
        if fact_result.added_names:
            issues.append(f"Tên riêng không có trong bản gốc (kiểm tra, nếu bịa thì xóa): {', '.join(fact_result.added_names)}")
        for warning in fact_result.warnings:
            issues.append(f"Cảnh báo đổi nghĩa/cấu trúc: {warning}")
        if not issues:
            issues.append("Linter không bắt lỗi rõ ràng nào, hãy tự soi kỹ theo hướng dẫn.")

        polish_prompt = (
            CRITIC_INSTRUCTIONS
            + "\n\nCác điểm máy kiểm tra đã phát hiện:\n"
            + "\n".join(issues)
            + f"\n\nBẢN GỐC ĐỂ ĐỐI CHIẾU DỮ KIỆN:\n---\n{text}\n---\n\n"
            + f"BẢN NHÁP LƯỢT 1 CẦN TINH CHỈNH:\n---\n{draft}\n---"
        )
        polished = sanitize_llm_output(
            llm.complete(
                system_prompt=system_prompt,
                user_prompt=polish_prompt,
                temperature=max(0.0, temperature - 0.15),
            )
        )
        passes_used = 2
        if polished:
            p2_report = lint_text(polished)
            p2_fact = check_facts(text, polished)
            p1_rank = (fact_result.passed, -after_report.ai_slop_score, -len(fact_result.warnings))
            p2_rank = (p2_fact.passed, -p2_report.ai_slop_score, -len(p2_fact.warnings))
            if p2_rank >= p1_rank:
                draft = polished
                after_report = p2_report
                fact_result = p2_fact

    return RewriteResult(
        original=text,
        rewritten=draft,
        before_report=before_report,
        after_report=after_report,
        fact_check=fact_result,
        passes_used=passes_used,
    )
