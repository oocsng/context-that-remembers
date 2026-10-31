#set page(
  paper: "a4",
  margin: (top: 1.4cm, bottom: 1.4cm, left: 1.5cm, right: 1.5cm),
  header: align(right)[
    #text(size: 7.5pt, fill: luma(100))[BÁO CÁO KỸ THUẬT: XÁC ĐỊNH BÀI TOÁN | DỊCH THUẬT TRUYỆN TRANH MANGA]
  ],
  footer: context [
    #line(length: 100%, stroke: 0.5pt + luma(180))
    #grid(
      columns: (1fr, 1fr),
      align(left)[#text(size: 7.5pt, fill: luma(100))[Đề tài: Ứng dụng Tư duy tính toán giải quyết bài toán dịch Manga Nhật - Việt]],
      align(right)[#text(size: 7.5pt, fill: luma(100))[Trang #counter(page).display("1/1", both: true)]]
    )
  ]
)

#set text(
  font: "Segoe UI",
  size: 9.3pt,
  lang: "vi",
  fill: luma(20)
)

#set par(
  justify: true,
  leading: 0.54em
)

// Document Header
#align(center)[
  #text(size: 13pt, weight: "bold", fill: luma(0))[
    XÁC ĐỊNH BÀI TOÁN CẦN GIẢI: DỊCH TỰ ĐỘNG MANGA NHẬT - VIỆT
  ]
  \ #v(2pt)
  #text(size: 9.5pt, weight: "bold", fill: luma(60))[
    BÀI TOÁN 1: Xác định đại từ xưng hô | BÀI TOÁN 2: Phân biệt và cô lập hồi tưởng
  ]
  \ #v(3pt)
  #line(length: 100%, stroke: 0.8pt + luma(90))
]

#v(5pt)

// Section 1: Overview
#block(
  fill: luma(250),
  stroke: 0.6pt + luma(180),
  inset: 7.5pt,
  radius: 2pt,
  width: 100%
)[
  #text(weight: "bold", size: 9.4pt, fill: luma(0))[1. TỔNG QUAN VẤN ĐỀ: VÌ SAO DỊCH MANGA SANG TIẾNG VIỆT LÀ THÁCH THỨC LỚN?] \
  #v(3pt)
  Dịch truyện tranh manga từ tiếng Nhật sang tiếng Việt là một bài toán xử lý ngôn ngữ rất đặc thù và khó khăn đối với các công cụ trí tuệ nhân tạo (AI) hiện nay. Thách thức này bắt nguồn từ sự khác biệt căn bản trong thói quen giao tiếp giữa hai nền ngôn ngữ:
  - *Đặc điểm tiếng Nhật trong manga:* Hơn 70% câu thoại bị lược bỏ hoàn toàn chủ ngữ hoặc tân ngữ. Tác giả chủ ý không nêu rõ ai đang nói với ai vì độc giả tiếng Nhật có thể tự suy luận dựa trên sắc thái đuôi câu, kính ngữ và biểu cảm nhân vật trong khung tranh.
  - *Đặc điểm bắt buộc của tiếng Việt:* Tiếng Việt không thể giao tiếp nếu thiếu hệ thống đại từ xưng hô phân cấp rõ ràng theo quan hệ thân tộc, tuổi tác hoặc vai vế xã hội (anh - em, chú - cháu, mày - tao, bố - con, sếp - tôi). Một câu thoại tiếng Việt nếu không có đại từ sẽ trở thành câu "nói trống không", gây phản cảm và khó hiểu cho độc giả.
  - *Hạn chế của các công cụ dịch hiện nay:* Khi gặp câu thoại bị lược bỏ đại từ, AI thông thường rơi vào hai tình trạng: hoặc dịch thành cặp "tôi - bạn" vô cảm như dịch thư từ tiếng Anh, hoặc tự ý đoán bừa một đại từ làm sai lệch hoàn toàn tính cách nhân vật và quan hệ trong tác phẩm.
]

#v(8pt)

