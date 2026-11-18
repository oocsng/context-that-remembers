# Hướng dẫn Local AI — Dịch Ja→Vi trên máy, fallback API ngoài khi cần

> **Vấn đề:** MVP đang gọi API ngoài (DeepSeek…) cho MỌI câu thoại → chi phí & phụ thuộc mạng.
> **Giải pháp:** Local AI Gateway — model chạy ngay trên máy (Apple Silicon), API ngoài
> chỉ được gọi khi model cục bộ làm hỏng việc (quyết định bởi bộ cổng chất lượng).

Tổng quan 3 yêu cầu đặt ra và cách đáp ứng:

| Yêu cầu | Cơ chế | Vị trí code |
| :--- | :--- | :--- |
| Phù hợp MVP (prompt 4 tầng, JSON schema, guardrails) | Gateway nói **giao thức OpenAI** như API MVP đang dùng → MVP **không sửa dòng code nào**; prompt/system vẫn là đặc tả `docs/context_translator_spec.md` | `src/localai/gateway.py` |
| Train thêm tri thức ngôn ngữ (xưng hô, glossary) | Pipeline sinh dữ liệu **tái dùng prompt thật** của pipeline + LoRA trên `mlx-lm` (Apple Silicon) | `src/localai/train/`, `scripts/train_lora.sh` |
| Gọi AI ngoài chỉ khi local làm hỏng → giảm chi phí | Local-first → **quality gate** (7 kiểm tra) → mới escalate; mọi quyết định ghi JSONL + thống kê chi phí | `src/localai/router.py`, `quality.py` |

---

## 1. Kiến trúc

```
                 (không đổi code MVP)
  MVP ApiTranslator ──POST /v1/chat/completions──▶ Local AI Gateway (:8001)
                                                      │
                                        ┌─────────────┴───────────────┐
                                        ▼ 1. thử trước                │
                              Ollama / mlx_lm.server                  │
                              qwen2.5:3b-instruct (trên máy)          │
                                        │                             │
                              quality gate (7 kiểm tra)               │
                              ┌─ ĐẠT ──┴─ RỚT ────────────────────────┘
                              ▼                ▼ 2. fallback (tốn tiền)
                        trả về MVP      API ngoài (MVP_API_*)
                                                           │
                                                     trả về MVP
                                         (kèm tag route + lý do rớt cổng)
```

Vì gateway **giữ nguyên giao thức OpenAI**, MVP chỉ đổi 3 biến môi trường
(trong `.env`) là mọi request đổi hướng sang Local AI:

```env
MVP_API_BASE=http://127.0.0.1:8001/v1
MVP_API_KEY=local
MVP_API_MODEL=qwen2.5:3b-instruct
```

Hoặc chạy thẳng `python3 -m src.cli --mode local` (tự trỏ vào gateway).

### Chọn model cục bộ (máy Apple M4 16GB)

| Model | Dung lượng | Nhận xét |
| :--- | :--- | :--- |
| `qwen2.5:3b-instruct` (mặc định) | ~1.9GB | Cân bằng tốc độ/chất lượng Ja–Vi, LoRA nhanh |
| `qwen2.5:7b-instruct` | ~4.7GB | Chất lượng cao hơn, chậm hơn, vẫn vừa 16GB |
| `gemma3:4b` | ~3.3GB | Đa ngữ tốt, tiếng Nhật yếu hơn Qwen một chút |

Qwen được chọn làm mặc định vì (1) dữ liệu huấn luyện Nhật + Việt mạnh, (2) tokenizer
hiểu tốt cả hai tiếng, (3) `mlx-lm` hỗ trợ LoRA đầy đủ cho họ Qwen — khớp tầng train.

---

## 2. Chạy lần đầu (5 phút)

```bash
./scripts/setup_local_ai.sh        # cài Ollama + kéo model + pip deps
python3 -m src.localai             # terminal 1: gateway :8001
python3 -m src.cli --mode local    # terminal 2: MVP dịch qua Local AI
```

Kiểm tra:
- `curl localhost:8001/healthz` — trạng thái local/external.
- `curl localhost:8001/stats` — tỉ lệ local vs escalated + chi phí tiết kiệm.
- Mỗi request ghi 1 dòng vào `results/localai_gateway_log.jsonl`
  (route, lý do rớt cổng, độ trễ local/external).

> **Fallback chỉ hoạt động khi `.env` có key API ngoài** (`MVP_API_*`).
> Chưa điền thì gateway vẫn chạy thuần local — bản dịch rớt cổng được trả kèm cảnh báo.

---

## 3. Bộ cổng chất lượng — khi nào "local làm hỏng"?

`src/localai/quality.py` chạy sau MỖI phản hồi của model cục bộ. Rớt MỘT mục là
đẩy cả request lên API ngoài:

