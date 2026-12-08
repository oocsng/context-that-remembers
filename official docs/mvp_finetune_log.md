# Nhật ký Finetune / Tinh chỉnh MVP từ công cụ có sẵn

> **Phạm vi:** MVP prototype Plan C (mốc C1–C3) — pipeline 4 tầng quản lý ngữ cảnh
> cho dịch manga Nhật–Việt, chạy offline-deterministic trên 10 trang Manga109
> (81 bóng thoại) có sẵn trong repo.
> **Ngày:** 26/10/2026 · **Người ghi:** trợ lý của nhóm Generation of Miracles
> **Cách tái lập mọi số liệu trong tài liệu này:**
> `python3 -m pytest tests/ -q` · `python3 -m src.cli` (xuất `results/mvp_offline_run.json`) · `python -m src.web`

---

## 0. Nguyên tắc minh bạch — ba mức "đụng vào công cụ có sẵn"

Nhóm phân biệt rõ ba mức để không dùng từ "finetune" sai ý nghĩa (đúng chính sách
AI tool của môn học — mọi nhận định đều truy về nguồn được):

| Mức | Định nghĩa | Có trong MVP này? |
|---|---|---|
| **M1 — Dùng nguyên trạng (as-is)** | Gọi thư viện/mô hình/benchmark đúng như tác giả cung cấp, không đổi gì | ✅ Manga109 annotations gốc, ảnh JPEG gốc |
| **M2 — Tinh chỉnh kỹ thuật (adaptation / tuning)** | Viết lại thuật toán theo mô tả, chỉnh ngưỡng/tham số/hậu xử lý, thay đầu vào-đầu ra, viết lại prompt | ✅ **Phần lớn các mục dưới** — đây là "finetune" thực sự của MVP |
| **M3 — Fine-tune trọng số mô hình (training)** | Huấn luyện tiếp trọng số (LoRA, SFT…) | ❌ **Chưa làm trong MVP.** Toàn bộ thí nghiệm Qwen2.5-1.5B trước đó cũng chạy zero-shot không fine-tune (proposal mục 4.3.3, Bảng 6). Kế hoạch M3 nằm ở mục 6 |

Tất cả các quyết định M2 đều có **bằng chứng trong code (file + hằng số)** và
**số đo trước/sau** khi áp dụng.

---

## 1. Bảng tổng công cụ có sẵn ↔ cách MVP sử dụng

| Công cụ/Nghiên cứu gốc | Vai trò gốc | MVP dùng thế nào | Mức |
|---|---|---|---|
| Manga109 (Matsui et al., MTAP 2017; Aizawa et al., IEEE MultiMedia 2020) | Bộ dữ liệu 109 tập truyện có nhãn bbox | 10 trang + ground truth bbox/OCR có sẵn trong `dataset/`; **bổ sung** nhãn speaker/quan hệ/flashback bằng tay (mục 2.2) | M1 + M2 |
| `manga-ocr` (kha-white) | OCR chữ manga | **Chưa chạy trong MVP** — dùng `ja_ocr_truth` của annotation thay OCR (Tier 1–2 là mức mô phỏng theo Plan C) | — |
| `comic-text-detector` | Phát hiện bong bóng thoại | Như trên — bbox có sẵn từ annotation | — |
| Manga109Dialog (Li, Aizawa & Matsui, ICME 2024; Sakurai et al.) | Gán người nói bằng Scene Graph Generation, Accuracy >75% | **Chưa chạy** — thay bằng nhãn tay + rule Yakuwarigo tự xây (mục 2.2) | M2 |
| Magiv2 (Sachdeva & Zisserman, CVPR/ACCV 2024) | Liên kết đuôi thoại + Character Bank | Chưa dùng (yêu cầu ảnh mẫu nhân vật); note trong Improvement | — |
| Hinami et al. (AAAI 2021) — reading order trên OpenMantra | Thứ tự đọc theo bố cục khung | **Tham khảo tư duy panel-first**; tự cài thuật toán phân cụm panel (mục 2.1) | M2 |
| Đề xuất riêng của nhóm (proposal mục 4.3.3, Bảng 7): bộ dò gutter A + C trên Manga109 | Phát hiện nền ngoài khung tối | **Cài đặt lại từ mô tả + sửa lỗi logic XY-cut gốc** (mục 2.3 — thích nghi quan trọng nhất) | M2 |
| CoD Summarization trong Context-Informed Machine Translation of Manga (Lippmann et al., COLING 2025) | Nén lịch sử trang thành tóm tắt giàu thực thể | **Placeholder quy tắc trích xuất** thay LLM (mục 2.4); giữ nguyên tắc "chi tiết ngữ dụng nằm trong DRPG, không phụ thuộc tóm tắt" | M2 |
| LLM API (DeepSeek / Gemini / Qwen — theo lộ trình chốt 12/10) | Sinh bản dịch | Adapter tương thích OpenAI trong `src/mt/translate_api.py`; **system prompt mở rộng** từ đặc tả sẵn (mục 2.5) | M2 |
| Chuẩn đo: Kendall τ (reading order), P/R/F1 | Thước đo học thuật | Tự cài thuần Python (`src/tiers/t1_layout.py`, `src/metrics.py`) | M1 |
| FastAPI + React | Khung UI mô phỏng | API mỏng `src/web/` và giao diện `web/`, không đổi pipeline | M1 |

