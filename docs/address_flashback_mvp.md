# Báo cáo kỹ thuật — Quản lý xưng hô & Hồi tưởng (Address Terms & Flashbacks MVP)

Tài liệu này mô tả chi tiết việc hiện thực hóa giải pháp quản lý xưng hô và phát hiện hồi tưởng theo đề xuất (`docs/Proposal-Address-Terms-and-Flashbacks.pdf`) trên nền tảng pipeline dịch manga 4 tầng.

---

## 1. Ánh xạ Slide đề xuất sang Mô-đun / Hàm mã nguồn

| Slide đề xuất | Nội dung chức năng | Mô-đun & Hàm cài đặt |
|---|---|---|
| **Slide 5** | Định dạng đầu ra từng bóng thoại: `scene_label` (`present` \| `flashback` \| `return`), `who -> whom`, cặp xưng hô, gắn nhãn `[Needs Review]` khi không chắc chắn | [`src/data_model.py`](../src/data_model.py) (`TranslationResult.display_line`, `ContextPack`, `PageResult`)<br>[`src/chapter.py`](../src/chapter.py) (`ChapterRunner.process_page`) |
| **Slide 8** | Trích xuất tín hiệu vai giao tiếp (từ tự xưng, từ gọi người nghe, hô ngữ thân tộc/danh xưng/tên kèm hậu tố, kính ngữ keigo, giọng điệu thô/thân mật, benefactive) | [`src/tiers/address_cues.py`](../src/tiers/address_cues.py) (`extract_cues`, `address_terms`, `RoleCues`) |
| **Slide 10** | **Thuật toán 1 — Flashback score**: tính điểm vào/ra hồi tưởng từng trang dựa trên thị giác, dẫn chuyện, lời thoại trực tiếp và biến dịch xưng hô | [`src/tiers/flashback_score.py`](../src/tiers/flashback_score.py) (`score_entry`, `score_exit`, `FlashbackScore`, `has_flashback_evidence`)<br>[`src/tiers/gutter.py`](../src/tiers/gutter.py) |
| **Slide 11A** | **Cổng thời gian (Timeline Memory Gate)**: đóng băng sổ hiện tại khi vào hồi tưởng, mở sổ tạm thời; hủy sổ tạm và xả FIFO Tier-4 khi thoát | [`src/tiers/t3_drpg.py`](../src/tiers/t3_drpg.py) (`DRPG.push_snapshot`, `pop_snapshot`, `present_ledger`, `set_pair`)<br>[`src/tiers/t4_buffer.py`](../src/tiers/t4_buffer.py) (`Tier4Buffer.drop_time_label`)<br>[`src/chapter.py`](../src/chapter.py) |
| **Slide 11B** | **Thuật toán 2B — Address Mapper**: Reader lock → Tra cứu sổ (conf $\ge \theta$) → Suy luận vai/tuổi/quan hệ (conf $\ge \theta$) → Fallback cặp trung tính `tôi - bạn` + `[Needs Review]` | [`src/tiers/address_mapper.py`](../src/tiers/address_mapper.py) (`infer_pair`, `decide_address`, `AddressDecision`) |
| **Slide 12** | Đánh giá & so sánh đa trục: Accuracy, Acc (Confident), Needs Review rate, Consistency, Leakage qua thời gian, Names Kept, Flashback F1 | [`src/metrics.py`](../src/metrics.py) (`address_metrics`, `summarize_run`)<br>[`scripts/address_flashback_eval.py`](../scripts/address_flashback_eval.py) |

---

## 2. Bảng điểm hồi tưởng và Quy tắc Cổng thời gian (Algorithm 1 & Timeline Gate)

### 2.1. Điểm kích hoạt vào hồi tưởng (Entry Score — Ngưỡng $\ge 3$)
Một trang chỉ chuyển sang trạng thái hồi tưởng khi tổng điểm các tín hiệu $\ge 3$. Riêng nền tối / gutter đen (+2) không bao giờ đủ để tự kích hoạt hồi tưởng nếu thiếu chứng cứ văn bản.

| Tín hiệu | Trọng số | Điều kiện áp dụng (tối đa 1 lần/trang) |
|---|:---:|---|
| `visual:black_gutter` | +2 | Bộ dò A+C phát hiện gutter đen (`black_gutter_flag == True`). |
| `narration_lookback:<bid>:<cue>` | +3 | Bất kỳ bóng thoại dẫn chuyện (`is_narration`) nào chứa từ khóa quá khứ (`TIME_CUE_PATTERNS`). |
| `speech_lookback_white:<bid>:<cue>` | -2 | Bóng thoại nhân vật (không phải dẫn chuyện) chứa từ khóa quá khứ trên **trang trắng** (hồi tưởng cục bộ trong thoại, không đổi cảnh trang). |
| `present_no_lookback` | -1 | Toàn bộ trang không có bất kỳ từ khóa quá khứ nào. |
| `address_shift:<spk>-><adr>` | +1 | Cặp nhân vật có xưng hô quan sát được khác biệt và tách biệt hoàn toàn (`disjoint`) với xưng hô đã biết trong sổ hiện tại. |

