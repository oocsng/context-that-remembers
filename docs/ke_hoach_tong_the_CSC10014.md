# Kế hoạch tổng thể đồ án CSC10014 — từ hiện trạng đến nộp bài

> **Dự án:** Smart Manga Reading Assistant — Generation of Miracles
> **Đề bài:** CSC10014 – Project: Smart Virtual Assistant System (8 trang, kèm rubric)
> **Ngày lập:** 26/10/2026 · **Lập bởi:** trợ lý của nhóm, duyệt bởi trưởng nhóm Châu Tiến Phát

---

## 0. Kết luận nhanh (TL;DR)

1. **Đề tài hợp lệ, không cần đổi hướng.** Đề bài cho phép nhóm tự chọn chức năng của "virtual assistant"; mục *Content & Communication Assistant → Translation & Proofreading* phủ trực tiếp đề tài manga Nhật–Việt. Phase 1 Report đã đặt tên đúng khung này từ tuần 1–2.
2. **Nhóm đang dẫn trước về phân tích – thiết kế, nhưng đang thiếu đúng 3 hạng mục chiếm 55% điểm:** Implementation/Simulation (25%), Algorithm Design & Representation (20%), Testing & Improvement (10%). Hiện mới có 2 script mô phỏng console với dữ liệu cứng — chưa phải "fully working prototype with clear AI model integration" như mức Excellent.
3. **Thời gian còn ~6 tuần (tuần 6–11)** nếu học kỳ bắt đầu 21/9 (cần xác nhận lại mốc tuần với giảng viên). Theo lịch môn, tuần 6–7 là giai đoạn prototype — bắt đầu ngay tuần này.
4. Cần làm 6 kế hoạch thành phần (A–F, chi tiết mục 2–7), tóm tắt lịch ở mục 9, phân công 5 người ở mục 8.

---

## 1. Đối chiếu rubric ↔ hiện trạng ↔ khoảng trống

| Tiêu chí (rubric) | Trọng số | Hiện trạng đã có | Còn thiếu để đạt 9–10 | Kế hoạch |
|---|---|---|---|---|
| Problem Analysis | 10% | ✅ Phase 1 Report (bối cảnh, KPI, in/out spec, use cases UC-01..03, scoping) | Gần đủ; chỉ cần rà lại tính nhất quán KPI với prototype | A |
| Decomposition & Pattern Recognition | 10% | 🟡 Proposal 4 tầng + pipeline_architecture.md (9 bước) = decomposition rõ; **pattern recognition chưa được viết thành mục riêng** (các "pattern": thứ tự đọc R→L, yakuwarigo, gutter đen, đại từ bị lược) | 1 mục "Pattern Recognition" tường minh: 4–5 pattern phát hiện được + cách hệ thống khai thác | A |
| Abstraction | 10% | 🟡 DRPG (đỉnh = nhân vật, cạnh = quan hệ), đơn vị nội dung k, context stack — bản chất là abstraction tốt | Bảng thuộc tính trừu tượng kiểu ví dụ đề bài (Entity_ID, Relation_Type, Context_Unit, Urgency…) + nêu rõ "bỏ chi tiết gì" | A |
| Algorithm Design & Representation | 20% | 🟡 Mô tả bằng lời trong proposal + 1 sơ đồ mermaid luồng dữ liệu | **Pseudocode chuẩn cho 6–7 thuật toán lõi + flowchart thuật toán + sequence diagram** (đề bài ghi rõ pseudocode & flowcharts) | B |
| Implementation / Simulation | 25% | ❌ mock_pipeline_test.py + benchmark_runner.py (console, dữ liệu cứng) | **Prototype Streamlit chạy được**: nạp trang → Tier 1–4 → dịch (mock hoặc API thật) → hiển thị song ngữ; cấu trúc repo gọn, có README | C |
| Testing & Improvement | 10% | 🟡 Thí điểm Qwen C0/C1 (8 trang tự tạo) + benchmark_guide.md | Ma trận test case (edge cases theo đề), unit test cho Tier 3–4, số đo p50/p95 thật, mục Reflection–Improvement | D |
| Report & Presentation | 15% | 🟡 Proposal 28 trang, slide VI/EN + kịch bản 5 phút (dùng cho bảo vệ proposal) | **Báo cáo cuối GroupID.pdf** viết lại theo khung 7 bước CT (không nộp proposal nghiên cứu nguyên trạng), slide cuối kỳ + demo | E |
| Quy định (không tính điểm riêng nhưng bắt buộc) | — | Logbook có mục họp 07/10/2026 | Logbook cập nhật **hàng tuần** tuần 3→11 + bảng phân công + % đóng góp từng thành viên cho **mọi giai đoạn** | F |

