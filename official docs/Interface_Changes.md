# Thay đổi giao diện app demo (nhánh `feat/web-frontend`, 24/11)

> Cập nhật 30/11: sau ghi chú này, nút **Dừng** là nút riêng, nút đang chạy chuyển xám, trang đã dịch được vẽ tiếng Việt lên tranh
> (khung màu hiện khi bấm "Hiện chữ Nhật"), và có thêm tải trang lên / xoá bộ đã tải. Xem `docs/guide.vi.md`.

> Cập nhật 07/12: mặc định app là trình đọc. Bốn chế độ, công tắc Sổ xưng hô, khung màu, bảng Lời thoại và nút Khoá cặp… (mục 2-5) chỉ hiện khi bật công tắc **Khám phá**. Mỗi trang dịch một lần; bản không sổ chỉ có khi bật **Dịch đối chiếu**.

Giao diện Streamlit (`src/app.py`) được thay bằng một ứng dụng web: React + TypeScript (`web/`, bản build ở `src/web/static/`)
trên một API FastAPI mỏng (`src/web/`). Không đổi pipeline, prompt, cache, cách chấm điểm. `pytest` 208/208, `vitest` 31/31.
Cùng một cache thì bản cũ và bản mới hiện **cùng bản dịch**. Chạy bằng `py -m src.web`.

## Thấy gì khi mở app

1. **Thanh bên:** danh sách bộ truyện (OpenMantra, Manga109), nút **Dịch cả bộ** ở góc dưới trái (thành nút **Dừng** kèm tiến độ khi đang chạy),
   dòng trạng thái mô hình và nút Cài đặt. Nút ở đầu thanh công cụ đóng/mở thanh bên; trạng thái được nhớ lại.
2. **Thanh công cụ:** bốn chế độ **Đọc / So sánh / Ngữ cảnh / Số liệu**, công tắc **Sổ xưng hô**, nút **Dịch trang** (menu kèm Dịch cả bộ, Dịch lại, Đọc lại từ trang đầu).
3. **Tranh:** mỗi bong bóng là một khung tô màu theo người nói (8 màu, cùng một người luôn cùng màu trong cả bộ), có số thứ tự đọc
   và nhãn cặp xưng hô. Bộ không có nhãn người nói giữ khung trung tính.
4. **Bảng bên phải ("Lời thoại"):** mỗi câu một dòng, cùng màu người nói với bong bóng; chip nguồn cặp xưng hô:
   **Khoá** (người đọc khoá), **Theo sổ**, **Suy luận** (từ vai, tuổi, quan hệ), **Cần xem lại** (trung tính).
   Bản **không sổ** khác thì hiện ngay dưới. Nút **Khoá cặp…** nằm ở dòng đang chọn.
5. **Ngữ cảnh / So sánh / Số liệu:** bốn tầng, đồ thị sổ và gói ngữ cảnh; hai bản cạnh nhau; độ chính xác xưng hô hoặc P/R/F1 hồi tưởng.
6. **Dấu ?** cạnh các mục khó hiểu (Cài đặt, công tắc Sổ xưng hô, khoá cặp, số liệu...) hiện giải thích ngắn khi rê chuột hoặc dùng Tab.
   Nội dung ở `web/src/hints.ts`.
7. **Chuyển động:** thanh bên và bảng phải trượt khi đóng/mở, trang đổi thì mờ chuyển, các dòng lời thoại hiện lần lượt sau khi dịch.
   Rê chuột và chọn dòng bằng ↑ ↓ luôn tức thì. Tôn trọng `prefers-reduced-motion`.
8. **Phím:** ← → đổi trang, ↑ ↓ chọn dòng, `Enter` dịch trang, `Ctrl+,` mở Cài đặt, `Esc` đóng.

## Màu và kiểu chữ

Giao diện sáng, tối hoặc theo hệ thống (Cài đặt). Mọi màu nằm ở `web/src/styles/tokens.css` (biến `light-dark()`; tám màu người nói là `--h0` đến `--h7`),
bố cục và chuyển động ở `web/src/styles/app.css`. Sửa xong chạy `cd web && npm run build` để cập nhật `src/web/static/`.

## Muốn quay lại bản Streamlit cũ

`git checkout 46b14e3 -- src/app.py .streamlit/config.toml tests/test_app_smoke.py` rồi `pip install streamlit` và chạy `streamlit run src/app.py`.
(`46b14e3` là commit cuối trước khi thay giao diện.)
