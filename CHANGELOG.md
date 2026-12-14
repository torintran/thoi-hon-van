# Changelog

## Chưa phát hành

### Linter
- Sửa lỗi nhận diện **"chất liệu"**: đại từ ngôi thứ nhất ("mình/tôi") không còn tự động được coi là chi tiết cụ thể. Nhờ vậy bài rỗng kiểu *"Mình tin rằng… Mình thấy rằng…"* không còn được chấm là "rất tự nhiên". Bổ sung tín hiệu cụ thể: số đếm viết bằng chữ ("nửa tiếng", "ba dòng"), số thứ tự ("cách thứ ba"), mốc thời gian ("có hôm", "đợt đó").
- **Thang điểm không bão hòa**: mỗi luật chỉ cộng tối đa 2 lần; trên 50 điểm thô thì điểm được nén dần. Báo cáo in thêm điểm thô và phân bổ điểm theo nhóm.
- Thêm tín hiệu **văn dịch theo mật độ**: danh từ hóa (*sự phát triển… trong việc áp dụng…*), bị động kiểu Tây (*được thiết kế, được thực hiện, được triển khai*), lạm dụng danh sách in đậm. Bổ sung 2 luật `trans-nominalization-chain` và `trans-purpose-formal`, nhờ đó câu *"Sự phát triển của thị trường trong việc áp dụng công nghệ nhằm mục đích tối ưu chi phí…"* không còn bị 0 điểm.
- `scripts/eval_linter.py`: sửa lỗi vỡ encoding trên Windows, in điểm từng mẫu, và **chặn cả chấm oan lẫn bỏ lọt** (trước đây chỉ chặn chấm oan). Corpus mở rộng lên 7 mẫu người viết + 7 mẫu AI, trải 4 thể loại; thêm test hồi quy cho toàn bộ corpus.

### Bảo toàn dữ kiện (`thv check-facts`)
- **Chuẩn hóa số trước khi so sánh**: `1.000.000` = `1000000`, `3,5` = `3.5`, `1,5 triệu đồng` = `1.500.000 đồng`, `50tr` = `50.000.000`. Trước đây khác cách viết bị báo sai là mất dữ kiện.
- **Sửa O(n²)** trong `_extract_names`: văn bản 32 KB từ ~1,15 giây xuống ~0,04 giây.
- Thêm **cảnh báo mềm** không chặn: số chỗ phủ định giảm, mức khẳng định bị đẩy lên (*"có thể"* → *"chắc chắn"*), mất gạch đầu dòng hoặc tiêu đề mục — các kiểu "thổi quá tay" mà so số liệu không bắt được.

### Viết lại (`thv rewrite`)
- Làm sạch đầu ra LLM: gỡ ` ```markdown ` và câu rào đón ("Dưới đây là…") nếu model tự thêm; báo lỗi rõ ràng khi model trả về rỗng.
- Sửa lỗi lượt tự phản biện có thể **tăng** temperature thay vì giảm khi người dùng đặt `--temperature` thấp.

### Skills
- `thoi-hon-van` 1.3.0: thêm mục **Guardrail: đừng thổi quá tay** (giữ cấu trúc, giữ mức độ khẳng định, không đổi nghĩa, không suồng sã hóa, kiểm tra idempotency).
- `kiem-dinh-van` 1.3.0: rubric đồng bộ với linter (mật độ danh từ hóa/bị động, cap 2 lần/luật, nén thang điểm, cách đọc `raw_points`/`category_points`) và bổ sung mục cảnh báo mềm khi đối chiếu dữ kiện.
- Thêm test `tests/test_skill_sync.py` khóa đồng bộ `skills/` ↔ `bundled_skills/skills/`.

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
