# Thay đổi giao diện app demo (nhánh `ui/ink-room-demo`, 16/11)

Chỉ đổi phần **hiển thị**: `src/app.py` (các đoạn vẽ giao diện) và `.streamlit/config.toml` (theme).
Không đổi pipeline, prompt, cache, cách chấm điểm, nút, nhãn, `key` hay 4 tab. `pytest` vẫn 167/167.
Cùng một cache thì bản cũ và bản mới hiện **cùng bản dịch**.

## Thấy gì khác khi mở app

1. **Nền đen** bằng theme có sẵn của Streamlit (không chèn CSS, nâng cấp Streamlit không vỡ).
2. **Tiêu đề** nêu đúng bài toán đã thu hẹp; pipeline hiện thành chuỗi các bước.
3. **Hàng 5 thẻ** trên các tab, cho trang đang xem: τ thứ tự đọc, số bóng biết người nói, cảnh + điểm hồi tưởng,
   FIFO, số cặp lấy theo sổ / số câu cần xem lại (chương benchmark: nhãn người gán của trang).
4. **Đọc truyện**
   - Cặp xưng hô vẽ thẳng lên tranh, màu theo nguồn (bảng dưới). Số thứ tự đọc thành chấm tròn màu người nói.
   - Trang bị chấm là hồi tưởng: viền màu đồng quanh ảnh.
   - Mỗi câu một thẻ; nếu bản **không ledger** khác thì hiện ngay dưới: `Không ledger: ...`.
   - Danh sách câu cuộn riêng bên cạnh ảnh.
   - Dải trang "Hệ thống / Nhãn người gán" (chỉ hiện khi chương có hồi tưởng hoặc là chương benchmark).
5. **Bốn tầng ngữ cảnh**: sổ xưng hô vẽ thành đồ thị có hướng A → B (bảng cũ vẫn ở dưới).
6. **C0 vs C1**: thẻ đếm số câu khác nhau, tô màu các dòng khác.
7. **Số liệu**: 3 con số chính kèm chênh lệch so với không ledger, biểu đồ thanh; chương benchmark có dải 40 trang
   so hệ thống với nhãn.

## Màu có nghĩa cố định

| Màu | Nghĩa |
|---|---|
| Ngà | 1 · người đọc khóa |
| Vàng sâm panh | 2 · theo sổ |
| Đồng xỉn | 3 · suy luận từ vai, tuổi, quan hệ |
| San hô | 4 · trung tính, `[Needs Review]` |
| Đồng (viền, ô) | hồi tưởng |

Bảng màu nằm ở đầu `.streamlit/config.toml` và `SOURCE_STYLE` trong `src/app.py`.

## Muốn quay lại bản cũ

`git checkout main -- src/app.py .streamlit/config.toml`