// Section 2: Problem 1
#text(weight: "bold", size: 9.8pt, fill: luma(0))[2. BÀI TOÁN 1: XÁC ĐỊNH ĐẠI TỪ XƯNG HÔ TRONG BỐI CẢNH TỈNH LƯỢC]

#v(3.5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[2.1. Định nghĩa bài toán:] \
Bài toán đặt ra là: Làm thế nào để từ một câu thoại tiếng Nhật đã bị lược bỏ toàn bộ chủ ngữ và tân ngữ, hệ thống có thể tự động xác định chính xác danh tính người nói, người nghe và mối quan hệ giữa họ, từ đó lựa chọn đúng cặp đại từ xưng hô tiếng Việt tự nhiên và chuẩn mực nhất.

#v(5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[2.2. Các thách thức cốt lõi cần giải quyết (Rút gọn):]
#v(2.5pt)
- *Thiếu thông tin bề mặt:* Câu thoại gốc không có chủ ngữ hay tân ngữ; hệ thống bắt buộc phải kết hợp hình ảnh nhân vật và bối cảnh câu chuyện để suy ra người nói - người nghe.
- *Hệ thống xưng hô tiếng Việt phức tạp:* Phân cấp nghiêm ngặt theo tuổi tác, thân tộc và địa vị xã hội; việc chọn sai đại từ sẽ làm sai lệch hoàn toàn tính cách và tâm lý nhân vật.
- *Duy trì tính nhất quán dài hạn:* Phải ghi nhớ và đồng bộ quan hệ xưng hô của từng cặp nhân vật xuyên suốt hàng trăm chương truyện, tránh việc mỗi chương dịch một kiểu.
- *Tôn trọng sự mờ danh tính:* Phải nhận biết khi nào tác giả cố tình giấu danh tính nhân vật (như trong truyện trinh thám) để không tự ý điền đại từ cụ thể làm lộ bí mật cốt truyện.

#v(5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[2.3. Mục tiêu và yêu cầu đầu ra của Bài toán 1:]
#v(2.5pt)
- Tự động nhận diện chính xác cặp nhân vật giao tiếp (ai đang nói với ai) cho từng bóng thoại trên trang truyện.
- Khôi phục chính xác cặp đại từ xưng hô tiếng Việt tự nhiên, phù hợp với vai vế, tính cách và ngữ cảnh giao tiếp.
- Loại bỏ hoàn toàn lối dịch máy móc "tôi - bạn", tạo ra lời thoại thuần phong mỹ tục và giàu sắc thái tình cảm.
- Bảo đảm tính nhất quán trong cách xưng hô của từng cặp nhân vật xuyên suốt toàn bộ bộ truyện.

#pagebreak()

// PAGE 2
#text(weight: "bold", size: 9.8pt, fill: luma(0))[3. BÀI TOÁN 2: PHÂN BIỆT VÀ CÔ LẬP PHÂN CẢNH HỒI TƯỞNG (FLASHBACK)]

#v(3.5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[3.1. Định nghĩa bài toán:] \
Trong nghệ thuật truyện tranh manga, cốt truyện thường xuyên đan xen giữa dòng thời gian thực tại và các đoạn hồi tưởng ký ức quá khứ (flashback). Bài toán đặt ra là: Làm thế nào để hệ thống tự động nhận biết chính xác khi nào câu chuyện bước vào một đoạn hồi tưởng và khi nào quay trở lại hiện tại, từ đó cô lập ngữ cảnh dịch thuật cho từng mốc thời gian riêng biệt.

