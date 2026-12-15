# Danh mục 40+ dấu hiệu AI-Slop & Văn dịch tiếng Việt

Tài liệu tham chiếu (Tier 3 — mở khi cần tra cứu sâu hoặc audit bài nặng) tổng hợp các dấu hiệu phổ biến khiến văn bản tiếng Việt bị "lộ" AI hoặc dịch máy, đồng bộ với `patterns.py` và `linter.py`.

---

## Nhóm 1: Từ vựng "nhựa" & Hán-Việt sáo rỗng

| Dấu hiệu AI-Slop | Vì sao giả tạo | Cách viết thuần Việt |
|---|---|---|
| *Trong bối cảnh hiện nay / Trong kỷ nguyên số phát triển như vũ bão...* | Mở bài rào đón quen thuộc của LLM | Bỏ hẳn, vào thẳng vấn đề hoặc tình huống cụ thể |
| *Không thể phủ nhận rằng / Cần phải nhấn mạnh rằng / Điều quan trọng cần lưu ý là...* | Rào đón thừa thãi kiểu báo cáo | Bỏ cụm dẫn, nói thẳng nhận định |
| *Đóng vai trò then chốt / vô cùng quan trọng / mang ý nghĩa chiến lược* | Dán nhãn chung chung, thiếu sức nặng | Nêu rõ nó làm được việc gì cụ thể |
| *Mở ra một chương mới / Kỷ nguyên mới / Đặt nền móng cho* | Phóng đại kịch tính giả tạo | Mô tả đúng mức độ thay đổi thực tế |
| *Bức tranh toàn cảnh* | Dịch cứng từ *big picture / landscape* | *Nhìn rộng ra*, *góc nhìn tổng thể*, hoặc bỏ |
| *Nâng tầm trải nghiệm / Tối ưu hóa toàn diện / Tạo giá trị bền vững / Đánh thức tiềm năng* | Văn quảng cáo công nghiệp | *Dùng sướng hơn*, *đỡ tốn công hơn*, *nhanh hơn* |
| *Một cách liền mạch / đáng kể / rõ rệt / sâu sắc / tinh tế / nhất quán* | Dịch máy đuôi `-ly` từ tiếng Anh | Bỏ *"một cách"*, dùng động từ/tính từ trực diện |
| *Khám phá sâu hơn / Đi sâu vào / Đào sâu vào* | Dịch từ *delve into / dive deep* | *Bóc tách kỹ hơn*, *xem kỹ*, *mổ xẻ* |
| *Hành trình đầy cảm hứng / Đáng nhớ* | Sáo rỗng kiểu truyền thông | Kể chi tiết thật thay vì dán nhãn |
| *Minh chứng rõ nét cho / Đáng chú ý là* | Dịch từ *testament to / notably* | *Cho thấy rõ*, *ví dụ dễ thấy nhất là* |

---

## Nhóm 2: Cấu trúc câu máy móc (AI Cadence)

### 2.1. Đối lập giả tạo ("Không chỉ X, mà còn Y" & "X không phải là A — mà là B")
- **AI**: *"Viết blog không chỉ là chia sẻ kiến thức, mà còn là hành trình khám phá bản thân."*
- **AI**: *"Đây không phải là một công cụ đơn thuần — mà là người bạn đồng hành đắc lực."* (hoặc *"Viết tốt không phải là năng khiếu — mà là kỹ năng rèn được."*)
- **Người viết thật**: *"Viết blog giúp mình sắp xếp lại suy nghĩ rõ hơn, tiện thể chia sẻ luôn cho ai cần."*
- *Lưu ý chống chấm oan*: Cụm *"không chỉ... mà còn"* ngắn trong văn nói (*"không chỉ mệt mà còn cáu"*) là tiếng Việt bình thường.