Điểm mốc thời gian (cần xác nhận với giảng viên): Phase 1 chốt ~07/10 = cuối tuần 2 → hôm nay 26/10 ≈ **đầu tuần 6/11**. Nếu học kỳ bắt đầu 28/9 thì mọi mốc dưới đây dời thêm 1 tuần (nộp cuối ~13/12 thay vì ~06/12).

---

## 2. Plan A — Chốt khung trần thuật theo 7 bước Tư duy tính toán (viết lại, không nghiên cứu mới)

**Mục đích:** rubric chấm theo 7 bước CT của đề bài, không chấm theo cấu trúc "đề án nghiên cứu" của proposal. Việc còn lại chủ yếu là *tổ chức lại và viết thêm 2 mục*, không phải làm mới.

**Việc cần làm:**
1. Lập bảng mapping "tài liệu sẵn có → từng bước CT" (Phase 1 → bước 1; pipeline_architecture + 4 tầng → bước 2–3; DRPG/FIFO → bước 3–4; …) làm khung cho báo cáo cuối.
2. **Viết mục "Pattern Recognition"** (~1 trang): 5 pattern — (i) bố cục manga R→L, trên xuống; (ii) chủ ngữ bị lược 51/53; (iii) gutter đen = hồi tưởng; (iv) yakuwarigo – giọng nhân vật; (v) quan hệ nhân xưng ổn định theo cặp (đưa vào đại từ VI). Mỗi pattern nêu: phát hiện ở đâu → hệ thống khai thác ở tầng nào.
3. **Viết mục "Abstraction"** theo đúng kiểu ví dụ trong đề bài: bảng thuộc tính chuẩn hóa (Entity_ID, Relation_Type, Pronoun_Pair, Context_Unit, Time_Label, Is_Flashback, Buffer_Position…) + danh sách "chi tiết bị bỏ qua" (nền tranh, màu, phong cách vẽ, lịch sử chat thô).
4. Rà nhất quán KPI Phase 1 (latency ≤ 2s, pronoun ≥ 85%, slang ≥ 80%) với cái gì prototype thật sự đo được — KPI nào không đo được ở mức mô phỏng thì ghi rõ là "mục tiêu thiết kế, đo ở mức demo".

**Đầu ra:** `docs/ct_framework_mapping.md` (bảng mapping + 2 mục viết sẵn để ghép vào báo cáo cuối).

---

## 3. Plan B — Algorithm Design & Representation (20% điểm)

**Việc cần làm — pseudocode chuẩn cho 7 thuật toán lõi** (mỗi cái ~½ trang, kiểu Python-pseudocode như ví dụ Urgency_Score trong đề):

1. `reading_order(boxes)` — dựng DAG panel-first + topo sort (Tier 1).
2. `detect_black_gutter(page, τ)` — cờ flashback (Tier 3).
3. `drpg_update(G_t, mention)` — giải quyết đại từ, cập nhật cạnh (Tier 3).
4. `context_stack(gutter_event)` — push/pop ngữ cảnh khi vào/ra flashback (Tier 3).
5. `fifo_evict(k)` + `summarize(old_units)` — evict và nén tệp tóm tắt (Tier 4).
6. `retrieve_subgraph(entities, G_t)` — dựng ngữ cảnh đưa vào prompt (Tier 4).
7. `batch_translate(page, context)` + guardrails (kiểm tra độ dài, glossary, nhất quán đại từ) (bước dịch).