#v(5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[3.2. Các thách thức cốt lõi cần giải quyết (Rút gọn):]
#v(2.5pt)
- *Tín hiệu thời gian nằm ở hình ảnh:* Bước nhảy quá khứ trong manga được biểu đạt qua thị giác (rãnh tranh màu đen, viền lượn sóng/nét đứt); các mô hình AI thuần văn bản sẽ hoàn toàn không thể nhận biết.
- *Lẫn lộn ngữ cảnh (Context Contamination):* Nguy cơ áp đặt nhầm vị thế và cách xưng hô hiện tại (ví dụ "sếp - tôi") vào phân cảnh hồi tưởng thời thơ ấu (khi hai nhân vật còn là bạn bè xưng "cậu - tớ").
- *Xác định ranh giới phân cảnh:* Đoạn hồi tưởng có độ dài linh hoạt (từ vài khung tranh đến cả chương), đòi hỏi hệ thống phải bắt trúng điểm bắt đầu và điểm kết thúc để chuyển đổi chế độ dịch.

#v(5pt)
#text(weight: "bold", size: 9.0pt, fill: luma(40))[3.3. Mục tiêu và yêu cầu đầu ra của Bài toán 2:]
#v(2.5pt)
- Tự động phát hiện chính xác ranh giới bắt đầu và kết thúc của các phân cảnh hồi tưởng trên từng trang truyện.
- Cô lập hoàn toàn phạm vi ngữ cảnh dịch thuật giữa các mốc thời gian khác nhau, ngăn chặn triệt để hiện tượng lẫn lộn xưng hô.
- Điều chỉnh linh hoạt quan hệ và cách xưng hô của nhân vật khớp đúng với từng giai đoạn lịch sử trong cốt truyện.

#v(8pt)

// Section 4: Coordination between 2 Problems
#block(
  fill: luma(250),
  stroke: 0.6pt + luma(180),
  inset: 7.5pt,
  radius: 2pt,
  width: 100%
)[
  #text(weight: "bold", size: 9.4pt, fill: luma(0))[4. MỐI QUAN HỆ TƯƠNG HỖ VÀ Ý NGHĨA KHOA HỌC CỦA ĐỀ TÀI] \
  #v(3pt)
  Hai bài toán trên không tách rời mà có mối quan hệ bổ trợ chặt chẽ, tạo thành giải pháp toàn diện cho dịch thuật manga:
  - *Bài toán 2 đóng vai trò định vị thời gian:* Giúp hệ thống trả lời câu hỏi "Phân cảnh này đang diễn ra ở thời điểm nào (hiện tại hay quá khứ)?", từ đó thiết lập phạm vi ngữ cảnh và quan hệ nhân vật tương ứng.
  - *Bài toán 1 đóng vai trò xử lý ngôn ngữ:* Dựa trên mốc thời gian đã được xác định, hệ thống giải quyết tiếp câu hỏi "Trong thời điểm đó, hai nhân vật này xưng hô với nhau như thế nào?", từ đó chọn đúng đại từ tiếng Việt.
  - *Ý nghĩa thực tiễn:* Việc kết hợp giải quyết đồng thời hai bài toán giúp tạo ra các bản dịch manga tự động vừa chính xác về ngữ nghĩa, vừa tự nhiên, giàu cảm xúc, giữ trọn vẹn văn phong tác giả và loại bỏ triệt để các hạt sạn dịch thuật phổ biến hiện nay.
]

#v(8pt)

// References
#line(length: 100%, stroke: 0.5pt + luma(180))
#v(2.5pt)
#text(size: 7.2pt, fill: luma(70))[
  *Tài liệu tham khảo chính:* \
  [1] Kinsui, S. (2003). _Vācharu Nihongo: Yakuwarigo no Nazo_ (Bí ẩn của Ngôn ngữ Vai trò). Tokyo: Iwanami Shoten. \
  [2] Hinami, R., & Ishiwatari, S. (2021). Towards Fully Automated Manga Translation. _arXiv:2012.14271_. \
  [3] Manabe, K., et al. (2025). Context-Aware Manga Translation using Multimodal LLMs. _Proc. of COLING 2025_, pp. 3394-3407. \
  [4] Hoàng Anh Thi & Trương Phương Thuý (2026). Khảo sát cấu trúc xưng hô và tỉnh lược phương tiện xưng hô trong giao tiếp tiếng Nhật và dịch thuật Nhật - Việt. _Tạp chí Khoa học ĐH Đại Nam_, tập 05(66).
]
