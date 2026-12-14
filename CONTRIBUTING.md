# Đóng góp cho Thổi Hồn Văn

Cảm ơn bạn đã quan tâm đóng góp cho **Thổi Hồn Văn**! Tiếng Việt rất giàu sắc thái, nên mọi đóng góp về mẫu AI-slop mới, lỗi văn dịch hay preset giọng văn mới đều cực kỳ quý giá.

## Bạn có thể đóng góp gì?

1. **Bổ sung mẫu AI-slop & Văn dịch tiếng Việt**:
   - Cập nhật tài liệu tham chiếu tại `skills/thoi-hon-van/references/ai-slop-vi.md`.
   - Thêm quy tắc regex tương ứng vào `src/thoi_hon_van/patterns.py` kèm test trong `tests/test_linter.py`.
2. **Đóng góp Preset giọng văn mới (`voices/presets/`)**:
   - Ví dụ: giọng review sách, giọng báo chí công nghệ, giọng miền Nam đời thường, giọng newsletter tài chính...
   - Giữ đúng cấu trúc JSON của các preset hiện có và đính kèm 2 đoạn `sample_anchors` tự nhiên.
3. **Cải thiện Linter / CLI / Skills**:
   - Giữ nguyên nguyên tắc **zero external dependencies** cho gói Python lõi để ai cũng cài và chạy được trong 3 giây.
   - Đảm bảo các Agent Skills trong `skills/` luôn chạy **độc lập 100% không phụ thuộc Python**.

## Quy trình gửi Pull Request

```bash
# 1. Fork và clone repo
git clone https://github.com/<your-username>/thoi-hon-van.git
cd thoi-hon-van

# 2. Chạy toàn bộ unit tests trước khi mở PR
# Cách nhanh nhất (không cần cài package; pyproject.toml đã trỏ pythonpath = src):
python -m pytest -q
# Hoặc dùng unittest chuẩn thư viện:
# PowerShell:
$env:PYTHONPATH="src"; python -m unittest discover -s tests -v
# macOS / Linux:
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Trước khi mở PR, chạy thêm bộ đo linter để chắc không làm tăng chấm oan / bỏ lọt:

```bash
python scripts/eval_linter.py
```

Nếu sửa skill trong `skills/`, nhớ copy sang `src/thoi_hon_van/bundled_skills/skills/` — test `tests/test_skill_sync.py` sẽ báo đỏ nếu hai bên lệch nhau.