---

## 2. Chi tiết từng chỗ tinh chỉnh (có bằng chứng + số đo)

### 2.1 Tier 1 — Thuật toán thứ tự đọc: từ sort 1 dòng → phân cụm panel

**Gốc:** `scripts/mock_pipeline_test.py` (script mô phỏng cũ của nhóm) sort toàn
trang bằng `sorted(key=lambda x: (-x.bbox[0], x.bbox[1]))` — một dòng, không biết
ranh giới panel.

**Vấn đề đo được:** trên 10 trang có nhãn, cách sort này chỉ đạt **Kendall τ
trung bình 0.575** — sai sớm ở mọi trang có panel so le (panel dưới bắt đầu cao
hơn bên trái) vì toạ độ x lấn hàng.

**Tinh chỉnh (toàn bộ trong `src/tiers/t1_layout.py`):**
1. **Phân cụm panel theo giao đoạn dọc** (single-linkage): hộp nhập cụm khi giao
   đoạn dọc ≥ 30% chiều cao nhỏ hơn — hằng số `OVERLAP_MIN_FRAC = 0.30`
   (`t1_layout.py:18`), chọn bằng cách đối chiếu thứ tự đọc do người gán trên 10
   trang: ngưỡng 0.2 gộp sát hàng quá (β thấp), 0.4 tách panel liền mạch ra.
2. **Quy tắc cột chú thích mép (margin column)**: hộp cao > 50% trang và hẹp
   < 15% trang (`MARGIN_COL_H_FRAC/MARGIN_COL_W_FRAC`, `t1_layout.py:16-17`) là
   cột tác giả chạy dọc mép — được tách khỏi phân cụm và chèn theo **tung độ tâm**
   vào dòng chảy panel. Thêm quy tắc này vì trang MN109-02 có cột tác giả cao
   813px bị sort tràn lên đầu trang.
3. Trong cụm: sort phải-sang-trái theo -tâm_x (hỗ trợ tham số LTR cho mở rộng).

**Kết quả đo:** τ trung bình **0.575 → 0.9408** trên cùng 10 trang
(`results/mvp_offline_run.json`, key `kendall_tau`).

**Thất bại còn lại (ghi trung thực):** MN109-07 τ = 0.667 và MN109-03 τ = 0.818 —
người gán đọc 5 bóng thoại trải trên 2 "hàng" hình học như MỘT panel liên tục
(xuất hiện trong khung cảnh rộng); phân cụm thuần hình học không biết ranh giới
khung vẽ thật. Hướng sửa trong Improvement: dùng nhãn panel của Manga109 /
phân đoạn khung (Xie et al., CVPR 2025) thay phân cụm heuristic — đúng thiết kế
"panel-first DAG" của Plan B.

### 2.2 Tier 2 — Người nói: annotation tay + rule Yakuwarigo tự xây

**Gốc dự kiến:** Manga109Dialog (SGG) + Magiv2 (đuôi thoại) — chưa thể cài trong
mốc C1 vì cần chạy model thị giác nặng.

