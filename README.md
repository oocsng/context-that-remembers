# Realtime Manga Translator

Hệ thống hỗ trợ dịch thuật manga Nhật - Việt tương tác trực tiếp trên trình duyệt qua Chrome Extension và mô hình AI xử lý thị giác/ngôn ngữ.

Dự án thuộc học phần **Tư duy tính toán** (Generation of Miracles - Nhóm 5).

---

## 1. Kiến trúc hệ thống

Quy trình xử lý tuần tự theo thời gian thực (Real-time Pipeline):

```
Trang Manga (DOM/Canvas)
       │
       ▼ (Chrome Extension)
  Cắt ảnh Bounding Box
       │
       ▼ (OpenCV / ComicTextDetector)
  Phát hiện bóng thoại (BBox)
       │
       ▼ (manga-ocr)
  Nhận dạng ký tự tiếng Nhật (OCR)
       │
       ▼ (LLM / Qwen2.5 / Gemini)
  Dịch máy Nhật - Việt
       │
       ▼ (Shadow DOM Injection)
  Hiển thị Popover / Side-by-Side
```

- **Frontend**: Chrome Extension (Manifest V3), đóng gói giao diện trong Shadow DOM để tránh xung đột CSS với trang web gốc.
- **Backend / AI**:
  - Tách bóng thoại: OpenCV / ComicTextDetector.
  - OCR tiếng Nhật: `manga-ocr`.
  - Dịch thuật: Qwen2.5 (cục bộ) hoặc Gemini 1.5 Flash (hybrid cloud API).

---

## 2. Tiêu chí nghiệm thu định lượng (UAT Metrics)

Chất lượng hệ thống được đo lường tự động dựa trên 4 chỉ số:

| Chỉ số | Ngưỡng đạt | Công thức | Mục đích đo lường |
| :--- | :---: | :--- | :--- |
| **IoU** | $\ge 0.70$ | $\frac{\text{Area}(B_{\text{pred}} \cap B_{\text{gt}})}{\text{Area}(B_{\text{pred}} \cup B_{\text{gt}})}$ | Độ chính xác bao trọn vùng chữ của OpenCV |
| **CER** | $\le 5\%$ | $\frac{S + D + I}{N}$ | Tỷ lệ lỗi nhận dạng ký tự của `manga-ocr` |
| **SacreBLEU** | $\ge 35.0$ | $p_n = \frac{\text{Match}(n\text{-gram})}{\text{Total}(n\text{-gram})} \times \text{BP}$ | Độ chuẩn xác và tự nhiên của câu dịch LLM |
| **Latency** | $\le 1.8\text{s}$ | $t_{\text{crop}} + t_{\text{ocr}} + t_{\text{llm}} + t_{\text{inject}}$ | Tổng thời gian xử lý toàn trình trên mỗi trang |

---

## 3. Bộ dữ liệu đối chuẩn (Benchmark Dataset)

Thư mục `dataset/` lưu trữ 10 trang manga mẫu tuyển chọn từ tập ngữ liệu học thuật **Manga109** (Đại học Tokyo), phục vụ kiểm thử hồi quy và đo đạc chỉ số:

- **10 file ảnh**: `manga109_page_01.jpg` đến `manga109_page_10_test.jpg` (kèm trang đối chuẩn `SL-01: Aisazu ni wa Irarenai`).
- **File nhãn chuẩn**: `dataset/ground_truth_benchmark.json` chứa 81 bóng thoại có cấu trúc:

```json
{
  "page_id": "MN109-02",
  "reading_direction": "RTL",
  "bubbles": [
    {
      "bubble_id": "b01",
      "reading_order": 1,
      "bbox": { "x": 708, "y": 87, "w": 63, "h": 189 },
      "ja_ocr_truth": "あたしはナナ！！ ５さい！",
      "vi_gold_trans": "Tớ là Nana!! 5 tuổi rồi!",
      "continues_in": "b02"
    }
  ]
}
```

---

## 4. Đặc tả trải nghiệm người dùng (Bilingual UX)

- **Contextual Popover Cues**: Giữ nguyên vẹn tranh gốc; rê chuột kích hoạt popup bản dịch kèm phân tích từ vựng (debounce 150ms lọc rung, tự động lật hướng chống che mặt nhân vật).
- **Side-by-Side Dual-Layer**: Khung chia đôi màn hình (70% tranh gốc, 30% danh sách dịch), hỗ trợ đồng bộ cuộn và phát sáng hai chiều (two-way highlighting).
- **Phím tắt chuyển đổi**: Phím `T` để chuyển nhanh giữa chế độ tranh gốc, đè chữ tiếng Việt hoặc xem song ngữ.