1. **JSON hợp lệ** — đầu ra phải là danh sách `[{bubble_id, translation_vi, ...}]`
   đúng schema đặc tả (model nhỏ hay lỗi này nhất).
2. **Đủ bong bóng** — mọi `bubble_id` trong request phải có trong đáp án.
3. **Việt hoá** — không được sót ký tự Nhật (kana/kanji) trong bản dịch.
4. **Tỷ lệ độ dài** — `len(vi)/len(ja)` ngoài `[0.2, 6.0]` = tràn bong bóng hoặc cụt câu
   (đúng tinh thần Bước 7 — Verification Guardrails).
5. **Không lặp từ** — một từ lặp ≥ 4 lần liên tiếp (dấu hiệu sinh chữ lỗi của model nhỏ).
6. **Glossary** — thuật ngữ JA trong câu gốc phải xuất hiện trong bản dịch.
7. **Tự chấm** — `confidence_score` trung bình < 0.35.

Tinh chỉnh ngưỡng trong `.env` (`LOCALAI_MIN_CONFIDENCE`, `LOCALAI_MAX_LEN_RATIO`…).
Muốn ép so sánh A/B local vs ngoài: đặt tên model là `force-external:<tên>` trong
request — gateway chuyển thẳng ra ngoài (có trong `/v1/models`).

---

## 4. Train thêm tri thức ngôn ngữ (LoRA)

### 4.1. Sinh dữ liệu

```bash
python3 -m src.localai.train.build_dataset --augment
```

Điểm mấu chốt: dữ liệu train **không tự bịa format** — bộ sinh chạy `ChapterRunner`
thật trên `dataset/Manga109/annotations_mvp.json`, ghi lại **đúng chuỗi messages** mà
`ApiTranslator` sẽ gửi (system prompt đặc tả + payload JSON + khối ngữ cảnh 4 tầng
động theo từng trang), rồi ghép nhãn `vi_gold` làm đáp án. LoRA học đúng phân phối
phục vụ → tri thức chuyển thẳng vào pipeline.

Cờ `--augment` bổ sung:
- 12 mẫu **xưng hô** từ bảng ánh xạ đại từ (mục 4 đặc tả + JapaneseVietnamese
  Linguistic Specifics): `お前/俺 → mày-tao`, `先生 + keigo → thầy-em`,
  `貴様 → ngươi-ta`, `兄貴 → anh-em`, `部長 → trưởng phòng-tôi`…
- Mẫu **glossary** ép model dùng đúng thuật ngữ nhóm đã chốt.

Kết quả: `dataset/lora/train.jsonl`, `valid.jsonl` (2 trang cuối làm valid),
`meta.json`. **28 mẫu chỉ đủ demo cơ chế** — muốn model thật sự tiến bộ cần
annotation thêm vài trăm bong bóng (manga109 còn nhiều trang chưa gán nhãn).

### 4.2. Huấn luyện (mlx-lm, Apple Silicon)

```bash
./scripts/train_lora.sh          # ~15–40 phút trên M4, adapter LoRA + fuse
```

Script tự tạo venv riêng `.venv-lora`, tải `mlx-community/Qwen2.5-3B-Instruct-4bit`,
chạy `mlx_lm.lora` trên dữ liệu ở mục 4.1, gộp adapter thành model độc lập
`models/qwen25-manga-vi`.

### 4.3. Đưa model đã học vào gateway

`mlx_lm.server` cũng nói giao thức OpenAI nên gateway không đổi gì:

```bash
python3 -m mlx_lm.server --model models/qwen25-manga-vi --port 8002 &
LOCALAI_LOCAL_BASE=http://127.0.0.1:8002/v1 python3 -m src.localai
```

(Biến `LOCALAI_MODEL` đặt thành tên model đã fuse nếu cần.)

---

## 5. Cấu trúc code

```
src/localai/
  config.py     cấu hình từ env (LOCALAI_*), nạp .env stdlib
  backends.py   client OpenAI-tương-thích (dùng cho local lẫn ngoài)
  quality.py    7 kiểm tra của bộ cổng
  router.py     local-first → gate → fallback; log JSONL + thống kê chi phí
  gateway.py    FastAPI: /v1/chat/completions, /v1/models, /healthz, /stats
  __main__.py   chạy gateway
  train/build_dataset.py   sinh dữ liệu LoRA từ pipeline thật (CaptureTranslator)
scripts/
  setup_local_ai.sh   cài Ollama + model + deps (chạy lần đầu)
  train_lora.sh       LoRA + fuse + hướng dẫn phục hồi
tests/test_localai_*.py   36 test — chạy không cần model (backend giả)
```

Tài liệu liên quan: `docs/pipeline_architecture.md` (9 bước), `docs/context_translator_spec.md`
(prompt & bảng xưng hô), `docs/benchmark_guide.md` (đánh giá).