**Thay thế trong MVP + tinh chỉnh:**
- `scripts/build_annotations.py` (đã xoá, xem commit `008e20f`) gán tay (speaker, addressee, confidence) cho cả
  81 bóng thoại → `dataset/Manga109/annotations_mvp.json`. Confidence 0.5–0.6 cho các bóng
  mờ nghĩa ("...", "!"). Đây là **đầu vào giả lập của Tier 2**, không phải kết quả mô hình.
- **Bộ quy tắc Yakuwarigo tự viết** (`src/tiers/t2_speaker.py`): 5 mẫu tự xưng
  (あたし/私/僕/俺/わし) + 4 nhóm trợ từ cuối câu (わ・かしら / ぜ・ぞ・だろ /
  じゃろ・わい / ですわ / ニャ). **Thích nghi so với mô tả proposal:** Yakuwarigo
  không được dùng để ĐOÁN người nói, mà chỉ làm **bằng chứng giới tính** cho hồ sơ
  thực thể — `infer_gender_evidence()` trả về (giới tính, nguồn) và Tier 3 chỉ ghi
  khi hồ sơ còn trống. Kết quả: Nora Boss (俺) → M, Nana (あたし) → F, còn sen/gaasan
  giữ `gender=None` vì không có bằng chứng — đúng chính sách "chỉ ghi khi có bằng
  chứng" của proposal mục 4.3.1.
- **Chính sách nhân vật lạ** (đối chiếu triết lý lộ trình 12/10): hai thực thể
  `girl`/`boy` của trang SL-01 **cố tình không seed** — Tier 3 tự tạo hồ sơ
  `provisional`, không đoán giới tính, không bịa cặp xưng hô; guardrail ghi
  "quan hệ chưa chốt — không ép đại từ". Event tương ứng: `T3 NEW-ENTITY girl (SL-01)`.

### 2.3 Bộ dò gutter — thích nghi quan trọng nhất của MVP (sửa lỗi logic gốc)

**Gốc:** mô tả thí nghiệm trong proposal (Bảng 7): bộ dò A (viền 4% mép tối,
ngưỡng > 0.3) + bộ dò C (XY-cut, "diện tích gutter tối / tổng diện tích gutter",
ngưỡng > 0.5), tổ hợp A+C đạt F1 = 0.68 trên Manga109 chế độ nhanh.

**Lỗi logic phát hiện khi cài lại:** XY-cut chuẩn **tìm dải TRẮNG làm chỗ cắt** —
nghĩa là gutter đen (chính là thứ cần phát hiện!) không bao giờ xuất hiện trong
tập "gutter" mà bộ dò C đo. Đây là lỗi mô tả-giải-mã giữa thí nghiệm gốc và cách
cài trung chuyển; nếu cài máy móc, C luôn ≈ 0 trên trang hồi tưởng đen.

**Tinh chỉnh (`src/tiers/gutter.py`):**
1. Bộ dò C cài lại thành **dải phân cách đồng nhất**: dải hàng/cột được tính là
   gutter khi ≥ 90% pixel **cùng một lớp** (tối hoặc trắng — `UNIFORM_FRAC = 0.90`,
   `gutter.py:32`) **và** nằm **giữa hai khối có mực** (bounded-both-sides, hàm
   `_axis_gutter_areas`). C = diện tích dải tối / tổng diện tích dải phân cách.
   Điều kiện "giữa hai khối có mực" chống việc nền trắng vô hạn bị tính là gutter.
2. Giữ nguyên 2 ngưỡng gốc từ proposal: `TAU_A = 0.30`, `TAU_C = 0.50`
   (`gutter.py:27-28`); cờ đen = A > τ_A **VÀ** C > τ_C.
3. Giữ nguyên quyết định thiết kế "không kết luận hồi tưởng chỉ từ độ sáng":
   cờ đen chỉ là MỘT tín hiệu; tín hiệu thứ hai là **cue lời thoại** — regex
   tự xây (`TIME_CUE_PATTERNS`: 数年前, 〜年前, 昔, あの頃, 当時, 思い出…) quét
   text OCR của trang.