**Trực quan hóa (Representation):**
- 2 flowchart thuật toán: vòng đời DRPG qua 1 chapter; chu kỳ FIFO đầy → tóm tắt → truy xuất.
- 1 sequence diagram: người dùng → Streamlit/extension → Tier 1→4 → API dịch → overlay.
- Công cụ: mermaid (đã dùng trong pipeline_architecture.md) → xuất PNG nhúng báo cáo; hoặc draw.io.

**Đầu ra:** `docs/algorithm_design.md` (pseudocode + mermaid) — đồng thời là nguyên liệu thẳng cho chương tương ứng của báo cáo cuối và cho khung code của Plan C (viết pseudocode trước, code sau cho khớp nhau).

---

## 4. Plan C — Prototype Streamlit (25% điểm, khoảng trống lớn nhất)

**Quyết định phạm vi (đề xuất chốt luôn):**
- Sản phẩm chấm điểm là **app mô phỏng Streamlit** ("simulation level" đúng tinh thần đề bài và đúng scoping của Phase 1: "Browser Web Extension prototype integrated with a Streamlit Web UI simulation"). Extension trình duyệt làm demo mở rộng/nói trong phần Improvement, **không** là cam kết chấm điểm.
- Hai chế độ chạy: **(1) Offline-deterministic** — dùng 8 trang tự tạo + annotation sẵn + bản dịch mẫu, demo luôn chạy được không cần mạng (an toàn khi bảo vệ); **(2) Live** — gọi 1 API dịch (DeepSeek Flash hoặc Gemini Flash-Lite theo lộ trình đã chốt 12/10; giữ Qwen2.5-1.5B cho thí nghiệm so sánh C0/C1).
- Tier 1–2 ở mức mô phỏng: dùng bounding box annotation sẵn (hoặc comic-text-detector nếu cài được) — chấp nhận được vì rubric chấm "clear AI model integration", trọng tâm AI nằm ở Tier 3–4 + bước dịch.

**Cấu trúc repo đề xuất:**
```
src/
  app.py                  # Streamlit UI: upload/chọn trang → chạy pipeline → hiển thị
  tiers/t1_layout.py      # nạp annotation, reading order
  tiers/t2_speaker.py     # gán người nói (từ annotation / rule đuôi bong bóng)
  tiers/t3_drpg.py        # DRPG + cờ gutter + context stack (thuần Python, test được)
  tiers/t4_buffer.py      # FIFO k + truy xuất đồ thị con + tóm tắt
  mt/translate_mock.py    # chế độ offline
  mt/translate_api.py     # adapter 1 API (không nhúng key trong code, đọc từ .env)
  data/pages/ + data/annotations.json   # 8 trang tự tạo + 10 trang bộ test
tests/                    # Plan D
```

**3 mốc (milestone):**
- **C1 — cuối tuần 6 (~01/11):** pipeline offline chạy end-to-end 1 trang: reading order → DRPG + gutter → FIFO → dịch mock → hiển thị song ngữ + panel đồ thị DRPG.
- **C2 — giữa tuần 7 (~05/11):** chế độ live với 1 API; dịch theo trang (batch prompt); cache trong phiên.
- **C3 — cuối tuần 7 (~08/11):** demo kịch bản flashback (push/pop ngữ cảnh) + FIFO đầy → tóm tắt + truy xuất nhân vật cũ; README chạy bằng 1 lệnh.

---

## 5. Plan D — Testing & Improvement (10% điểm)

