#set document(title: "Hướng dẫn chạy app demo", author: "Generation of Miracles")
#set page(paper: "a4", margin: (x: 2cm, y: 1.8cm),
  footer: context [#set text(size: 8.5pt, fill: rgb("#777777")); #h(1fr) #counter(page).display("1 / 1", both: true)])
#set text(font: "Segoe UI", size: 9.6pt, lang: "vi")
#set par(leading: 0.55em, spacing: 0.75em)
#let accent = rgb("#1F5E99")
#let muted = rgb("#666666")
#let codebg = rgb("#F0F2F5")
#show heading.where(level: 1): it => block(above: 1.1em, below: 0.55em, text(size: 12.5pt, weight: "bold", fill: accent, it.body))
#show raw.where(block: true): it => block(fill: codebg, inset: 6pt, radius: 3pt, width: 100%, text(size: 8.4pt, it))
#show raw.where(block: false): it => text(size: 8.8pt, fill: rgb("#333333"), it)
#show raw: set text(font: ("Cascadia Mono", "Consolas"))
#let note(body, c: rgb("#B7791F")) = block(fill: c.lighten(88%), stroke: (left: 2.5pt + c), inset: 7pt, width: 100%, body)
#set list(indent: 4pt, body-indent: 5pt, spacing: 0.55em)
#set enum(indent: 4pt, body-indent: 5pt, spacing: 0.65em)

#align(center)[
  #text(size: 19pt, weight: "bold")[Hướng dẫn chạy app demo]
  #v(-0.2em)
  #text(fill: muted, size: 9pt)[Nhóm Generation of Miracles · CSC10014 · chạy trên Windows (PowerShell)]
]
#v(0.3em)

App là giao diện web (`python -m src.web`), mở ngay trong trình duyệt. Mọi bản dịch đều do #strong[mô hình thật] tạo ra; app không còn chế độ offline. Khi đọc, mỗi trang được dịch một lần, #strong[có sổ xưng hô] (ledger, đủ ngữ cảnh); bản #strong[không có sổ] (baseline) chỉ được dịch khi bật #strong[Dịch đối chiếu], để so sánh. Chọn một trong hai cách chạy mô hình:

#table(columns: (auto, 1fr, 1fr), stroke: 0.5pt + rgb("#CCCCCC"), inset: 5pt,
  [], [*Remote API* (mục 2)], [*Local model* (mục 3)],
  [Cần gì], [API key của một dịch vụ tương thích OpenAI (DeepSeek, OpenRouter...)], [GPU (khuyến nghị ≥ 8GB VRAM) + Ollama hoặc LM Studio],
  [Chi phí], [Trả tiền theo lượng dùng], [Miễn phí, chạy trên máy],
  [Tốc độ / chất lượng], [Nhanh, thường tốt hơn], [Chậm hơn, phụ thuộc model và GPU],
)

= 1. Cài đặt lần đầu (cả hai cách)
#strong[Cách nhanh (Windows):] cài Python 3.10 trở lên và Node 24, rồi bấm đúp `setup.bat` một lần. Nó cài thư viện, tải model đọc chữ và vẽ lại, rồi hỏi: dịch bằng Remote API (chọn nhà cung cấp, dán khoá) hay Local model (Ollama hoặc LM Studio, nhập cổng và tên model; Ollama thì tự tải model); có dùng model đọc ảnh cục bộ để đoán người nói ở trang tải lên không; đọc và xoá chữ bằng CPU hay card đồ hoạ rời (DirectML). Câu trả lời được ghi vào `.env`, không cần tự sửa file. Từ đó chạy app bằng `start.bat` (nếu chọn Local, nó tự mở gateway trong cửa sổ nhỏ, không mở lại nếu cổng 8001 đang dùng). Chạy lại `setup.bat` và chọn "start over" để làm lại từ đầu; file cũ đổi tên thành `.env.old`.

Cài thủ công, nếu không dùng `.bat`. Mở PowerShell tại thư mục gốc repo:
```
git pull
py -m pip install -r requirements.txt
Copy-Item .env.example .env      # chỉ làm lần đầu, nếu chưa có file .env
```
File `.env` chứa cấu hình mô hình. #strong[Không bao giờ commit file này] (đã nằm trong `.gitignore`). Giao diện đã được build sẵn trong repo (`src/web/static/`), nên chạy app không cần Node. #strong[Node chỉ cần để vẽ tiếng Việt lên tranh và tải trang của bạn lên] (mục 5).

