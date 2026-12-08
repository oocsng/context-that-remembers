# Hướng dẫn chi tiết (Tiếng Việt)

[Về README](../README.md)

### 1. Tổng quan đề tài

Dịch truyện tranh manga từ tiếng Nhật sang tiếng Việt gặp phải rào cản lớn khi áp dụng các mô hình dịch máy truyền thống:

1. **Tiếng Nhật thường xuyên lược bỏ đại từ:** Ngược lại, tiếng Việt bắt buộc phải sử dụng cặp xưng hô thân tộc có hướng ($A \rightarrow B \neq B \rightarrow A$) phân cấp theo vai vế, tuổi tác. Việc thiếu ngữ cảnh khiến AI thường dịch thành "tôi - bạn" vô cảm hoặc đoán bừa đại từ làm sai lệch tính cách nhân vật.
2. **Cốt truyện manga thường xuyên đan xen hồi tưởng (Flashback):** Sự chuyển dịch thời gian thường được gợi bằng hình ảnh (như rãnh đen) và lời dẫn chuyện. AI đọc cả chương truyện thường bị lẫn lộn ngữ cảnh (Context Contamination), mang cách xưng hô hiện tại (sếp - tôi) áp đặt vào phân cảnh thời thơ ấu (cậu - tớ).

Đề tài giải quyết bài toán trên bằng cách xây dựng cơ chế quản lý ngữ cảnh có nhận thức thời gian (State-Aware Memory), kết hợp bộ dò rãnh tối, từ chỉ thời gian và biểu diễn tri thức dạng sổ cái xưng hô (Address Ledger Stack).

---

### 2. Ánh xạ 4 trụ cột Tư duy tính toán (Computational Thinking)

- **Phân rã (Decomposition):** Bóc tách quy trình thành các bước độc lập: sắp xếp thứ tự đọc chuẩn Manga RTL $\rightarrow$ kiểm tra mốc thời gian (hiện tại vs hồi tưởng) $\rightarrow$ xác định người nói $\rightarrow$ dịch thuật có điều kiện ràng buộc.
- **Nhận dạng mẫu (Pattern Recognition):** Nhận diện mẫu rãnh tranh màu đen (*kuro-beta*), từ ngữ chỉ thời gian và các hạt trợ từ đuôi câu biểu thị cá tính (*shūjoshi*: `~ze`, `~wa`, `~jaro`).
- **Trừu tượng hóa (Abstraction):** Rút gọn không gian dữ liệu hàng triệu điểm ảnh thành **Sổ cái xưng hô (Address Ledger)** chỉ lưu 3 dữ kiện cốt lõi:
  1. Ai nói với ai ($u \rightarrow v$).
  2. Mốc thời gian nào (Hiện tại hay Hồi tưởng).
  3. Cặp đại từ xưng hô tương ứng và bằng chứng xác thực.
- **Thiết kế thuật toán (Algorithm Design):**
  - *Thuật toán 1 (điểm hồi tưởng):* cộng điểm từ rãnh tối và từ chỉ thời gian để quyết định trang bắt đầu hay kết thúc hồi tưởng; chạy trên CPU (khoảng 1 ms cho riêng phép đo viền tối; cả bước phân tích trung vị 15,7 ms/trang trên 200 trang đã gán nhãn, xem báo cáo).
  - *Thuật toán 2 (ngăn xếp sổ xưng hô):* lưu và khôi phục sổ (push/pop) khi chuyển dòng thời gian.
  - *Thuật toán 3 (chọn cặp xưng hô):* khoá của người đọc, rồi sổ, rồi suy luận từ lời thoại, cuối cùng là cặp trung tính cần xem lại.

---

### 3. Quy trình gán nhãn thủ công (Human Annotation Workflow)

