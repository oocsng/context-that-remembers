# Context that Remembers: Address Terms and Flashbacks in Japanese - Vietnamese Manga Translation

**Course:** Computational Thinking (CSC10014)  
**Team:** Generation of Miracles (Châu Tiến Phát, Ao Trường Giang, Hồ Anh Khoa, Lê Nhật Huy, Nguyễn Minh Nghĩa)  
**Date:** November 2026  

[English](#english) | [Tiếng Việt](#tiếng-việt)

---

<a name="english"></a>
## English Version

### 1. Project Overview

Translating Japanese manga into Vietnamese presents two critical challenges that conventional machine translation models fail to address:

1. **Radical Zero-Anaphora in Japanese (>70% of dialogue lines):** Japanese dialogue frequently omits grammatical subjects and objects. Conversely, Vietnamese strictly mandates directed kinship and social address pairs ($A \rightarrow B \neq B \rightarrow A$) reflecting age, hierarchy, and familial ties. When lacking contextual grounding, standard machine translation models either default to impersonal, robotic "tôi - bạn" pairs or guess arbitrary pronouns that distort character personalities.
2. **Visual Narrative Shifts (Flashbacks):** Manga communicates temporal shifts via visual grammar (such as dark gutters, gradient panel borders, and wavy panel frames) rather than explicit textual indicators. Feeding sequential chapter text into LLMs leads to severe **Context Contamination**, where current relationship dynamics (such as superior - subordinate) erroneously leak into childhood flashback scenes (where characters were close friends).

This project addresses these challenges by designing a state-aware dynamic memory architecture combining multimodal visual cue detection with an **Address Ledger Stack** grounded in Computational Thinking principles.

---

### 2. Mapping to the Four Pillars of Computational Thinking

- **Decomposition:** Dividing the end-to-end pipeline into distinct, modular stages: page & text filtering (removing cover pages, non-story art, sound effects) $\rightarrow$ right-to-left (RTL) reading order reconstruction $\rightarrow$ temporal scene state check (Present vs. Flashback) $\rightarrow$ speaker-addressee attribution $\rightarrow$ constrained translation generation.
- **Pattern Recognition:** Identifying layout patterns (dark page surrounds / *kuro-beta*, tail-less speech bubbles, temporal keyword cues) and character voice patterns (sentence-final pragmatic particles / *shūjoshi*: `~ze`, `~wa`, `~jaro`).
- **Abstraction:** Compressing millions of raw pixels into an **Address Ledger** tracking only three essential facts:
  1. Communicative dyad: Who speaks to whom ($u \rightarrow v$).
  2. Temporal state: Active timeline anchor (Present or Flashback).
  3. Resolved address term pair and supporting grounding evidence.
- **Algorithm Design:**
  - *Algorithm 1 (Dark Gutter Detector):* A lightweight pixel-luminance analysis algorithm detecting flashback boundaries with ~1ms per page latency on CPU.
  - *Algorithm 2 (Ledger Stack & Address Resolver):* A stack-based mechanism (Push/Pop) saving and restoring address ledgers across temporal transitions, ensuring address terms align with each character's historical timeline.

---

### 3. Repository Structure

```text
├── FINAL GROUP PROPOSAL.pdf               # Official 15-page project presentation slide deck
├── README.md                              # Project overview and repository documentation
│
├── problem/                               # Formal scientific problem definition (2-page PDF + Markdown)
│   ├── problem.pdf                        # Formatted monochrome publication-ready PDF
│   ├── problem.md                         # Synchronized Markdown documentation
│   └── problem.typ                        # Typst layout source file
│
├── input-output/                          # Streamlined Input / Output specifications (1-page PDF + Markdown)
│   ├── input_output.pdf                   # Compact I/O data flow table and concrete example
│   ├── input_output.md                    # Synchronized Markdown documentation
│   └── input_output.typ                   # Typst layout source file
│
├── JapaneseVietnameseLinguisticSpecifics.pdf # Linguistic foundation survey (Yoshimoto 1988)
├── deep research.pdf                      # In-depth technical report on manga grammar & Yakuwarigo
├── Manga_Page_Input_Specification.pdf     # Geometric specifications for Manga109 page layouts
│
├── dataset/                               # Ground-truth evaluation benchmark (50 pages: 25 normal + 25 flashback)
│   ├── images/                            # Manga page scans (50 pages across shonen, romance, gag, historical)
│   ├── annotations/                       # XML structural ground-truth annotations
│   ├── ground_truth_benchmark.json        # Unified 50-page mixed benchmark (single JSON ground truth)
│   └── ground_truth_benchmark.csv         # Spreadsheet export for manual human annotation
│
├── tools/                                 # Annotation & benchmark utilities
│   └── manage_benchmark.py                # Two-way CSV export/import & progress tracking CLI
│
└── archive/                               # Archived legacy documents (early Chrome Extension / UX scope)
    ├── Persona.pdf                        # Legacy user persona study
    ├── TAI_LIEU_THAM_KHAO.pdf             # Legacy hardware latency benchmark
    └── Benchmark_Data_Set_And_UX.pdf      # Legacy bilingual reading UX specification
```

---

### 4. Key References

1. Aizawa, K., et al. (2020). *Building a Manga Dataset "Manga109" with Annotations for Multimedia Applications*. IEEE MultiMedia.
2. Kinsui, S. (2003). *Vācharu Nihongo: Yakuwarigo no Nazo* (The Mystery of Role Language). Tokyo: Iwanami Shoten.
3. Yoshimoto, K. (1988). *Identifying zero pronouns and analyzing summary sentences in Japanese dialogue*. Proc. of COLING 1988.
4. Manabe, K., et al. (2025). *Context-Aware Manga Translation using Multimodal LLMs*. Proc. of COLING 2025.

---

### 5. Manual Ground-Truth Annotation Workflow

To support rigorous human evaluation of address terms and flashbacks without circular AI dependencies:
1. **Export to CSV:** `python tools/manage_benchmark.py --export-csv` (generates Excel-compatible spreadsheet `dataset/ground_truth_benchmark.csv` for 50 mixed pages).
2. **Annotate in Spreadsheet:** Team members fill in `vi_gold_trans`, `speaker`, `listener`, and `pronoun_pair`, then toggle `human_verified` to `TRUE`.
3. **Synchronize back to JSON:** `python tools/manage_benchmark.py --import-csv` (safely updates the underlying JSON benchmarks).
4. **Track Progress:** `python tools/manage_benchmark.py --status` prints real-time verification coverage.

---

<a name="tiếng-việt"></a>
## Bản Tiếng Việt

### 1. Tổng quan đề tài

Dịch truyện tranh manga từ tiếng Nhật sang tiếng Việt gặp phải rào cản lớn khi áp dụng các mô hình dịch máy truyền thống:

1. **Tiếng Nhật thường xuyên lược bỏ đại từ (>70% câu thoại):** Ngược lại, tiếng Việt bắt buộc phải sử dụng cặp xưng hô thân tộc có hướng ($A \rightarrow B \neq B \rightarrow A$) phân cấp theo vai vế, tuổi tác. Việc thiếu ngữ cảnh khiến AI thường dịch thành "tôi - bạn" vô cảm hoặc đoán bừa đại từ làm sai lệch tính cách nhân vật.
2. **Cốt truyện manga thường xuyên đan xen hồi tưởng (Flashback):** Sự chuyển dịch thời gian được mã hóa bằng ký hiệu hình ảnh (rãnh đen, viền lượn sóng) thay vì câu chữ. AI đọc cả chương truyện thường bị lẫn lộn ngữ cảnh (Context Contamination), mang cách xưng hô hiện tại (sếp - tôi) áp đặt vào phân cảnh thời thơ ấu (cậu - tớ).

Đề tài giải quyết bài toán trên bằng cách xây dựng cơ chế quản lý ngữ cảnh có nhận thức thời gian (State-Aware Memory), kết hợp thị giác máy tính và biểu diễn tri thức dạng sổ cái xưng hô (Address Ledger Stack).

---

### 2. Ánh xạ 4 trụ cột Tư duy tính toán (Computational Thinking)

- **Phân rã (Decomposition):** Bóc tách quy trình thành các bước độc lập: lọc trang bìa/âm thanh tượng thanh $\rightarrow$ sắp xếp thứ tự đọc chuẩn Manga RTL $\rightarrow$ kiểm tra mốc thời gian (hiện tại vs hồi tưởng) $\rightarrow$ xác định người nói $\rightarrow$ dịch thuật có điều kiện ràng buộc.
- **Nhận dạng mẫu (Pattern Recognition):** Nhận diện mẫu rãnh tranh màu đen (*kuro-beta*), ô thoại không đuôi, từ ngữ chỉ thời gian và các hạt trợ từ đuôi câu biểu thị cá tính (*shūjoshi*: `~ze`, `~wa`, `~jaro`).
- **Trừu tượng hóa (Abstraction):** Rút gọn không gian dữ liệu hàng triệu điểm ảnh thành **Sổ cái xưng hô (Address Ledger)** chỉ lưu 3 dữ kiện cốt lõi:
  1. Ai nói với ai ($u \rightarrow v$).
  2. Mốc thời gian nào (Hiện tại hay Hồi tưởng).
  3. Cặp đại từ xưng hô tương ứng và bằng chứng xác thực.
- **Thiết kế thuật toán (Algorithm Design):**
  - *Thuật toán 1 (Dark Gutter Detector):* Đo độ sáng rãnh tranh để phát hiện phân cảnh hồi tưởng với tốc độ ~1ms/trang trên CPU.
  - *Thuật toán 2 (Ledger Stack & Address Resolver):* Cơ chế lưu và khôi phục sổ cái qua ngăn xếp (Stack Push/Pop) khi chuyển đổi dòng thời gian, đảm bảo xưng hô chuẩn xác theo từng mốc lịch sử nhân vật.

---

### 3. Quy trình gán nhãn thủ công (Human Annotation Workflow)

Để nhóm chủ động tạo ground-truth đánh giá xưng hô và hồi tưởng mà không phụ thuộc vào AI:
1. **Xuất sang bảng tính Excel/CSV:** Chạy `python tools/manage_benchmark.py --export-csv` (sinh file `dataset/ground_truth_benchmark.csv` gồm 50 trang: 25 trang bình thường xen kẽ 25 trang hồi tưởng).
2. **Điền thông tin thẩm định:** Mở file CSV trong Microsoft Excel hoặc Google Sheets để phân chia công việc:
   - Điền câu dịch tiếng Việt chuẩn (`vi_gold_trans`).
   - Khai báo vai trò người nói (`speaker`), người nghe (`listener`), và cặp xưng hô tiếng Việt chuẩn (`pronoun_pair` ví dụ: `cậu - tớ`, `anh - em`).
   - Đổi `human_verified` thành `TRUE` và ghi tên người duyệt (`annotator`).
3. **Đồng bộ ngược lại JSON:** Chạy `python tools/manage_benchmark.py --import-csv` để cập nhật tự động vào benchmark JSON.
4. **Theo dõi tiến độ hoàn thành:** Chạy `python tools/manage_benchmark.py --status`.

Tham khảo repository về manga-ocr: https://github.com/kha-white/manga-ocr/tree/master

---

## MVP Prototype (Plan C): pipeline 4 tầng quản lý ngữ cảnh

**Streamlit simulation** theo `docs/ke_hoach_tong_the_CSC10014.md` (Plan C):
Tier 1 thứ tự đọc → Tier 2 người nói → Tier 3 DRPG + hồi tưởng → Tier 4 FIFO/tóm
tắt → dịch → guardrails, chạy offline không cần mạng trên 9 trang Manga109 có
sẵn trong `dataset/`.

### Chạy nhanh

```bash
pip install -r requirements.txt

# 1) UI demo (khuyên dùng khi bảo vệ: không cần mạng)
streamlit run src/app.py

# 2) Chạy headless toàn chapter + xuất báo cáo results/mvp_offline_run.json
python3 -m src.cli            # thử: --k 8 | --k 20 để quét FIFO

# 3) Unit test 4 tầng + Local AI (121 test, không cần model/mạng)
python3 -m pytest tests/ -q
```

### Demo nhanh: bật/tắt quản lý ngữ cảnh

Trên Windows nếu lệnh `streamlit` không nhận: `py -m pip install -r requirements.txt` rồi `py -m streamlit run src/app.py`.

1. Thanh bên, mục "Chọn chương": chọn **Demo dựng tay — Kenta**.
2. Bấm "Trang sau" tới trang **D-06** (Kenta gặp lại Ryo sau cảnh hồi tưởng).
3. Bật/tắt **Quản lý ngữ cảnh (ledger)** ở thanh bên:
   - Bật: "Anh Ryo, lâu rồi không gặp." kèm cặp xưng hô, nhãn cảnh và `[Needs Review]` khi không chắc.
   - Tắt: "bạn Ryo, lâu rồi không gặp." Mọi câu về "tôi - bạn", ẩn nhãn cảnh. Đây là baseline C0 **giả lập**, không phải mô hình dịch thật.
4. Tab "C0 vs C1" xếp hai bản cạnh nhau và đánh dấu câu lệch. Số liệu ablation: `python scripts/address_flashback_eval.py`.

### Chế độ Live API (tùy chọn)

```bash
cp .env.example .env   # điền MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL
streamlit run src/app.py   # chọn "Live API" ở thanh bên
```

### Local AI: dịch trên máy, chỉ fallback API ngoài khi rớt cổng chất lượng

Model cục bộ (Ollama, Qwen2.5) phục vụ mọi câu; API ngoài chỉ bị tính tiền khi
model nhỏ vi phạm một trong 7 kiểm tra (sót chữ Nhật, thiếu bong bóng, tràn
bong bóng, sai glossary…). Gateway nói giao thức OpenAI nên MVP không sửa code.

```bash
./scripts/setup_local_ai.sh     # lần đầu: cài Ollama + model (~1.9GB) + deps
python3 -m src.localai          # terminal 1: gateway :8001
python3 -m src.cli --mode local # terminal 2: MVP qua Local AI
```

Chi tiết (quality gate, LoRA tri thức xưng hô, thống kê chi phí):
**`docs/local_ai_guide.md`**.

### Cấu trúc

```
src/
  app.py                # Streamlit UI: đọc truyện + inspect 4 tầng + C0/C1 + số liệu
  chapter.py            # ChapterRunner: điều phối Tier 1->4 -> dịch -> guardrails
  cli.py                # chạy offline/toàn chapter, xuất results JSON (--mode offline|live|local)
  data_model.py         # dataclass dùng chung
  metrics.py            # Kendall τ, pronoun C0/C1, guardrail, flashback P/R/F1, p50/p95
  guardrails.py         # Bước 7: độ dài / glossary / nhất quán đại từ
  tiers/
    t1_layout.py        # thứ tự đọc: phân cụm panel + RTL (τ = 0.94 trên 10 trang)
    t2_speaker.py       # người nói: annotation + rule Yakuwarigo (bằng chứng giới tính)
    t3_drpg.py          # DRPG + đóng băng hồi tưởng + push/pop ngăn xếp ngữ cảnh
    t4_buffer.py        # FIFO k + tóm tắt dài hạn + truy xuất đồ thị con
    gutter.py           # bộ dò gutter A+C + cue lời thoại thời gian
  mt/
    translate_mock.py   # offline-deterministic (gold + giả lập C0)
    translate_api.py    # adapter API tương thích OpenAI (đọc .env)
  localai/              # Local AI Gateway: local-first + fallback + train LoRA
    gateway.py          #   server FastAPI tương thích OpenAI (:8001)
    router.py           #   định tuyến local → quality gate → API ngoài
    quality.py          #   7 kiểm tra chất lượng bản dịch
    train/build_dataset.py  # sinh dữ liệu LoRA TÁI DÙNG prompt pipeline thật
dataset/
  annotations_mvp.json  # ground truth + speaker/quan hệ/flashback do nhóm gán
  ground_truth_benchmark.json, *.jpg
  lora/                 # dữ liệu huấn luyện sinh từ build_dataset.py
tests/                  # 121 test (36 cho Local AI: chạy không cần model)
results/                # báo cáo chạy CLI (mvp_offline_run.json, localai_gateway_log.jsonl)
docs/mvp_finetune_log.md  # nhật ký chi tiết mọi finetune/tinh chỉnh từ công cụ có sẵn
docs/local_ai_guide.md    # hướng dẫn Local AI: cài đặt, fallback, LoRA
scripts/build_annotations.py  # tái sinh annotations_mvp.json
scripts/setup_local_ai.sh     # cài Ollama + model (lần đầu)
scripts/train_lora.sh         # LoRA mlx-lm + fuse (Apple Silicon)
```

### Minh bạch về mức hiện thực

- Tier 1-2 dùng annotation thay mô hình thị giác (quyết định scoping Plan C);
  trọng tâm AI nằm ở Tier 3-4 + prompt dịch.
- Không fine-tune trọng số mô hình nào trong MVP: chi tiết đầy đủ trong
  `docs/mvp_finetune_log.md` (kể cả mọi tham số đã tinh chỉnh và số đo trước/sau).

---

## Quản lý xưng hô & Hồi tưởng (Address Terms & Flashbacks MVP)

Tài liệu chi tiết về thuật toán điểm hồi tưởng, cổng thời gian cô lập quá khứ và bộ ánh xạ xưng hô (Algorithm 2B):
**[`docs/address_flashback_mvp.md`](docs/address_flashback_mvp.md)**

Hai lệnh chính:

```bash
# 1) Đánh giá đa trục 3 cấu hình trên 2 chương (demo & nyan)
.venv/bin/python scripts/address_flashback_eval.py

# 2) Chạy pipeline CLI trên chương demo (Kenta)
.venv/bin/python -m src.cli --annotations dataset/demo_flashback/annotations.json --out results/demo_run.json
```
