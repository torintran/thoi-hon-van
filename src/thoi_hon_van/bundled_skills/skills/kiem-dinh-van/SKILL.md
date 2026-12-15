---
name: kiem-dinh-van
description: "Kiểm định chất lượng văn bản tiếng Việt: chấm điểm AI-slop (0-100), soi lỗi văn dịch, văn rỗng thiếu chất liệu, nhịp câu, và kiểm tra bảo toàn dữ kiện / phát hiện chi tiết bịa hay đảo nghĩa giữa bản gốc và bản sửa. Dùng khi người dùng hỏi bài có giống AI viết không, nhờ soi lỗi, chấm điểm hoặc nghiệm thu bản biên tập (chỉ chấm & báo cáo, không viết lại). Không cần Python."
version: 1.4.0
---

# Kiểm Định Văn — Audit AI-Slop & Bảo Toàn Dữ Kiện (Zero-Setup)

Dùng kỹ năng này khi người dùng muốn **soi lỗi / chấm điểm** một bài viết, hoặc **nghiệm thu** bản đã biên tập so với bản gốc. **Không tự ý viết lại bài** trừ khi người dùng yêu cầu bước tiếp theo.

> Hoạt động **100% độc lập không cần cài đặt**. Nếu có CLI `thv`, có thể chạy `thv lint <file> --json` (hoặc `thv lint <file> --max-score 35` để chặn ngưỡng) và `thv check-facts <gốc> <mới>` để đối chiếu tự động.

## Danh mục soi nhanh & Thang điểm đồng bộ với `thv lint` (0–100)

- **Từ vựng "nhựa" AI (+4 đến +10 điểm/lỗi)**: *trong bối cảnh hiện nay, trong kỷ nguyên số, không thể phủ nhận, đóng vai trò then chốt, mở ra một chương mới, bức tranh toàn cảnh, nâng tầm trải nghiệm, tối ưu hóa toàn diện, hành trình đầy cảm hứng, minh chứng rõ nét, đặt nền móng cho, mang ý nghĩa chiến lược, tạo giá trị bền vững, cần phải nhấn mạnh rằng, điều quan trọng cần lưu ý là, đáng chú ý là*.
- **Cấu trúc máy móc (+4 đến +9 điểm/lỗi)**: *"Không chỉ X, mà còn Y"* (vế X dài), *"X không phải (chỉ) là A — mà là B"*, *"tưởng chừng như... nhưng thực chất..."*, *"dù... đi chăng nữa, thì..."*, bộ ba tính từ ép buộc, kết bài *Tóm lại / Nhìn chung / Hãy nhớ rằng / Tương lai hứa hẹn*.
- **Văn dịch (+4 đến +8 điểm/lỗi & theo mật độ)**:
  - Luật trực tiếp: *đào sâu vào*, *một cách + tính từ* (*liền mạch, đáng kể, rõ rệt, sâu sắc, tinh tế, linh hoạt, bền vững, tối đa, nhất quán...*), *thay đổi cuộc chơi*, *được <động từ> bởi*, *làm cho nó trở nên / khiến nó trở nên*, *từ đó giúp/tạo ra/mang lại*, *thông qua việc*, chuỗi danh từ hóa (*sự ... trong việc / thông qua việc / nhằm mục đích ...*), *nhằm mục đích / mang tính chất*.
  - **Mật độ danh từ hóa** (bài `>= 30` từ, trừ từ ghép đời thường *thực sự, thật sự, sự thật, sự cố, sự nghiệp, sự việc, sự kiện*): `>= 2` cụm & `>= 1.5/100` từ (+4); `>= 4` cụm & `>= 3.0/100` từ (+8).
  - **Mật độ bị động kiểu Tây** (*được/bị + động từ trang trọng*): `>= 2` cụm & `>= 1.5/100` từ (+5). Một câu bị động đơn lẻ không bị trừ.
- **Định dạng ChatGPT & tàn dư chatbot (+3 đến +15 điểm/lỗi)**: Gạch ngang dài (`—`) chen giữa câu (miễn trừ gạch đầu dòng lời thoại `— ` ở đầu dòng), emoji đầu dòng máy móc (`🚀✨💡`), mật độ danh sách in đậm dày (`list_line_ratio >= 0.4` & `bold_label_bullet_count >= 3`: +4), câu mở/kết kiểu trợ lý (*Chắc chắn rồi!, Dưới đây là..., Hy vọng hữu ích!*).
- **Nhịp điệu & nhất quán (+5 đến +8 điểm)**:
  - **Nhịp phẳng (CV-normalized)**: bài `>= 5` câu và độ dài trung bình `avg >= 12` từ mà `std < 3.5` hoặc hệ số biến thiên `CV = std / avg < 0.22` (+8); hoặc `avg > 18` từ và câu ngắn `< 10%` (+6). *(Văn đối thoại ngắn `avg < 12` từ được miễn trừ để không chấm oan.)*
  - **Nhảy đại từ tự xưng**: vừa `mình` vừa `tôi` mỗi từ `>= 2` lần (+5; không tính cụm phản thân như *tự mình, một mình, hết mình, bản thân mình*).
