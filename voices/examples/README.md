# Hồ sơ giọng mẫu tham khảo kỹ thuật viết (`voices/examples/`)

Thư mục này chứa các **hồ sơ tham khảo kỹ thuật viết (craft reference examples)** nhằm minh họa cách mô hình hóa nhịp câu, tiết tấu thoại, khoảng lặng và kỷ luật biên tập trong hệ thống Voice Profile của **Thổi Hồn Văn**.

> **Lưu ý quan trọng (Disclaimer & Bản quyền):**
> - Các file trong `voices/examples/` là **ví dụ tham khảo kỹ thuật viết** (`"category": "example"`), **không** tuyên bố sao chép hay tái tạo 100% giọng văn của bất kỳ nhà văn hay biên kịch cụ thể nào.
> - Toàn bộ đoạn `sample_anchors` là **văn bản nguyên tác viết mới cho dự án**, an toàn bản quyền — không trích chép đoạn dài từ tác phẩm có bản quyền.
> - Mọi hồ sơ đều bắt buộc tuân thủ kỷ luật **chống bịa dữ kiện**: không bịa trải nghiệm cá nhân, bối cảnh, lời thoại, số liệu hay kịch tính hóa sự thật không có trong bản gốc.
> - Để giữ gọn 5 preset mặc định (`voices/presets/`) và tách biệt với profile cá nhân của bạn (`voices/custom/`), các hồ sơ này được đặt riêng tại `voices/examples/`.

## Danh sách hồ sơ tham khảo

| File | ID | Trọng tâm kỹ thuật (Craft Mechanics) | Phù hợp khi biên tập |
|---|---|---|---|
| [doi-thoai-kich-ban.json](doi-thoai-kich-ban.json) ([xem .md](doi-thoai-kich-ban.md)) | `doi-thoai-kich-ban` | Câu ngắn (TB ~9.5 từ), 55% câu `<=10` từ, câu đơn đẳng lập (parataxis), hàm ngôn (subtext), nối lượt bằng lặp từ khóa | Kịch bản video/podcast, đoạn đối thoại, UX copy ngắn, lời thoại sắc gọn |
| [tan-van-quan-sat.json](tan-van-quan-sat.json) ([xem .md](tan-van-quan-sat.md)) | `tan-van-quan-sat` | Nhịp dài–ngắn (TB ~17.5 từ, std 8.5), tối đa 1 mệnh đề phụ gọn, cắt trạng từ/tính từ sáo, chuyển đoạn bằng dư âm ý | Tản văn, bài quan sát đời sống, ghi chép chậm rãi giàu khoảng lặng |

## Cách dùng trực tiếp với CLI `thv` hoặc AI Agent

`load_voice()` hỗ trợ truyền trực tiếp đường dẫn file `.json`, nên bạn có thể dùng ngay mà không cần di chuyển file:

```bash
# Xem hồ sơ dạng Markdown dễ đọc
thv voice show voices/examples/doi-thoai-kich-ban.json
thv voice show voices/examples/tan-van-quan-sat.json

# Thổi hồn bài nháp theo hồ sơ tham khảo
thv rewrite bai-nhap.md --voice voices/examples/doi-thoai-kich-ban.json --provider gemini --show-report
thv rewrite bai-nhap.md --voice voices/examples/tan-van-quan-sat.json --provider gemini --show-report
```

Nếu dùng với **AI Agent** (Antigravity, Claude Code, Cursor, Codex), bạn có thể đính kèm file `.json` hoặc `.md` tương ứng cùng bài nháp và yêu cầu áp dụng đúng nhịp điệu và mục `anti_patterns` trong hồ sơ.
