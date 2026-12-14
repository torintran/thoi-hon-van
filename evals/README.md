# Bộ đánh giá linter (evals)

Bộ này để đo xem `thv lint` phân biệt văn người viết và văn AI tốt đến đâu. Trọng số các luật trong `patterns.py` và `linter.py` đang được đặt tay, nên mỗi lần thêm hay sửa luật, hãy chạy lại bộ này để chắc rằng mình không làm tăng số lần chấm oan **và** không làm giảm khả năng bắt văn AI.

```bash
python scripts/eval_linter.py            # ngưỡng mặc định: điểm > 35 thì coi là "AI"
python scripts/eval_linter.py --threshold 25
python scripts/eval_linter.py --max-false-neg 1   # tạm nới ngưỡng khi đang thử luật mới
```

Script trả mã lỗi 1 nếu vượt ngưỡng cho phép (mặc định 0 chấm oan và 0 bỏ lọt), nên CI sẽ chặn mọi thay đổi làm linter tệ đi. Unit test `tests/test_linter_calibration.py` cũng khóa lại kết quả trên toàn bộ corpus này.

## Cấu trúc
- `human/`: văn **người thật** viết (blog, Facebook, newsletter, hướng dẫn kỹ thuật…), mỗi file một đoạn hoặc một bài.
- `ai/`: văn **AI** viết cùng chủ đề, gồm cả loại "sạch từ sáo nhưng rỗng", không chỉ loại đầy từ nhựa.

Corpus hiện tại gồm 7 mẫu người viết và 7 mẫu AI, trải 4 thể loại (tâm sự, review, kỹ thuật, kinh doanh/email). Đây vẫn là **hạt giống**, chưa đủ để kết luận thống kê. Muốn số đo có ý nghĩa:
1. Gom ít nhất 50 đoạn người viết thật (có xin phép tác giả nếu không phải bài của bạn) và 50 đoạn AI viết cùng chủ đề, từ nhiều model khác nhau.
2. Trộn đủ thể loại: tâm sự, review, kỹ thuật, kinh doanh. Văn hướng dẫn kỹ thuật tự nhiên có nhiều câu *cần/nên*, nên đây là nhóm dễ bị chấm oan nhất.
3. Đừng chỉnh luật cho khớp đúng các mẫu đã có (học vẹt). Hãy giữ riêng khoảng 20% mẫu để kiểm tra cuối.
