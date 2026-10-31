#set page(
  paper: "a4",
  margin: (top: 0.9cm, bottom: 0.9cm, left: 1.2cm, right: 1.2cm),
  header: align(right)[
    #text(size: 7.0pt, fill: luma(100))[BÁO CÁO KỸ THUẬT: ĐẶC TẢ INPUT - OUTPUT | ĐỀ TÀI DỊCH THUẬT MANGA NHẬT - VIỆT]
  ],
  footer: [
    #line(length: 100%, stroke: 0.4pt + luma(180))
    #grid(
      columns: (1fr, 1fr),
      align(left)[#text(size: 7.0pt, fill: luma(100))[Học phần: Tư duy tính toán | Nhóm 2 - Đề tài Manga Translation]],
      align(right)[#text(size: 7.0pt, fill: luma(100))[Trang 1/1]]
    )
  ]
)

#set text(
  font: "Segoe UI",
  size: 8.0pt,
  lang: "vi",
  fill: luma(20)
)

#set par(
  justify: true,
  leading: 0.40em
)

// Header
#align(center)[
  #text(size: 11.5pt, weight: "bold", fill: luma(0))[
    ĐẶC TẢ INPUT VÀ OUTPUT CỦA BÀI TOÁN DỊCH THUẬT MANGA NHẬT - VIỆT
  ]
  \ #v(1pt)
  #text(size: 8.2pt, weight: "bold", fill: luma(60))[
    Mô hình hóa dữ liệu đầu vào và kết quả đầu ra cho bài toán xưng hô và phân cảnh hồi tưởng
  ]
  \ #v(2pt)
  #line(length: 100%, stroke: 0.7pt + luma(90))
]

#v(1.5pt)

// Section 1: Summary Block (Matching user's desired screenshot)
#block(
  fill: luma(252),
  stroke: 0.5pt + luma(180),
  inset: 5.5pt,
  radius: 2pt,
  width: 100%
)[
  #text(weight: "bold", size: 8.4pt, fill: luma(0))[1. TÓM TẮT DỄ HIỂU: HỆ THỐNG NHẬN VÀO GÌ VÀ TRẢ RA GÌ?] \
  #v(1.5pt)
  Hệ thống dịch truyện manga hoạt động rất dễ hiểu: Chỉ cần đưa vào trang truyện tranh gốc kèm danh sách nhân vật. Hệ thống sẽ tự động xem hình vẽ, đọc câu chữ tiếng Nhật, xác định ai nói với ai, và tạo ra câu dịch tiếng Việt xưng hô đúng, không nhầm cảnh hồi tưởng, nằm vừa vặn bên trong ô thoại.
  
  #v(2.5pt)
  #table(
    columns: (1.05fr, 1.25fr, 1.15fr),
    stroke: 0.35pt + luma(160),
    fill: (x, y) => if y == 0 { luma(235) } else { luma(255) },
    inset: 3.8pt,
    align: (left, left, left),
    table.header(
      [*Đưa vào hệ thống (Input)*],
      [*Cách hệ thống phân tích và xử lý*],
      [*Kết quả nhận được (Output)*]
    ),
    [1. Ảnh scan trang truyện manga],
    [Tìm vị trí các khung tranh và xác định vùng ô thoại trên trang.],
    [Biết chính xác từng ô thoại nằm ở đâu],

    [2. Vị trí và hình dạng ô thoại],
    [Xem đuôi ô thoại chỉ vào ai, kiểm tra rãnh tranh màu trắng hay đen.],
    [Biết rõ ai nói với ai, cảnh hiện tại hay hồi tưởng],

    [3. Chữ tiếng Nhật trong ô thoại],
    [Đọc chữ từ trên xuống dưới, nhận biết giọng điệu từ các từ đệm cuối câu.],
    [Nội dung câu nói và phong cách của nhân vật],

    [4. Danh sách nhân vật và xưng hô],
    [Tra cứu cách xưng hô giữa từng cặp nhân vật theo mốc thời gian.],
    [Câu dịch tiếng Việt xưng hô chuẩn, vừa khít ô thoại]
  )
]

#v(2pt)

