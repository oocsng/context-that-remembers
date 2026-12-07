# Kịch bản thuyết trình cuối kỳ (5–10 phút, 1–2 người nói)

Slide dùng bản `official docs/Final_Presentation_Slides.pdf` (build từ `Final_Presentation_Slides.typ`, 10 slide chính + 3 slide backup B1–B3).
Mọi con số đều khớp với `official docs/Final_Report.pdf` và được ghi rõ điều kiện đo ở slide B2.

**Tư tưởng trình bày chung:**
- **Slide ít chữ, người nói kể chuyện.** Mỗi slide chỉ mang 1 ý (hình, sơ đồ hoặc 1 con số lớn). Trọng tâm là **xưng hô có chiều (A → B), sổ xưng hô và ngữ cảnh theo thời điểm** — OCR, xoá chữ và vẽ chữ Việt là lớp sản phẩm bọc ngoài để người dùng thấy thành quả thật.
- **Tài liệu này viết cho 1 hoặc 2 người nói** (nhóm tự chốt vai sau). Với mỗi slide, bạn sẽ có 2 phần:
  1. **Cần trình bày:** ý chính + lời gợi ý tự nhiên (các câu có dấu `✂` là phần phụ: bỏ đi nếu bị ép về 5 phút).
  2. **Speaker note (Lý do đằng sau):** giải thích *vì sao lại thiết kế và nói như vậy*, để người thuyết trình hiểu sâu bản chất đồ án khi luyện nói và không bị lúng túng khi thầy cô hỏi vặn.

---

## 1. Phân bổ thời gian linh hoạt (5–10 phút, gồm Demo)

- **Nhịp chuẩn (~7 phút 30 giây):** nói đủ ý chính + demo mượt trên app thật.
- **Nếu thầy cô chỉ cho 5 phút:** bỏ toàn bộ đoạn đánh dấu `✂`, rút demo xuống 1 phút 15 giây (chỉ mở 1 trang bộ upload + tab `Tojime` So sánh/Ngữ cảnh, không bấm `Khoá cặp…` hay `Ai nói?`).
- **Nếu có 9–10 phút:** nói thêm các đoạn `✂` và demo sâu hơn ở app (`3 chữ để nguyên`, `Ai nói?`, `Từ trang N trở đi`).

| Phần | Slide | Thời lượng (5p / 7.5p / 10p) | Gợi ý chia nếu 2 người nói |
|---|---|---|---|
| Mở đầu & Bài toán | 1, 2 | 0:40 / 0:55 / 1:15 | **Người nói A:** Slide 1–5 + Demo |
| Lớp xưng hô & Hai bộ nhãn | 3 | 0:35 / 0:45 / 1:00 | *(vì phần này là câu chuyện mạch liền từ bài toán → thiết kế → demo)* |
| Hai thuật toán | 4 | 0:40 / 0:55 / 1:15 | |
| **Demo trực tiếp** | 5 + App | 1:15 / 2:00 / 2:45 | |
| Kết quả & Đánh giá trung thực | 6, 7, 8 | 1:05 / 1:40 / 2:15 | **Người nói B:** Slide 6–10 *(hoặc 1 người nói hết từ đầu tới cuối)* |
| Tư duy tính toán, Hướng tiếp & Kết | 9, 10 | 0:45 / 1:15 / 1:30 | |

**Lưu ý về Trailer (`video/intro.mp4`, 72 giây):** Chiếu trước khi bấm giờ nếu được phép. Con số *"0.7% → 47.0% trên 151 dòng"* trong trailer là của một lượt chạy cũ; số cuối cùng chính thức nằm trên Slide 6 (`44.3%` trên 673 dòng).

---

## 2. Chuẩn bị & Kịch bản bấm Demo trực tiếp

### Trước giờ trình bày (xong hết trước khi lên bục)

1. **Mở app bằng `start.bat`.**
   - `start.bat` đã được gắn sẵn `PYTHONIOENCODING=utf-8` và `OPENBLAS_NUM_THREADS=1` để tránh sập vì thiếu bộ nhớ ảo khi mở cùng PowerPoint/PDF và trình duyệt.
   - Mở `http://127.0.0.1:8000` bằng Chrome hoặc Edge, zoom 100%, tắt thông báo máy.
2. **Kiểm tra `.env` và số dư:**
   - `MVP_API_MODEL=deepseek/deepseek-v4.1-flash-1017:floor`
   - `MVP_VISION_MODEL=anthropic/claude-haiku-5.5`
   - Số dư OpenRouter `> $1` (lượt chạy live 15 trang tốn khoảng `$0.025`).