4. **Hằng số làm mượt thoát hồi tưởng** `EXIT_GRACE_DEFAULT = 2` trang
   (`src/chapter.py:23`): vào flashback khi có tín hiệu, chỉ thoát khi hết tín
   hiệu quá 2 trang liên tiếp — theo quy ước "làm mượt hai trang liền nhau" của
   proposal. Trên bộ 10 trang: trang 06 có cue "数年前のお話" → PUSH; 07–08 không
   lặp cue nhưng chưa quá 2 trang → giữ trạng thái; SL-01 đổi series → POP + reset.

**Kết quả đo:**
- 10 trang Manga109-thật: A = 0.005–0.102, C = 0.000 → **cờ đen tắt toàn bộ** —
  arc hồi tưởng 06–08 của bộ truyện này dùng cue lời thoại, không dùng gutter đen.
  Phát hiện flashback trên 10 trang: **P = R = F1 = 1.0** (3/3 trang nhãn flashback
  đúng; 0 báo sai). Quy mô nhỏ, không suy ra đại trà. **Đã thay bằng số đo trên 200
  trang ở mục 2.3b; không dùng con số 1.0 này trong báo cáo.**

### 2.3b Tinh chỉnh Thuật toán 1 trên 200 trang Manga109 (12/2026)

Bộ `flashback_gold.json` (5 bộ × 40 trang, 55 trang hồi tưởng) đã đủ nhãn `is_narration`
và `time`. Chạy offline, luật cũ báo nhầm **67/145 trang hiện tại** là hồi tưởng
(P 0.33, R 0.60, F1 0.43). Hai thay đổi trong `src/tiers/flashback_score.py`:

1. Từ chỉ quá khứ **mơ hồ** trong lời dẫn (昔, あの日, その日, 思い出, かつて…) chỉ còn
   **+2** (cần thêm một tín hiệu nữa mới vào hồi tưởng); từ **nêu khoảng cách thời gian**
   (〜年前, 数年前, 当時) giữ **+3** (`W_NARRATION_LOOKBACK_VAGUE`, `EXPLICIT_LOOKBACK`).
2. Điểm thoát thêm **+1** khi trang trắng không còn từ chỉ quá khứ nào
   (`W_EXIT_NO_LOOKBACK`): vào bằng trang tối thì ra ở trang trắng đầu tiên không nhắc quá khứ.

Kết quả: báo nhầm 67 → **16**, P 0.33 → **0.65**, R 0.60 → **0.55**, F1 0.43 → **0.59**.
Chọn luật trên 4 bộ và thử trên bộ thứ 5 (lần lượt từng bộ): P 0.47, R 0.55, F1 0.50,
nên một phần cải thiện là khớp riêng với bộ này. Chi tiết, bảng theo từng bộ và giới hạn:
`official docs/Flashback_Algorithm_Changes.pdf`.
- Unit test ảnh tổng hợp (`tests/test_guardrails_gutter.py`): trang 2×2 panel có
  viền + gutter đen → A = 0.96, C > 0.5, cờ BẬT; trang đối chứng trắng → cờ tắt.
  Nghĩa là **đường gutter đen hoạt động thật**, còn dữ liệu demo chỉ tình cờ
  không có gutter đen.

### 2.4 Tier 3 + Tier 4 — DRPG, FIFO, tóm tắt: cài từ đặc tả, điều chỉnh ở chính sách cập nhật

**DRPG (`src/tiers/t3_drpg.py`)** — schema cạnh đúng Bảng 4 proposal
(self/target/third_person_ref/politeness/transient_mood/state_version/evidence).
Ba chỗ tinh chỉnh/ra quyết định khi cài:
1. **Đóng băng + rollback:** vào flashback thì `push_snapshot()` chép sâu toàn bộ
   cạnh; cập nhật trong flashback KHÔNG được ghi đè thuộc tính cạnh đã có (chỉ
   cạnh mới được tạo, gắn `state_version = "flashback:<page>"`); khi POP, các cạnh
   cũ được **phục hồi nguyên trạng** từ snapshot (kèm evidence `pop-restore:<page>`),
   cạnh sinh trong flashback được GIỮ nhưng vẫn mang nhãn thời gian quá khứ —
   vì đó là kiến thức quá khứ hữu ích, không phải nhiễu. (Đề án chỉ nói "tải bản
   chụp quá khứ / giải phóng trạng thái hiện tại" — cách cài này là diễn giải cụ
   thể của nhóm, đã unit test `test_flashback_freeze_and_pop_restores_edge`.)
