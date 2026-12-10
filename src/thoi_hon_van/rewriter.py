"""Pipeline Thổi Hồn Văn 2 lượt (Draft + Self-Critique & Fact-Check)."""

from __future__ import annotations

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
4. CHỈ xuất ra văn bản đã biên tập hoàn chỉnh, không giải thích, không mở đầu/kết thúc kiểu trợ lý.
"""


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
) -> RewriteResult:
    """Chạy pipeline Thổi Hồn Văn (1 hoặc 2 lượt) có kiểm định AI-slop & bảo toàn dữ kiện."""
    before_report = lint_text(text)
    voice_instructions = compile_voice_prompt(voice_profile)
    system_prompt = f"{CORE_EDITOR_PROMPT}\n\n{voice_instructions}"

    audit_summary = _summarize_findings(before_report)
    user_prompt_pass1 = (
        f"Các vết AI-slop & nhịp điệu cần gỡ bỏ trong bản gốc (điểm AI-slop hiện tại: {before_report.ai_slop_score}/100):\n"
        f"{audit_summary}\n\n"
        f"VĂN BẢN GỐC CẦN THỔI HỒN:\n---\n{text}\n---"
    )

    draft = llm.complete(system_prompt=system_prompt, user_prompt=user_prompt_pass1, temperature=temperature)
    passes_used = 1

    after_report = lint_text(draft)
    fact_result = check_facts(text, draft)

    # Lượt 2: Chỉ chạy khi bật two_pass và bản nháp vẫn còn vết AI-slop hoặc rơi rớt dữ kiện
    if two_pass and (after_report.ai_slop_score > 15 or not fact_result.passed):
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

        polish_prompt = (
            "Hãy tự phản biện và tinh chỉnh bản nháp dưới đây để khắc phục triệt để các điểm còn sót, "
            "giữ đúng Voice Profile và chỉ trả về bản cuối cùng:\n\n"
            + "\n".join(issues)
            + f"\n\nBẢN GỐC ĐỂ ĐỐI CHIẾU DỮ KIỆN:\n---\n{text}\n---\n\n"
            + f"BẢN NHÁP LƯỢT 1 CẦN TINH CHỈNH:\n---\n{draft}\n---"
        )
        polished = llm.complete(system_prompt=system_prompt, user_prompt=polish_prompt, temperature=max(0.4, temperature - 0.15))
        passes_used = 2
        if polished:
            p2_report = lint_text(polished)
            p2_fact = check_facts(text, polished)
            p1_rank = (fact_result.passed, -after_report.ai_slop_score)
            p2_rank = (p2_fact.passed, -p2_report.ai_slop_score)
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