3. **Tab 1 — Tải và dịch sẵn bộ demo live (15 tệp):**
   - Bấm **Tải trang lên**, chọn 15 tệp trong `dataset/Manga109/images/UchiNoNyan'sDiary/`:
     `000 001 002 003 004 006 007 009 013 018 019 022 023 024 026` (`.jpg`).
   - Chờ OCR xong (~85 s), bấm **Dịch cả bộ** (~98 s, hết `~$0.025`).
   - Mở sẵn **trang 2** ở chế độ **Đọc**. *(Không commit ảnh Manga109 vào repo.)*
4. **Tab 2 — Mở sẵn `Tojime no Siora`, trang 5 (dự phòng & So sánh):**
   - Vào chế độ **Đọc** trang 5 (chạy từ cache `0 s`, chữ `閉` ở bóng 16 đã sạch trên `main`).
   - **Quan trọng (lưu ý sau bản tối ưu chi phí PR #46):** Vì bản dịch đối chiếu *không có sổ* giờ là opt-in (không tự chạy ngầm để đỡ tốn tiền người dùng), trước khi lên bục bạn hãy bấm sang tab **So sánh** và bấm nút **`Dịch đối chiếu 5 trang · ~$0.002`** một lần. Khi chạy xong, lên sân khấu chỉ việc chuyển sang **So sánh** là hiện ngay lập tức (`0 s`).

### Các bước bấm trên sân khấu (khi tới Slide 5)

| Mốc | Thao tác | Ý chính cần chỉ cho thầy cô thấy |
|---|---|---|
| 1 | Ở Slide 5: chỉ vào 3 vòng tròn trên ảnh | Cùng 1 trang: có sổ giữ `tao – mày`, không sổ trượt thành `tôi – bạn`. |
| 2 | Chuyển sang **Tab 1** (bộ 15 trang upload), chế độ **Đọc** | Truyện raw chưa có nhãn tay → OCR + model thị giác + chữ Việt vẽ thẳng vào bóng thoại; dải trang đánh dấu trang hồi tưởng. |
| 3 | Bật **Hiện chữ Nhật** (hoặc bật **Khám phá** nếu còn dư giờ) | Cho thấy từng dòng có người nói, cặp xưng hô lấy từ đâu (`Theo sổ` / `Suy luận`) và nút `Ai nói?` / `3 chữ để nguyên` để người đọc sửa khi model chưa chắc. `✂` |
| 4 | Chuyển sang **Tab 2** (`Tojime no Siora`, trang 5), bấm **So sánh** | Mở đối chiếu sống 2 bên ngay trong app: Bill nói với Siora `tao – mày` (có sổ) vs `tôi – bạn` (không sổ). |
| 5 | Bấm **Ngữ cảnh**, kéo tới **Tier 3 · Sổ xưng hô và hồi tưởng** | Đồ thị sổ: mỗi cạnh là một cặp có hướng `A → B` kèm bằng chứng cụ thể. |
| 6 | Bấm **Khoá cặp…** ở một dòng, chỉ mục **`Từ trang 5 trở đi`**, rồi bấm **Esc** (không lưu) | Khoá của người đọc thắng mọi nguồn khác, lưu lịch sử và áp dụng từ mốc trang được chọn. `✂` |

### Khi có sự cố (tuyệt đối không sửa code trên sân khấu)
- **Bộ tải lên chưa dịch xong hoặc mất mạng:** Dùng toàn bộ phần demo trên **Tab 2 (`Tojime no Siora`)** — bộ này đã nằm trong cache/phiên sẵn, không cần mạng. Nói tự nhiên: *"Bộ upload đang xử lý mạng, em xin demo trực tiếp trên bộ đã dịch sẵn trong phiên."*
- **App không phản hồi quá 10 giây:** Quay lại ngay Slide 5. Hai ảnh trên Slide 5 là ảnh chụp thật do chính app vẽ — trình bày dựa vào 3 vòng tròn và 2 câu ví dụ bên phải.
- **Lưu ý lịch sử lỗi chữ `閉` (Tojime trang 5, bóng 16):** Lỗi glyph sát viền bóng đã được sửa và merge vào `main` (PR #46 và #50). Nếu vì lý do gì đó máy chiếu chạy nhầm bản cũ, không đứng ở chế độ Đọc trang 5 mà chuyển thẳng sang **So sánh** và **Ngữ cảnh**.

---

## 3. Hướng dẫn từng Slide (Slide 1 → Slide 10)

### Slide 1 · Tiêu đề (*Context that remembers*)
- **Mục tiêu & thời lượng:** Chào hỏi, đặt tên bài toán trong 1 câu (~15–20 giây).
- **Cần trình bày:**
  - Chào thầy cô, giới thiệu nhóm *Generation of Miracles* (đồ án cuối kỳ môn Tư duy tính toán).
  - Nêu câu mở: *"Ở buổi đề xuất, nhóm hứa làm một trình dịch manga **nhớ ai đang nói với ai, và vào lúc nào**. Hôm nay nhóm trình bày những gì đã làm, đã đo thật, và bài học rút ra."*
  - Chỉ nhẹ qua ảnh bên phải: đây là trang đọc tiếng Việt thật do app của nhóm vẽ trực tiếp lên trang truyện.
- **Speaker note (Lý do đằng sau):**
  - Không đọc lại từng tên thành viên trên slide (thầy cô tự nhìn thấy). Vào thẳng câu *"who speaks to whom, and when"* vì toàn bộ kiến trúc phía sau đều xoay quanh 2 biến số này: **Ai → Ai** và **Khi nào**.

---

### Slide 2 · Bài toán (*One Japanese line, many right Vietnamese lines*)
- **Mục tiêu & thời lượng:** Chứng minh tại sao dịch từng câu (kể cả LLM mạnh) vẫn sai xưng hô tiếng Việt (~30–40 giây).
- **Cần trình bày:**
  - Chỉ câu tiếng Nhật: `ここで待ってるよ。` — hoàn toàn **không có chủ ngữ**, **không có người nghe**.
  - Cùng một câu đó: mẹ nói với con phải là *"Mẹ chờ con ở đây"*, người yêu là *"Anh chờ em ở đây"*, học trò nói với thầy là *"Em chờ thầy ở đây"*.
  - `✂` Khi dịch rời rạc từng câu (như thử nghiệm pilot với NLLB-200 ở đề xuất), cả 3 đều bị bẻ phẳng thành *"Tôi sẽ đợi ở đây."*
  - Chỉ sang cột phải (thời điểm): hiện tại là `thầy – em`, nhưng quay về 10 năm trước trong **hồi tưởng**, hai người là bạn học phải chuyển về `tớ – cậu`. Vậy nên **xưng hô có chiều (`A → B` khác `B → A`) và phụ thuộc thời điểm**.
- **Speaker note (Lý do đằng sau):**
  - Vì sao phải nói rõ **"có chiều"**? Tiếng Anh chỉ có `I – you` đối xứng, nên các nghiên cứu dịch manga JP→EN (như Kaino et al.) chỉ giải quyết việc khôi phục ngôi, chứ không gặp bài toán chọn cặp đại từ bất đối xứng như tiếng Việt (`em → thầy` vs `thầy → em`).
  - Vì sao phải nói **"biết lúc nào trước khi chọn cặp"**? Nếu không tách trạng thái hồi tưởng, cặp `tớ – cậu` trong quá khứ sẽ ghi đè lên sổ hiện tại và làm hỏng toàn bộ các trang sau đó.

---

### Slide 3 · Phần của nhóm & Hai bộ nhãn (*Our part: who → whom, and when*)
- **Mục tiêu & thời lượng:** Khoanh đúng phạm vi đóng góp của nhóm trong pipeline lớn và nói về bộ dữ liệu tự gán nhãn (~35–50 giây).
- **Cần trình bày:**
  - Chỉ vào sơ đồ pipeline: các công cụ dịch truyện khác chỉ làm 3 bước mờ (tìm bóng thoại → đọc chữ Nhật → dịch). Phần lõi của nhóm nằm ở **lớp ở giữa** (viền nét đứt): xác định **Ai nói với ai** → **Hiện tại hay Quá khứ** → **Sổ xưng hô có chiều `A → B` kèm bằng chứng** → **Chốt cặp cho từng câu**.
  - Nhờ **phân rã**, lớp này gồm **9 module nhỏ**, mỗi module chạy lại độc lập và có test riêng.
  - Để đo đạc khách quan (vì trước đó không có benchmark tiếng Việt), nhóm tự gán nhãn 2 bộ dữ liệu chuẩn: **200 trang đôi Manga109** cho hồi tưởng (5 bộ), và **717 câu OpenMantra** có người nói, người nghe và mọi cách xưng hô chấp nhận được.
  - `✂` Bao quanh lớp lõi này là ứng dụng đọc hoàn chỉnh nhận trang truyện thô, tự OCR, nhận diện và vẽ chữ Việt lại vào đúng bóng thoại.
- **Speaker note (Lý do đằng sau):**
  - Đây là slide "phòng thủ phạm vi" rất quan trọng: khẳng định nhóm không tự train OCR hay inpainting từ đầu (dùng công cụ có sẵn cho phần đầu/cuối), mà tập trung toàn bộ sức vào **bài toán xưng hô & ngữ cảnh**.
  - Gọi tên rõ **"9 module nhỏ"** và **"tự gán nhãn 200 spreads + 717 dòng"** cho thấy tính nghiêm túc về kỹ thuật: có dữ liệu chuẩn mới đo được, và tách module mới biết lỗi nằm ở khâu nào.

---

### Slide 4 · Hai thuật toán (*Decide when first, then pick the pair*)
- **Mục tiêu & thời lượng:** Giải thích cách 2 thuật toán hoạt động bằng trực giác, không đọc code (~45–60 giây).
- **Cần trình bày:**
  - **Thuật toán 1 (Bên trái — Xác định thời điểm):** Chấm điểm mỗi trang xem có vào hồi tưởng không.
    - Nhấn mạnh: **Viền khung tối chỉ là gợi ý (`+2`), chưa đủ kết luận**, vì cần tổng **`≥ 3`** điểm mới mở hồi tưởng (tránh nhầm các trang tối vì trời đêm hoặc cảnh căng thẳng).
    - Lời dẫn chuyện nêu rõ khoảng thời gian (ví dụ `十年前` — *mười năm trước*) được `+3`.
    - `✂` Sau khi tinh chỉnh trên 200 trang, nhóm giảm điểm từ quá khứ mơ hồ xuống `+2` và trừ `-2` nếu từ quá khứ chỉ nằm trong lời thoại trên trang nền trắng (nhân vật chỉ nhắc chuyện cũ chứ chưa quay về quá khứ).
    - Khi vào hồi tưởng, hệ thống **`push`** (cất tạm) sổ hiện tại vào ngăn xếp, dùng một sổ hồi tưởng riêng, và **`pop`** (khôi phục) khi thoát — **quá khứ không bao giờ ghi bẩn vào hiện tại**.
  - **Thuật toán 2 (Bên phải — Chốt cặp theo thứ tự ưu tiên, "gặp trước thắng trước"):**
    1. Khoá của người đọc (mức ưu tiên cao nhất, luôn thắng).
    2. Sổ xưng hô (`Ledger`) đã đủ độ tin cậy.
    3. Bảng nhân vật (`Character table`).
    4. Luật dấu hiệu trực tiếp từ câu Nhật (ví dụ gọi `お兄ちゃん` → `em – anh`).
    5. Nếu vẫn chưa biết: dùng cặp trung tính `"tôi – bạn"` và gắn cờ **`Needs Review`**, **tuyệt đối không lưu đoán mò vào sổ**.
- **Speaker note (Lý do đằng sau):**
  - Nguyên tắc vàng của Thuật toán 2 là **chống lan truyền sai (error propagation)**: một cặp đoán sai mà được lưu vào sổ thì 50 trang sau sẽ sai dây chuyền. Vì vậy, những gì đoán non hoặc ở tầng 5 chỉ dùng cho 1 dòng rồi vứt, không ghi vào sổ.
  - Vì sao viền tối (`black_gutter`) lấy đúng `+2` thay vì `+3`? Nhờ khảo sát định lượng trước đó trên 21.204 nửa trang Manga109: viền tối xuất hiện rất nhiều ở cảnh hành động/đêm tối hiện tại, nên nó chỉ được đóng vai trò tín hiệu bổ trợ, phải cộng thêm tín hiệu ngữ nghĩa mới đạt ngưỡng `3`.

---

### Slide 5 · Demo trực tiếp (*Same page, with our ledger and without it*)
- **Mục tiêu & thời lượng:** Chứng minh trực quan trên cùng 1 trang và chạy live trên app (~1 phút 30 – 2 phút 30 giây).
- **Cần trình bày:**
  - Chỉ vào 2 ảnh cạnh nhau (*Tojime no Siora* trang 5): cùng 1 mô hình dịch, cùng 1 trang truyện, 3 bóng thoại khoanh tròn.
  - Có sổ (trái): tên mafia Bill giữ đúng quan hệ **`tao – mày`** khi đe doạ Siora xuyên suốt mọi câu.
  - Không sổ (phải): lời đe doạ bắn súng bị dịch thành lịch sự vô lý: *"Muốn **tôi** bắn nát cái đầu điên của **bạn**…?"*.
  - Sau đó bấm chuyển sang trình duyệt chạy **Kịch bản bấm Demo** ở Mục 2.
- **Speaker note (Lý do đằng sau):**
  - Đây là "đinh" của bài thuyết trình: chỉ cần 1 trang này thầy cô thấy ngay giá trị của sổ xưng hô mà không cần giải thích lý thuyết dài dòng.
  - Khi demo trên bộ upload 15 trang `UchiNoNyan`, hãy nhấn mạnh đây là **trang truyện thô hoàn toàn không có nhãn gán tay** — khác với bộ benchmark ở Slide 6 dùng nhãn để cô lập năng lực dịch.

---

### Slide 6 · Kết quả Xưng hô (*With the ledger, the right term appears far more often*)
- **Mục tiêu & thời lượng:** Trình bày bằng chứng định lượng rằng sổ giúp cải thiện rõ rệt (~30–40 giây).
- **Cần trình bày:**
  - Đo trên **673 câu có nhãn** (OpenMantra, người nói/nghe lấy từ nhãn để cô lập phần dịch):
    - Toàn bộ câu: có sổ đạt **`44.3%`**, không sổ chỉ **`9.1%`**.
    - Trên **72 câu có gọi trực tiếp người nghe**: có sổ nhảy lên **`98.6%`** (`71/72`), so với **`22.2%`**.
    - So từng câu đối đầu: bản có sổ đúng ở **`241` câu** mà bản không sổ sai, và chỉ thua **`4` câu** (`p < 0.001`).
  - Nhấn mạnh câu chú thích dưới đáy: **Vì sao toàn tập chỉ 44.3%?** Vì đa số câu tiếng Nhật không gọi ai, và tiếng Việt tự nhiên thường lược chủ ngữ (ví dụ *"Mắt cha tôi cũng kém"* không cần nhét `tôi/bạn`), nhưng thước đo cứng nhắc của nhóm lại tính là thiếu.
  - `✂` Nhóm cũng kiểm chứng khả năng chạy không tốn phí trên laptop cá nhân (model 4B cục bộ đạt khoảng **`40.5%`** trên toàn tập).
- **Speaker note (Lý do đằng sau):**
  - Phải giải thích chủ động cặp số **`44.3%` vs `98.6%`** ngay tại slide này, nếu không thầy cô sẽ tưởng *"44.3% là quá thấp"*. Câu chuyện đúng là: **hệ thống gần như không bao giờ sai đại từ khi câu thực sự cần gọi người nghe (98.6%)**, còn con số 44.3% bị kéo xuống bởi lỗi thiết kế metric (phạt luôn câu tỉnh lược hợp lệ).

---

### Slide 7 · Kết quả Hồi tưởng (*Tuning cut false alarms by 76%*)
- **Mục tiêu & thời lượng:** Trình bày cải tiến thuật toán 1 và tự chỉ ra giới hạn thật của các tín hiệu heuristic (~30–40 giây).
- **Cần trình bày:**
  - Sau một vòng tinh chỉnh trọng số trên 200 trang đôi Manga109: **báo nhầm giảm 76% (từ `67` xuống `16` trang)**; F1 tăng từ **`0.43` lên `0.59`**.
  - Tuy nhiên, nhóm báo cáo trung thực con số kiểm chứng tách bộ (**leave-one-series-out** — chỉnh trên 4 bộ, thử trên bộ thứ 5): **F1 là `0.50`** (precision `0.47`, recall `0.55`).
  - Tốc độ phân tích chỉ **`15.7 ms/trang`** trên CPU (chưa cần gọi LLM).
  - Ô đỏ bên dưới (điểm trung thực nhất): **`20 / 25` lần bỏ sót** là những cảnh nhân vật nhớ lại quá khứ chỉ bằng **nét vẽ hoặc mạch chuyện hội thoại**, không có viền tối hay từ chỉ thời gian — nên các tín hiệu rule hiện tại không thể nhìn thấy.
- **Speaker note (Lý do đằng sau):**
  - **Không bao giờ bán `0.59` như kết quả tổng quát**, vì `0.59` là *in-sample* (đo lại trên chính 200 trang đã xem lỗi). Phải nói thẳng **`0.50`** mới là ước lượng trung thực khi gặp truyện mới.
  - Nếu được hỏi sâu hơn, biết sẵn 2 chi tiết thật từ dữ liệu: trên `UchiNoNyan'sDiary` bộ dò bắt được `21/30` trang, nhưng `Hamlet` rớt `0/6` (có trang ghi năm `一八九八年` hoặc hiragana `ころ` mà regex chưa bắt, và trang thoại hoàn toàn không có từ chỉ thời gian) và trên OpenMantra bộ dò không đánh dấu được trang nào.

---

### Slide 8 · Đối chiếu mục tiêu (*Against our own targets: honest results*)
- **Mục tiêu & thời lượng:** Nhìn thẳng vào 4 mục tiêu tự đặt từ buổi Proposal và giải thích đúng bản chất (~35–45 giây).
- **Cần trình bày:**
  - Nói thẳng: **Nhóm không đạt bất kỳ ngưỡng số ban đầu nào** đã đặt trong đặc tả:
    - Xưng hô đúng `> 90%` → đạt **`44.3%`** (`✗`).
    - Phát hiện hồi tưởng `> 95%` → recall **`0.55`** (`✗`).
    - Câu dịch vừa bong bóng `> 98%` → đạt **`83.7%`** (`✗`, ước lượng theo diện tích hộp thoại trên 1.586 câu).
    - Đọc tự nhiên → **`28/30`** câu trong mẫu đọc tự nhiên (Giang kiểm tay 30 câu bỏ đại từ, bốc ngẫu nhiên từ lượt chạy DeepSeek). Nói rõ đây chỉ là **mẫu nhỏ, một người chấm**, chưa phải user study, nên không tính là đạt mục tiêu.
  - **Tách rõ 2 ý khi giải thích phần xưng hô (tránh nhầm logic):**
    1. Toàn tập chỉ `44.3%` là do thước đo phạt các câu dịch tự nhiên bỏ đại từ (thực tế trên câu có gọi người nghe đạt `98.6%`).
    2. Nhìn sang khối xanh bên phải (**`658 / 673` cặp đến từ bảng nhân vật được nhóm duyệt**): con số này nhắc ta một giới hạn khác — thí nghiệm hiện tại mới chứng minh **trình dịch tuân thủ tốt cặp xưng hô khi đã có sẵn thông tin**, chứ **chưa chứng minh hệ thống tự suy ra quan hệ từ trang đầu tiên**.
- **Speaker note (Lý do đằng sau):**
  - Đây là slide ghi điểm học thuật cao nhất nếu nói đúng: hội đồng đánh giá rất cao sự trung thực khoa học (chỉ rõ *cái gì đã chứng minh được* vs *cái gì chưa chứng minh được* vì bảng nhân vật đã cho sẵn `658/673` dòng và người nói lấy từ nhãn).
  - Với `83.7%` vừa bong bóng: nếu thầy cô hỏi, bạn biết ngay nguyên nhân gốc là **158/259 câu tràn chỉ lố nhẹ ≤ 25% (nhiều câu dư 1–2 ký tự)** vì prompt hiện tại chưa truyền giới hạn `max_chars` của từng bóng vào cho LLM.

---

### Slide 9 · Tư duy tính toán & Hướng tiếp theo (*What computational thinking gave us, and what is next*)
- **Mục tiêu & thời lượng:** Đóng khung bài toán lại đúng chuẩn 4 trụ cột môn CSC10014 và nêu hướng phát triển sản phẩm thật (~35–45 giây).
- **Cần trình bày:**
  - **4 trụ cột Tư duy tính toán:**
    - *Decomposition (Phân rã):* tách 9 module giúp chạy lại ngoại tuyến và truy vết lỗi về đúng 1 khâu.
    - *Pattern Recognition (Nhận dạng mẫu):* viền tối, `十年前`, `お兄ちゃん`, `俺` → quy về các dấu hiệu đầu vào.
    - *Abstraction (Trừu tượng hoá):* mô hình hoá mỗi quan hệ thành một cạnh có hướng kèm bằng chứng.
    - *Algorithms (Thuật toán):* chấm điểm ngưỡng `≥ 3` + ngăn xếp hồi tưởng + quy tắc ưu tiên "gặp trước thắng trước".
  - **3 hướng đi tiếp (giải quyết đúng 3 lỗ hổng vừa thừa nhận ở Slide 7–8):**
    1. *Tự học người nói trong lúc đọc* — không dùng nhãn tay; chỉ hỏi lại người đọc khi model chưa chắc (đã có mẫu `Ai nói?` trong app).
    2. *Quan hệ thay đổi theo diễn biến truyện* — ví dụ đối thủ thành người yêu: **đã làm** phần phát hiện (mô hình dịch báo dòng tỏ tình / cầu hôn, kèm cặp mới; app hỏi người đọc ở mục `Quan hệ có thể đã đổi`, xác nhận thì áp dụng **từ trang N trở đi**, các trang trước giữ cặp cũ). Việc còn lại: đo trên một bộ truyện thật có quan hệ đổi (nhãn hiện chưa có trường hợp nào).
    3. *Đọc ngang từ chương mới* — tự tạo hồ sơ bộ truyện từ nguồn có trích dẫn, lọc chống spoiler.
  - Chốt bằng bài học kỹ thuật: **sửa thước đo trước khi chạy, mỗi lần đổi một biến, và giữ riêng một tập kiểm tra không chạm tới**.
- **Speaker note (Lý do đằng sau):**
  - Slide 9 nối thẳng Slide 8: không phải liệt kê ước mơ chung chung, mà mỗi ô `Next` đều là câu trả lời trực tiếp cho đúng lỗ hổng vừa chỉ ra (không phụ thuộc oracle/bảng nhân vật, xử lý chuyển đổi quan hệ, và hỗ trợ người đọc thực tế khi nhảy vào giữa bộ truyện).

---

### Slide 10 · Tổng kết (*Summary*)
- **Mục tiêu & thời lượng:** Chốt 1 câu đọng lại cuối bài (~10–15 giây).
- **Cần trình bày:**
  - *"Một trình dịch nhớ ai nói với ai, vào lúc nào, và luôn cho xem bằng chứng."*
  - Chỉ nhẹ vào đồ thị sổ *Tojime no Siora* bên phải. Cảm ơn thầy cô và mời đặt câu hỏi.
- **Speaker note (Lý do đằng sau):**
  - Kết ngắn, gọn, đúng lúc. Chuyển sang phần Q&A (có thể bấm nhảy sang Backup B1–B3 nếu thầy cô hỏi).

---

### Slide Backup B1 · B2 · B3 (Chỉ mở khi thầy cô hỏi)
- **B1 (Từ MVP 23/11 lên Final):** Mở khi thầy cô hỏi *"Từ buổi MVP tới nay nhóm làm thêm được gì?"* — cho thấy bước nhảy từ giao diện Streamlit + hộp màu giả lập sang web app đầy đủ (Đọc/So sánh/Ngữ cảnh/Số liệu), OCR + xoá vẽ chữ thật, upload ảnh raw + đoán người nói bằng vision model, hỗ trợ model local, bộ nhãn thật và CI test tự động.
- **B2 (Nguồn gốc từng con số):** Mở khi thầy cô chất vấn *"Số này lấy ở đâu, điều kiện đo thế nào?"* — minh bạch model (`deepseek-v4.1-flash-1017`), `oracle speakers`, `1 run` hay `in-sample`/`held-out`, và `RTX 4060` cho phần OCR/xoá chữ.
- **B3 (Tự chạy trên máy cá nhân):** Mở khi thầy cô hỏi *"Đây có phải browser extension hay web public không?"* — trả lời thẳng đây là web app chạy cục bộ (`setup.bat` → `start.bat` → `127.0.0.1:8000`), còn extension dịch trực tiếp trên web là bước tiếp theo.

---

## 4. Bảng Q&A dự kiến (Kèm số liệu & Slide đối chiếu)

| Thầy cô hỏi | Trả lời ngắn gọn, trúng trọng tâm |
|---|---|
| **"Đây có phải extension không? Chạy ở đâu?"** | Chưa phải extension hay web cloud. Đây là web app chạy cục bộ (`setup.bat` → `start.bat` mở `127.0.0.1:8000` trên Chrome/Edge/Firefox). Kiến trúc extension dịch đè trực tiếp trên web là bước sản phẩm tiếp theo. **(Slide B3)** |
| **"44,3% xưng hô có quá thấp không?"** | Không thấp nếu xét đúng bản chất tiếng Việt: đa số câu không gọi trực tiếp ai (vd *"Mắt cha tôi cũng kém"*), dịch tự nhiên bỏ đại từ nhưng bộ chấm cứng nhắc vẫn tính sai. Trên **72 câu có gọi người nghe**, độ chính xác là **`98,6%` (`71/72`)**; nhất quán cặp đạt **`92,9%`**. **(Slide 6 & Slide 9)** |
| **"Đọc tự nhiên đo thế nào?"** | Giang kiểm tay hai mẫu 30 câu bốc ngẫu nhiên (seed cố định) từ lượt chạy DeepSeek: **`28/30`** câu bỏ đại từ vẫn đọc tự nhiên; trong 30 câu bộ chấm tính sai, **`25/30`** tự xưng đúng và **`23/30`** không gọi người nghe. Mẫu nhỏ, một người chấm, nên chỉ cho thấy loại lỗi chứ không phải tỉ lệ chính xác. Dữ liệu ở `manual-check/`. **(Slide 8, báo cáo §7.3)** |
| **"Người nói lấy từ đâu trong bài đo?"** | Trong benchmark Slide 6: lấy từ nhãn (`oracle`) để đo riêng phần dịch khi biết đúng người nói. Khi người dùng upload trang raw như trong Demo: model thị giác (`Claude Haiku 5.5`) tự đoán, nên người nói ban đầu hiện dạng mô tả như `(boy, glasses)` và người đọc có thể xác nhận qua nút `Ai nói?`. Phần dự đoán người nói này chưa đo F1 chính thức. **(Slide 8 & Slide 9)** |
| **"Bảng nhân vật do ai làm? Có thiên vị không?"** | AI soạn nháp và thành viên nhóm duyệt sau khi đã xem nhãn (`658/673` câu lấy cặp từ bảng này). Nhóm thừa nhận thẳng đây là giới hạn: thí nghiệm chứng minh model dùng rất chuẩn cặp được cung cấp, chưa chứng minh hệ thống tự khám phá toàn bộ quan hệ từ đầu. **(Slide 8)** |
| **"F1 hồi tưởng 0,59 có đáng tin không?"** | `0,59` là kết quả *in-sample* (trên 200 trang đã dùng để tinh chỉnh). Con số trung thực hơn là **`0,50`** khi chạy *leave-one-series-out* (chỉnh 4 bộ, thử bộ thứ 5), và báo cáo cũng lưu ý vẫn có thể hơi lạc quan vì 24 bộ trọng số được thiết kế sau khi xem lỗi 5 bộ. **(Slide 7 & B2)** |
| **"Sao không dùng VLM (model thị giác) để phát hiện hồi tưởng?"** | Nhóm đã thử `qwen/qwen3-vl-4b` chạy cục bộ trên 200 trang: nó bắt được `47/55` trang quá khứ nhưng **báo nhầm tới `90/145` trang hiện tại** (hay nhầm bối cảnh cổ trang/cảnh tối là quá khứ), làm F1 tụt từ `0,59` xuống `0,49–0,51`. Do đó nhóm không đưa vào hệ thống. **(Slide 7)** |
| **"Nhận diện hồi tưởng 0,50 còn nâng cấp được không?"** | Có. Soi dữ liệu lỗi thấy `Hamlet` (`0/6`) bị rớt vì regex thiếu mốc năm tuyệt đối (`一八九八年`), thiếu hiragana (`ころ`), và 20/25 ca không có viền tối. Hướng đúng tiếp theo là đưa thoại của trang đặt cạnh **tóm tắt T4 trang trước** cho LLM text đánh giá ngữ cảnh liên tiếp (tránh nhầm như VLM nhìn ảnh rời), và chấm trên một tập chương liên tiếp mới hoàn toàn tách biệt. **(Slide 7)** |
| **"Tỉ lệ vừa bong bóng 83,7% cải thiện thế nào?"** | Phân tích 259 câu tràn cho thấy **158 câu (61%) chỉ lố nhẹ ≤ 25%** (nhiều câu dư đúng 1–2 ký tự, vd `58 > 57`). Lý do là payload hiện tại chưa truyền giới hạn `max_chars` của từng bóng vào cho LLM. Truyền thêm `max_chars` từng bóng (0 thêm lượt gọi API) và đo độ vừa thực tế từ engine vẽ chữ là bước tiếp theo. **(Slide 8)** |
| **"Trailer ghi 47%, sao slide ghi 44,3%?"** | Trailer dùng lượt chạy cũ trên 151 dòng trước khi chốt bộ nhãn 717 dòng và bộ chấm cuối. Số chính thức sau cùng nằm ở Slide 6 (`44,3%` trên 673 dòng). **(Slide B2)** |
| **"Chạy thật tốn bao nhiêu tiền và mất bao lâu?"** | Bộ demo 15 trang đôi tốn **`$0,025`** (`deepseek-v4.1-flash-1017` + `haiku-5.5`). OCR + đoán người nói mất **85 giây**, dịch + vẽ lại mất **98 giây** trên laptop GPU RTX 4060. Không muốn tốn phí có thể chạy model local 4B (đạt `40,5%` toàn tập, `94,4%` khi gọi người nghe). **(Slide 5 & Slide 6)** |
| **"p < 0,001 ở Slide 6 dựa trên giả định gì?"** | Kiểm định dấu chính xác (`exact sign test`, 241 thắng vs 4 thua) giả định các câu độc lập. Thực tế các câu trong cùng một bộ truyện có phụ thuộc ngữ cảnh với nhau, nhóm có ghi rõ hạn chế này ở báo cáo và B2. **(Slide B2)** |
| **"Nhóm không rành tiếng Nhật làm sao gán nhãn chuẩn?"** | Nhóm đối chiếu bản dịch tiếng Anh chính thức, dấu hiệu trực quan trên tranh và bảng danh mục dấu hiệu JP–VI; mọi bản nháp do AI gợi ý đều được thành viên nhóm rà lại (vd 19 nhãn hồi tưởng đã được sửa tay khi duyệt). **(Slide 3 & Report §8)** |
| **"So với MVP ngày 23/11 đã nâng cấp những gì?"** | Từ bản prototype Streamlit vẽ hộp màu trên 24 tình huống giả lập sang web app đọc hoàn chỉnh: vẽ chữ Việt thẳng vào bóng thoại, nhận upload trang raw, đoán người nói, hỗ trợ model local, thêm nút sửa xưng hô theo mốc trang (`Từ trang N trở đi`) + `Ai nói?`, và CI test tự động trên 2 bộ dữ liệu chuẩn. **(Slide B1)** |
| **"Sao một số chữ tiếng Nhật ngoài tranh không dịch?"** | Hiện app chỉ xoá và vẽ chữ nằm trong bóng thoại. Chữ hiệu ứng lớn (SFX) vẽ chồng lên nền tranh cần tách nét/inpaint phức tạp nên giữ nguyên phần tranh gốc — được ghi nhận là giới hạn phạm vi. **(Ngoài phạm vi Slide 3)** |