2. **Sự kiện Biến thiên Trạng thái Quan hệ** (điều kiện duy nhất được đổi cặp xưng
   hô cố định): MVP **chưa có bộ phát hiện** — mọi thay đổi pronoun đều bị chặn;
   `transient_mood` thì được phép đổi. An toàn theo hướng bảo thủ.
3. **Reset khi đổi series:** `ChapterRunner._maybe_reset` phát hiện `source_title`
   đổi → POP (nếu đang flashback) → dựng lại DRPG từ seed + FIFO rỗng. Đây là
   hành vi "đổi bộ truyện" không có trong đề án — thêm để demo SL-01 không bị
   "kế thừa" quan hệ của truyện trước.

**Tier 4 (`src/tiers/t4_buffer.py`):**
1. **k chưa chốt** — đúng quyết định của proposal: `k` là tham số constructor
   (mặc định 12), chỉnh được bằng CLI `--k` và ô trượt k trong Cài đặt của giao diện web; quét lưới giá trị
   thuộc Plan D. Với k = 12 trên 81 đơn vị nội dung: FIFO đầy và nén tóm tắt ở
   mọi trang từ MN109-03 trở đi (event `T4 EVICT n đơn vị…`).
2. **Tệp tóm tắt = quy tắc trích xuất** (bullet giàu thực thể: nhân vật hoạt động
   + diễn tiến, giới hạn `MAX_SUMMARY_CHARS = 1600` ký tự giữ phần cuối). Đây là
   **placeholder trung thực** cho CoD Summarization của Context-Informed Machine
   Translation of Manga (Lippmann et al., COLING 2025) — bản LLM chỉ thay được ở
   chế độ live; nguyên tắc "chi tiết ngữ dụng nằm trong DRPG, không bị mất khi
   nén" giữ nguyên vì đúng thiết kế.
3. **Truy xuất đồ thị con:** thẻ nhân vật (chỉ người có mặt trên trang + người
   bị nhắc tên), cạnh DRPG liên quan, 6 đơn vị gần nhất (`RECENT_UNITS = 6`) —
   nhập vào prompt qua `ContextPack.render_prompt_block()`.

### 2.5 Prompt dịch — system prompt gốc + 2 quy tắc mới + khối ngữ cảnh 4 tầng

**Gốc:** `docs/context_translator_spec.md` mục 3 (5 quy tắc + JSON schema).

**Tinh chỉnh (`src/mt/translate_api.py::SYSTEM_PROMPT`):**
- Thêm quy tắc 5: khi `[TIME] flashback` → dùng thì quá khứ/giọng hồi tưởng,
  KHÔNG đổi cách xưng hô hiện tại của nhân vật (nối với cơ chế Tier 3).
- Thêm quy tắc 6: quan hệ chưa chốt → không bịa cặp xưng hô thân mật, dùng cách
  gọi trung tính + ghi chú (nối với chính sách nhân vật lạ).
- Thêm khối ngữ cảnh có cấu trúc do Tier 4 sinh: `[TIME]`, `[TOM_TAT_TRUOC_DO]`,
  `[NHAN_VAT_TREN_TRANG]`, `[QUAN_HE_XUNG_HO]`, `[THOAI_GAN_DAY]`, `[CANH_BAO]`.
- Tham số sinh: `temperature = 0.3` (dịch cần ổn định, không sáng tạo).
- Chống sập: `_extract_json()` bóc khối JSON đầu tiên khi model trả lời kèm markdown.

### 2.6 Guardrails — hằng số được đo lại trên dữ liệu thật + 2 sửa logic

**Gốc:** `scripts/mock_pipeline_test.py` ước "số ký tự vừa bong bóng = diện tích/800".