- **Văn rỗng thiếu chất liệu (+5 đến +12 điểm, bài `>= 5` câu)**: `< 25%` câu có chi tiết cụ thể (+12); `>= 50%` câu khuyên chung *cần/nên/hãy/phải* (+8); `>= 3` câu & `>= 25%` mở bằng từ nối khuôn mẫu (*Ngoài ra, Bên cạnh đó, Mặt khác, Hơn thế nữa, Không chỉ vậy, Điều này, Trước tiên, Thứ nhất, Thứ hai, Cuối cùng...*) (+8); lặp cùng cụm mở đầu `>= 3` lần & `>= 30%` (+5). ***"Mình tin rằng / Mình thấy rằng" không phải chất liệu cụ thể.***

> **Công thức chấm khớp `thv lint`**:
> 1. Mỗi luật regex chỉ cộng tối đa **2 lần** (lặp 10 lần không nhân điểm lên 10).
> 2. **Chuẩn hóa bài dài**: nếu `word_count > 600`, nhân điểm thô với `max(0.65, sqrt(600 / word_count))`.
> 3. **Nén thang điểm trên 50**: trên 50 điểm thô thì nén dần (`50 + round(50 * (raw - 50) / raw)`) để phân biệt bài "khá nặng" với "rất nặng".
> 4. Khi có CLI, đối chiếu với `thv lint --json` (`raw_points`, `category_points`); lệch quá 15 điểm thì rà lại. Điểm AI-slop là tín hiệu hỗ trợ, không phải máy phát hiện AI tuyệt đối.

## Báo cáo kiểm định gồm 4 phần

1. **Điểm AI-Slop (0–100, càng thấp càng tự nhiên)**:
   - `0–15`: Rất tự nhiên — đọc như người viết thật.
   - `16–35`: Khá tự nhiên — chỉ còn vài vết sượng nhẹ.
   - `36–60`: Khá rõ mùi AI / văn dịch — nên thổi hồn lại.
   - `61–100`: Sặc mùi AI-slop — cần viết lại cấu trúc.
2. **Danh sách vết AI-slop & văn dịch**: trích đúng cụm từ + lý do + gợi ý sửa thuần Việt.
3. **Nhịp điệu & nhất quán giọng văn**: nhận xét độ dài câu, `std`/`CV`, xưng hô, mật độ danh từ hóa/bị động, định dạng.
4. **Checklist Bảo Toàn Dữ Kiện & Chống Bịa (4 điểm — khi có cả bản gốc và bản sửa)**:
   - **Thiếu dữ kiện gốc**: kiểm tra đủ mọi số liệu (đã chuẩn hóa: `1.000.000` = `1000000`, `3,5` = `3.5`, `1,5 triệu` = `1.500.000`, `5s` = `5 giây`, `100$` = `$100`), ngày tháng (`2025-03-05` = `05/03/2025`), tên riêng, URL, code/lệnh.
   - **Chi tiết bịa / thêm mới (lỗi nghiêm trọng)**: liệt kê mọi giai thoại ngôi thứ nhất, tần suất (*mỗi tuần, 3 năm nay*), con số, tên riêng hoặc trích dẫn xuất hiện ở bản sửa mà bản gốc không có (bỏ qua `[Thêm: …]`).
   - **Đảo cực phủ định (cả hai chiều)**: đối chiếu từng câu mang dữ kiện xem có bị *mất* phủ định (*không/chưa/chẳng/đừng*) hoặc *tự thêm* phủ định làm đảo nghĩa gốc không.
   - **Đẩy mức khẳng định & rơi cấu trúc (cảnh báo mềm)**: nêu riêng nếu bản sửa xóa từ rào đón (*có thể, ước tính, khoảng*) để nâng thành khẳng định tuyệt đối (*chắc chắn, hoàn toàn, 100%*), hoặc làm rơi gạch đầu dòng/tiêu đề mục gốc.