// Section 2 & 3: Details in 2 balanced columns
#grid(
  columns: (1fr, 1fr),
  gutter: 6pt,
  [
    #block(
      stroke: 0.45pt + luma(180),
      fill: luma(255),
      inset: 5.5pt,
      radius: 2pt
    )[
      #text(weight: "bold", size: 8.3pt, fill: luma(0))[2. CHI TIẾT 4 ĐẦU VÀO (INPUT)] \
      #v(1.5pt)
      - *Input 1 (Ảnh scan manga):* Tệp ảnh đen trắng rõ nét của từng trang truyện, hiển thị đầy đủ khung tranh, nét vẽ nhân vật và các ô thoại chứa chữ.
      #v(1.5pt)
      - *Input 2 (Vị trí & hình dạng ô thoại):* Tọa độ ô thoại; hướng đuôi nhọn trỏ vào nhân vật đang nói (hoặc ô thoại không đuôi là suy nghĩ/dẫn chuyện); rãnh tranh màu trắng (hiện tại) hay màu đen/viền lượn sóng (hồi tưởng).
      #v(1.5pt)
      - *Input 3 (Chữ tiếng Nhật OCR):* Chữ tiếng Nhật đọc dọc từ trên xuống dưới; các từ đệm cuối câu thể hiện cá tính (~ze, ~zo nam tính; ~wa, ~kashira nữ tính; ~jaro người già); kiểu ô thoại (nói to, nói nhỏ, tiếng hét).
      #v(1.5pt)
      - *Input 4 (Bảng nhân vật & xưng hô):* Danh sách nhân vật (tên, giới tính, tuổi tác); quy tắc xưng hô từng cặp (ví dụ: Conan gọi Ran là "chị", Shinichi gọi Ran là "cậu - tớ"); mốc thời gian hiện tại hay quá khứ.
    ]
  ],
  [
    #block(
      stroke: 0.45pt + luma(180),
      fill: luma(255),
      inset: 5.5pt,
      radius: 2pt
    )[
      #text(weight: "bold", size: 8.3pt, fill: luma(0))[3. CHI TIẾT 4 ĐẦU RA (OUTPUT)] \
      #v(1.5pt)
      - *Output 1 (Phân loại cảnh truyện):* Nhận diện chuẩn xác phân cảnh là hiện tại hay hồi tưởng quá khứ, cô lập ngữ cảnh để không lẫn lộn cách xưng hô giữa hai mốc thời gian.
      #v(1.5pt)
      - *Output 2 (Xác định người nói - nghe):* Chỉ rõ ai đang nói với ai; nếu tác giả cố ý giấu mặt nhân vật trong truyện trinh thám thì giữ nguyên trạng thái chưa rõ chứ không đoán bừa.
      #v(1.5pt)
      - *Output 3 (Giới hạn độ dài chống tràn):* Tính trước số từ tối đa cho phép để tiếng Việt (thường dài hơn 20% - 40%) không bị tràn chữ ra ngoài hình vẽ ô thoại.
      #v(1.5pt)
      - *Output 4 (Câu dịch tiếng Việt chuẩn):* Câu văn tự nhiên, xưng hô chuẩn xác theo vai vế thân tộc (anh - em, chú - cháu, mày - tao), tuyệt đối không dùng "tôi - bạn", nằm vừa vặn ô thoại.
    ]
  ]
)

#v(2pt)

// Section 4: Compact Real-world Example
#block(
  fill: luma(250),
  stroke: 0.5pt + luma(180),
  inset: 5.5pt,
  radius: 2pt,
  width: 100%
)[
  #text(weight: "bold", size: 8.3pt, fill: luma(0))[4. VÍ DỤ MINH HỌA QUY TRÌNH CHUYỂN HÓA THỰC TẾ] \
  #v(1.5pt)
  #table(
    columns: (1.05fr, 1.35fr, 1.25fr),
    stroke: 0.35pt + luma(160),
    fill: (x, y) => if y == 0 { luma(235) } else { luma(255) },
    inset: 3.8pt,
    align: (left, left, left),
    table.header(
      [*Dữ liệu đưa vào (Input)*],
      [*Hệ thống nhận diện và xử lý*],
      [*Kết quả tạo ra (Output)*]
    ),
    [Khung tranh có rãnh màu đen sẫm; đuôi ô thoại chỉ vào cậu bé Shinichi 7 tuổi; câu tiếng Nhật lược bỏ chủ ngữ: "Chotto matte yo!"],
    [
      - Rãnh màu đen -> Nhận diện cảnh hồi tưởng quá khứ.\
      - Đuôi thoại trỏ vào Shinichi nhỏ đang nói với Ran nhỏ.\
      - Tra bảng xưng hô lúc nhỏ: Cặp xưng hô "cậu - tớ".\
      - Đo diện tích ô thoại -> Giới hạn tối đa 8 từ.
    ],
    [
      - Phân cảnh: Hồi tưởng thời thơ ấu.\
      - Cặp giao tiếp: Shinichi nhỏ nói với Ran nhỏ.\
      - Câu dịch hoàn chỉnh: *"Cậu đợi tớ một chút nhé!"*\
      (Xưng hô chuẩn xác, vừa khít ô thoại).
    ]
  )
]

#v(1.5pt)

// Section 5: Evaluation Criteria
#block(
  stroke: 0.4pt + luma(190),
  fill: luma(255),
  inset: 4.5pt,
  radius: 2pt,
  width: 100%
)[
  #grid(
    columns: (1fr, 1fr),
    gutter: 10pt,
    [
      #text(weight: "bold", size: 7.8pt, fill: luma(30))[Tiêu chuẩn đánh giá kết quả:] \
      #text(size: 7.5pt, fill: luma(50))[
        - *Đúng xưng hô:* Đạt trên 90% số câu thoại xưng hô chuẩn theo vai vế thân tộc.\
        - *Đúng hồi tưởng:* Nhận diện chính xác trên 95% các phân cảnh quá khứ.
      ]
    ],
    [
      #text(weight: "bold", size: 7.8pt, fill: luma(30))[Chất lượng hoàn thiện:] \
      #text(size: 7.5pt, fill: luma(50))[
        - *Vừa vặn ô thoại:* Trên 98% câu dịch nằm gọn gàng bên trong bóng thoại.\
        - *Độ tự nhiên:* Đọc trôi chảy, thuần Việt, xóa bỏ hoàn toàn lối dịch máy móc.
      ]
    ]
  )
]