1. **Unit test thuần Python** cho Tier 3–4 (DRPG update đúng cạnh; context stack push/pop; FIFO evict đúng thứ tự; tóm tắt gọi đúng lúc) — chạy không cần model.
2. **Ma trận edge cases theo tinh thần đề bài** (đề ví dụ: 0 giờ trống, deadline chồng…): trang không có bong bóng; trang toàn gutter đen; nhân vật lạ xuất hiện (unknown → không ép đại từ, đúng triết lý lộ trình); FIFO đầy ngay chapter 1; OCR rỗng/lỗi; đại từ mơ hồ không giải được.
3. **Đo thật bằng benchmark_runner.py mở rộng**: p50/p95 latency từng bước trên máy thật (thay số giả lập), pronoun accuracy trên bộ 10 trang + 8 trang tự tạo, glossary compliance.
4. **Ablation C0/C1** (chỉ dùng ngữ cảnh trang hiện tại vs có DRPG+FIFO) trên bộ demo — tái lập kết quả thí điểm Qwen ở quy mô demo, làm số liệu chính cho báo cáo.
5. **Reflection & Improvement** (bắt buộc theo rubric): hạn chế (annotation tay, 1 API, chưa có extension thật, k chưa tinh chỉnh) → hướng cải thiện (extension MV3, prefetching, ONNX, Google Calendar-style sync không áp dụng được thì nêu tích hợp reader thật).

**Đầu ra:** `docs/test_plan_and_results.md` + thư mục `tests/` + bảng số liệu đo được.

---

## 6. Plan E — Báo cáo cuối, slide, demo, bảo vệ (15% điểm)

1. **GroupID.pdf** — viết lại theo 7 bước CT của đề (không nộp proposal nguyên trạng): Problem Analysis (từ Phase 1) → Decomposition & Pattern (Plan A) → Abstraction (Plan A) → Algorithm Design & Representation (Plan B) → Implementation (Plan C + ảnh chờ Streamlit) → Testing & Reflection (Plan D) → phụ lục kiến trúc, bảng so sánh công cụ (survey Task 1), kết quả thí điểm Qwen, tham chiếu theo tên bài báo.
2. **Slide cuối kỳ** — tái dùng bộ slide 4 tầng hiện có, thêm: màn demo, kết quả test thật, hướng cải thiện; giữ kịch bản 5 người đã có.
3. **Demo tại lớp** — chạy chế độ offline-deterministic (không phụ thuộc mạng); quay video dự phòng 2–3 phút.
4. **Tập bảo vệ** — mỗi thành viên phải trình bày và trả lời được phần pseudocode + code của tầng mình (ràng buộc "hiểu và viết lại" trong quy định về AI tool của đề bài).

---

## 7. Plan F — Logbook, phân công & quy định môn học

1. **Logbook hàng tuần** (bắt buộc nộp): mỗi tuần 1 mục họp — ngày, có mặt, việc đã làm, việc tuần sau, % đóng góp. Đã có mục 07/10; cần bổ sung tuần 3→11 (lùi thì khai bù các tuần đã qua bằng số liệu có thật: proposal, survey, thí điểm Qwen, slide, script).
2. **Ma trận đóng góp:** mỗi thành viên phải có tên ở **cả 4 giai đoạn** analysis–design–coding–report (quy định đề bài), phân công gợi ý ở mục 8.
3. **Bản quyền ảnh demo:** chỉ dùng 8 trang tự vẽ + bộ 10 trang đã xin quyền/nguồn hợp lệ (đúng "Bước 1 — Quyền và tập thử" trong lộ trình 12/10). Manga109 chỉ dùng cho số liệu nghiên cứu trong phạm vi giấy phép research.
4. **Chính sách AI tool:** ghi nguồn trợ giúp AI trong logbook theo đúng chính sách môn (được phép brainstorm/reference; toàn bộ nội dung nhóm phải hiểu và viết lại).

---

## 8. Phân công gợi ý (5 thành viên × mốc)