Để nhóm chủ động tạo ground-truth đánh giá xưng hô và hồi tưởng mà không phụ thuộc vào AI:
1. **Xuất sang bảng tính Excel/CSV:** Chạy `python tools/manage_benchmark.py --export-csv` (sinh file `dataset/Manga109/flashback_gold.csv`, bộ hồi tưởng 200 trang). Thêm `--set address` cho bộ xưng hô (`dataset/openmantra/address_gold.csv`). Chi tiết hai bộ: [evaluation.md](evaluation.md) (tiếng Anh).
2. **Điền thông tin thẩm định:** Mở file CSV trong Microsoft Excel hoặc Google Sheets để phân chia công việc:
   - `vi_gold_trans` (câu dịch chuẩn) là **tùy chọn**: không chỉ số nào cần nó, việc chấm điểm dùng tập xưng hô chấp nhận được.
   - Khai báo vai trò người nói (`speaker`), người nghe (`listener`), và cách xưng hô tiếng Việt: bộ xưng hô dùng `self_terms` / `address_terms` (ví dụ `tớ`, `cậu`); bộ hồi tưởng có `pronoun_pair` tùy chọn (ví dụ `cậu - tớ`).
   - Đổi `human_verified` thành `TRUE` và ghi tên người duyệt (`annotator`).
3. **Đồng bộ ngược lại JSON:** Chạy `python tools/manage_benchmark.py --import-csv` để cập nhật tự động vào benchmark JSON.
4. **Theo dõi tiến độ hoàn thành:** Chạy `python tools/manage_benchmark.py --status`.

---

## MVP Prototype (Plan C): pipeline 4 tầng quản lý ngữ cảnh

**Bản demo web** (Plan C):
Tier 1 thứ tự đọc → Tier 2 người nói → Tier 3 DRPG + hồi tưởng → Tier 4 FIFO/tóm
tắt → dịch → guardrails, chạy trên các bộ truyện có sẵn trong `dataset/`; mọi bản
dịch do mô hình thật tạo ra (Remote API hoặc Local), không có chế độ offline.

### Chạy nhanh