**Tinh chỉnh (`src/guardrails.py`):**
1. **`AREA_PER_CHAR: 800 → 300`** (`guardrails.py:15`). Lý do có số: hằng số 800
   được ước trên hộp giả lập của script cũ; trên 81 bóng thật (trang 827×1170,
   font Việt ~20px, dòng cách ~28px, rộng ký tự ~11px → ~308 px²/ký tự khi render
   ngang tiếng Việt), ngưỡng 800 phạt 58/81 bóng (71.6%) kể cả nhiều câu ngắn
   hoàn toàn vừa; ngưỡng 300 phạt 37/81 (45.7%) — các trường hợp còn lại đúng là
   câu dài so với bong bóng nhỏ (ví dụ MN109-03 b03: 53 ký tự trong hộp 80×161px).
2. **Pronoun check tôn trọng pro-drop:** chỉ báo lỗi khi bản dịch *có dùng* đại từ
   ngôi 1/2 mà lệch cặp chốt từ DRPG; câu tỉnh lược chủ ngữ (hợp lệ trong tiếng
   Nhật/Việt) không bị phạt. Từ vựng đại từ `PRONOUN_VOCAB` (`guardrails.py:20`).
3. **Khớp token theo ranh giới từ** (`contains_token`, regex lookaround chữ
   Việt): "ta" không match trong "tan biến"/"bắt"; glossary so không phân biệt
   hoa thường ("Gaasan" khớp "gaasan").
4. **Chữ Nhật/Trung còn sót trong bản dịch** (5/12/2026, `guardrails.py` +
   `translate_api.py`): `JA_CHARS` không còn tính `ー` và `・` là chữ Nhật (trước đó
   mọi dòng kéo dài âm như "Hiroyaーー" bị hỏi lại 2 lần vô ích rồi vẫn giữ). Kana còn
   sót sau 2 lượt hỏi lại bị cắt (`drop_stray_kana`); kanji không cắt được nên
   guardrail báo "CÒN CHỮ NHẬT: ...". Số đo: trên cache demo 10 bộ, 4 dòng kana
   sót (Burari) và 1 dòng kanji (rasetugari-029-07 trong bản đánh giá) trước khi sửa;
   sau khi sửa và dịch lại 3 trang, cache không còn dòng nào chứa chữ Nhật.
5. **Bong bóng nhãn gộp trong bản web** (`src/web/series.py`, `SPLIT_BALLOONS`):
   OpenMantra gộp câu chạy qua hai bong bóng vào một nhãn một hộp
   (`tojime_no_siora-008-02`); bản web tách thành `-008-02` và `-008-02b` để bong
   bóng thứ hai được dịch và xoá chữ. Nhãn chấm điểm và chương dùng cho lượt đánh
   giá không đổi. Phát hiện đã lưu của 214 trang OpenMantra: 1.532/1.593 hộp chữ nằm trong bong bóng
   tìm được. Quét OCR cả 414 trang: khoảng 4 chỗ thoại không có nhãn ở OpenMantra; bộ tải lên không phụ thuộc nhãn.

### 2.7 Bản dịch offline (mock) — cơ chế giả lập C0/C1 ghi rõ để không hiểu nhầm

- `vi_c1` = bản gold do nhóm chuẩn bị trong annotation (Tier 3–4 cung cấp cặp
  xưng hô/mốc thời gian hiển thị trong UI).
- `vi_c0` = **giả lập**: `neutralize_pronouns()` trung hòa cặp xưng hô chốt thành
  "tôi/bạn" (regex không phân biệt hoa thường — sửa lỗi "Mày" viết hoa lọt sót).
- Số đo trên 10 trang: trong 14 bóng có cạnh DRPG, 3 câu bản dịch thực sự dùng
  đại từ — C1 đúng **3/3 (100%)**, C0 **0/3**. **Đây là số của cơ chế guardrail,
  không phải chất lượng mô hình dịch.** Số C0/C1 mô hình thật đã có từ thí điểm
  Qwen2.5-1.5B (Bảng 6 proposal: phân loại thời gian tự sự đúng 5/8 → 6/8) và sẽ
  đo lại bằng chế độ live API.

### 2.8 Dữ liệu & annotation thêm vào dataset có sẵn

