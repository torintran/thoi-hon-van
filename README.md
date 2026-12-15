<div align="center">

# Thổi Hồn Văn

**Diệt sạch AI-slop, khử văn dịch và cá nhân hóa giọng văn (Voice Clone) thuần Việt — giúp bài viết đọc lên có hồn như người thật viết.**

[![PyPI](https://img.shields.io/pypi/v/thoi-hon-van.svg)](https://pypi.org/project/thoi-hon-van/)
[![CI](https://github.com/torintran/thoi-hon-van/actions/workflows/ci.yml/badge.svg)](https://github.com/torintran/thoi-hon-van/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/torintran/thoi-hon-van/blob/main/LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Claude%20%7C%20Cursor%20%7C%20Antigravity%20%7C%20Codex-10b981.svg)](#1-dùng-ngay-trong-ai-agent-không-cần-python-không-cần-voice-clone)
[![Zero Dependencies](https://img.shields.io/badge/Python%20CLI-Zero%20Dependencies-f59e0b.svg)](#3-cli-thv--linter-offline--voice-clone-tự-động-tùy-chọn-cho-power-user)
[![Language: Vietnamese](https://img.shields.io/badge/Tiếng%20Việt-Thuần%20Việt-ef4444.svg)](#trước--sau-khi-thổi-hồn-văn)

[Cài nhanh 1 dòng](#-bắt-đầu-trong-10-giây) · [Prompt cho ChatGPT/Claude Web](https://github.com/torintran/thoi-hon-van/blob/main/PROMPT.md) · [Voice Clone](#-cá-nhân-hóa-giọng-văn-voice-clone--5-preset-thuần-việt) · [CLI & Linter](#3-cli-thv--linter-offline--voice-clone-tự-động-tùy-chọn-cho-power-user) · [Đóng góp](https://github.com/torintran/thoi-hon-van/blob/main/CONTRIBUTING.md)

</div>

---

## Trước & Sau khi Thổi Hồn Văn

| ❌ Bản nháp AI-Slop (Điểm AI-Slop: **64/100**) | ✅ Sau khi Thổi Hồn Văn (Điểm AI-Slop: **0/100**, dữ kiện: **ĐẠT**) |
|---|---|
| *"Trong bối cảnh kỷ nguyên số phát triển như vũ bão hiện nay, không thể phủ nhận rằng viết blog đóng vai trò then chốt. Đây không phải là một sở thích đơn thuần — mà là hành trình đầy cảm hứng giúp bạn khai phá tiềm năng một cách liền mạch. Tóm lại, viết blog là kẻ thay đổi cuộc chơi giúp nâng tầm trải nghiệm nghề nghiệp của bạn!"* | *"Viết blog giúp ích cho sự nghiệp nhiều hơn người ta tưởng. Nó buộc bạn nghĩ cho rõ trước khi viết. Người khác đọc vào cũng biết bạn giỏi việc gì."* |

> **Không bịa để "có hồn".** Bản gốc không có trải nghiệm thật nào, nên Thổi Hồn Văn không tự chế giai thoại kiểu *"Hồi mới tập viết, mình…"*. Thiếu chất liệu thì nó viết gọn lại cho thật, và bài trả về luôn đăng được ngay. Muốn được gợi ý chỗ nên thêm ví dụ của chính bạn, hãy nhắn *"đánh dấu chỗ thiếu"* (hoặc dùng `thv rewrite --placeholders`): bài sẽ có `[Thêm: …]` đúng nơi cần để bạn tự điền.

---

## 🚀 Bắt đầu trong 10 giây

Chọn đúng cách phù hợp nhất với bạn — **không cần cài thừa thứ mình không dùng**:

### 1. Dùng ngay trong AI Agent *(Không cần Python, Không cần Voice Clone)*

Hoạt động trên **Claude Code, Cursor, Antigravity, Codex, Windsurf**...

**Chỉ muốn cài 1 skill thổi hồn văn siêu gọn:**
```bash
npx skills add torintran/thoi-hon-van --skill thoi-hon-van
```

**Hoặc cài trọn bộ 4 skills (Thổi hồn + Voice Clone + Khử văn dịch + Kiểm định văn):**
```bash
npx skills add torintran/thoi-hon-van
```

> **Cài xong dùng luôn, không cần cấu hình gì thêm:**
> - Dán văn bản và nhắn: *"Thổi hồn đoạn này giúp mình"* → Tự diệt AI-slop, giữ 100% dữ kiện gốc.
> - Muốn đổi màu giọng nhanh: *"Thổi hồn theo giọng tâm sự"* / *"giọng chuyên gia"* / *"giọng cà phê"* / *"giọng phân tích"*.
> - Muốn bắt chước giọng cá nhân ngay tại chỗ: Dán kèm 1–2 đoạn văn cũ của bạn → *"Viết lại bài này theo đúng giọng của đoạn mẫu trên"*.

*(Cài nhanh trực tiếp từ PyPI — không cần Node.js hay `git clone`)*
- **Antigravity (Cài trọn bộ Plugin 1 dòng — tự nhận đủ 4 skills ngay ở turn kế tiếp):**
  ```bash
  # Cách 1: Chạy 1 dòng bằng uvx (không cần cài gói vĩnh viễn)
  uvx --from thoi-hon-van thv install-skill antigravity

  # Cách 2: Cài qua pip rồi cài Plugin cho Antigravity (hoặc claude / cursor / codex)
  pip install thoi-hon-van
  thv install-skill antigravity
  # Chỉ cài lẻ 1 skill vào workspace hiện tại (.agents/skills/):
  thv install-skill antigravity --workspace --skill thoi-hon-van
  ```
- **Hoặc cài bằng `git clone` (không cần Python):**
  ```powershell
  # Windows PowerShell
  git clone https://github.com/torintran/thoi-hon-van.git "$HOME\.gemini\config\plugins\thoi-hon-van"
  ```
  ```bash
  # macOS / Linux
  git clone https://github.com/torintran/thoi-hon-van.git ~/.gemini/config/plugins/thoi-hon-van
  ```
- **Cursor / Claude Code (từ PyPI hoặc copy thủ công):** `thv install-skill cursor` / `thv install-skill claude` (thêm `--workspace` để cài cục bộ), hoặc copy `skills/thoi-hon-van/` vào `.cursor/skills/` / `.claude/skills/`.

---

### 2. Dùng trên ChatGPT / Claude / Gemini Web *(Không cần IDE, Không cần Terminal)*

Mở file [**PROMPT.md**](https://github.com/torintran/thoi-hon-van/blob/main/PROMPT.md), bấm copy toàn bộ prompt và dán vào **Custom Instructions** (ChatGPT), **Project Instructions** (Claude) hoặc **Gemini Gem**. Dán bài nháp vào là dùng được ngay.

---

### 3. CLI `thv` — Linter offline & Voice Clone tự động *(Tùy chọn cho Power User)*

Dành cho bạn muốn **chấm điểm AI-slop tự động (0–100)**, **lưu Voice Profile thành file dùng lâu dài**, hoặc **viết lại hàng loạt qua API / Local LLM** (Gemini, OpenAI, Claude, Ollama, llama.cpp). **Zero external dependencies** (chỉ cần Python 3.10+):

```bash
# Cài trực tiếp từ PyPI (nhanh nhất)
pip install thoi-hon-van

# Hoặc chạy ngay không cần cài bằng uvx
uvx --from thoi-hon-van thv lint bai-viet.md

# Hoặc cài từ mã nguồn
git clone https://github.com/torintran/thoi-hon-van.git
cd thoi-hon-van
pip install -e .
```

```bash
# Soi AI-slop & văn dịch tức thì (chạy offline 100%; thử với examples/sample_ai_slop.md nếu đã clone repo)
thv lint bai-nhap.md
thv lint bai-nhap.md --max-score 35   # Trả mã lỗi 1 nếu vượt ngưỡng (dùng trong CI)

# Xem 5 preset giọng văn thuần Việt tích hợp sẵn (thêm --json để xuất JSON)
thv voice list

# Voice Clone: trích xuất Voice Profile từ các bài viết mẫu của chính bạn
# (lưu tự động tại ~/.thoi-hon-van/voices/ khi cài qua PyPI, hoặc voices/custom/ khi chạy trong repo)
thv voice extract --name giong-cua-toi ./bai-mau-cua-toi/

# Thiết lập API key trước khi dùng `thv rewrite` với Cloud LLM (bỏ qua nếu dùng Ollama local)
# PowerShell:
$env:GEMINI_API_KEY="your-api-key"   # hoặc OPENAI_API_KEY / ANTHROPIC_API_KEY
# macOS / Linux (bash/zsh):
export GEMINI_API_KEY="your-api-key" # hoặc OPENAI_API_KEY / ANTHROPIC_API_KEY

# Thổi hồn bài nháp qua Gemini / OpenAI / Claude / Ollama (mặc định --voice tu-nhien-toi-gian; tự phản biện 2 lượt + kiểm tra dữ kiện)
thv rewrite bai-nhap.md --provider gemini --show-report
thv rewrite bai-nhap.md --voice blog-tam-su --provider gemini --show-report
thv rewrite bai-nhap.md --voice giong-cua-toi --provider ollama --model qwen2.5:7b

# Kiểm tra bảo toàn số liệu, ngày tháng, URL, code, tên riêng giữa 2 bản
# (số liệu mới xuất hiện trong bản sửa cũng bị tính là TRƯỢT vì nghi bịa)
# 1.000.000 = 1000000, 3,5 = 3.5, 1,5 triệu = 1.500.000 — khác cách viết không bị báo thiếu
thv check-facts ban-goc.md ban-moi.md
```

> **Model mặc định**: `gemini-2.5-flash`, `gpt-4o-mini`, `claude-sonnet-5-5`, `qwen2.5:7b` (Ollama). Tên model thay đổi rất nhanh: nếu báo lỗi model không tồn tại, truyền `--model <tên>` hoặc đặt biến môi trường `THV_MODEL`.

### Linter chấm những gì?
- **Từ "nhựa", cấu trúc máy móc, văn dịch, định dạng ChatGPT, tàn dư chatbot**: bắt bằng hơn 20 luật regex tiếng Việt.
- **Văn rỗng** (điểm mới từ v0.2.0): tỷ lệ câu có chi tiết cụ thể (con số, tên, trải nghiệm, mốc thời gian), tỷ lệ câu khuyên chung (*cần/nên/hãy/phải*), chuỗi câu mở bằng từ nối khuôn mẫu (*Ngoài ra, Bên cạnh đó, Điều này…*). Nhờ vậy một bài "sạch từ sáo" nhưng rỗng vẫn bị phát hiện.
- **Nhịp câu & xưng hô**: độ biến thiên độ dài câu, tỷ lệ câu ngắn, nhảy đại từ.
- **Văn dịch theo mật độ**: danh từ hóa (*sự phát triển… trong việc áp dụng…*), bị động kiểu Tây (*được thiết kế, được thực hiện, được triển khai*), lạm dụng danh sách in đậm. Chỉ trừ điểm khi dày, không trừ vì một lần xuất hiện.
- **Thang điểm không bão hòa**: mỗi luật chỉ cộng tối đa 2 lần, và trên 50 điểm thô thì điểm được nén dần để vẫn phân biệt được bài "khá nặng" với bài "rất nặng" (trước đây mọi bài nặng đều dừng ở 100/100). Báo cáo in kèm điểm thô và phân bổ điểm theo nhóm để bạn biết con số đến từ đâu.

`thv check-facts` còn nêu **cảnh báo mềm** (không chặn): số chỗ phủ định giảm, mức khẳng định bị đẩy lên (*"có thể"* thành *"chắc chắn"*), mất gạch đầu dòng hoặc tiêu đề mục. Đây là những kiểu "thổi quá tay" mà chỉ so số liệu sẽ bỏ sót.

Điểm linter là tín hiệu hỗ trợ, không phải máy phát hiện AI. Hãy kiểm tra lại độ chính xác trên chính dữ liệu của bạn bằng `python scripts/eval_linter.py` (xem `evals/README.md`). Script này chặn **cả hai chiều**: chấm oan người viết và bỏ lọt văn AI, nên CI sẽ đỏ nếu một thay đổi luật làm linter tệ đi.

---

## Bộ 4 Agent Skills độc lập (`skills/`)

Mọi skill đều chạy **100% độc lập không cần Python**:

| Skill | Vai trò | Khi nào dùng |
|---|---|---|
| [`thoi-hon-van`](https://github.com/torintran/thoi-hon-van/blob/main/skills/thoi-hon-van/SKILL.md) | Biên tập 5 bước diệt AI-slop, khử văn dịch, tích hợp sẵn 5 giọng thuần Việt | Muốn thổi hồn bài viết nhanh ngay lập tức |
| [`voice-clone-vi`](https://github.com/torintran/thoi-hon-van/blob/main/skills/voice-clone-vi/SKILL.md) | Phân tích 2–10 bài mẫu để rút trích **Voice DNA** cá nhân | Muốn AI viết y hệt giọng blog / Facebook của chính mình |
| [`khu-van-dich`](https://github.com/torintran/thoi-hon-van/blob/main/skills/khu-van-dich/SKILL.md) | Đặc trị lỗi dịch máy, danh từ hóa, bị động kiểu tiếng Anh | Khi dịch bài nước ngoài hoặc bản nháp nghe bị "Tây hóa" |
| [`kiem-dinh-van`](https://github.com/torintran/thoi-hon-van/blob/main/skills/kiem-dinh-van/SKILL.md) | Chấm điểm AI-slop (0–100), soi nhịp câu & kiểm tra bảo toàn dữ kiện | Muốn soi lỗi trước khi đăng hoặc nghiệm thu bài biên tập |

---

## 🎙️ Cá nhân hóa giọng văn (Voice Clone) & 5 Preset thuần Việt

### 5 Preset tích hợp sẵn
| ID Preset | Xưng hô | Phù hợp với |
|---|---|---|
| `tu-nhien-toi-gian` *(mặc định)* | Giữ bản gốc | Tài liệu, email, bài viết trung tính — chỉ gột sạch AI-slop |
| `blog-tam-su` | `mình / bạn` | Blog cá nhân, nhật ký, kể chuyện đời thường gần gũi |
| `chuyen-gia-thuc-chien` | `mình / bạn` | Blog công nghệ, sản phẩm, marketing — sắc gọn, có chính kiến |
| `ke-chuyen-cafe` | `mình / mấy bạn` | Facebook, Threads, storytelling tếu táo có duyên |
| `phan-tich-sau` | `tôi / bạn` | Bài luận, newsletter chuyên sâu, bình luận điềm tĩnh *(Phân tích chiều sâu)* |

### Profile tham chiếu kỹ thuật viết (`voices/examples/`)
Ngoài 5 preset mặc định, thư mục [`voices/examples/`](https://github.com/torintran/thoi-hon-van/blob/main/voices/examples/README.md) cung cấp 2 **profile tham chiếu kỹ thuật (craft reference profiles)** minh họa cách cấu hình nhịp điệu nâng cao:
- `voices/examples/doi-thoai-kich-ban.json` — **Nhịp Đối Thoại Kịch Bản**: câu ngắn gọn, giàu ẩn ý (*subtext*), chuyển lượt nhanh, bỏ giải thích thừa.
- `voices/examples/tan-van-quan-sat.json` — **Tản Văn Quan Sát Chậm**: nhịp dài–ngắn linh hoạt, cắt tính từ sáo, chuyển đoạn bằng lặp hình ảnh thay vì từ nối công thức.

> *Lưu ý*: Đây là **profile tham chiếu kỹ thuật biên tập**, không tuyên bố sao chép 100% giọng của bất kỳ tác giả nào. Dùng trực tiếp bằng `thv rewrite bai-nhap.md --voice voices/examples/tan-van-quan-sat.json`.

### Cách Voice Clone hoạt động
Thay vì chỉ mô tả chung chung *"viết tự nhiên hơn"*, **Thổi Hồn Văn** trích xuất 2 tầng **Voice DNA** từ các bài viết thật của bạn:
1. **Dấu vân tay định lượng (Stylometrics)**: Độ dài câu trung bình, độ biến thiên nhịp câu (*burstiness*), tỷ lệ câu ngắn, độ dài đoạn, cặp đại từ nhân xưng, mật độ tiểu từ tình thái (*thật ra, cơ mà, nhé, đấy...*), tỷ lệ xen từ tiếng Anh (*code-switching*), thói quen dấu câu.
2. **Voice DNA định tính**: Persona, khí chất, kiểu mở bài / kết bài, cụm từ cửa miệng, danh sách những thứ tác giả **không bao giờ viết** (`anti_patterns`), và 2–3 đoạn trích thật (`sample_anchors`) để giữ nguyên thần thái.

---

## Cấu trúc dự án

```text
thoi-hon-van/
├── plugin.json                # Manifest chuẩn Antigravity Plugin (nhận trọn bộ 4 skills tự động)
├── PROMPT.md                  # Prompt 1-click Copy-Paste cho ChatGPT / Claude / Gemini Web
├── skills/                    # Bộ 4 Agent Skills chuẩn (chạy độc lập 100%, không cần Python)
│   ├── thoi-hon-van/          # Skill chính + danh mục 40+ dấu hiệu AI-slop tiếng Việt
│   ├── voice-clone-vi/        # Skill trích xuất Voice DNA cá nhân
│   ├── khu-van-dich/          # Skill khử văn dịch (Translationese Cleaner)
│   └── kiem-dinh-van/         # Skill kiểm định AI-slop & bảo toàn dữ kiện
├── voices/
│   ├── presets/               # 5 preset giọng văn thuần Việt (.json)
│   ├── examples/              # 2 craft reference profiles (đối thoại kịch bản, tản văn quan sát)
│   └── custom/                # Nơi lưu Voice Profile cá nhân của bạn
├── src/thoi_hon_van/          # CLI & Linter Python zero-dependency (tùy chọn)
├── examples/                  # Bài mẫu AI-slop & bài mẫu tác giả để thử ngay
└── tests/                     # Bộ unit tests
```

---

## Tham khảo & Ghi nhận

Dự án học hỏi và phát triển tiếp từ những công trình mã nguồn mở tuyệt vời:
- [**blader/humanizer**](https://github.com/blader/humanizer) — Chuẩn Agent Skill & quy trình kiểm duyệt dấu hiệu AI writing theo Wikipedia.
- [**longhang2004/vietnamese-humanizer**](https://github.com/longhang2004/vietnamese-humanizer) — Bộ kỹ năng biên tập tiếng Việt, khử văn dịch và triết lý bảo toàn dữ kiện gốc.
- [**ContextBoxAI/vi-humanizer**](https://github.com/ContextBoxAI/vi-humanizer) — Hướng tiếp cận local-first và đối chiếu dữ kiện/số liệu thực tế cho tiếng Việt.

**Đồng xây dựng cùng AI Agent:** Toàn bộ kiến trúc, bộ Agent Skills thuần Việt, hệ thống Voice Clone, Linter/CLI và tài liệu của dự án được thiết kế và hoàn thiện với sự đồng hành của **Antigravity** (Google DeepMind).

---

## Đóng góp & Giấy phép

Mọi đóng góp về mẫu AI-slop mới, preset giọng vùng miền/ngành nghề hay cải tiến linter đều rất được hoan nghênh — xem [CONTRIBUTING.md](https://github.com/torintran/thoi-hon-van/blob/main/CONTRIBUTING.md).

Phát hành theo giấy phép [MIT](https://github.com/torintran/thoi-hon-van/blob/main/LICENSE).
