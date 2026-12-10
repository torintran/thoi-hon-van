# Changelog

## 0.2.0

### Chống bịa chất liệu
- Skill `thoi-hon-van` thêm bước **Kiểm kê chất liệu**: không tự chế giai thoại, con số, tần suất, tên riêng; thiếu chất liệu thì viết gọn lại cho thật. Mặc định bài trả về luôn đăng được ngay; chỉ khi người dùng yêu cầu "đánh dấu chỗ thiếu" (hoặc `thv rewrite --placeholders`) mới chèn `[Thêm: …]` để tự điền. Văn giải thích/tài liệu không bao giờ bị đánh dấu.
- Áp dụng cùng nguyên tắc cho `PROMPT.md`, `voice-clone-vi`, `khu-van-dich`, `kiem-dinh-van`, `voice-dna-guide.md` và cả 5 preset giọng.
- Sửa ví dụ Trước/Sau trong README: bản cũ tự chế giai thoại không có trong bản gốc.

### Linter
- Phát hiện **văn rỗng**: tỷ lệ câu có chi tiết cụ thể, tỷ lệ câu khuyên chung (cần/nên/hãy/phải), chuỗi câu mở bằng từ nối khuôn mẫu, mở câu lặp lại.
- Luật mới: `ai-generic-abstract` (góp phần nâng cao, mang tính chất, yếu tố quan trọng…), `ai-one-of-the-most`.
- `cadence-textbook-conclusion` bắt cả "Nhìn chung, / Tóm lại," nằm giữa đoạn.
- Giảm chấm oan: "không chỉ… mà còn" ngắn trong văn nói, "Tuyệt vời!" giữa bài, "bạn bè", "anh em"; bỏ "mà, đâu, luôn, ấy" khỏi danh sách tiểu từ tình thái.
- Thêm `scripts/eval_linter.py` và thư mục `evals/` để đo độ chính xác (chạy trong CI).

### Kiểm tra dữ kiện (`check-facts`)
- Số liệu **mới xuất hiện** trong bản sửa bị tính là trượt (nghi bịa).
- Kiểm tra tên riêng: báo thiếu tên gốc, cảnh báo tên mới xuất hiện.
- Bỏ qua chỗ trống `[Thêm: …]`.

### Viết lại (`thv rewrite`)
- Lượt 2 luôn chạy khi bật hai lượt, đóng vai biên tập viên khó tính: viết lại 3 câu giả nhất, cắt câu thừa, xóa chi tiết bịa so với bản gốc.
- Model Claude mặc định đổi thành `claude-sonnet-5-5` (model cũ đã ngừng hỗ trợ); thêm biến môi trường `THV_MODEL`.