= 2. Cách 1: Remote API
+ Mở `.env`, điền ba dòng (ví dụ DeepSeek):
  ```
  MVP_API_BASE=https://api.deepseek.com/v1
  MVP_API_KEY=sk-...                     # key thật của bạn
  MVP_API_MODEL=deepseek-chat
  ```
  Dịch vụ nào tương thích OpenAI cũng được; chỉ cần đổi `MVP_API_BASE` và `MVP_API_MODEL`.
+ Chạy app:
  ```
  py -m src.web
  ```
+ Trình duyệt tự mở `http://127.0.0.1:8000`. Mở #strong[Cài đặt] (nút bánh răng ở góc dưới thanh bên, hoặc `Ctrl+,`), mục #strong["Mô hình dịch"] chọn #strong[Remote API].

= 3. Cách 2: Local model (Ollama + Local AI gateway)
Cần hai cửa sổ PowerShell chạy song song. (Nếu đã chọn Local trong `setup.bat` thì chỉ cần bấm `start.bat`; nó mở gateway giúp, nhưng không có `--no-external`.)
+ #strong[Cài Ollama] (https://ollama.com), mở app Ollama, rồi tải model:
  ```
  ollama pull qwen3:8b      # GPU 8GB; máy yếu hơn: qwen2.5:3b-instruct
  ```
+ Mở `.env`, đặt tên model vừa tải:
  ```
  LOCALAI_MODEL=qwen3:8b
  ```
+ #strong[Cửa sổ 1], chạy gateway (để mở suốt buổi):
  ```
  py -m src.localai --no-external
  ```
  Kiểm tra: mở `http://127.0.0.1:8001/healthz`, phải thấy `"status": "ok"`.
+ #strong[Cửa sổ 2], chạy app: `py -m src.web`. Trong Cài đặt, chọn #strong[Local].

#note[#strong[Về `--no-external`:] nếu bỏ cờ này và `.env` có `MVP_API_*`, gateway sẽ tự gửi sang Remote API những trang mà model local dịch hỏng (JSON lỗi, sót chữ Nhật...). Tốt cho chất lượng, nhưng tốn tiền và kết quả không còn là "thuần local". Khi đo cho báo cáo, nên giữ `--no-external`.]
#v(0.4em)
#note[#strong[Dùng LM Studio thay Ollama:] đặt `LOCALAI_LOCAL_BASE=http://127.0.0.1:1234/v1`, nạp model với #strong[context length ít nhất 16384] rồi bật server. Đã đo với `qwen/qwen3-vl-4b` (nhanh) và `qwen/qwen3-vl-8b` (chính xác hơn, chậm khoảng 2.7 lần).]
#v(0.4em)
#note(c: rgb("#B7791F"))[#strong[Qwen3 và chế độ "thinking":] Qwen3 mặc định viết suy luận dài trước khi trả lời, làm chậm và có thể làm hỏng JSON. Nếu thấy chậm hoặc lỗi JSON, chuyển sang `qwen2.5:7b-instruct`.]