### 2.2. Điểm thoát hồi tưởng (Exit Score — Ngưỡng $\ge 3$)
Khi đang trong hồi tưởng, hệ thống tính điểm thoát hồi tưởng theo trang:

| Tín hiệu | Trọng số | Điều kiện áp dụng |
|---|:---:|---|
| `visual_return` | +2 | Trang chuyển từ nền đen sang nền trắng (`entered_with_visual` và không còn `black_gutter_flag`). |
| `present_narration:<bid>:<cue>` | +3 | Bóng thoại dẫn chuyện chứa từ khóa hiện tại (`PRESENT_CUE_PATTERNS` như `現在`, `そして今`...). |
| `present_address:<spk>-><adr>` | +1 | Xưng hô xuất hiện trùng khớp với xưng hô thời hiện tại đã ghi trong sổ DRPG. |
| *Exit Grace (fallback)* | Thoát | Khi điểm $< 3$, nếu qua `exit_grace` trang liên tiếp (mặc định 2) không có bất kỳ chứng cứ hồi tưởng nào (`has_flashback_evidence == False`), hệ thống tự động thoát về hiện tại. |

### 2.3. Quy tắc Cổng thời gian (Timeline Memory Gate)
1. **Khi vào hồi tưởng (Push)**:
   - Sổ DRPG thời hiện tại được đóng băng nguyên vẹn và đưa vào ngăn xếp `context_stack`.
   - Một sổ xưng hô tạm thời được khởi tạo từ các quan hệ hạt giống có phạm vi `time in {"flashback", "any"}`.
   - Trạng thái `scene_label = "flashback"`.
2. **Trong hồi tưởng**:
   - Mọi suy luận và cập nhật xưng hô chỉ ghi vào sổ tạm thời. Sổ đóng băng thời hiện tại không bị ảnh hưởng.
3. **Khi thoát hồi tưởng (Pop)**:
   - Sổ tạm thời bị **hủy bỏ hoàn toàn**.
   - Sổ xưng hô thời hiện tại được khôi phục từ ngăn xếp.
   - Toàn bộ các đơn vị thoại thuộc hồi tưởng (`time_label == "flashback"`) được **loại bỏ (drop)** khỏi bộ đệm FIFO Tier-4 để tránh rò rỉ ngữ cảnh vào bản tóm tắt tương lai.
   - Trạng thái trang chuyển tiếp được gắn nhãn `scene_label = "return"`.

---

## 3. Thuật toán 2B — Ánh xạ đại từ xưng hô (Address Mapper with Fallback)

Quy trình quyết định cho từng bóng thoại:
1. **Bước 0: Loại trừ thoại không cần xưng hô**:
   - Nếu `speaker` hoặc `addressee` là `None`, hoặc người nói là `narrator`: trả về `pair = None`, `source = "none"`, không cần xem xét.
2. **Bước 1: Reader Lock (Khóa người đọc)**:
   - Nếu người dùng đã gán khóa cưỡng bức cho cặp nhân vật ở phạm vi tương ứng: sử dụng cặp khóa, `source = "locked"`, `confidence = 1.0`.
3. **Bước 2: Tra cứu sổ DRPG hiện hành**:
   - Lấy quan hệ giữa `speaker -> addressee`.
   - Nếu cạnh tồn tại, có đủ cặp đại từ và $\min(\text{speaker\_conf}, \text{edge.confidence}) \ge \theta$: sử dụng cặp từ sổ, `source = "ledger"`.
   - Nếu cạnh tồn tại nhưng độ tin cậy $< \theta$: chuyển sang Bước 4 (không suy luận đè lên quan hệ đã biết).
4. **Bước 3: Suy luận từ tín hiệu giao tiếp (`infer_pair`)**:
   - Thân tộc (`kinship`): conf 0.9 (`em - chị`, `con - mẹ`...).
   - Danh xưng (`titles`): `先生` (0.85/0.6), `先輩` (0.8/0.6), các chức vụ công ty (0.85).
   - Kính ngữ (`keigo`): conf 0.75 (`tôi - anh`/`tôi - chị`) hoặc 0.5 khi chưa rõ giới tính.
   - Đối xứng / Đảo vai (`mirror`): sao chép đối xứng (`tớ - cậu`, `tao - mày`) hoặc đảo tôn ti (`thầy - em` $\rightarrow$ `em - thầy`) từ chiều ngược lại (`addressee -> speaker`), conf $\min(0.8, \text{reverse.conf})$.
   - Thân mật ngang hàng (`casual-peer` / `rough-peer`): `tao - mày` nếu thô, `tớ - cậu` nếu thân mật, conf 0.72 khi cùng nhóm tuổi, 0.5 khi lệch tuổi.
   - Nếu tìm thấy quy tắc và $\min(\text{speaker\_conf}, \text{infer\_conf}) \ge \theta$: ghi cặp mới vào sổ hoạt động với nhãn nguồn `inferred`, trả về `source = "inferred"`.