### 2.2. Công thức lật kèo & nhượng bộ khuôn mẫu
- **AI**: *"Tưởng chừng như đơn giản, nhưng thực chất lại vô cùng phức tạp."*
- **AI**: *"Dù công nghệ có phát triển đến đâu đi chăng nữa, thì con người vẫn là trung tâm."*
- **Người viết thật**: *"Nhìn tưởng dễ, làm mới thấy nhiều chỗ vướng."*

### 2.3. Bộ ba ép buộc (Rule of Three)
- **AI**: *"Giải pháp này mang lại sự nhanh chóng, hiệu quả và bền vững cho doanh nghiệp."*
- **Người viết thật**: *"Cách này giúp đội mình đỡ tốn nửa ngày làm thủ công mà ít sai sót hơn hẳn."*

### 2.4. Mở bài "học sinh giỏi văn" & Kết bài dạy đời
- **Mở bài AI**: *"Trong thời đại công nghệ 4.0, AI đang thay đổi mọi mặt của đời sống..."*
- **Kết bài AI**: *"Tóm lại, việc ứng dụng AI là xu thế tất yếu. Hãy nhớ rằng công cụ chỉ là phương tiện... Tương lai hứa hẹn nhiều điều thú vị phía trước!"*
- **Người viết thật**: Kết bằng một suy nghĩ mở, một câu hỏi thật lòng, hoặc dừng ngay khi hết ý.

---

## Nhóm 3: Văn dịch (Translationese)

### 3.1. Danh từ hóa nặng nề & Chuỗi danh từ hóa
- **Văn dịch**: *"Sự thực hiện của việc tối ưu hóa quy trình đã dẫn đến sự gia tăng đáng kể về năng suất."*
- **Chuỗi danh từ hóa**: *"Sự phát triển của thị trường trong việc áp dụng công nghệ thông qua việc tối ưu nhằm mục đích cắt giảm chi phí."*
- **Thuần Việt**: *"Thị trường áp dụng công nghệ để cắt chi phí và làm nhanh hơn thấy rõ."*
- *Lưu ý*: Không trừ điểm các từ ghép đời thường như *"thực sự", "thật sự", "sự thật", "sự cố", "sự nghiệp", "sự việc", "sự kiện"*.

### 3.2. Câu bị động kiểu tiếng Anh (đặc biệt `được <động từ> bởi`)
- **Văn dịch**: *"Tính năng này được thiết kế bởi đội ngũ kỹ sư để mang lại trải nghiệm tốt nhất."*
- **Thuần Việt**: *"Đội kỹ sư làm tính năng này để người dùng đỡ phải bấm nhiều lần."*

### 3.3. Thành ngữ & cấu trúc nối dịch sát chữ (Calques)
- *Thay đổi cuộc chơi* (`game-changer`) → *tạo bước ngoặt*, *đổi hẳn cách làm*
- *Tấm thảm dệt nên* (`rich tapestry`) → bỏ, diễn đạt trực tiếp
- *Tạo ra tiếng vang / cộng hưởng với* (`resonate with`) → *chạm đúng nỗi lòng*, *khiến người đọc gật gù*
- *Làm cho nó trở nên / khiến nó trở nên* (`make it become`) → dùng thẳng động từ/tính từ (*làm bài gọn hơn*)
- *Từ đó giúp / tạo ra / mang lại* (dịch phân từ `-ing` cuối câu) → tách thành 2 vế rõ ràng hoặc bỏ
- *Nhằm mục đích / với mục đích / mang tính chất* (`for the purpose of`) → *để*, *nhằm*, hoặc nói thẳng
- *Cuối cùng nhưng không kém phần quan trọng / Ở cuối ngày / Từ góc độ của / Trên cùng một trang* → *và một chuyện nữa cũng đáng nói*, *suy cho cùng*, *nhìn từ phía...*, *hiểu giống nhau*

---

## Nhóm 4: Định dạng "sặc mùi ChatGPT"

