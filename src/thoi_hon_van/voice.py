"""Voice Clone Engine — Quản lý, trích xuất Voice DNA và biên dịch Voice Profile."""

from __future__ import annotations

import importlib.resources as importlib_resources
import json
import re
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Any

from thoi_hon_van.linter import WORD_RE, analyze_metrics, split_paragraphs, split_sentences, strip_non_prose
from thoi_hon_van.patterns import CONNECTOR_OPENER_RE, PARTICLES_RE

if TYPE_CHECKING:
    from thoi_hon_van.llm import LLMClient

PROFILE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_OPENER_STOPWORDS: frozenset[str] = frozenset(
    {
        "và", "của", "là", "có", "trong", "cho", "với", "để", "từ", "đến",
        "các", "những", "một", "này", "đó", "khi", "nếu", "thì", "mà", "nhưng",
    }
)


def validate_profile_id(profile_id: str) -> str:
    """Kiểm tra ID profile hợp lệ, tránh path traversal và ký tự không hợp lệ trên Windows."""
    if not isinstance(profile_id, str) or not PROFILE_ID_RE.fullmatch(profile_id):
        raise ValueError(
            f"ID Voice Profile không hợp lệ: '{profile_id}'. "
            "Chỉ dùng chữ thường a-z, số 0-9, '-' hoặc '_' (tối đa 64 ký tự, bắt đầu bằng chữ/số)."
        )
    return profile_id


def _coerce_str(value: Any, default: str) -> str:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return default


def _coerce_str_list(value: Any, default: list[str]) -> list[str]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value if str(item).strip()]
        return items if items else list(default)
    if isinstance(value, str):
        items = [part.strip() for part in value.split(",") if part.strip()]
        return items if items else list(default)
    return list(default)


def get_project_root() -> Path | None:
    """Tìm thư mục gốc dự án (nơi chứa thư mục `voices/`), trả về None nếu cài độc lập."""
    here = Path(__file__).resolve()
    for parent in (here.parent.parent.parent, Path.cwd()):
        if (parent / "voices").is_dir():
            return parent
    return None


def get_voice_dirs() -> tuple[Path | None, Path]:
    """Trả về (thư mục preset trên đĩa nếu có, thư mục custom profile của người dùng)."""
    root = get_project_root()
    if root is not None:
        return root / "voices" / "presets", root / "voices" / "custom"
    return None, Path.home() / ".thoi-hon-van" / "voices"