**Windows:** cài [Python](https://www.python.org/downloads/) (3.10 trở lên, tick "Add python.exe to PATH") và [Node.js](https://nodejs.org/) 24, rồi bấm đúp `setup.bat` một lần (tải thư viện và model, rồi hỏi dịch bằng API từ xa hay model cục bộ: API thì chọn nhà cung cấp (DeepSeek, OpenRouter hoặc API tương thích OpenAI khác) và dán khoá; cục bộ thì chọn [Ollama](https://ollama.com) hoặc [LM Studio](https://lmstudio.ai), nhập cổng và tên model (Ollama: setup tự tải model), có thể chọn thêm model đọc ảnh cục bộ trên cùng server để đoán người nói ở trang tải lên, `start.bat` tự chạy gateway; cuối cùng hỏi đọc và xoá chữ bằng CPU hay card đồ hoạ rời. Không cần tự sửa file; chạy lại `setup.bat` và chọn "start over" để làm lại từ đầu, file cũ đổi tên thành `.env.old`). Từ đó chạy bằng `start.bat`.

Cài thủ công:

```bash
pip install -r requirements.txt

# 1) UI demo (mở trình duyệt ở 127.0.0.1:8000): dịch bằng mô hình thật (Remote API hoặc Local),
#    khoá API của mô hình đặt trong .env, xem bên dưới
python -m src.web          # sửa giao diện: cd web && npm install && npm run dev

# 2) Chạy headless toàn chapter + xuất báo cáo results/mvp_offline_run.json
python3 -m src.cli            # thử: --k 8 | --k 20 để quét FIFO

# 3) Test (không cần model hay mạng)
python3 -m pytest -q                    # 4 tầng, Local AI, cache, web API, upload
(cd web && npm ci && npm test)          # giao diện
(cd redraw && npm ci && npm test)       # sidecar OCR/vẽ lại
```

### Demo thật: có ledger vs không ledger

Demo không còn chế độ offline hay bản dịch giả lập. Mọi dòng tiếng Việt do một mô hình thật tạo ra. Khi đọc, mỗi trang được dịch **một lần**, có ledger (bảng nhân vật + ngữ cảnh 4 tầng). Bản không ledger (`address_mode="none"`, baseline thật, cùng mô hình) chỉ được dịch khi bật **Dịch đối chiếu** trong chế độ Khám phá, để so sánh; khi đó mỗi trang tốn hai lượt gọi.

**Chế độ đọc và chế độ Khám phá.** Mặc định ứng dụng là một trình đọc: trang đã dịch có chữ Việt vẽ lên tranh, "Hiện chữ Nhật" cho xem tranh gốc nguyên vẹn (không khung), không có bảng lời thoại hay các chế độ xem khác. Công tắc **Khám phá** (góc phải thanh công cụ, nhớ lại lần sau) hiện phần phía sau: khung và nhãn cặp xưng hô trên tranh gốc, bảng lời thoại, công tắc Sổ xưng hô, các chế độ So sánh / Ngữ cảnh / Số liệu và nhãn hồi tưởng của người gán. Ở So sánh và Số liệu, nút "Dịch đối chiếu N trang · ~$x" dịch thêm bản không sổ cho các trang đã đọc (giá ước tính theo chi phí trung bình đã đo một lượt gọi; trang có trong cache thì không tốn phí), rồi các trang đọc sau đó được dịch cả hai bản. Tắt lại trong Cài đặt thì không gọi gì thêm.

```bash
cp .env.example .env       # Remote: điền MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL
                           # Local: chạy `python3 -m src.localai`
python -m src.web         # chọn mô hình trong Cài đặt (Remote API hoặc Local)
```

1. Thanh bên liệt kê các bộ truyện. Cả 5 bộ OpenMantra dịch được (đo xưng hô, có bảng nhân vật); 5 bộ Manga109 (đo hồi tưởng) cũng dịch được. Nút ở đầu thanh công cụ đóng/mở thanh bên (nhớ lại lần sau). Cài đặt (mô hình, cache, θ, k, số trang làm mượt, timeline gate, giao diện sáng/tối) mở bằng nút bánh răng hoặc `Ctrl+,`; dấu **?** cạnh các mục giải thích ngắn từng thông số.
2. Bấm "Dịch cả bộ" (góc dưới trái thanh bên, hoặc mũi tên cạnh "Dịch trang") để điền cache trước khi trình bày (≈ 1 lần gọi mô hình mỗi trang, 2 khi bật Dịch đối chiếu; nút ghi cả chi phí ước tính khi nhà cung cấp báo giá; có nút "Dừng" khi đang chạy). Nút màu xanh là bấm được; đang chạy thì chuyển xám và không bấm được. Trang hoặc bộ đã dịch xong thì nút đổi thành "Dịch lại trang…" / "Dịch lại cả bộ…" và hỏi lại trước khi chạy. Câu trả lời lưu ở `results/cache/`; cùng một yêu cầu thì không gọi lại, đổi k, θ, khóa xưng hô hay ngữ cảnh thì tự gọi lại.
3. Trang đã dịch hiện **tiếng Việt vẽ thẳng lên tranh** (cần sidecar, xem "Upload và vẽ lại"). Bấm "Hiện chữ Nhật" (phím J) để xem tranh gốc; trong chế độ Khám phá mỗi bong bóng được tô màu theo người nói và gắn nhãn cặp xưng hô, cùng màu đó hiện ở danh sách lời thoại bên phải. Phóng to trang bằng nút − / % / + ở góc dưới phải, hoặc phím `+`, `-`, `0` (vừa khung); đổi Nhật/Việt vẫn giữ nguyên chỗ đang xem. Bật/tắt công tắc **Sổ xưng hô** để xem hai lần chạy (có sổ / không sổ; cần trang đã dịch đối chiếu); chế độ "So sánh" xếp hai bản cạnh nhau (C0 vs C1); "Ngữ cảnh" hiện Tier 1-4, đồ thị sổ và gói ngữ cảnh đưa vào lời nhắc.
4. Chế độ "Số liệu" hiển thị tỷ lệ câu vừa bóng sau khi dịch: C1 trên các trang đã dịch, C0 khi đã dịch đối chiếu (cả hai trên cùng các trang đó). Bước kiểm độ dài ước lượng số ký tự vừa bóng theo diện tích. Tỷ lệ bằng số câu vừa bóng chia cho số câu có bản dịch. Câu tràn và câu trống được đếm riêng. OpenMantra có thêm số liệu xưng hô và giữ tên riêng (chấm bằng `scripts/score_address.py` trên nhãn đã kiểm tra, cả hai cột trên cùng các trang đã dịch đối chiếu). Manga109 có thêm precision, recall và F1 hồi tưởng.

Để chấm độ dài lại trên JSON đã lưu mà không gọi mô hình, chạy `python scripts/score_bubble_length.py results/om_ledger.json results/om_none.json --annotations dataset/openmantra/address_gold.json`. Tham số `--out` ghi thêm JSON thống kê và chi tiết từng câu tràn.

#### Khóa xưng hô, dịch lại và bộ nhớ đệm

- **Khoá và bỏ khoá:** chọn một dòng thoại rồi bấm "Khoá cặp…" để ép cặp xưng hô; mỗi khoá có nút "Bỏ khoá" riêng trong chế độ "Ngữ cảnh" (mục "Khoá của người đọc"). Gỡ một khóa thì đôi nhân vật đó quay về cặp do sổ hoặc suy luận quyết định, các khóa khác giữ nguyên.
- **Quan hệ đổi giữa truyện** (kẻ thù thành người yêu, bạn thành thù…): khi dịch, mô hình được hỏi thêm (quy tắc 9 của lời nhắc) dòng nào cho thấy quan hệ giữa người nói và người nghe vừa đổi; nó trả về quan hệ mới và cặp xưng hô mới. Ứng dụng không tự áp dụng: khi người đọc tới trang được đánh dấu, chế độ đọc hiện thẻ hỏi trên trang, và chế độ "Ngữ cảnh" hiện cùng câu hỏi ở mục "Quan hệ có thể đã đổi" (vd "Ken → Aya: đang tao - mày, từ trang 40 gợi ý anh - em (người yêu)"). "Áp dụng từ trang N" tạo khoá từ trang đó (các trang trước giữ cặp cũ, chỉ dịch lại từ trang N); "Không đổi" bỏ câu hỏi. Dấu hiệu kinship/chức danh trái với sổ trên 2 trang cũng tạo câu hỏi như trước. Đo ngày 6/12 với DeepSeek V4.1 Flash trên 10 bộ demo: lần chạy đầu (414 trang) không đánh dấu dòng nào (thử trên một trang tỏ tình dựng sẵn, quy tắc 9 bản đầu khiến mô hình chép lại cặp cũ); sửa lời nhắc xong, lần chạy thứ hai (395 trang, dừng ở trang 21/40 của YumeNoKayoiji khi khoá API hết hạn mức) không đánh dấu dòng nào ở 5 bộ OpenMantra (nhãn không có quan hệ đổi, nên mọi câu hỏi ở đó đều là báo nhầm) và đánh dấu 9 dòng tỏ tình / cầu hôn ở các bộ Manga109. 9 dòng đó không thành câu hỏi: nhãn Manga109 không có người nghe, nên app không dùng cặp xưng hô cho dòng nào ở các bộ này, và một câu hỏi cũng không đổi được bản dịch. Trên trang dựng sẵn, DeepSeek báo đúng 3/3 lời tỏ tình và 0/3 câu cãi nhau. Model cục bộ qwen3-vl-8b không làm được (0/2); thêm ví dụ vào lời nhắc thì nó chỉ chép ví dụ.
- **Dịch lại trang này…** (nút chính khi trang đã dịch, hoặc trong menu cạnh nút đó; có hộp xác nhận): bỏ câu trả lời đã cache của trang đang xem và dịch mới hoàn toàn. Các trang phía sau bị cắt khỏi lịch sử (ngữ cảnh của chúng đã đổi) và dịch lại khi bấm tới. Mục chỉ bật sau khi trang đã được dịch. "Đọc lại từ trang đầu" xoá lịch sử đọc nhưng giữ cache.
- **Dịch lại cả bộ…:** như trên cho mọi trang của bộ đang chọn, có hộp xác nhận (≈ 1 lần gọi mô hình mỗi trang, 2 khi bật Dịch đối chiếu).
- **Bản cũ không bị xóa.** Mọi tệp cache của các trang dịch lại được chuyển vào `results/cache_backup/<ngày-giờ>/`, mỗi lần bấm một thư mục, không ghi đè bản sao lưu đã có. Muốn lấy lại thì chép các tệp đó về `results/cache/`.
- **Dịch mới thật sự.** Trang dịch lại dùng nhiệt độ lấy mẫu ngẫu nhiên 0,5 đến 0,9 (các trang khác 0,3), để cùng một lời nhắc không trả lại bản y hệt. Việc này áp dụng cả khi tắt cache.
- **Tên tệp cache** là `<mã trang>__<băm>.json`, nên tìm lại được mọi bản của một trang. Tệp cache cũ chỉ có `<băm>.json` vẫn được dùng nhưng không tìm ra theo trang (không được sao lưu khi dịch lại theo trang).
- **Xoá toàn bộ bộ nhớ đệm…** (cuối Cài đặt, có hộp xác nhận): xoá `results/cache/` và `results/redraw_cache/`; mọi bộ trở về chưa dịch ngay, lần dịch sau gọi lại mô hình từ đầu (có thể tốn phí) và vẽ lại từ đầu. Giữ khoá xưng hô và `results/cache_backup/`. Không tự dịch lại, bị khoá khi đang dịch, không hoàn tác được.
- **Đổi `.env`** (địa chỉ, khóa hoặc tên mô hình) thì ứng dụng tự dựng lại translator ở lần chạy kế tiếp, không cần khởi động lại.
- **Chi phí từng lượt gọi.** Mỗi lượt gọi mô hình (dịch, hỏi lại, đọc ảnh) ghi số token và số tiền bị tính (OpenRouter trả về khi được hỏi) vào `results/usage_log.jsonl` (git bỏ qua). Cài đặt hiện số lượt gọi và số tiền từ lúc mở app. `python -m scripts.cost_probe --series <mã bộ> [--ledger-only]` đo một bộ không dùng cache (tốn phí thật). Đo ngày 5/12 trên bộ tải lên 15 trang (DeepSeek V4.1 Flash 1017, 1 lượt, không cache): trước là 30 lượt gọi, $0,0111, 98 s; chỉ bản có sổ là 15 lượt, $0,0065, 83 s. Lời nhắc lớn nhất 4.249 token, rất xa mốc 100k token mà từ đó Haiku 5.5 tính gấp 5 lần.
- **Demo từ cache.** Khoá cache gồm tên mô hình, lời nhắc và cài đặt. Cache của bản demo được làm ấm bằng `MVP_API_MODEL=deepseek/deepseek-v4.1-flash-1017:floor` (OpenRouter; `:floor` chọn nhà cung cấp rẻ nhất), `MVP_TRANSLATOR` không đặt là `local` (mặc định là `live`) và cài đặt mặc định (k=12, θ=0.7, grace=2, timeline gate bật): đổi một trong số đó là trượt cache. Cache của cả 10 bộ (414 trang, 851 tệp, 3,3 MB) được commit sẵn ở `results/cache/` (thư mục `results/` bị `.gitignore`, các tệp này được thêm bằng `git add -f`), nhưng cache này làm trước quy tắc 9 của lời nhắc (quy tắc 9 đã vào `main`) nên không còn khớp (kiểm tra ngày 8/12: bản clone mới trúng 0 trang): clone về phải làm ấm lại một lần; muốn dịch lại từ đầu thì bấm "Dịch cả bộ" cho từng bộ (khoảng 30–45 phút, khoảng 0,3 USD). Đã kiểm tra ngày 5/12 (trước quy tắc 9): đặt `MVP_API_BASE` vào một cổng không có dịch vụ rồi dịch lại cả 10 bộ vẫn xong, 0 lần gọi mô hình. Ảnh vẽ lại (`results/redraw_cache/`, 414 trang, 8 MB) cũng được commit sẵn; nó chỉ khớp khi bản dịch và ảnh trang không đổi, nếu không thì sidecar OCR/vẽ lại cục bộ dựng lại ở lần mở trang (vài giây, không cần mạng).
- **Chữ Nhật còn sót trong bản dịch**: dòng còn kana sau hai lần hỏi lại thì bị cắt kana, dòng còn kanji được giữ và guardrail báo "CÒN CHỮ NHẬT". Dấu kéo dài `ー` không tính là chữ Nhật.
- **Bong bóng nhãn gộp**: OpenMantra gộp câu chạy qua hai bong bóng vào một nhãn; bản web tách trang 8 của tojime_no_siora (`SPLIT_BALLOONS` trong `src/web/series.py`) thành hai bong bóng. Nhãn chấm điểm không đổi. Bộ tải lên không dùng nhãn: mọi vùng bộ dò thấy đều thành bong bóng.

Giới hạn cần nêu khi báo cáo (với các bộ có sẵn; bộ tải lên xem mục "Upload và vẽ lại"): người nói/người nghe và chữ/hộp thoại lấy từ nhãn (oracle, không chạy OCR); tóm tắt Tier 4 là tóm tắt trích xuất theo quy tắc, không dùng LLM; số liệu chỉ có giá trị cho mô hình và cấu hình vừa chạy; bộ Manga109 có người nói (Manga109Dialog) nhưng không có nhãn cặp xưng hô nên không đo xưng hô; hồi tưởng chỉ đo trên Manga109 (xem `official docs/Flashback_Algorithm_Changes.pdf`).

### Upload và vẽ lại

Bấm **Tải trang lên** ở thanh bên, đặt tên (không bắt buộc) và chọn ảnh trang tiếng Nhật: tối đa 40 trang, mỗi ảnh 20 MB, PNG, JPEG hoặc WebP, xếp theo số trong tên tệp. Ứng dụng đọc chữ (OCR), đồng thời hỏi model đọc ảnh ai đang nói cho các trang đã đọc xong (lần lượt từng trang, một lần gọi mỗi trang, có tính phí).

Bộ xuất hiện trong nhóm "Tải lên" **ngay khi trang đầu xong**, rồi dài dần: đọc và dịch được trong lúc các trang sau còn đang tải (dịch bắt đầu tính phí từ lúc đó). Bấm "Dịch cả bộ" lúc này thì lượt dịch đợi và dịch tiếp các trang mới cho đến khi tải xong. Bấm "Dừng" ở phần tải lên, hoặc lỗi giữa chừng, thì **giữ lại các trang đã xong** (thanh bên ghi còn thiếu); chưa trang nào xong thì không còn gì. Khi bật Dịch đối chiếu, hai bản dịch của mỗi trang (có sổ / không sổ) được gọi cùng lúc.

- Ảnh và kết quả đọc nằm ở `results/uploads/<mã bộ>/` (git bỏ qua).
- Xoá bộ đã tải lên bằng nút thùng rác cạnh tên bộ: xoá cả bộ cùng ảnh trên máy, **không hoàn tác được**. Không xoá được từng trang. Nút bị khoá khi đang dịch, và với bộ đang tải lên.
- Nếu Windows còn giữ tệp lúc xoá, thư mục `results/uploads/<mã bộ>.deleted/` có thể còn lại: xoá tay.
- Người nói do model đoán và chữ do OCR đọc, nên có thể sai; không dùng bộ tải lên để lấy số liệu.

OCR, đánh dấu và vẽ lại trang chạy trong một sidecar Node ở `redraw/` (cần cài Node, CI dùng bản 24). Vẽ tiếng Việt lên tranh áp dụng cho **mọi bộ**, không chỉ bộ tải lên:

```bash
cd redraw && npm install && npm run models   # chỉ lệnh này tải model (khoảng 160 MB), ứng dụng không tự tải
cd .. && python -m src.web                   # tự khởi động sidecar và tắt nó khi thoát (nếu tiến trình Python bị ép tắt, tiến trình node có thể vẫn chạy ở cổng 8788)
```

- Thiếu Node hoặc model thì web vẫn chạy và chế độ đọc tiếng Nhật có sẵn vẫn dùng được; các chức năng cần sidecar báo "Chưa cài OCR/vẽ lại: chạy npm run models trong redraw/".
- Sidecar đang chạy sẵn thì phải khởi động lại sau `npm run models` hoặc sau khi mã trong `redraw/` thay đổi: ứng dụng dùng lại tiến trình đang nghe ở cổng 8788.
- Đoán người nói cần `MVP_VISION_API_BASE`, `MVP_VISION_API_KEY`, `MVP_VISION_MODEL` trong `.env` (model đọc được ảnh; `setup.bat` ghi ba dòng này khi chọn model đọc ảnh cục bộ, hoặc dùng khoá OpenRouter). Thiếu thì vẫn upload được, nhưng bộ không có người nói và dòng cảnh báo hiện ở thanh bên. Điền xong thì xoá bộ đó và tải lên lại. `REDRAW_URL` (mặc định `http://127.0.0.1:8788`) là địa chỉ sidecar. Xem `.env.example`.
- Trang đã xoá chữ Nhật được lưu ở `results/redraw_cache/` (git bỏ qua, trừ cache demo đã commit sẵn): mở lại, tải lại trang hay khởi động lại app đều không phải chờ.
- Xoá chữ Nhật trên card rời (Windows): chọn card đồ hoạ ở câu hỏi cuối của `setup.bat` (hoặc thêm `INPAINT_DEVICE=dml` vào `.env`) rồi khởi động lại app và sidecar. Trên RTX 3070 Laptop, mỗi trang mất 1,5-1,9 giây thay vì 8-16 giây trên CPU.
- Đọc chữ (OCR) cũng chạy trên card khi có `INPAINT_DEVICE=dml`; chỉ cần `OCR_DEVICE` (`dml` hoặc `cpu`) khi muốn khác. Trên RTX 3070 Laptop, đọc chữ 40 trang mất 52 giây thay vì khoảng 160 giây; 540/554 câu giống hệt bản đọc bằng CPU.

Ghi công:

- Baberu OCR (Apache-2.0). Trained with the Manga109-s dataset (courtesy of the authors; http://www.manga109.org)
- Comic text and bubble detector (ogkalu, Apache-2.0)
- MI-GAN (Picsart, MIT)
- Patrick Hand font (OFL)

### Local AI: dịch trên máy, chỉ fallback API ngoài khi rớt cổng chất lượng

Model cục bộ (Ollama, Qwen2.5) phục vụ mọi câu; API ngoài chỉ bị tính tiền khi
model nhỏ vi phạm một trong 7 kiểm tra (sót chữ Nhật, thiếu bong bóng, tràn
bong bóng, sai glossary…). Từ 3/12 kiểm tra tên riêng hoạt động thật (trước đó đọc nhầm trường, không bao giờ chạy): khoảng 11% số lượt gọi bị đánh rớt vì lý do này hoặc lý do khác, nên khi bật API ngoài sẽ tốn thêm tiền. Đo benchmark thì chạy gateway với `--no-external`. Gateway nói giao thức OpenAI nên MVP không sửa code.

```bash
./scripts/setup_local_ai.sh     # lần đầu: cài Ollama + model (~1.9GB) + deps
python3 -m src.localai          # terminal 1: gateway :8001
python3 -m src.cli --mode local # terminal 2: MVP qua Local AI
```

LM Studio: nạp model với context length ít nhất 16384. Các luồng chạy song song chia nhau context, nên `qwen/qwen3-vl-8b` ở mặc định 10240 báo "Context size has been exceeded" ở trang dài và gateway trả 503.

### Kiểm tra tự động (CI)

`.github/workflows/ci.yml` chạy trên mọi pull request và trên `main` sau khi gộp:

| Job | Chạy |
|---|---|
| `python` | `pytest` |
| `web` | lint, test, build, và so `src/web/static/` với bản vừa build |
| `redraw` | typecheck, test (không cần model) |

- Sửa gì trong `web/` hoặc `redraw/packages/` thì chạy `cd web && npm run build` rồi commit luôn `src/web/static/`, nếu không job `web` báo đỏ.
- CI chỉ báo xanh hay đỏ, **không chặn được nút Merge** (repo private gói miễn phí không đặt được required checks). Đừng gộp khi còn đỏ.

### Cấu trúc

```
src/
  web/                  # FastAPI (python -m src.web): API, upload, gọi sidecar; static/ là bản build giao diện
  chapter.py            # ChapterRunner: điều phối Tier 1->4 -> dịch -> guardrails
  cli.py                # chạy offline/toàn chapter, xuất results JSON (--mode offline|live|local)
  data_model.py         # dataclass dùng chung
  metrics.py            # Kendall τ, pronoun C0/C1, guardrail, flashback P/R/F1, p50/p95
  guardrails.py         # Bước 7: độ dài / glossary / nhất quán đại từ / chữ Nhật còn sót
  tiers/
    t1_layout.py        # thứ tự đọc: phân cụm panel + RTL (τ = 0.94 trên 10 trang)
    t2_speaker.py       # người nói: annotation + rule Yakuwarigo (bằng chứng giới tính)
    t3_drpg.py          # DRPG + đóng băng hồi tưởng + push/pop ngăn xếp ngữ cảnh
    t4_buffer.py        # FIFO k + tóm tắt dài hạn + truy xuất đồ thị con
    gutter.py           # bộ dò gutter A+C + cue lời thoại thời gian
    flashback_score.py  # Thuật toán 1: điểm vào/ra hồi tưởng (đã tinh chỉnh 12/2026, xem official docs/Flashback_Algorithm_Changes.pdf)
  mt/
    translate_mock.py   # offline-deterministic (gold + giả lập C0)
    translate_api.py    # adapter API tương thích OpenAI (đọc .env)
    cache.py            # cache đĩa theo trang, sao lưu bản cũ khi dịch lại, hủy trang đang dịch
    speakers.py         # model đọc ảnh đoán người nói cho trang tải lên (MVP_VISION_*)
  localai/              # Local AI Gateway: local-first + fallback + train LoRA
    gateway.py          #   server FastAPI tương thích OpenAI (:8001)
    router.py           #   định tuyến local → quality gate → API ngoài
    quality.py          #   7 kiểm tra chất lượng bản dịch
    train/build_dataset.py  # sinh dữ liệu LoRA TÁI DÙNG prompt pipeline thật
web/                    # mã giao diện React + TypeScript (Vite)
redraw/                 # sidecar Node: tìm bong bóng, OCR, xoá chữ Nhật, vẽ chữ Việt
.github/workflows/      # CI
dataset/
  Manga109/             # images/, annotations/, flashback_gold.json, annotations_mvp.json (chương Nyan gán tay)
  openmantra/           # ảnh + annotation OpenMantra, address_gold.json, address_names.json
  lora/                 # dữ liệu huấn luyện sinh từ build_dataset.py (không có trong git)
tests/                  # pytest (không cần model hay mạng); test giao diện ở web/src/, sidecar ở redraw/
results/                # báo cáo chạy CLI (mvp_offline_run.json, localai_gateway_log.jsonl)
  cache/                #   câu trả lời của mô hình, tên tệp <mã trang>__<băm>.json (git bỏ qua, trừ cache demo đã commit sẵn)
  cache_backup/<giờ>/   #   câu trả lời cũ bị thay khi bấm "Dịch lại" (git bỏ qua)
official docs/mvp_finetune_log.md  # nhật ký chi tiết mọi finetune/tinh chỉnh từ công cụ có sẵn
scripts/build_annotations.py  # cũ: dựng annotations_mvp.json từ nhãn trang MN109-01..10, KHÔNG chạy được trên flashback_gold.json hiện tại
scripts/setup_local_ai.sh     # cài Ollama + model (lần đầu)
scripts/train_lora.sh         # LoRA mlx-lm + fuse (Apple Silicon)
```

### Minh bạch về mức hiện thực

- Với các bộ có sẵn, Tier 1-2 dùng annotation thay mô hình thị giác (quyết định
  scoping Plan C); trọng tâm AI nằm ở Tier 3-4 + prompt dịch. Chỉ bộ tải lên mới
  dùng OCR và model đọc ảnh.
- Không fine-tune trọng số mô hình nào trong MVP: chi tiết đầy đủ trong
  `official docs/mvp_finetune_log.md` (kể cả mọi tham số đã tinh chỉnh và số đo trước/sau).

---

## Quản lý xưng hô & Hồi tưởng (Address Terms & Flashbacks MVP)

Hai lệnh chính:

```bash
# 1) Đánh giá đa trục 3 cấu hình trên 2 chương (demo & nyan)
.venv/Scripts/python scripts/address_flashback_eval.py

# 2) Chạy pipeline CLI trên chương demo (Kenta)
.venv/Scripts/python -m src.cli --annotations dataset/demo_flashback/annotations.json --out results/demo_run.json
```