| Thành viên | Plan A/B (viết) | Plan C (code chính) | Plan D/E (đo & viết) | Trình bày cuối kỳ |
|---|---|---|---|---|
| Châu Tiến Phát (trưởng nhóm) | Tổng hợp mapping CT | `app.py` + tích hợp pipeline | Chương Report cuối, kiểm tra nhất quán | Mở đầu + demo + kết |
| Ao Trường Giang | Pattern Recognition | `t1_layout.py` + `t2_speaker.py` | Unit test reading order + số liệu latency | Phần kiến trúc + Tier 1–2 |
| Hồ Anh Khoa | Abstraction (bảng thuộc tính) | `t3_drpg.py` (đồ thị + gutter) | Ablation C0/C1 | Tier 3 |
| Lê Nhật Huy | Pseudocode 1–4 | `t3_drpg.py` (context stack) + `mt/` | Ma trận edge cases + kết quả test | Tier 3 + kết quả |
| Nguyễn Minh Nghĩa | Pseudocode 5–7 | `t4_buffer.py` (FIFO + tóm tắt + truy xuất) | Benchmark p50/p95 + biểu đồ báo cáo | Tier 4 + đánh giá |

Nguyên tắc: người code module nào thì viết pseudocode + test + chương báo cáo + slide phần đó (một dây xuyên suốt, tự nhiên thỏa "contribute to all major phases").

---

## 9. Lịch tuần (giả sử học kỳ bắt đầu 21/9 — cần xác nhận; nếu 28/9 thì dời +1 tuần)

| Tuần (ngày) | Mốc chính | Đầu ra kiểm được |
|---|---|---|
| 6 (26/10–01/11) | Chốt Plan A mapping; xong `algorithm_design.md`; C1 pipeline offline | ct_framework_mapping.md, algorithm_design.md, demo C1 |
| 7 (02–08/11) | C2 live API; C3 kịch bản flashback + FIFO; bắt đầu unit test | Repo prototype hoàn chỉnh + README |
| 8 (09–15/11) | Toàn bộ test edge cases; benchmark đo thật; ablation | test_plan_and_results.md (bản nháp) |
| 9 (16–22/11) | Viết báo cáo cuối (7 chương CT); slide cuối kỳ v1 | GroupID.pdf bản nhấp |
| 10 (23–29/11) | Sửa báo cáo sau phản hồi trong nhóm; tập demo + tập bảo vệ; quay video dự phòng | Bản gần cuối + video demo |
| 11 (30/11–06/12) | Hoàn thiện 4 sản phẩm nộp: GroupID.pdf, slide, repo code, logbook | **Nộp bài** |

---

## 10. Rủi ro & ứng phó

| Rủi ro | Tác động | Ứng phó |
|---|---|---|
| Mốc tuần sai lệch với lịch thật của lớp | Chen kế hoạch | Xác nhận với giảng viên tuần này; lịch trên đã để phương án +1 tuần |
| API đổi giá/đổi model, hết hạn key | Demo live chết | Chế độ offline-deterministic là demo chính; adapter chỉ 1 lớp, đổi model không đổi pipeline |
| Không kịp prototype hoàn chỉnh | Mất điểm 25% | Ưu tiên C1 (offline end-to-end) trước mọi thứ khác; C2/C3 là phần cộng |
| Ảnh demo vi phạm bản quyền | Trừ điểm/liên quan pháp lý | Chỉ dùng 8 trang tự tạo + bộ đã xin quyền; không nạp ảnh có bản quyền vào repo công khai |
| Thành viên không giải thích được phần mình (chính sách AI) | Rủi ro coi như đạo văn | Tập bảo vệ theo phần pseudocode→code của từng người (mục 6.4) |
|Proposal "đại" hơn mức mô phỏng | Giáo viên chê không thực tế | Báo cáo cuối trình bày rõ mức hiện thực: "mô phỏng Streamlit + thí điểm 8 trang", phần lớn để Improvement |
