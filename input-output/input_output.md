# ĐẶC TẢ INPUT VÀ OUTPUT CỦA BÀI TOÁN DỊCH THUẬT MANGA NHẬT - VIỆT

### Mô hình hóa dữ liệu đầu vào và kết quả đầu ra cho bài toán xưng hô và phân cảnh hồi tưởng

---

## 1. TÓM TẮT DỄ HIỂU: HỆ THỐNG NHẬN VÀO GÌ VÀ TRẢ RA GÌ?

Hệ thống dịch truyện manga hoạt động rất dễ hiểu: Chỉ cần đưa vào trang truyện tranh gốc kèm danh sách nhân vật. Hệ thống sẽ tự động xem hình vẽ, đọc câu chữ tiếng Nhật, xác định ai nói với ai, và tạo ra câu dịch tiếng Việt xưng hô đúng, không nhầm cảnh hồi tưởng, nằm vừa vặn bên trong ô thoại.

### Bảng luồng dữ liệu của hệ thống

| Đưa vào hệ thống (Input) | Cách hệ thống phân tích và xử lý | Kết quả nhận được (Output) |
| :--- | :--- | :--- |
| **1. Ảnh scan trang truyện manga** | Tìm vị trí các khung tranh và xác định vùng ô thoại trên trang. | Biết chính xác từng ô thoại nằm ở đâu |
| **2. Vị trí và hình dạng ô thoại** | Xem đuôi ô thoại chỉ vào ai, kiểm tra rãnh tranh màu trắng hay đen. | Biết rõ ai nói với ai, cảnh hiện tại hay hồi tưởng |
| **3. Chữ tiếng Nhật trong ô thoại** | Đọc chữ từ trên xuống dưới, nhận biết giọng điệu từ các từ đệm cuối câu. | Nội dung câu nói và phong cách của nhân vật |
| **4. Danh sách nhân vật và xưng hô** | Tra cứu cách xưng hô giữa từng cặp nhân vật theo mốc thời gian. | Câu dịch tiếng Việt xưng hô chuẩn, vừa khít ô thoại |

---

## 2. CHI TIẾT 4 ĐẦU VÀO (INPUT)
- **Input 1 - Ảnh scan trang truyện manga:** Tệp ảnh đen trắng rõ nét của từng trang truyện, hiển thị đầy đủ khung tranh, nét vẽ nhân vật và các ô thoại chứa chữ.
- **Input 2 - Vị trí và hình dạng ô thoại:** Tọa độ ô thoại; hướng đuôi nhọn trỏ vào nhân vật đang nói (hoặc ô thoại không đuôi là suy nghĩ/dẫn chuyện); rãnh tranh màu trắng (hiện tại) hay màu đen/viền lượn sóng (hồi tưởng).
- **Input 3 - Chữ tiếng Nhật trong ô thoại (OCR):** Chữ tiếng Nhật đọc dọc từ trên xuống dưới; các từ đệm cuối câu thể hiện cá tính (~ze, ~zo nam tính; ~wa, ~kashira nữ tính; ~jaro người già); kiểu ô thoại (nói to, nói nhỏ, tiếng hét).
- **Input 4 - Bảng nhân vật và xưng hô:** Danh sách nhân vật (tên, giới tính, tuổi tác); quy tắc xưng hô từng cặp (ví dụ: Conan gọi Ran là "chị", Shinichi gọi Ran là "cậu - tớ"); mốc thời gian hiện tại hay quá khứ.

---

## 3. CHI TIẾT 4 ĐẦU RA (OUTPUT)
- **Output 1 - Phân loại cảnh truyện:** Nhận diện chuẩn xác phân cảnh là hiện tại hay hồi tưởng quá khứ, cô lập ngữ cảnh để không lẫn lộn cách xưng hô giữa hai mốc thời gian.
- **Output 2 - Xác định người nói - nghe:** Chỉ rõ ai đang nói với ai; nếu tác giả cố ý giấu mặt nhân vật trong truyện trinh thám thì giữ nguyên trạng thái chưa rõ chứ không đoán bừa.
- **Output 3 - Giới hạn độ dài chống tràn:** Tính trước số từ tối đa cho phép để tiếng Việt (thường dài hơn 20% - 40%) không bị tràn chữ ra ngoài hình vẽ ô thoại.
- **Output 4 - Câu dịch tiếng Việt chuẩn:** Câu văn tự nhiên, xưng hô chuẩn xác theo vai vế thân tộc (anh - em, chú - cháu, mày - tao), tuyệt đối không dùng "tôi - bạn", nằm vừa vặn ô thoại.

---

## 4. VÍ DỤ MINH HỌA QUY TRÌNH CHUYỂN HÓA THỰC TẾ

| Dữ liệu đưa vào (Input) | Hệ thống nhận diện và xử lý | Kết quả tạo ra (Output) |
| :--- | :--- | :--- |
| Khung tranh có rãnh màu đen sẫm; đuôi ô thoại chỉ vào cậu bé Shinichi 7 tuổi; câu tiếng Nhật lược bỏ chủ ngữ: "Chotto matte yo!" | - Rãnh màu đen -> Nhận diện cảnh hồi tưởng quá khứ.<br>- Đuôi thoại trỏ vào Shinichi nhỏ đang nói với Ran nhỏ.<br>- Tra bảng xưng hô lúc nhỏ: Cặp xưng hô "cậu - tớ".<br>- Đo diện tích ô thoại -> Giới hạn tối đa 8 từ. | - Phân cảnh: Hồi tưởng thời thơ ấu.<br>- Cặp giao tiếp: Shinichi nhỏ nói với Ran nhỏ.<br>- Câu dịch hoàn chỉnh: *"Cậu đợi tớ một chút nhé!"*<br>(Xưng hô chuẩn xác, vừa khít ô thoại). |

---

## 5. TIÊU CHUẨN ĐÁNH GIÁ KẾT QUẢ
- **Đúng xưng hô:** Đạt trên 90% số câu thoại xưng hô chuẩn theo đúng vai vế thân tộc.
- **Đúng hồi tưởng:** Nhận diện chính xác trên 95% các phân cảnh quá khứ.
- **Vừa vặn ô thoại:** Trên 98% câu dịch nằm gọn gàng bên trong bóng thoại.
- **Độ tự nhiên:** Đọc trôi chảy, thuần Việt, xóa bỏ hoàn toàn lối dịch máy móc.
