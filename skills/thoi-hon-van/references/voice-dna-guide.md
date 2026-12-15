# Hướng dẫn áp dụng Voice DNA (Voice Clone) & Bảo toàn dữ kiện

## 1. Cấu trúc một Voice Profile

Voice Profile có thể nằm ở:
- `voices/presets/<id>.json` — 5 preset thuần Việt tích hợp sẵn.
- `voices/custom/<id>.json` (trong repo) hoặc `~/.thoi-hon-van/voices/<id>.json` (khi cài qua PyPI) — Voice Profile cá nhân.
- `voices/examples/<id>.json` — **Craft reference profiles** (ví dụ tham chiếu kỹ thuật nhịp điệu & biên tập như `doi-thoai-kich-ban`, `tan-van-quan-sat`; xem lưu ý ở mục 3).

Mỗi file JSON gồm hai tầng thông tin:

1. **Tầng Định lượng (`metrics`)**:
   - `avg_sentence_words`: Độ dài câu trung bình (vd: 14–18 từ; đối thoại ngắn 8–10 từ).
   - `sentence_length_std`: Độ biến thiên độ dài câu (càng cao nhịp điệu càng sinh động; kết hợp hệ số `CV = std / avg`).
   - `short_sentence_ratio`: Tỷ lệ câu ngắn `<= 10` từ (vd: `0.25`–`0.40`, đối thoại `>= 0.55`).
   - `avg_paragraph_sentences`: Số câu trung bình mỗi đoạn.
   - `pronoun_pair`: Cặp đại từ nhân xưng (`mình / bạn`, `tôi / bạn`, `tui / mấy bạn`, hoặc giữ bản gốc).
   - `particle_density`: Mức độ dùng tiểu từ tình thái (`none | low | medium | high`).
   - `code_switching`: Mức độ xen tiếng Anh chuyên ngành (`none | light | moderate | heavy`).
   - `uses_emoji`: `true` / `false`.
   - `punctuation_habits`: Thói quen dấu câu đặc trưng (ngoặc đơn nói chen, dấu chấm dứt khoát, tránh `—`...).

2. **Tầng Định tính (`dna`)**:
   - `persona`: Vai người kể và thái độ với người đọc.
   - `tone_keywords`: 3–5 tính từ mô tả khí chất.
   - `opening_style` & `closing_style`: Cách mở và kết bài quen thuộc.
   - `signature_phrases`: Từ cửa miệng, lối chuyển ý đặc trưng (**chỉ dùng 0–2 lần/bài, không nhồi nhét**).
   - `anti_patterns`: Những kiểu câu/từ tuyệt đối tránh.
   - `sample_anchors`: 2–3 đoạn trích mẫu để đối chiếu nhịp điệu và khẩu khí.

## 2. Cách "nhập vai" tự nhiên (không bị lố)

- **Bắt nhịp trước, bắt từ sau**: Bắt đúng độ dài câu, cách ngắt đoạn, cách vào đề và thái độ trước khi dùng từ cửa miệng.
- **Nhất quán đại từ**: Toàn bài giữ một cặp đại từ duy nhất, không nhảy giữa `mình`, `tôi` và `chúng ta`.
- **Giữ khoảng lặng**: Giữ đúng thói quen xuống dòng/đoạn ngắn của profile.
- **Học giọng, không mượn ký ức**: `sample_anchors` chỉ để bắt nhịp và khẩu khí — **không chép câu chữ hay câu chuyện** trong đoạn neo sang bài mới, không bịa trải nghiệm "cho giống tác giả".

## 3. Lưu ý về Craft Reference Profiles (`voices/examples/`)

Các profile trong `voices/examples/` (`"category": "example"`) là **profile tham chiếu kỹ thuật viết** (nhịp đối thoại kịch bản, tản văn quan sát chậm...), **không** tuyên bố sao chép 100% giọng của bất kỳ tác giả nào. Khi áp dụng:
- Chỉ học **cơ chế kỹ thuật** (nhịp câu dài-ngắn, ngắt đoạn, chuyển ý bằng lặp hình ảnh/từ khóa, cắt tính từ sáo).
- Không tự chế xung đột kịch tính, chi tiết cảm giác hay kỷ niệm không có trong văn bản gốc.

## 4. Quy tắc bảo toàn dữ kiện (Fact-Preservation Guard)

Các thành phần sau là **bất khả xâm phạm**:
- Số liệu, %, đơn vị tiền tệ, kích thước, thời lượng (vd: `15%`, `2.5 triệu`, `300ms`).
- Ngày tháng, năm, mốc thời gian.
- Tên người, tổ chức, sản phẩm, địa danh.
- URL, lệnh CLI, tên hàm/biến trong backticks (`` `...` ``) và code block.
- Trích dẫn trực tiếp trong ngoặc kép của nhân vật khác.
- Cực phủ định (*không, chưa, chẳng, đừng*) và mức độ khẳng định gốc (*có thể, khoảng* ≠ *chắc chắn, 100%*).

Chiều ngược lại cũng bất khả xâm phạm: **không thêm** giai thoại, con số, tần suất, tên riêng hay trích dẫn mà bản gốc và người dùng không cung cấp. Thiếu chất liệu thì viết gọn lại, không lấp bằng chi tiết tự chế.
