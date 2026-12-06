/** Help texts of the "?" buttons, one short sentence each. Edit here; <Hint k="..."/> reads them by key. */
export const HINTS = {
  model: ['mô hình dịch', 'Remote API gọi mô hình từ xa, Local chạy mô hình trên máy bạn; thiếu cấu hình thì báo lỗi, không tự chuyển sang bên kia.'],
  theta: ['θ', 'Mức tin cậy tối thiểu để dùng một cặp xưng hô: tăng thì nhiều câu bị đánh dấu Cần xem lại hơn, giảm thì nhận cả những cặp ít chắc chắn.'],
  k: ['k', 'Số đơn vị lời thoại gần nhất mà bộ đệm giữ trước khi nén vào tóm tắt; tối đa 6 đơn vị mới nhất được đưa nguyên văn vào lời nhắc.'],
  grace: ['số trang làm mượt', 'Hồi tưởng kết thúc khi điểm thoát đạt ngưỡng, hoặc khi có hơn chừng này trang liền nhau không còn dấu hiệu hồi tưởng.'],
  gate: ['cô lập hồi tưởng', 'Khi bật, xưng hô và ngữ cảnh của đoạn hồi tưởng được tách riêng và bỏ đi khi quay về hiện tại, không lẫn sang các trang sau.'],
  ledger: ['sổ xưng hô', 'Bật để xem bản dịch dùng sổ xưng hô; tắt để xem bản dịch không có sổ, dùng làm mốc so sánh.'],
  explore: ['chế độ khám phá', 'Hiện phần phía sau: khung từng bóng thoại, bảng lời thoại, so sánh có/không sổ, ngữ cảnh và số liệu. Tắt để đọc như người dùng bình thường.'],
  compare: ['dịch đối chiếu', 'Dịch thêm mỗi trang một lần không có sổ xưng hô, chỉ để so sánh. Mỗi trang tốn hai lượt gọi mô hình thay vì một; trang đã có trong bộ nhớ đệm không tốn phí.'],
  status: ['trạng thái', 'Mô hình và cache đang dùng; chấm đỏ nghĩa là mô hình chưa dùng được, rê vào dòng chữ để xem lỗi.'],
  lock: ['khoá cặp', 'Khoá ghim cặp tự xưng và cách gọi người nghe cho đôi nhân vật này, riêng cho hiện tại hoặc hồi tưởng; các lần dịch sau luôn dùng đúng cặp đó.'],
  address: ['độ chính xác xưng hô', 'So cặp xưng hô trong bản dịch với nhãn đã kiểm tra, khi có sổ và khi không có sổ.'],
  flashback: ['phát hiện hồi tưởng', 'Hệ thống đoán trang nào là hồi tưởng rồi so với nhãn người gán: P là độ chính xác, R là độ phủ, F1 là điểm tổng hợp của hai số đó.'],
  gutter: ['bộ dò viền trang', 'Đo độ tối của viền trang (A) và của các dải giữa khung (C); cả hai cao chỉ là tín hiệu gợi ý hồi tưởng, chưa đủ để kết luận.'],
} as const satisfies Record<string, readonly [name: string, text: string]>

export type HintKey = keyof typeof HINTS