= 4. Dùng app
- #strong[Chọn bộ truyện] ở thanh bên (nút ở góc trái thanh công cụ để đóng/mở): năm bộ OpenMantra có bảng nhân vật (đo xưng hô), năm bộ Manga109 (đo hồi tưởng); các bộ còn lại chỉ xem.
- #strong[Dịch trang] (hoặc `Enter`): trang đầu tiên của mỗi bộ cần chờ mô hình; các trang trước trang đang xem cũng được dịch theo thứ tự để giữ ngữ cảnh, các lần sau lấy từ cache. `←` `→` đổi trang, `↑` `↓` chọn dòng thoại.
- #strong[Dịch cả bộ] (nút ở góc dưới trái, hoặc trong menu cạnh nút Dịch trang): điền cache trước khi trình bày, ≈ 1 lần gọi mô hình mỗi trang (2 khi bật #strong[Dịch đối chiếu]), có nút #strong[Dừng] khi đang chạy. Nút xanh là bấm được; đang chạy thì chuyển xám.
- #strong[Demo không cần mạng]: cache khoá theo tên mô hình, lời nhắc và cài đặt. Cache của bản demo được làm ấm bằng `MVP_API_MODEL=deepseek/deepseek-v4.1-flash-1017:floor` (OpenRouter), `MVP_TRANSLATOR` không đặt là `local` và cài đặt mặc định (k=12, θ=0,7, grace=2, timeline gate bật); đổi một trong số đó là trượt cache. `results/cache` (3,3 MB) được commit sẵn bằng `git add -f` vì `results/` bị `.gitignore`, nhưng cache này làm trước quy tắc 9 của lời nhắc (quy tắc 9 đã vào `main`) nên không còn khớp: clone về phải làm ấm lại một lần; muốn dịch lại từ đầu thì bấm #strong[Dịch cả bộ] cho từng bộ (khoảng 30–45 phút, khoảng 0,3 USD cho cả mười bộ). Đã thử ngày 5/12 (trước quy tắc 9): trỏ `MVP_API_BASE` vào một cổng không có dịch vụ, cả mười bộ vẫn dịch xong từ cache, 0 lần gọi mô hình. Ảnh vẽ lại (`results/redraw_cache`, 8 MB) cũng được commit sẵn; trang nào không khớp thì sidecar cục bộ dựng lại khi mở trang (vài giây, không cần mạng).
- Trang đã dịch hiện #strong[tiếng Việt vẽ thẳng lên tranh] (cần cài ở mục 5). Bấm #strong["Hiện chữ Nhật"] (phím `J`) để xem tranh gốc; khi bật công tắc #strong[Khám phá] (góc phải thanh công cụ), mỗi bong bóng được #strong[tô màu theo người nói] và gắn nhãn cặp xưng hô; cùng màu đó hiện ở danh sách lời thoại bên phải. Rê vào dấu #strong[?] cạnh các mục để xem giải thích ngắn.
- Công tắc #strong[Khám phá] (mặc định tắt) hiện bảng lời thoại và bốn chế độ: #strong[Đọc], #strong[So sánh] (hai bản cạnh nhau), #strong[Ngữ cảnh] (4 tầng, đồ thị sổ, gói ngữ cảnh đưa vào lời nhắc), #strong[Số liệu] (độ chính xác xưng hô; hồi tưởng P/R/F1). Công tắc #strong["Sổ xưng hô"] chuyển giữa bản có sổ và không sổ (cần trang đã #strong[dịch đối chiếu]).
- #strong[Quan hệ đổi giữa truyện] (kẻ thù thành người yêu…): khi dịch, mô hình báo dòng nào cho thấy quan hệ vừa đổi, kèm cặp xưng hô mới. App không tự áp dụng: tới trang đó, chế độ đọc hiện thẻ hỏi trên trang (nút #strong["Áp dụng"]), và chế độ Ngữ cảnh hiện câu hỏi #strong["Quan hệ có thể đã đổi"]; #strong["Áp dụng từ trang N"] khoá cặp mới từ trang đó (các trang trước giữ cặp cũ), #strong["Không đổi"] bỏ câu hỏi.
- #strong["Khoá cặp…"] (chế độ Khám phá) hoặc #strong["Sửa xưng hô"] (khi đọc): chọn một dòng rồi ép cặp xưng hô; gỡ khoá ở chế độ Ngữ cảnh. #strong["Dịch lại trang…"] / #strong["Dịch lại cả bộ…"] (nút chính khi đã dịch xong, hoặc menu cạnh nút đó; có hỏi lại) bỏ câu đã lưu và dịch mới; bản cũ được chép vào `results/cache_backup/`.
- #strong[Cài đặt]: mô hình, #strong["Lưu câu trả lời của mô hình"] (cache ở `results/cache`; đổi model, hoặc muốn dịch lại từ đầu thì bấm #strong["Xoá toàn bộ bộ nhớ đệm…"] ở cuối Cài đặt, hoặc bỏ chọn ô này), #strong["Dịch đối chiếu (không sổ) cho chế độ khám phá"], θ, k, số trang làm mượt, cô lập hồi tưởng, giao diện sáng/tối.

