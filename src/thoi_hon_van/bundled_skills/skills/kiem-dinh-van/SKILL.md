---
name: kiem-dinh-van
description: "Kiểm định chất lượng văn bản tiếng Việt: chấm điểm AI-slop (0-100), soi lỗi văn dịch, văn rỗng thiếu chất liệu, nhịp câu, và kiểm tra bảo toàn dữ kiện / phát hiện chi tiết bịa giữa bản gốc và bản đã biên tập. Dùng khi người dùng hỏi bài có giống AI viết không, nhờ soi lỗi, chấm điểm hoặc nghiệm thu bản biên tập. Không cần Python."
version: 1.2.0
---

# Kiểm Định Văn — Audit AI-Slop & Bảo Toàn Dữ Kiện (Zero-Setup)

Dùng kỹ năng này khi người dùng muốn **soi lỗi** một bài viết trước khi sửa, hoặc **nghiệm thu** bản đã biên tập so với bản gốc.

> Skill hoạt động độc lập 100% không cần cài đặt. Nếu môi trường có sẵn CLI `thv`, có thể chạy thêm `thv lint <file>` hoặc `thv check-facts <gốc> <mới>` để đối chiếu số liệu chính xác.

## Danh mục soi nhanh & Thang trừ điểm (0–100, cộng dồn tối đa 100)

- **Từ vựng "nhựa" AI (+6 đến +10 điểm/lỗi)**: *trong bối cảnh hiện nay, trong kỷ nguyên số, không thể phủ nhận, đóng vai trò then chốt, mở ra một chương mới, bức tranh toàn cảnh, nâng tầm trải nghiệm, tối ưu hóa toàn diện, hành trình đầy cảm hứng, minh chứng rõ nét*.
- **Cấu trúc máy móc (+8 đến +12 điểm/lỗi)**: *"Không chỉ X, mà còn Y"*, *"Đây không phải là X — mà là Y"*, bộ ba tính từ ép buộc (*nhanh chóng, hiệu quả và bền vững*), mở bài rào đón, kết bài dạy đời (*Tóm lại, Nhìn chung, Hãy nhớ rằng, Tương lai hứa hẹn...*).
- **Văn dịch (+6 đến +10 điểm/lỗi)**: Danh từ hóa nặng (*sự thực hiện của việc*), bị động kiểu Tây (*được thiết kế để mang lại*), dịch sát chữ (*đào sâu vào, thay đổi cuộc chơi, tạo ra tiếng vang, một cách liền mạch*).
- **Định dạng ChatGPT & tàn dư chatbot (+5 đến +15 điểm/lỗi)**: Lạm dụng gạch ngang dài (`—`), emoji đầu dòng máy móc (`🚀`, `💡`, `✨`), danh sách `**Tiêu đề in đậm:**` hàng loạt, câu mở/kết kiểu trợ lý (*Chắc chắn rồi!, Dưới đây là..., Hy vọng hữu ích!*).
- **Nhịp điệu phẳng lì (+5 đến +10 điểm)**: Câu dài đều tăm tắp thiếu câu ngắn 4–10 từ, hoặc nhảy đại từ xưng hô thiếu nhất quán (*mình / tôi / chúng ta*).
- **Văn rỗng thiếu chất liệu (+8 đến +15 điểm)**: Dấu hiệu khó thấy nhất nhưng phổ biến nhất ở văn AI đời mới. Phần lớn câu là lời khuyên chung (*cần, nên, hãy, phải*), không có con số, tên, ví dụ hay trải nghiệm cụ thể nào; mở câu lặp khuôn (*Ngoài ra, Bên cạnh đó, Điều này, Việc…*); cụm khái quát (*góp phần nâng cao, yếu tố quan trọng, mang tính chất*). Một bài không có từ sáo nào vẫn có thể bị điểm cao ở mục này.

> Lưu ý chống chấm oan: một cụm *"không chỉ… mà còn"* ngắn, một câu bị động, một dấu `—` không tự biến bài thành văn AI. Chấm theo **mật độ và sự lặp lại**, không theo một lần xuất hiện.

## Báo cáo kiểm định gồm 4 phần

1. **Điểm AI-Slop (0–100, càng thấp càng tự nhiên)**:
   - `0–15`: Rất tự nhiên — đọc như người viết thật.
   - `16–35`: Khá ổn — chỉ còn vài vết sượng nhẹ.
   - `36–60`: Khá rõ mùi AI / văn dịch — nên thổi hồn lại.
   - `61–100`: Sặc mùi AI-slop — cần viết lại cấu trúc.
2. **Danh sách vết AI-slop & văn dịch** (trích đúng cụm từ trong bài + lý do + gợi ý sửa thuần Việt).
3. **Nhịp điệu & nhất quán giọng văn**:
   - Các câu có dài đều tăm tắp (thiếu câu ngắn dứt khoát) không?
   - Đại từ nhân xưng có bị nhảy qua lại (*mình / tôi / chúng ta*) không?
   - Có lạm dụng gạch ngang dài (`—`), in đậm đầu mục hay emoji máy móc không?
4. **Đối chiếu bảo toàn dữ kiện** *(khi có cả bản gốc và bản sửa)*:
   - Kiểm tra đủ mọi con số, %, ngày tháng, tên riêng, URL, code/lệnh và mức độ khẳng định gốc.
   - **Soi chi tiết bịa**: liệt kê mọi thứ bản sửa có mà bản gốc không có: giai thoại ngôi thứ nhất, tần suất (*mỗi tuần, 3 năm nay*), con số, tên người/sản phẩm, trích dẫn. Mỗi chi tiết như vậy là lỗi nghiêm trọng, trừ khi người dùng đã cung cấp.
