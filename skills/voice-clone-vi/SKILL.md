---
name: voice-clone-vi
description: "Trích xuất Voice DNA (dấu vân tay giọng văn) từ 2-10 bài viết mẫu của chính tác giả tiếng Việt và lưu thành Voice Profile để tái sử dụng. Hoạt động độc lập 100% không cần Python. Dùng khi người dùng muốn nhân bản giọng văn cá nhân (voice clone), học phong cách viết blog của chính mình, hoặc tạo file Voice Profile."
version: 1.3.0
---

# Voice Clone Tiếng Việt — Trích xuất Voice DNA (Zero-Setup)

Nhiệm vụ của bạn là phân tích các bài viết mẫu **do chính người dùng viết** để chưng cất ra **Voice Profile** chuẩn xác, dùng ngay trong hội thoại hoặc lưu thành file để tái sử dụng lâu dài.

> Hoạt động **100% độc lập không cần Python**. Nếu có CLI `thv`, có thể dùng thêm `thv voice extract --name <id> <thư-mục>` (thêm `--use-llm` để phân tích sâu DNA định tính), `thv voice list --json`, và `thv voice show <id>`.

## Đầu vào & Nguyên tắc Đạo đức (Craft Ethics)

- **Đầu vào chuẩn**: **2 đến 10 bài viết thật** (blog, Facebook, newsletter, ghi chú...) do chính người dùng viết (tổng ~600–5.000 từ). Nếu chỉ có **1 đoạn mẫu ngắn**, vẫn phân tích phiên bản gọn để dùng ngay.
- **Không giả mạo tác giả khác**: Chỉ trích xuất Voice Profile cá nhân từ văn bản của chính người dùng. Nếu người dùng muốn học kỹ thuật viết của một thể loại (đối thoại kịch bản, tản văn quan sát...), hãy xây dựng **craft reference profile** (`"category": "example"`, tham khảo `voices/examples/doi-thoai-kich-ban.json` và `voices/examples/tan-van-quan-sat.json`) tập trung vào *cơ chế nhịp điệu/chuyển ý*, kèm disclaimer rõ ràng rằng đây là mẫu tham chiếu kỹ thuật, **không** tuyên bố sao chép 100% giọng của bất kỳ tác giả nào và **không** chép đoạn dài có bản quyền.

## Quy trình trích xuất Voice DNA

### Bước 1: Đo dấu vân tay định lượng (Stylometrics)
Tự quan sát và ước lượng từ bài mẫu:
1. **Nhịp câu**: Độ dài câu trung bình, độ biến thiên (`std` và `CV = std / avg`), tỷ lệ câu ngắn (`<= 10` từ).
2. **Đoạn văn**: Trung bình mỗi đoạn mấy câu, thói quen xuống dòng tạo khoảng thở.
3. **Xưng hô**: Cặp đại từ nhất quán (*mình/bạn, tôi/bạn, tui/mấy bạn, anh/em...*).
4. **Dấu câu**: Thói quen dùng `...`, ngoặc đơn `(nói chen)`, `?`, `!`, hay tránh gạch ngang dài `—`.
5. **Tiểu từ tình thái & tiếng Anh**: Mức độ dùng *thật ra, cơ mà, nhé, nha, đấy, chứ...* và mức độ xen thuật ngữ tiếng Anh.

### Bước 2: Rút trích Voice DNA định tính
1. **Persona & Khí chất**: Khi đọc bài, cảm giác đang nghe ai kể chuyện? (3–5 tính từ).
2. **Kiểu mở bài & kết bài**: Vào thẳng chuyện, kể khoảnh khắc nhỏ, hay đặt câu hỏi ngược? Dừng gọn hay để câu hỏi mở?
3. **Từ cửa miệng & lối nối ý**: 5–8 cụm từ thực sự xuất hiện tự nhiên trong bài mẫu.
4. **Anti-patterns**: Những kiểu viết ngược hoàn toàn với tác giả (luôn bao gồm: không bịa trải nghiệm/số liệu, không dùng AI-slop).
5. **Đoạn neo (`sample_anchors`)**: Trích nguyên văn 2–3 đoạn (3–5 câu/đoạn) giàu thần thái nhất, không sửa chữ nào.

### Bước 3: Xuất hoặc Lưu Voice Profile
- **Trong chat thuần**: Xuất bản Voice Profile Markdown gọn đẹp để người dùng copy dùng lại.
- **Trong dự án có quyền ghi file**: Lưu vào `voices/custom/<ten-profile>.json` (hoặc `~/.thoi-hon-van/voices/<ten-profile>.json` khi dùng gói PyPI) theo đúng schema chuẩn bên dưới:

```json
{
  "id": "giong-cua-toi",
  "name": "Tên hiển thị của giọng văn",
  "category": "custom",
  "description": "Mô tả ngắn 1-2 câu về khí chất giọng văn.",
  "metrics": {
    "avg_sentence_words": 15.0,
    "sentence_length_std": 7.0,
    "short_sentence_ratio": 0.3,
    "avg_paragraph_sentences": 2.5,
    "pronoun_pair": "mình / bạn",
    "particle_density": "medium",
    "code_switching": "light",
    "uses_emoji": false,
    "punctuation_habits": ["câu ngắn dứt khoát", "ngoặc đơn nói chen"]
  },
  "dna": {
    "persona": "Mô tả vai người kể chuyện và thái độ với người đọc.",
    "tone_keywords": ["gần gũi", "thẳng thắn", "tự nhiên"],
    "opening_style": "Cách mở bài quen thuộc.",
    "closing_style": "Cách kết bài quen thuộc.",
    "signature_phrases": ["Thật ra thì", "Nói thật là"],
    "anti_patterns": [
      "Không dùng từ ngữ AI-slop",
      "Không bịa trải nghiệm, con số hay tên riêng không có trong bài gốc"
    ],
    "sample_anchors": [
      "Trích nguyên văn đoạn mẫu 1 giàu thần thái nhất.",
      "Trích nguyên văn đoạn mẫu 2 giàu thần thái nhất."
    ]
  }
}
```
*(Giá trị hợp lệ: `category` ∈ `custom | preset | example`; `particle_density` ∈ `none | low | medium | high`; `code_switching` ∈ `none | light | moderate | heavy`.)*

### Bước 4: Hiệu chỉnh nhanh (Calibration)
Viết thử 1 đoạn 3–4 câu bằng Voice Profile vừa trích xuất (dùng một tình huống trung tính do người dùng đưa ra, không bịa sự kiện cá nhân) để người dùng xác nhận *"đúng giọng mình chưa"* và tinh chỉnh nếu cần.

## Khi dùng Voice Profile để viết
- Học **nhịp, cách vào đề, thái độ** từ `sample_anchors`; **không chép lại câu chữ hay nội dung** của đoạn neo vào bài mới.
- **Bắt chước giọng ≠ mượn ký ức**: Không đem chuyện trong bài mẫu sang bài mới, không bịa trải nghiệm hay con số "cho giống tác giả". Thiếu chất liệu thì viết gọn lại (chỉ đánh dấu `[Thêm: …]` khi người dùng yêu cầu).
- `signature_phrases` chỉ dùng 0–2 lần mỗi bài, đúng chỗ tự nhiên.