= 5. Vẽ lại và tải trang của bạn lên
+ Cài Node 24 (https://nodejs.org), rồi tải model đọc chữ và vẽ lại (một lần, khoảng 160 MB; cần cho cả việc vẽ tiếng Việt lên các bộ có sẵn). `setup.bat` đã làm bước này; làm tay thì:
  ```
  cd redraw; npm install; npm run models; cd ..
  ```
+ Để đoán được người nói cần một model đọc được ảnh (gọi một lần mỗi trang). Dùng model cục bộ: chọn ở `setup.bat` (cùng server Ollama hoặc LM Studio, model phải đọc được ảnh). Hoặc điền trong `.env` một model trả phí (#strong[có tính phí]):
  ```
  MVP_VISION_API_BASE=https://openrouter.ai/api/v1
  MVP_VISION_API_KEY=sk-...
  MVP_VISION_MODEL=anthropic/claude-haiku-5.5
  ```
+ Muốn đọc và xoá chữ nhanh hơn, dùng card đồ hoạ rời (Windows, DirectML): chọn ở câu hỏi cuối của `setup.bat`, hoặc thêm `INPAINT_DEVICE=dml` vào `.env` rồi khởi động lại app. Trên RTX 3070 Laptop, mỗi trang mất 1,5-1,9 giây thay vì 8-16 giây trên CPU.
+ Chạy `py -m src.web` (hoặc `start.bat`), bấm #strong[Tải trang lên] ở thanh bên: tối đa 40 trang, mỗi ảnh 20 MB, PNG, JPEG hoặc WebP, xếp theo số trong tên tệp.
+ Chọn bộ vừa thêm (nhóm "Tải lên") rồi dịch như các bộ khác.
+ Nút #strong[thùng rác] cạnh tên bộ xoá cả bộ cùng ảnh trên máy, #strong[không hoàn tác được].

#note[Chữ do OCR đọc và người nói do model đoán nên có thể sai. Không dùng bộ tải lên để lấy số liệu.]

= 6. Lỗi thường gặp
#table(columns: (1fr, 1.5fr), stroke: 0.5pt + rgb("#CCCCCC"), inset: 5pt,
  [*Thấy lỗi*], [*Cách sửa*],
  [Trang chỉ có chữ "Chưa build giao diện"], [Thiếu `src/web/static/`: chạy `git pull` lại. Nếu vẫn thiếu: `cd web; npm install; npm run build`.],
  [#strong["Không dùng được mô hình đã chọn: ..."]], [Kiểm tra `.env` có đủ ba dòng `MVP_API_*` (Remote) hoặc `LOCALAI_MODEL` (Local), rồi bấm dịch lại; không cần khởi động lại app.],
  [Local: lỗi kết nối, không dịch được], [Gateway (cửa sổ 1) chưa chạy hoặc Ollama chưa mở. Kiểm tra `http://127.0.0.1:8001/healthz`.],
  [Local: rất chậm hoặc hết thời gian chờ], [Model quá lớn cho GPU. Dùng model nhỏ hơn (`qwen2.5:3b-instruct`).],
  [Local: lỗi 503, log LM Studio ghi "Context size has been exceeded"], [Nạp lại model trong LM Studio với context length 16384 trở lên.],
  [#strong["Đang có một tác vụ chạy. Bấm Dừng trước."]], [Chỉ chạy một lượt dịch một lúc: bấm #strong[Dừng] rồi thử lại.],
  [Trang vẫn hiện bản dịch cũ sau khi đổi model hay sửa code], [Bấm #strong["Xoá toàn bộ bộ nhớ đệm…"] ở cuối Cài đặt (hoặc xoá `results/cache`), hoặc bỏ chọn ô "Lưu câu trả lời của mô hình".],
  [#strong["Chưa cài OCR/vẽ lại..."]], [Chạy lệnh `npm` ở mục 5, rồi khởi động lại app.],
  [Bộ tải lên báo #strong["Chưa đoán được người nói"]], [Điền ba dòng `MVP_VISION_*`, khởi động lại app, xoá bộ đó và tải lên lại.],
  [Sau `git pull`, upload hoặc vẽ lại vẫn như cũ], [Tắt app, tắt tiến trình `node` còn giữ cổng 8788 rồi chạy lại. Lệnh tắt: `Get-NetTCPConnection -LocalPort 8788 -State Listen | % { Stop-Process -Id $_.OwningProcess -Force }`],
  [Cổng 8000 hoặc 8001 đã bị dùng], [Tắt cửa sổ PowerShell cũ. Cổng 8000: chạy `py -m src.web --port 8002`. Cổng 8001: đặt `LOCALAI_GATEWAY_PORT=8003` trong `.env`, rồi chạy lại gateway và app.],
)

= 7. Lấy số liệu không cần giao diện
```
py scripts/translate_openmantra.py --mode live --out results/om_ledger.json
py scripts/translate_openmantra.py --mode live --address-mode none --out results/om_none.json
py scripts/score_address.py results/om_ledger.json
```
Thay `--mode live` bằng `--mode local` để dùng Local model (gateway phải đang chạy).

#text(size: 8.3pt, fill: muted)[Chi tiết hơn: `docs/guide.vi.md` trong repo. Muốn sửa giao diện: `cd web; npm install; npm run dev` (mở cổng Vite, tự chuyển `/api` sang cổng 8000). Tên model gợi ý dựa trên hiểu biết lúc viết; nên thử với model rồi so điểm bằng `score_address.py`.]