def _load_package_presets() -> dict[str, dict[str, Any]]:
    """Đọc các preset JSON đóng gói sẵn bên trong package `thoi_hon_van.presets`."""
    presets: dict[str, dict[str, Any]] = {}
    try:
        pkg_dir = importlib_resources.files("thoi_hon_van.presets")
        entries = sorted(pkg_dir.iterdir(), key=lambda item: item.name)
    except (ModuleNotFoundError, FileNotFoundError, OSError):
        return presets

    for entry in entries:
        if not entry.name.endswith(".json"):
            continue
        try:
            data = json.loads(entry.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                continue
            pid = data.setdefault("id", entry.name[:-5])
            data.setdefault("category", "preset")
            data["_path"] = f"package://thoi_hon_van.presets/{entry.name}"
            presets[pid] = data
        except (json.JSONDecodeError, OSError):
            continue
    return presets


def list_voices() -> list[dict[str, Any]]:
    """Liệt kê tất cả Voice Profile (presets đóng gói + overlay đĩa + custom)."""
    presets_dir, custom_dir = get_voice_dirs()
    presets_by_id = _load_package_presets()

    # Overlay preset từ thư mục voices/presets nếu đang chạy trong repo checkout
    if presets_dir is not None and presets_dir.is_dir():
        for path in sorted(presets_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict):
                    continue
                pid = data.setdefault("id", path.stem)
                data.setdefault("category", "preset")
                data["_path"] = str(path)
                presets_by_id[pid] = data
            except (json.JSONDecodeError, OSError):
                continue

    profiles: list[dict[str, Any]] = [presets_by_id[k] for k in sorted(presets_by_id)]

    if custom_dir.is_dir():
        for path in sorted(custom_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict):
                    continue
                data.setdefault("id", path.stem)
                data.setdefault("category", "custom")
                data["_path"] = str(path)
                profiles.append(data)
            except (json.JSONDecodeError, OSError):
                continue
    return profiles


def load_voice(name_or_path: str) -> dict[str, Any]:
    """Tải Voice Profile theo tên ID hoặc đường dẫn file JSON."""
    candidate = Path(name_or_path)
    if candidate.is_file():
        return json.loads(candidate.read_text(encoding="utf-8-sig"))

    presets_dir, custom_dir = get_voice_dirs()

    if PROFILE_ID_RE.fullmatch(name_or_path):
        # Ưu tiên custom profile của người dùng trước nếu trùng tên
        search_dirs = [custom_dir]
        if presets_dir is not None:
            search_dirs.append(presets_dir)
        for folder in search_dirs:
            file_path = folder / f"{name_or_path}.json"
            if file_path.is_file():
                return json.loads(file_path.read_text(encoding="utf-8-sig"))

        # Fallback sang preset đóng gói trong package
        try:
            resource = importlib_resources.files("thoi_hon_van.presets").joinpath(f"{name_or_path}.json")
            if resource.is_file():
                return json.loads(resource.read_text(encoding="utf-8-sig"))
        except (ModuleNotFoundError, FileNotFoundError, OSError):
            pass

    available = ", ".join(p["id"] for p in list_voices())
    raise FileNotFoundError(
        f"Không tìm thấy Voice Profile '{name_or_path}'. Các profile hiện có: {available or '(chưa có)'}"
    )


def _extract_offline_signature_phrases(text: str, max_phrases: int = 6) -> list[str]:
    """Trích cụm từ cửa miệng / lối mở câu đặc trưng hoàn toàn offline (zero-dependency)."""
    lower_prose = strip_non_prose(text).lower()
    particle_counts: Counter[str] = Counter(PARTICLES_RE.findall(lower_prose))

    candidates: list[tuple[int, str]] = []
    # Ưu tiên tiểu từ tình thái đa từ (thật ra, cơ mà, nói thật...) xuất hiện từ 2 lần
    # hoặc 1 lần nếu văn bản ngắn (< 400 từ).
    min_particle_freq = 2 if len(WORD_RE.findall(lower_prose)) >= 400 else 1
    for phrase, count in particle_counts.most_common():
        if count >= min_particle_freq and (" " in phrase or count >= 3):
            candidates.append((count * 3, phrase))

    # Bổ sung lối mở câu 2-3 từ lặp lại tự nhiên (bỏ qua từ nối khuôn mẫu AI & cụm toàn hư từ)
    opener_counts: Counter[str] = Counter()
    for sent in split_sentences(text):
        lower_sent = sent.lower().lstrip("\"“'([ ")
        if CONNECTOR_OPENER_RE.match(lower_sent):
            continue
        words = WORD_RE.findall(lower_sent)
        if len(words) < 4:
            continue
        for k in (3, 2):
            gram = words[:k]
            if any(w not in _OPENER_STOPWORDS for w in gram):
                opener_counts[" ".join(gram)] += 1

    for opener, count in opener_counts.most_common(12):
        if count >= 2:
            candidates.append((count * 2, opener))

    candidates.sort(key=lambda item: (-item[0], -len(item[1]), item[1]))
    chosen: list[str] = []
    for _, phrase in candidates:
        # Tránh thêm cụm con đã nằm trong cụm dài hơn vừa chọn
        if any(phrase in existing or existing in phrase for existing in chosen):
            continue
        chosen.append(phrase)
        if len(chosen) >= max_phrases:
            break
    return chosen


def _pick_sample_anchors(
    texts: list[str],
    max_anchors: int = 3,
    dominant_self: str = "không rõ",
) -> list[str]:
    """Chọn 2-3 đoạn văn giàu thần thái nhất (30-120 từ), ưu tiên đa dạng nguồn bài mẫu."""
    # (score, file_idx, para_text)
    candidates: list[tuple[float, int, str]] = []
    for file_idx, text in enumerate(texts):
        for para in split_paragraphs(text):
            stripped = para.strip()
            if stripped.startswith(("-", "*", "+", "1.", ">", "```", "~~~")):
                continue
            prose_para = strip_non_prose(stripped)
            words = WORD_RE.findall(prose_para)
            n = len(words)
            if not (30 <= n <= 120):
                continue

            # Điểm độ dài gần mức lý tưởng ~65 từ
            score = max(0.0, 20.0 - abs(n - 65) * 0.3)

            # Điểm giàu thần thái: tiểu từ tình thái, biến thiên nhịp câu, xưng hô & dấu câu tự nhiên
            lower_para = prose_para.lower()
            particle_hits = len(PARTICLES_RE.findall(lower_para))
            score += min(3, particle_hits) * 3.0

            sents = split_sentences(prose_para)
            if len(sents) >= 2:
                lens = [len(WORD_RE.findall(s)) for s in sents]
                if max(lens) - min(lens) >= 5:
                    score += 2.5

            if dominant_self != "không rõ" and dominant_self in lower_para:
                score += 1.5
            if any(ch in prose_para for ch in ("?", "...", "…", "(")):
                score += 1.0

            candidates.append((score, file_idx, stripped))

    candidates.sort(key=lambda item: (-item[0], item[1]))
    chosen: list[str] = []
    used_files: set[int] = set()

    # Vòng 1: ưu tiên chọn tối đa 1 đoạn đẹp nhất từ mỗi bài mẫu khác nhau
    for _, file_idx, para in candidates:
        if file_idx in used_files or para in chosen:
            continue
        chosen.append(para)
        used_files.add(file_idx)
        if len(chosen) >= max_anchors:
            return chosen

    # Vòng 2: lấp đủ max_anchors từ các đoạn điểm cao còn lại
    for _, _, para in candidates:
        if para not in chosen:
            chosen.append(para)
        if len(chosen) >= max_anchors:
            break
    return chosen


def _detect_punctuation_habits(metrics_dict: dict[str, Any], word_count: int) -> list[str]:
    habits: list[str] = []
    if word_count <= 0:
        return habits
    per_1k = 1000 / word_count
    if metrics_dict["ellipsis_count"] * per_1k >= 2.0:
        habits.append("hay dùng dấu ba chấm (...) tạo khoảng lặng")
    if metrics_dict["parenthetical_count"] * per_1k >= 1.5:
        habits.append("hay dùng ngoặc đơn (...) để nói chen suy nghĩ")
    if metrics_dict["question_count"] * per_1k >= 3.0:
        habits.append("thường đặt câu hỏi tu từ tương tác với người đọc")
    if metrics_dict["exclamation_count"] * per_1k >= 2.5:
        habits.append("dùng dấu chấm than (!) để tạo cảm xúc")
    elif metrics_dict["exclamation_count"] == 0:
        habits.append("hạn chế dấu chấm than, giữ giọng điềm đạm")
    if metrics_dict["em_dash_count"] == 0:
        habits.append("không dùng dấu gạch ngang dài (—)")
    return habits


def _extract_dna_with_llm(combined_text: str, metrics: dict[str, Any], llm: LLMClient) -> dict[str, Any]:
    """Dùng LLM phân tích sâu Voice DNA định tính từ bài viết mẫu."""
    excerpt = combined_text[:9000]
    system_prompt = (
        "Bạn là chuyên gia phân tích phong cách ngôn ngữ tiếng Việt. "
        "Hãy phân tích các bài viết mẫu của tác giả và trả về DUY NHẤT một JSON hợp lệ (không bọc markdown ```json) "
        "gồm các trường: persona (string), tone_keywords (list 3-5 string), opening_style (string), "
        "closing_style (string), signature_phrases (list 4-8 cụm từ đặc trưng có thật trong bài mẫu), "
        "anti_patterns (list 3-5 kiểu câu/từ ngược hoàn toàn với giọng tác giả)."
    )
    user_prompt = (
        f"Chỉ số định lượng đã đo:\n{json.dumps(metrics, ensure_ascii=False, indent=2)}\n\n"
        f"Các bài viết mẫu của tác giả:\n---\n{excerpt}\n---"
    )
    raw = llm.complete(system_prompt=system_prompt, user_prompt=user_prompt, temperature=0.3)
    # Gỡ markdown fence nếu model vẫn bọc
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE)
    match = re.search(r"\{[\s\S]*\}", cleaned)
    if not match:
        raise ValueError("LLM không trả về JSON hợp lệ khi phân tích Voice DNA.")
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ValueError(f"LLM trả về JSON lỗi cú pháp khi phân tích Voice DNA: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("LLM phải trả về JSON object khi phân tích Voice DNA.")
    return parsed


def extract_voice_profile(
    texts: list[str],
    profile_id: str,
    display_name: str | None = None,
    llm: LLMClient | None = None,
) -> dict[str, Any]:
    """Trích xuất Voice Profile (Stylometrics + Voice DNA) từ danh sách bài viết mẫu."""
    validate_profile_id(profile_id)
    cleaned_texts = [t.lstrip("\ufeff").strip() for t in texts if t and t.lstrip("\ufeff").strip()]
    combined = "\n\n".join(cleaned_texts)
    if not combined:
        raise ValueError("Cần ít nhất một bài viết mẫu có nội dung để trích xuất giọng văn.")

    m = analyze_metrics(combined)
    pronoun_pair = (
        f"{m.dominant_self_pronoun} / {m.dominant_reader_pronoun}"
        if m.dominant_self_pronoun != "không rõ" or m.dominant_reader_pronoun != "không rõ"
        else "giữ tự nhiên theo ngữ cảnh"
    )
    habits = _detect_punctuation_habits(
        {
            "ellipsis_count": m.ellipsis_count,
            "parenthetical_count": m.parenthetical_count,
            "question_count": m.question_count,
            "exclamation_count": m.exclamation_count,
            "em_dash_count": m.em_dash_count,
        },
        m.word_count,
    )

    metrics_payload: dict[str, Any] = {
        "avg_sentence_words": m.avg_sentence_words,
        "sentence_length_std": m.sentence_length_std,
        "short_sentence_ratio": m.short_sentence_ratio,
        "avg_paragraph_sentences": m.avg_paragraph_sentences,
        "pronoun_pair": pronoun_pair,
        "particle_density": m.particle_density,
        "code_switching": m.code_switching_level,
        "uses_emoji": bool(_EMOJI_RE.search(combined)),
        "punctuation_habits": habits,
        "sample_word_count": m.word_count,
    }

    anchors = _pick_sample_anchors(
        cleaned_texts,
        max_anchors=3,
        dominant_self=m.dominant_self_pronoun,
    )

    if llm is not None:
        dna_ai = _extract_dna_with_llm(combined, metrics_payload, llm)
        dna = {
            "persona": _coerce_str(dna_ai.get("persona"), "Giọng văn cá nhân trích xuất từ bài viết mẫu."),
            "tone_keywords": _coerce_str_list(dna_ai.get("tone_keywords"), ["tự nhiên", "chân thật"]),
            "opening_style": _coerce_str(dna_ai.get("opening_style"), "Vào đề trực tiếp theo mạch của bài mẫu."),
            "closing_style": _coerce_str(dna_ai.get("closing_style"), "Kết gọn tự nhiên, không chốt kiểu văn mẫu."),
            "signature_phrases": _coerce_str_list(dna_ai.get("signature_phrases"), []),
            "anti_patterns": _coerce_str_list(
                dna_ai.get("anti_patterns"),
                ["Không dùng từ ngữ AI-slop", "Không dùng cấu trúc văn dịch"],
            ),
            "sample_anchors": anchors,
        }
    else:
        dna = {
            "persona": "Giọng văn cá nhân trích xuất định lượng từ bài viết mẫu (bạn có thể bổ sung thêm bằng tay hoặc dùng --use-llm).",
            "tone_keywords": ["thuần Việt", "cá nhân hóa", "tự nhiên"],
            "opening_style": "Bám theo cách vào đề trong các đoạn sample_anchors bên dưới.",
            "closing_style": "Kết tự nhiên theo mạch suy nghĩ, tuyệt đối không dùng 'Tóm lại' hay giọng dạy đời.",
            "signature_phrases": _extract_offline_signature_phrases(combined),
            "anti_patterns": [
                "Không dùng từ ngữ AI-slop ('trong bối cảnh hiện nay', 'không thể phủ nhận', 'nâng tầm trải nghiệm')",
                "Không dùng cấu trúc 'Không chỉ X, mà còn Y' lặp đi lặp lại",
                "Không dùng văn dịch danh từ hóa nặng nề hay bị động kiểu tiếng Anh",
            ],
            "sample_anchors": anchors,
        }

    return {
        "id": profile_id,
        "name": display_name or profile_id,
        "category": "custom",
        "description": f"Voice Profile cá nhân trích xuất từ {len(cleaned_texts)} bài viết mẫu ({m.word_count} từ).",
        "metrics": metrics_payload,
        "dna": dna,
    }


def save_voice_profile(profile: dict[str, Any], target_dir: Path | None = None) -> tuple[Path, Path]:
    """Lưu Voice Profile ra cả file .json và file .md tóm tắt dễ đọc."""
    pid = validate_profile_id(str(profile.get("id", "")))
    _, custom_dir = get_voice_dirs()
    out_dir = target_dir or custom_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"{pid}.json"
    md_path = out_dir / f"{pid}.md"

    json_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(format_voice_markdown(profile), encoding="utf-8")
    return json_path, md_path


def format_voice_markdown(profile: dict[str, Any]) -> str:
    m = profile.get("metrics", {})
    dna = profile.get("dna", {})
    lines = [
        f"# Voice Profile: {profile.get('name', profile.get('id'))}",
        "",
        f"- **ID**: `{profile.get('id')}`",
        f"- **Loại**: {profile.get('category', 'custom')}",
        f"- **Mô tả**: {profile.get('description', '')}",
        "",
        "## 1. Dấu vân tay định lượng (Stylometrics)",
        f"- **Độ dài câu trung bình**: {m.get('avg_sentence_words')} từ (độ biến thiên std: {m.get('sentence_length_std')})",
        f"- **Tỷ lệ câu ngắn (<=10 từ)**: {int(float(m.get('short_sentence_ratio', 0)) * 100)}%",
        f"- **Số câu trung bình / đoạn**: {m.get('avg_paragraph_sentences')}",
        f"- **Xưng hô**: {m.get('pronoun_pair')}",
        f"- **Tiểu từ tình thái**: {m.get('particle_density')}",
        f"- **Xen tiếng Anh (code-switching)**: {m.get('code_switching')}",
        f"- **Dùng emoji**: {'Có' if m.get('uses_emoji') else 'Không'}",
    ]
    habits = m.get("punctuation_habits") or []
    if habits:
        lines.append(f"- **Thói quen dấu câu**: {'; '.join(habits)}")

    lines.extend(
        [
            "",
            "## 2. Voice DNA định tính",
            f"- **Persona**: {dna.get('persona', '')}",
            f"- **Khí chất**: {', '.join(dna.get('tone_keywords') or [])}",
            f"- **Kiểu mở bài**: {dna.get('opening_style', '')}",
            f"- **Kiểu kết bài**: {dna.get('closing_style', '')}",
        ]
    )
    sigs = dna.get("signature_phrases") or []
    if sigs:
        lines.append(f"- **Cụm từ cửa miệng**: {', '.join(sigs)}")

    antis = dna.get("anti_patterns") or []
    if antis:
        lines.append("")
        lines.append("### Điều tuyệt đối tránh (Anti-patterns)")
        for a in antis:
            lines.append(f"- {a}")

    anchors = dna.get("sample_anchors") or []
    if anchors:
        lines.append("")
        lines.append("## 3. Đoạn mẫu neo thần thái (Sample Anchors)")
        for idx, anchor in enumerate(anchors, start=1):
            lines.append(f"\n> **Mẫu {idx}:** {anchor}")

    return "\n".join(lines) + "\n"


def compile_voice_prompt(profile: dict[str, Any]) -> str:
    """Biên dịch Voice Profile thành chỉ dẫn prompt ngắn gọn, sắc nét cho LLM."""
    m = profile.get("metrics", {})
    dna = profile.get("dna", {})

    parts = [
        f"VOICE PROFILE MỤC TIÊU: {profile.get('name', profile.get('id'))}",
        f"- Persona: {dna.get('persona', '')}",
        f"- Khí chất: {', '.join(dna.get('tone_keywords') or [])}",
        f"- Xưng hô nhất quán: {m.get('pronoun_pair', 'giữ theo bài gốc')}",
        f"- Nhịp câu mục tiêu: trung bình ~{m.get('avg_sentence_words', 15)} từ/câu, "
        f"xen kẽ câu ngắn (~{int(float(m.get('short_sentence_ratio', 0.25)) * 100)}% câu <= 10 từ) "
        f"và đoạn ngắn ~{m.get('avg_paragraph_sentences', 2.5)} câu/đoạn.",
        f"- Mức độ tiểu từ tình thái: {m.get('particle_density', 'low')}.",
        f"- Mức độ xen từ tiếng Anh chuyên ngành: {m.get('code_switching', 'light')}.",
        f"- Emoji: {'có thể dùng rất tiết chế' if m.get('uses_emoji') else 'KHÔNG dùng emoji'}.",
        f"- Kiểu mở bài: {dna.get('opening_style', '')}",
        f"- Kiểu kết bài: {dna.get('closing_style', '')}",
    ]

    sigs = dna.get("signature_phrases") or []
    if sigs:
        parts.append(
            "- Từ/lối chuyển ý đặc trưng (chỉ dùng 1-2 cụm khi thật tự nhiên, TUYỆT ĐỐI không nhồi nhét): "
            + "; ".join(sigs)
        )

    antis = dna.get("anti_patterns") or []
    if antis:
        parts.append("- TUYỆT ĐỐI TRÁNH:\n  * " + "\n  * ".join(antis))

    anchors = dna.get("sample_anchors") or []
    if anchors:
        parts.append(
            "- ĐOẠN MẪU THẦN THÁI (chỉ học nhịp điệu và khẩu khí; KHÔNG chép câu chữ, "
            "KHÔNG mượn câu chuyện trong đoạn mẫu sang bài mới):"
        )
        for idx, anchor in enumerate(anchors, start=1):
            parts.append(f'  [{idx}] "{anchor}"')

    return "\n".join(parts)
