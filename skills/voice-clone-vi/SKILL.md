---
name: voice-clone-vi
description: Trích xuất "Voice DNA" (dấu vân tay giọng văn) từ 2-10 bài viết mẫu của chính tác giả tiếng Việt và lưu thành Voice Profile để tái sử dụng. Hoạt động độc lập 100% không cần Python. Dùng khi người dùng muốn nhân bản giọng văn cá nhân (voice clone), học phong cách viết blog của bản thân, hoặc "viết giống mình".
version: 1.2.0
---

# Voice Clone Tiếng Việt — Trích xuất Voice DNA (Zero-Setup)

Nhiệm vụ của bạn là phân tích các bài viết mẫu do chính người dùng viết để chưng cất ra **Voice Profile** chuẩn xác, có thể dùng ngay trong hội thoại hoặc lưu thành file để tái sử dụng lâu dài.

> Skill này **hoạt động độc lập 100% không cần Python**. Nếu workspace có sẵn CLI `thv`, bạn có thể chạy thêm để đo định lượng nhanh, nhưng hoàn toàn không bắt buộc.

## Đầu vào
- **2 đến 10 bài viết thật** (blog, Facebook, newsletter, ghi chú...) do chính tác giả viết (tổng ~600–5.000 từ).
- Nếu người dùng chỉ có **1 đoạn mẫu ngắn**: vẫn phân tích được phiên bản gọn và áp dụng ngay.

## Quy trình trích xuất Voice DNA

### Bước 1: Đo dấu vân tay định lượng (Stylometrics)
Tự quan sát và ước lượng từ bài mẫu:
1. **Nhịp câu**: Độ dài câu trung bình, tần suất dùng câu ngắn (<= 10 từ), độ biến thiên ngắn-dài.
2. **Đoạn văn**: Trung bình mỗi đoạn mấy câu, thói quen xuống dòng tạo khoảng thở.
3. **Xưng hô**: Cặp đại từ nhất quán (*mình/bạn, tôi/bạn, tui/mấy bạn, anh/em...*).
4. **Dấu câu**: Thói quen dùng `...`, ngoặc đơn `(nói chen)`, `?`, `!`, hay tránh gạch ngang dài `—`.
5. **Tiểu từ tình thái & tiếng Anh**: Mức độ dùng *thật ra, cơ mà, nhé, nha, đấy, chứ...* và mức độ giữ nguyên thuật ngữ tiếng Anh.

### Bước 2: Rút trích Voice DNA định tính
1. **Persona & Khí chất**: Khi đọc bài, cảm giác đang nghe ai kể chuyện? (3–5 tính từ).
2. **Kiểu mở bài**: Vào thẳng chuyện, kể khoảnh khắc nhỏ, hay đặt câu hỏi ngược?
3. **Kiểu kết bài**: Dừng gọn khi hết ý, để câu hỏi mở, hay chốt nhẹ?
4. **Từ cửa miệng & lối nối ý**: 5–8 cụm từ thực sự xuất hiện tự nhiên trong bài mẫu.
5. **Anti-patterns**: Những kiểu viết ngược hoàn toàn với tác giả (tuyệt đối tránh).
6. **Đoạn neo (`sample_anchors`)**: Trích nguyên văn 2–3 đoạn (3–5 câu/đoạn) giàu thần thái nhất, không sửa chữ nào.

### Bước 3: Xuất hoặc Lưu Voice Profile
- **Nếu đang ở trong chat thuần (không cần lưu file)**: Xuất trực tiếp bản Voice Profile Markdown gọn đẹp để người dùng copy dùng lại bất cứ lúc nào.
- **Nếu đang ở trong dự án có quyền ghi file**: Lưu vào `voices/custom/<ten-profile>.json` (hoặc file `.md` theo nơi người dùng muốn) theo đúng schema chuẩn bên dưới để tương thích 100% với CLI `thv` và các preset sẵn có:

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
    "anti_patterns": ["Không dùng từ ngữ AI-slop", "Không dùng giọng dạy đời"],
    "sample_anchors": [
      "Trích nguyên văn đoạn mẫu 1 giàu thần thái nhất.",
      "Trích nguyên văn đoạn mẫu 2 giàu thần thái nhất."
    ]
  }
}
```
*(Giá trị hợp lệ: `particle_density` ∈ `none | low | medium | high`; `code_switching` ∈ `none | light | moderate | heavy`.)*

### Bước 4: Hiệu chỉnh nhanh (Calibration)
Viết thử 1 đoạn 3–4 câu bằng Voice Profile vừa trích xuất để người dùng xác nhận *"đúng giọng mình chưa"* và tinh chỉnh nếu cần.

## Khi dùng Voice Profile để viết
- Học **nhịp, cách vào đề, thái độ** từ `sample_anchors`; **không chép lại câu chữ hay nội dung** của đoạn neo vào bài mới.
- Bắt chước giọng không có nghĩa là mượn ký ức: không đem chuyện trong bài mẫu sang bài mới, không bịa thêm trải nghiệm "cho giống tác giả". Thiếu chất liệu thì viết gọn lại (tác giả muốn thì đánh dấu `[Thêm: …]` để tự điền).
- `signature_phrases` chỉ dùng 0–2 lần mỗi bài, đúng chỗ tự nhiên.