5. **Bước 4: Fallback trung tính (Cảnh báo người đọc)**:
   - Trả về cặp trung tính mặc định `("tôi", "bạn")`, đánh dấu `needs_review = True`, `source = "neutral"`.
   - **Tuyệt đối không ghi cặp trung tính này vào sổ DRPG**. Lời thoại hiển thị có tiền tố `[Needs Review]`.

---

## 4. Cách chạy và Kiểm thử

Chạy từ thư mục gốc của repository với Python môi trường ảo (`.venv/bin/python`):

```bash
# 1. Chạy đánh giá toàn diện 3 cấu hình trên 2 chương:
.venv/bin/python scripts/address_flashback_eval.py

# 2. Chạy pipeline CLI trên chương demo (mặc định có cổng thời gian):
.venv/bin/python -m src.cli --annotations dataset/demo_flashback/annotations.json --out results/demo_run.json

# 3. Chạy pipeline CLI mô phỏng baseline không ngữ cảnh C0:
.venv/bin/python -m src.cli --annotations dataset/demo_flashback/annotations.json --address-mode none

# 4. Chạy toàn bộ bộ kiểm thử tự động (113+ tests):
.venv/bin/python -m pytest -q
```

---

## 5. Bảng kết quả thực nghiệm

Kết quả trích xuất tự động từ kịch bản [`scripts/address_flashback_eval.py`](../scripts/address_flashback_eval.py):

> [!NOTE]
> Bảng kết quả dưới đây chạy trên **chương dựng tay — kiểm thử chức năng, không phải kết quả benchmark**.

| Chapter | Setting | Accuracy | Acc (Confident) | Needs Review | Consistency | Leakage | Names Kept | Flashback F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **demo** | `c0_simulated` (mô phỏng không ngữ cảnh) | 0.00% | 0.00% | 0.00% | 100.00% | 0 | 100.00% | 1.0000 |
| **demo** | `single_ledger` (không cổng thời gian) | 83.33% | 88.24% | 5.56% | 100.00% | **2** | 100.00% | 1.0000 |
| **demo** | `gated_ledger` (có cổng thời gian) | **94.44%** | **100.00%** | 5.56% | 100.00% | **0** | 100.00% | 1.0000 |
| **nyan** | `c0_simulated` (mô phỏng không ngữ cảnh) | N/A | N/A | N/A | 100.00% | 0 | 100.00% | 1.0000 |
| **nyan** | `single_ledger` (không cổng thời gian) | N/A | N/A | N/A | 100.00% | 0 | 100.00% | 1.0000 |
| **nyan** | `gated_ledger` (có cổng thời gian) | N/A | N/A | N/A | 100.00% | 0 | 100.00% | 1.0000 |

*Ghi chú*: `c0_simulated` là mô phỏng baseline không ngữ cảnh (gán cặp trung tính cố định `tôi - bạn`), không phải kết quả chạy mô hình dịch máy (MT) thật.

### Nhận xét kết quả:
- **Ngăn chặn rò rỉ thời gian (`leakage`)**: Khi tắt cổng thời gian (`single_ledger`), quan hệ `tớ - cậu` thời niên thiếu của Kenta và Ryo trong hồi tưởng ghi đè vào sổ đơn và rò rỉ sang cảnh hiện tại ở D-06 (`leakage = 2`). Khi bật cổng thời gian (`gated_ledger`), `leakage` giảm triệt để về **0**, độ chính xác trên các câu tự tin đạt **100.00%**.
- **Cơ chế lọc rà soát (`needs_review`)**: Tại D-07 b03, nhân viên bán hàng lạ mặt (`clerk`) có độ tin cậy người nói thấp ($0.5 < \theta = 0.7$). Hệ thống gán nhãn chính xác `[Needs Review]` (tỉ lệ 5.56% = 1/18), giúp tránh việc ghi nhận sai danh tính vào DRPG.
- **Flashback F1**: Cả hai chương đều đạt F1 = 1.0000 trên bài toán phân định hồi tưởng.

---

## 6. Hạn chế và Hướng phát triển

1. **Phụ thuộc vào nhãn của Tier 1 và Tier 2**:
   - Hiện tại, bounding box bóng thoại và nhãn phân vai người nói vẫn được đọc từ annotation của tập dữ liệu. Khi ghép nối với mô hình OCR và gán vai tự động ngoài đời thực, sai số lan truyền từ Tier 1–2 có thể ảnh hưởng đến độ chính xác của bộ trích xuất vai `address_cues`.
2. **Bộ trọng số điểm và ngưỡng $\theta$**:
   - Bộ trọng số trong Thuật toán 1 và ngưỡng tin cậy $\theta = 0.7$ hiện được thiết lập theo kinh nghiệm chuyên gia trong proposal. Cần thu thập bộ dữ liệu benchmark gán nhãn tay từ 200 trang trở lên để tiến hành tối ưu hóa tham số (grid search / Bayesian optimization).