- `dataset/Manga109/annotations_mvp.json` sinh bởi `scripts/build_annotations.py` (đã xoá, xem commit `008e20f`) (chạy
  lại được): 81 nhãn speaker/addressee/confidence, 8 hồ sơ nhân vật, 7 cạnh quan
  hệ seed với cặp xưng hô Việt (theo ngôn ngữ truyện: sen–Nana "tao–mày khi cáu /
  tớ–sen ơi", Nora Boss "ta–loài người", bầy mèo "bọn em–đại ca"…), glossary 8 từ,
  nhãn `is_flashback_truth` cho 3 trang 06–08.
- `is_flashback_truth` **chỉ** dùng để tính P/R/F1 — pipeline không đọc (đã kiểm
  tra: hàm `flashback_prf` trong `src/metrics.py` là nơi duy nhất truy cập).

---

## 3. Bảng tham số đã tinh chỉnh (tra nhanh)

| Tham số | Giá trị | File:vị trí | Nguồn gốc giá trị |
|---|---|---|---|
| `OVERLAP_MIN_FRAC` | 0.30 | `src/tiers/t1_layout.py:18` | Đối chiếu nhãn người gán trên 10 trang |
| `MARGIN_COL_H_FRAC / W_FRAC` | 0.50 / 0.15 | `t1_layout.py:16-17` | Cột tác giả trang MN109-02 (cao 813px, rộng 37px) |
| `TAU_A` / `TAU_C` | 0.30 / 0.50 | `src/tiers/gutter.py:27-28` | Giữ nguyên từ Bảng 7 proposal |
| `UNIFORM_FRAC` | 0.90 | `gutter.py:32` | Mới — do cách cài lại bộ dò C (mục 2.3) |
| `DARK_THR` / `WHITE_THR` | 100 / 200 (trên 255) | `gutter.py:29-30` | Theo nhãn thay thế của thí nghiệm gốc (median sáng < 100) |
| `EXIT_GRACE_DEFAULT` | 2 trang | `src/chapter.py:23` | Quy ước làm mượt 2 trang của proposal; khớp nhãn 06–08; giữ nguyên khi tinh chỉnh 200 trang (3 trang chỉ hơn 2 trang đúng) |
| `W_NARRATION_LOOKBACK` / `_VAGUE` | 3 / 2 | `src/tiers/flashback_score.py` | Tinh chỉnh trên 200 trang Manga109 (mục 2.3b) |
| `W_EXIT_NO_LOOKBACK` | 1 | `flashback_score.py` | Mới, đối xứng với −1 khi vào (mục 2.3b) |
| FIFO `k` | 12 (mặc định, chưa chốt) | `src/chapter.py:46` | Proposal mục 4.4 — để quét thực nghiệm |
| `RECENT_UNITS` | 6 | `src/tiers/t4_buffer.py` | Cân bằng token prompt vs ngữ cảnh gần |
| `MAX_SUMMARY_CHARS` | 1600 | `t4_buffer.py:19` | Ngân sách token ~400 token cho tóm tắt |
| `AREA_PER_CHAR` | 300 px²/ký tự | `src/guardrails.py:15` | Đo lại trên 81 bóng thật (gốc 800 của script mock) |
| `temperature` (API) | 0.3 | `src/mt/translate_api.py` | Ổn định đầu ra dịch |
| Regex cue thời gian | 13 mẫu | `gutter.py` (`TIME_CUE_PATTERNS`) | 数年前/年前/昔/あの頃/当時/思い出/むかし/その日/あの日/子供の頃/かつて…; chỉ 〜年前 và 当時 tính là "nêu khoảng cách" (+3) |

---

## 4. Kết quả MVP đo được (một lệnh `python3 -m src.cli`)

| Chỉ số | Giá trị | Ghi chú minh bạch |
|---|---|---|
| Kendall τ Tier 1 (ours / baseline naive) | **0.9408** / 0.575 | 10 trang có nhãn; 2 trang yếu: 0.667 (MN109-07), 0.818 (MN109-03) |
| Flashback P / R / F1 | 1.0 / 1.0 / 1.0 | 10 trang, 3 trang nhãn flashback; quy mô nhỏ. **Đã thay:** trên 200 trang là 0.65 / 0.55 / 0.59 (mục 2.3b) |
| Guardrail pass-all | 62.6% | 37/81 cảnh báo đều là TRÀN BONG BÓNG — bản gold chưa tối ưu độ dài; live mode sẽ auto-cô đọng (chưa cài → Improvement) |
| Pronoun C1 / C0-giả-lập | 100% / 0% (3 bóng) | Số của cơ chế, không phải mô hình (mục 2.7) |
| Xưng hô OpenMantra, mô hình thật (có / không ledger) | **45.5% / 3.1%** (reasoning bật); **41.8% / 18.7%** (reasoning tắt) (chấm lại bằng bộ chấm ngày 3/12) (673 dòng). Chỉ tính 72 dòng mà câu Nhật thật sự gọi người nghe: **86.1% / 4.2%** và **86.1% / 68.1%**. Cấu hình cuối (5/12/2026, `deepseek/deepseek-v4.1-flash-1017` qua OpenRouter, reasoning tắt, hai lượt 123 s): **44.3% / 9.1%** (673 dòng), **98.6% / 22.2%** (72 dòng), tự xưng 40.8% / 26.4%, nhất quán 92.9% / 69.2%, tên 93.1% / 100%; 22 dòng hồi tưởng 68.2% / 27.3%. Model cục bộ `qwen/qwen3-vl-4b` (2/12/2026), thêm quy tắc 8 dịch さん/くん thành từ xưng hô: **39.7% / 13.2%** (673 dòng), **83.3% / 37.5%** (72 dòng); trước quy tắc 8: 36.9% / 11.1% và 70.8% / 36.1%. Sau PR #35 (trung bình 3 lượt, chỉ có ledger): 41.1% (673 dòng), **93.5%** (72 dòng), tự xưng 42.5% (trước 35.2%), cùng 3 bộ 472 s thay vì 885 s | 1/12/2026, `anthropic/claude-haiku-5.5`, người nói oracle, 5 bộ; riêng 22 dòng hồi tưởng: 13.6% / 27.3% và 40.9% / 54.5% (bộ dò không bắt được hồi tưởng nào của OpenMantra). Tắt reasoning: cả hai lượt 5.4 phút thay vì khoảng 80. Bảng đầy đủ: docs/evaluation.md |
| Đơn vị nội dung / tệp tóm tắt | 81 đơn vị / 1600 ký tự | FIFO k=12 đầy từ trang 03 |
| Latency p50/p95 mỗi trang (toàn tầng, không gồm API) | ~10–14ms / ~44–60ms | Python thuần trên máy cá nhân |

---

## 5. Những gì MVP KHÔNG làm (để không quá cam kết khi báo cáo)

1. Không chạy OCR/detection/speaker-model thật — Tier 1–2 ở mức annotation
   (quyết định scoping Plan C; trọng tâm AI nằm ở Tier 3–4 + prompt).
2. Không fine-tune trọng số bất kỳ mô hình nào (mục 0, mức M3).
3. Không có extension trình duyệt, không inpainting LaMa (Improvement).
4. C0 trong app là giả lập; số C0/C1 mô hình thật phải chạy Live API hoặc lấy từ
   thí điểm Qwen đã có.
5. Bộ 10 trang không có gutter đen thật — đường gutter đen chỉ được kiểm chứng
   bằng unit test ảnh tổng hợp.

---

## 6. Hướng finetune thật (mức M3 — cho mục Improvement của báo cáo)

1. **Quét k:** `python3 -m src.cli --k 4..40` trên bộ lớn hơn → chọn k theo
   chất lượng dịch + tỷ lệ tràn bóng + token (đúng kế hoạch proposal).
2. **LoRA cho mô hình dịch nhỏ** (Qwen2.5-1.5B hoặc NLLB-200 distilled): dữ liệu
   = cặp (JA, VI-gold) của nhóm + context pack 4 tầng làm điều kiện đầu vào —
   biến MVP thành bộ sinh dữ liệu huấn luyện (cặp DRPG ↔ cặp xưng hô đúng).
3. **Thay tóm tắt quy tắc bằng CoD LLM** (giữ DRPG làm nguồn thật) khi có API ổn định.
4. **Tinh chỉnh `EXIT_GRACE` và `UNIFORM_FRAC`** trên ~200 trang Manga109 có gutter
   theo kế hoạch gán nhãn tay của nhóm (proposal mục 4.3.3).
