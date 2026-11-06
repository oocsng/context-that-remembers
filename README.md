# Realtime Manga Translator

A real-time in-browser Japanese-to-Vietnamese manga translation system powered by a Chrome Extension and vision/language AI models.

Course project for **Computational Thinking** (Generation of Miracles - Team 2).

Tham khảo repository về manga-ocr: https://github.com/kha-white/manga-ocr/tree/master

---

## MVP Prototype (Plan C) — pipeline 4 tầng quản lý ngữ cảnh

**Streamlit simulation** theo `docs/ke_hoach_tong_the_CSC10014.md` (Plan C):
Tier 1 thứ tự đọc → Tier 2 người nói → Tier 3 DRPG + hồi tưởng → Tier 4 FIFO/tóm
tắt → dịch → guardrails, chạy offline không cần mạng trên 10 trang Manga109 có
sẵn trong `dataset/`.

### Chạy nhanh

```bash
pip install -r requirements.txt

# 1) UI demo (khuyên dùng khi bảo vệ — không cần mạng)
streamlit run src/app.py

# 2) Chạy headless toàn chapter + xuất báo cáo results/mvp_offline_run.json
python3 -m src.cli            # thử: --k 8 | --k 20 để quét FIFO

# 3) Unit test 4 tầng + Local AI (48 test, không cần model/mạng)
python3 -m pytest tests/ -q
```

### Chế độ Live API (tùy chọn)

```bash
cp .env.example .env   # điền MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL
streamlit run src/app.py   # chọn "Live API" ở thanh bên
```

### Local AI — dịch trên máy, chỉ fallback API ngoài khi rớt cổng chất lượng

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
  localai/              # ⭐ Local AI Gateway: local-first + fallback + train LoRA
    gateway.py          #   server FastAPI tương thích OpenAI (:8001)
    router.py           #   định tuyến local → quality gate → API ngoài
    quality.py          #   7 kiểm tra chất lượng bản dịch
    train/build_dataset.py  # sinh dữ liệu LoRA TÁI DÙNG prompt pipeline thật
dataset/
  annotations_mvp.json  # ground truth + speaker/quan hệ/flashback do nhóm gán
  ground_truth_benchmark.json, *.jpg
  lora/                 # dữ liệu huấn luyện sinh từ build_dataset.py
tests/                  # 48 unit test (36 cho Local AI — chạy không cần model)
results/                # báo cáo chạy CLI (mvp_offline_run.json, localai_gateway_log.jsonl)
docs/mvp_finetune_log.md  # ⭐ nhật ký chi tiết mọi finetune/tinh chỉnh từ công cụ có sẵn
docs/local_ai_guide.md    # ⭐ hướng dẫn Local AI: cài đặt, fallback, LoRA
scripts/build_annotations.py  # tái sinh annotations_mvp.json
scripts/setup_local_ai.sh     # cài Ollama + model (lần đầu)
scripts/train_lora.sh         # LoRA mlx-lm + fuse (Apple Silicon)
```

### Minh bạch về mức hiện thực

- Tier 1–2 dùng annotation thay mô hình thị giác (quyết định scoping Plan C);
  trọng tâm AI nằm ở Tier 3–4 + prompt dịch.
- Không fine-tune trọng số mô hình nào trong MVP — chi tiết đầy đủ trong
  `docs/mvp_finetune_log.md` (kể cả mọi tham số đã tinh chỉnh và số đo trước/sau).

---

## Quản lý xưng hô & Hồi tưởng (Address Terms & Flashbacks MVP)

Tài liệu chi tiết về thuật toán điểm hồi tưởng, cổng thời gian cô lập quá khứ và bộ ánh xạ xưng hô (Algorithm 2B):
👉 **[`docs/address_flashback_mvp.md`](docs/address_flashback_mvp.md)**

Hai lệnh chính:

```bash
# 1) Đánh giá đa trục 3 cấu hình trên 2 chương (demo & nyan)
.venv/bin/python scripts/address_flashback_eval.py

# 2) Chạy pipeline CLI trên chương demo (Kenta)
.venv/bin/python -m src.cli --annotations dataset/demo_flashback/annotations.json --out results/demo_run.json
```