1. **Lạm dụng gạch ngang dài (`—`) chen giữa câu**: Tiếng Việt tự nhiên chuộng dấu phẩy, ngoặc đơn, hoặc ngắt hẳn thành câu mới. *(Lưu ý: gạch đầu dòng lời thoại `— ...` ở đầu dòng là quy ước văn học tiếng Việt, không phải lỗi AI.)*
2. **Danh sách `**Tiêu đề in đậm:** Giải thích...` hàng loạt**: Khi viết blog hoặc kể chuyện, gộp thành đoạn văn có mạch liên kết thay vì liệt kê đồng dạng (chỉ giữ danh sách khi bài gốc thực sự là tài liệu/checklist).
3. **Emoji trang trí đầu mục máy móc**: `🚀 Tăng tốc...`, `💡 Mẹo hay...`, `✨ Kết luận...`. Chỉ dùng nếu thuộc Voice Profile của tác giả.

---

## Nhóm 5: Nhịp điệu phẳng lì (Low Burstiness)

- Văn AI thường có độ dài câu đều tăm tắp (18–24 từ mỗi câu, hệ số biến thiên `CV = std / avg < 0.22`).
- Văn người Việt tự nhiên có **nhịp thở**: xen câu dài giải thích với câu ngắn 4–8 từ để chốt hoặc chuyển mạch. *(Với văn đối thoại ngắn `avg < 12` từ, câu ngắn đều là bình thường, không bị coi là phẳng lì.)*
- Dùng chừng mực **tiểu từ tình thái** tùy sắc thái: *thật ra, nói thật là, cơ mà, thành ra, rốt cuộc, nhé, nha, đấy, chứ, nhỉ, hẳn là...*.

---

## Nhóm 6: Tàn dư Chatbot & Lấy lòng

Xóa sạch các câu mở/kết kiểu trợ lý ảo: *"Chắc chắn rồi! Dưới đây là..."*, *"Đây là một chủ đề rất thú vị!"*, *"Hy vọng bài viết này mang lại nhiều giá trị cho bạn!"*, *"Nếu bạn cần chỉnh sửa thêm, đừng ngần ngại..."*.

---

## Nhóm 7: Văn rỗng — "sạch từ sáo" nhưng vẫn là AI

- **Toàn lời khuyên chung chung**: *"Người viết cần xác định rõ đối tượng độc giả mục tiêu. Nội dung nên được tổ chức logic."*
- **Mở câu lặp khuôn**: *Ngoài ra, Bên cạnh đó, Mặt khác, Hơn thế nữa, Không chỉ vậy, Điều này, Trước tiên, Thứ nhất, Thứ hai, Cuối cùng...* nối tiếp nhau.
- **Cụm khái quát vô chủ**: *góp phần nâng cao, mang tính chất, yếu tố quan trọng, đóng góp tích cực, có ý nghĩa to lớn*.
- **Không có chi tiết cụ thể**: không con số, không tên, không mốc thời gian, không trải nghiệm thật. *(Lưu ý: *"Mình tin rằng..."*, *"Mình thấy rằng..."* không phải chất liệu cụ thể.)*

**Cách sửa**: Cắt câu không mang thông tin. Có chi tiết thật trong bản gốc thì đưa lên trước; không có thì viết gọn lại, **không bịa**.

---

## Nhóm 8: Bịa chất liệu khi "thổi hồn" (lỗi của chính biên tập viên AI)

Khi được bảo "viết cho có hồn", AI rất hay tự chế:
- Giai thoại ngôi thứ nhất (*"Hồi mới tập viết, mình hay áp lực..."*) không có trong bản gốc.
- Tần suất, thời lượng (*"mỗi tuần", "suốt 3 năm nay"*).
- Con số "cho thuyết phục" (*"tăng gần gấp đôi"*).
- Tên người, tên quán, trích dẫn (*"một người bạn từng nói"*).

Mỗi chi tiết như vậy là **bịa đặt**, dù câu văn hay đến đâu. Thiếu chất liệu thì viết gọn lại; chỉ đánh dấu `[Thêm: …]` khi người dùng yêu cầu.
