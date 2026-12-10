# Hướng dẫn áp dụng Voice DNA (Voice Clone) & Bảo toàn dữ kiện

## 1. Cấu trúc một Voice Profile

Mỗi file Voice Profile (lưu ở `voices/presets/<id>.json` hoặc `voices/custom/<id>.json`) gồm hai tầng thông tin:

1. **Tầng Định lượng (`metrics`)**:
   - `avg_sentence_words`: Độ dài câu trung bình (ví dụ: 14–18 từ).
   - `sentence_length_std`: Độ biến thiên độ dài câu (càng cao nhịp điệu càng sinh động).
   - `short_sentence_ratio`: Tỷ lệ câu ngắn `<= 10` từ (ví dụ: `0.25` – `0.40`).
   - `avg_paragraph_sentences`: Số câu trung bình mỗi đoạn.
   - `pronoun_pair`: Cặp đại từ nhân xưng (ví dụ: `mình / bạn`, `tôi / bạn`, `tui / mấy bạn`).
   - `particle_density`: Mức độ dùng tiểu từ tình thái (`none`, `low`, `medium`, `high`).
   - `code_switching`: Mức độ xen tiếng Anh chuyên ngành (`none`, `light`, `moderate`, `heavy`).
   - `uses_emoji`: Tác giả có dùng emoji hay không (`true` / `false`).
   - `punctuation_habits`: Danh sách thói quen dấu câu đặc trưng (dấu `...`, ngoặc đơn, câu hỏi tu từ, tránh `—`...).

2. **Tầng Định tính (`dna`)**:
   - `persona`: Tác giả là ai, đang nói chuyện với ai, trong bối cảnh nào.
   - `tone_keywords`: 3–5 tính từ mô tả khí chất (ví dụ: *thẳng thắn, ấm áp, hơi tếu, thực chiến*).
   - `opening_style`: Cách tác giả thường mở đầu bài viết.
   - `closing_style`: Cách tác giả thường kết bài.
   - `signature_phrases`: Từ cửa miệng, lối chuyển ý đặc trưng (dùng tự nhiên, **tuyệt đối không nhồi nhét tất cả vào một bài**).
   - `anti_patterns`: Những kiểu câu/từ tác giả ghét và **không bao giờ dùng**.
   - `sample_anchors`: 2–3 đoạn trích thật của tác giả để đối chiếu nhịp điệu và khẩu khí.

## 2. Cách "nhập vai" tự nhiên (không bị lố)

- **Bắt nhịp trước, bắt từ sau**: Đừng cố nhét 5 từ cửa miệng vào 1 đoạn ngắn — điều đó khiến văn bị giả trân. Hãy bắt đúng **độ dài câu, cách ngắt đoạn, cách vào đề và thái độ** trước.
- **Nhất quán đại từ**: Nếu profile dùng `mình / bạn`, toàn bài phải giữ `mình / bạn`, không nhảy sang `chúng ta` hay `bạn đọc` một cách vô cớ.
- **Giữ nguyên khoảng lặng**: Nếu tác giả hay viết đoạn ngắn 1–2 câu để tạo nhịp thở trên blog, hãy giữ đúng kiểu xuống dòng đó.
- **Học giọng, không mượn ký ức**: `sample_anchors` để bắt nhịp và khẩu khí. Không chép câu chữ hay câu chuyện trong đó sang bài mới, không bịa trải nghiệm "cho giống tác giả".

## 3. Quy tắc bảo toàn dữ kiện (Fact-Preservation Guard)

Khi thổi hồn văn, các thành phần sau là **bất khả xâm phạm**:
- Số liệu, phần trăm, đơn vị tiền tệ, kích thước (ví dụ: `15%`, `2.5 triệu`, `300ms`).
- Ngày tháng, năm, mốc thời gian.
- Tên người, tên tổ chức, tên sản phẩm, địa danh.
- Đường dẫn URL, tên lệnh CLI, tên hàm/biến trong backticks (`` `...` ``) và code block.
- Trích dẫn trực tiếp trong ngoặc kép của nhân vật khác.
- Quan hệ nhân quả và mức độ khẳng định gốc (không biến *"có thể giúp giảm"* thành *"chắc chắn loại bỏ hoàn toàn"*).

Và chiều ngược lại cũng bất khả xâm phạm: **không thêm** giai thoại, con số, tần suất, tên riêng hay trích dẫn mà bản gốc và người dùng không cung cấp. Thiếu chất liệu thì viết gọn lại, không lấp bằng chi tiết tự chế.
