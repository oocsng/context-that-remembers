import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def create_script_document(output_path):
    doc = Document()
    
    # 1-inch margins
    for s in doc.sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)

    # Base Normal Style
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    style.paragraph_format.line_spacing = 1.25
    style.paragraph_format.space_after = Pt(4)

    def add_p(text="", bold=False, italic=False, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=0, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        if text:
            r = p.add_run(text)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(size)
            r.font.bold = bold
            r.font.italic = italic
            r.font.color.rgb = color
        return p

    def add_h(text, level=1):
        if level == 1:
            p = add_p(text, bold=True, size=15, color=RGBColor(0xD0, 0x31, 0x2D), space_before=14, space_after=6)
        elif level == 2:
            p = add_p(text, bold=True, size=13, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=10, space_after=4)
        elif level == 3:
            p = add_p(text, bold=True, size=11.5, color=RGBColor(0x4B, 0x55, 0x63), space_before=6, space_after=2)
        return p

    # Header
    add_p("GENERATION OF MIRACLES · TƯ DUY TÍNH TOÁN CSC10014 · TRƯỜNG ĐH KHTN – ĐHQG-HCM", bold=True, size=10, color=RGBColor(0x6B, 0x72, 0x80), space_after=2)
    add_p("KỊCH BẢN THUYẾT TRÌNH 5 PHÚT — 5 THÀNH VIÊN (VI-EN)", bold=True, size=16, color=RGBColor(0xD0, 0x31, 0x2D), space_after=2)
    add_p("Kiến trúc quản lý ngữ cảnh 4 tầng cho dịch manga thời gian thực — Bản song ngữ chi tiết thuật toán", italic=True, size=12, color=RGBColor(0x1A, 0x1A, 0x1A), space_after=12)

    # Note
    p_box = doc.add_paragraph()
    p_box.paragraph_format.space_before = Pt(4)
    p_box.paragraph_format.space_after = Pt(12)
    r_box = p_box.add_run(
        "HƯỚNG DẪN SỬ DỤNG: Kịch bản đồng bộ hoàn toàn với bộ Slide 10 trang (Slide trình bày - Kiến trúc quản lý ngữ cảnh 4 tầng.pptx/.pdf). "
        "Kịch bản đi sâu chi tiết vào bản chất toán học và thuật toán của từng tầng (Panel-First Topological DAG, Yakuwarigo, DRPG, Context Stack Push/Pop, Sub-graph RAG, Syllable-budget Constrained Decoding). "
        "Mỗi thành viên có bản Tiếng Việt chính để tập dượt và bản English tương ứng khi hội đồng yêu cầu."
    )
    r_box.font.size = Pt(10)
    r_box.font.italic = True
    r_box.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)

    # 1. Phân vai và mốc thời gian
    add_h("1. Phân vai và mốc thời gian (Tổng thời lượng: 5 phút)", level=1)
    
    t1 = doc.add_table(rows=6, cols=5)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Phần", "Thành viên", "Slide", "Nội dung kỹ thuật trọng tâm", "Thời gian"]
    widths = [Inches(0.6), Inches(1.5), Inches(0.8), Inches(2.7), Inches(1.0)]

    for c_idx, title in enumerate(headers):
        cell = t1.cell(0, c_idx)
        cell.text = title
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.size = Pt(10)
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        set_cell_background(cell, "1A1A1A")
        set_cell_margins(cell, 120, 120, 150, 150)

    rows_data = [
        ("1", "Châu Tiến Phát", "Slide 1–2", "Mở đầu — Bài toán Zero-Anaphora (ZAR), lệch pha cú pháp Ja-Vi, ví dụ「止めたろ！」", "0:00–0:55 (55s)"),
        ("2", "Ao Trường Giang", "Slide 3–4", "Hiện trạng — Vì sao MLLM, Vector RAG và CoD thất bại; Tổng quan Middleware 4 tầng", "0:55–1:40 (45s)"),
        ("3", "Hồ Anh Khoa", "Slide 5", "Tầng 1 (Panel-First DAG, Kendall τ) & Tầng 2 (Hybrid Attribution, Yakuwarigo, F1)", "1:40–2:35 (55s)"),
        ("4", "Lê Nhật Huy", "Slide 6–7", "Tầng 3 (DRPG, cờ Gutter đen ~1ms, Context Stack Push/Pop, PAR) & Thực nghiệm Qwen", "2:35–3:40 (65s)"),
        ("5", "Nguyễn Minh Nghĩa", "Slide 8–10", "Tầng 4 (FIFO k, Sub-graph RAG, Spatially-Constrained Decoding N_max); Lộ trình 11 tuần", "3:40–4:45 (65s)")
    ]

    for r_idx, r_data in enumerate(rows_data):
        row = t1.rows[r_idx + 1]
        bg_col = "F9FAFB" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            cell = row.cells[c_idx]
            cell.text = val
            cell.paragraphs[0].runs[0].font.size = Pt(9.5)
            set_cell_background(cell, bg_col)
            set_cell_margins(cell, 100, 100, 120, 120)

    add_p("15 giây cuối (4:45–5:00) là quỹ thời gian dự phòng cho phần chốt cảm ơn và chuyển sang hỏi đáp.", italic=True, size=9.5, color=RGBColor(0x6B, 0x72, 0x80), space_before=4, space_after=14)

    # 2. Kịch bản chi tiết từng thành viên
    add_h("2. Kịch bản chi tiết từng thành viên (Song ngữ VI–EN)", level=1)

    # ---------------- PHẦN 1 ----------------
    add_h("Phần 1 · Châu Tiến Phát — Mở đầu & Thách thức Ngôn ngữ học", level=2)
    add_p("Slide 1–2 · 0:00–0:55 (55 giây) · Chuyển tiếp cho Ao Trường Giang", italic=True, size=10, color=RGBColor(0x6B, 0x72, 0x80))
    add_p("Nhiệm vụ: Giành chú ý bằng ví dụ đại từ ẩn; phân tích sự lệch pha ngôn ngữ học (typological divergence); nêu con số 51/53 đại từ bị lược bỏ và bài toán phân loại đa nhãn tôn ti tiếng Việt.", bold=True, size=10, color=RGBColor(0xD0, 0x31, 0x2D))

    add_p("Tiếng Việt — bản chính để tập:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p1_vi = (
        "Kính chào quý thầy cô và các bạn, chúng em là nhóm Generation of Miracles. Đề tài của nhóm là "
        "Kiến trúc điều phối ngữ cảnh đồ thị đa phương thức cho hệ thống dịch manga thời gian thực.\n"
        "Thách thức cốt lõi của đề tài bắt nguồn từ sự lệch pha cấu trúc ngôn ngữ học sâu sắc: tiếng Nhật là ngôn ngữ chắp dính, trật tự SOV "
        "và mang đặc tính tỉnh lược đại từ cực hạn — zero-anaphora. Khảo sát học thuật của Yoshimoto chỉ ra rằng 51 trên 53 đại từ trong hội thoại manga "
        "hoàn toàn bị ẩn khỏi bề mặt câu. Ngược lại, tiếng Việt là ngôn ngữ đơn lập, bắt buộc phân loại tường minh hệ thống đại từ thân tộc và tôn ti: "
        "anh–em, tao–mày, chú–cháu, hay tiền bối–hậu bối.\n"
        "Một câu thoại ngắn chỉ ba ký tự như 「止めたろ！」 không thể dịch đúng nếu xử lý từng khung tranh rời rạc. Mô hình bắt buộc phải giải bài toán "
        "khôi phục đại từ ẩn dựa trên bộ ba biến số: ai nói, nói với ai, và thời điểm phát ngôn thuộc hiện tại hay hồi tưởng. Dịch đứt đoạn sẽ gây loạn xưng hô, "
        "đảo ngược tôn ti và sụp đổ tính mạch lạc của câu chuyện. Để giải quyết triệt để, nhóm đề xuất kiến trúc điều phối đồ thị đa phương thức 4 tầng — bạn Giang sẽ trình bày tổng quan."
    )
    add_p(p1_vi, space_after=6)

    add_p("English — dùng khi được yêu cầu thuyết trình bằng tiếng Anh:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p1_en = (
        "Good morning, professors and peers. We are team Generation of Miracles, presenting our Multimodal Graph-Context Orchestration Architecture "
        "for Real-Time Manga Translation.\n"
        "The core challenge stems from deep typological divergence: Japanese is an agglutinative, SOV pro-drop language where subject and object pronouns "
        "are omitted at an extreme rate. Yoshimoto's benchmark shows that 51 out of 53 pronouns in manga dialogue are completely dropped. "
        "Conversely, Vietnamese is an isolating language strictly requiring explicit honorific and kinship pronoun pairs: anh–em, tao–mày, chú–cháu, or senpai–kouhai.\n"
        "An isolated three-character utterance like 「止めたろ！」 cannot be translated correctly frame-by-frame. The system must solve zero-anaphora resolution "
        "conditioned on speaker identity, addressee identity, and temporal state. Disconnected translation leads to pronoun collapse and character misattribution. "
        "To solve this, we introduce a four-tier architecture — Giang will now provide the overview."
    )
    add_p(p1_en, space_after=14)

    # ---------------- PHẦN 2 ----------------
    add_h("Phần 2 · Ao Trường Giang — Hiện trạng & Tổng quan Kiến trúc 4 tầng", level=2)
    add_p("Slide 3–4 · 0:55–1:40 (45 giây) · Nhận từ Phát, chuyển cho Khoa", italic=True, size=10, color=RGBColor(0x6B, 0x72, 0x80))
    add_p("Nhiệm vụ: Phân tích 3 lý do toán học/NLP khiến MLLM, Vector RAG và CoD thất bại; vẽ bức tranh lớn Middleware 4 tầng với nguyên tắc 'mỗi tầng một thuật toán, mỗi tầng một chỉ số đo'.", bold=True, size=10, color=RGBColor(0xD0, 0x31, 0x2D))

    add_p("Tiếng Việt — bản chính để tập:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p2_vi = (
        "Khảo sát tài liệu học thuật từ 2020 đến 2026 cho thấy ba giải pháp kinh điển đều bế tắc trước manga:\n"
        "Thứ nhất, mô hình ngôn ngữ lớn đa phương thức MLLM toàn trang có độ phức tạp bậc hai O(L^2), gây loãng chú ý Lost-in-the-Middle và độ trễ 4–8 giây mỗi trang, hoàn toàn bất khả thi cho việc đọc thời gian thực.\n"
        "Thứ hai, Vector RAG truyền thống thất bại do suy biến vector trên các câu thoại siêu ngắn, đánh đồng độ tương đồng từ vựng với tính liên tục tự sự, và hoàn toàn bất lực trước sự chuyển dịch quan hệ nhân vật theo thời gian.\n"
        "Thứ ba, nén tóm tắt tự do CoD làm bay hơi các biến thiên vi mô về xưng hô.\n"
        "Để khắc phục, nhóm định vị hệ thống như một Lớp Trung gian Điều phối Ngữ cảnh 4 tầng: "
        "Tầng 1 giải quyết trật tự không gian; Tầng 2 định danh người nói – người nghe; Tầng 3 duy trì sổ thực thể động DRPG kèm bộ lọc hồi tưởng; Tầng 4 điều phối bộ nhớ làm việc FIFO và giải mã ràng buộc không gian. "
        "Mỗi tầng giải quyết một bài toán cụ thể và có một thước đo độc lập. Bạn Khoa sẽ đi sâu vào thuật toán của hai tầng đầu."
    )
    add_p(p2_vi, space_after=6)

    add_p("English — dùng khi được yêu cầu thuyết trình bằng tiếng Anh:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p2_en = (
        "Our survey of academic literature from 2020 to 2026 reveals that three conventional paradigms fail in manga:\n"
        "First, brute-force long-context MLLMs suffer from quadratic attention complexity O(L^2), severe Lost-in-the-Middle degradation, and high 4-to-8 second latency, making real-time reading impossible.\n"
        "Second, traditional Vector RAG fails due to embedding degeneracy on short elliptical lines, falsely equates lexical similarity with narrative continuity, and cannot handle dynamic relationship overrides.\n"
        "Third, free-text density summarization evaporates micro-level pronoun shifts.\n"
        "To solve this, we design a 4-tier multimodal middleware: Tier 1 handles spatial reading order; Tier 2 identifies speaker-addressee pairs; Tier 3 tracks dynamic entity states and filters flashbacks; Tier 4 orchestrates FIFO working memory with spatial decoding. "
        "Each tier addresses a specific problem with its own independent metric. Khoa will now detail the algorithms of the first two tiers."
    )
    add_p(p2_en, space_after=14)

    # ---------------- PHẦN 3 ----------------
    add_h("Phần 3 · Hồ Anh Khoa — Chi tiết Thuật toán Tầng 1 & Tầng 2", level=2)
    add_p("Slide 5 · 1:40–2:35 (55 giây) · Nhận từ Giang, chuyển cho Huy", italic=True, size=10, color=RGBColor(0x6B, 0x72, 0x80))
    add_p("Nhiệm vụ: Trình bày chi tiết thuật toán Panel-First Topological DAG (lọc cột mép, phân cụm single-linkage, duyệt Topo, trích mặt nạ A_mask, Kendall τ) và thuật toán Hybrid Speaker Attribution (đuôi thoại, Zero-shot Fusion, bóc tách Yakuwarigo, Speaker F1).", bold=True, size=10, color=RGBColor(0xD0, 0x31, 0x2D))

    add_p("Tiếng Việt — bản chính để tập:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p3_vi = (
        "Em xin đi thẳng vào chi tiết giải thuật của Tầng 1 và Tầng 2:\n"
        "Ở Tầng 1, bài toán là sắp xếp thứ tự đọc chính xác. Thuật toán Panel-First Topological DAG hoạt động qua ba bước: "
        "Bước một, tách lọc các cột chú thích biên trang có chiều cao trên 50% và bề rộng dưới 15%. "
        "Bước hai, phân cụm các khung tranh theo quan hệ giao đoạn dọc bằng liên kết đơn single-linkage với ngưỡng 30% chiều cao. "
        "Bước ba, dựng đồ thị có hướng không chu trình DAG theo hình học manga: từ phải sang trái, từ trên xuống dưới. Sau khi duyệt tô-pô xác định thứ tự khung toàn trang, hệ thống mới sắp xếp các bóng thoại nội bộ từng khung theo tung độ và hoành độ âm của tâm. Giải thuật này triệt tiêu hoàn toàn lỗi đảo lộn cặp câu hỏi–đáp của cách sắp xếp tọa độ toàn cục. Đồng thời, tầng 1 trích xuất mặt nạ diện tích A_mask theo bài báo CVPR 2025. Thước đo chính là hệ số tương quan thứ bậc Kendall τ trên Manga109.\n"
        "Ở Tầng 2, bài toán là định danh người nói và người nghe lai ghép. Chúng em kết hợp ba nguồn tín hiệu: "
        "Thứ nhất, vector hình học đuôi thoại từ mô hình Magiv2 nối bóng thoại tới nhân vật. "
        "Thứ hai, chu trình lặp Zero-Shot Iterative Fusion của ACM Multimedia 2024: LLM dự đoán người nói từ văn bản, lan truyền nhãn không gian, và huấn luyện bộ phân loại khuôn mặt tức thời on-the-fly. "
        "Thứ ba là đóng góp đặc thù: thuật toán bóc tách Ngôn ngữ Vai diễn Nhật Bản — Yakuwarigo. Hệ thống phân tích cú pháp trợ từ cuối câu: trợ từ ~ze, ~daro xác định nam giới thô; ~wa, ~kashira xác định nữ giới; ~jaro, ~wai xác định người cao tuổi; ~desu wa xác định tiểu thư quý tộc. Nhờ đó, giải thuật 'cứu' được các bóng thoại khuyết đuôi, thoại nội tâm hoặc nhân vật ngoài khung. Đầu ra là cặp (speaker_id, addressee_id) chuẩn hóa đo bằng Speaker Attribution F1 trên Manga109Dialog, đối sánh baseline trên 75% của ICME 2024. Bạn Huy sẽ trình bày tầng 3."
    )
    add_p(p3_vi, space_after=6)

    add_p("English — dùng khi được yêu cầu thuyết trình bằng tiếng Anh:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p3_en = (
        "I will now detail the core algorithms of Tier 1 and Tier 2:\n"
        "In Tier 1, the objective is robust topological reading order. Our Panel-First Topological DAG algorithm operates in three steps: "
        "First, it separates margin commentary columns where height exceeds 50% and width is below 15% of the page. "
        "Second, it clusters manga panels via single-linkage vertical overlap at a 30% threshold. "
        "Third, it constructs a Directed Acyclic Graph enforcing manga reading geometry: right-to-left, top-to-bottom. After topological sorting determines the global panel order, speech bubbles inside each panel are sorted by relative -x_center. This eliminates Q&A inversion errors caused by naive global coordinate sorting. In parallel, Tier 1 extracts the balloon instance mask A_mask following CVPR 2025. The metric is Kendall's τ on Manga109.\n"
        "In Tier 2, the objective is hybrid speaker-addressee attribution, fusing three multimodal signals: "
        "First, text-tail geometric vectors from Magiv2 connecting bubbles to character bodies. "
        "Second, the Zero-Shot Iterative Fusion loop from ACM Multimedia 2024: LLM text-based prediction, spatial label propagation, and on-the-fly face classifier training. "
        "Third, our specialized contribution: parsing Japanese Role Language — Yakuwarigo. The algorithm extracts sentence-ending particles: ~ze and ~daro for rough masculine speech; ~wa and ~kashira for feminine speech; ~jaro for elderly characters; and ~desu wa for noble status. This uniquely rescues tail-less bubbles, inner thoughts, and off-screen dialogue. The output is a normalized (speaker_id, addressee_id) pair evaluated by Speaker Attribution F1 on Manga109Dialog, targeting the >75% ICME 2024 baseline. Huy will now present Tier 3."
    )
    add_p(p3_en, space_after=14)

    # ---------------- PHẦN 4 ----------------
    add_h("Phần 4 · Lê Nhật Huy — Chi tiết Thuật toán Tầng 3 & Bằng chứng Thực nghiệm", level=2)
    add_p("Slide 6–7 · 2:35–3:40 (65 giây) · Nhận từ Khoa, chuyển cho Nghĩa", italic=True, size=10, color=RGBColor(0x6B, 0x72, 0x80))
    add_p("Nhiệm vụ: Phân tích sâu cấu trúc đồ thị DRPG G_t = (V, E_t), thuật toán cờ Gutter đen OpenCV (~1ms/trang, F1 0.68), giải thuật Ngăn xếp Ngữ cảnh Context Stack Push/Pop, thước đo PAR và bằng chứng thực nghiệm Qwen2.5-1.5B.", bold=True, size=10, color=RGBColor(0xD0, 0x31, 0x2D))

    add_p("Tiếng Việt — bản chính để tập:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p4_vi = (
        "Tầng 3 là trái tim kiến trúc của đề tài, giải quyết triệt để lỗi loạn xưng hô và ô nhiễm thời gian.\n"
        "Về cấu trúc dữ liệu, chúng em mô hình hóa sổ thực thể thành Đồ thị Tri thức Xưng hô Có hướng — DRPG G_t = (V, E_t). Mỗi nút lưu hồ sơ nhân vật gồm định danh, giới tính có bằng chứng, nhóm tuổi và phong cách Yakuwarigo. Mỗi cạnh có hướng e_ij từ người nói sang người nghe lưu cặp xưng hô tiếng Việt cố định: self, target, ngôi 3, cùng trạng thái cảm xúc tức thời transient_mood.\n"
        "Thuật toán cập nhật đồ thị tuân theo chính sách kiểm soát trạng thái: cặp đại từ cố định chỉ được ghi đè khi phát hiện Sự kiện Biến thiên Quan hệ có độ tin cậy cao như tỏ tình, kết hôn, phản bội; còn cảm xúc nhất thời chỉ cập nhật transient_mood, bảo vệ tính ổn định tôn ti dài hạn.\n"
        "Để phát hiện hồi tưởng, chúng em phát triển thuật toán phát hiện Gutter đen bằng OpenCV: thuật toán quét trắc diện độ sáng viền mép và dải phân cách khung tranh, chạy siêu nhẹ chỉ xấp xỉ 1 mili-giây mỗi trang trên một nhân CPU, đạt F1 bằng 0,68 trên 21.204 trang Manga109.\n"
        "Khi cờ gutter đen kích hoạt bước nhảy thời gian, hệ thống vận hành thuật toán Ngăn xếp Ngữ cảnh Context Stack: hàm push(G_present) đẩy trạng thái hiện tại vào ngăn xếp đóng băng, nạp bản chụp quá khứ G_past. Khi phân cảnh hồi tưởng kết thúc, hàm pop(G_present) khôi phục trạng thái hiện tại, ngăn chặn 100% hiện tượng xưng hô của hai người lớn bị áp đặt nhầm vào đoạn hồi tưởng thuở nhỏ. Thước đo là Pronoun Accuracy Rate (PAR).\n"
        "Thực nghiệm đối chứng trên Qwen2.5-1.5B chứng minh thêm ngữ cảnh thô là chưa đủ: ngữ cảnh thô làm giảm chrF++ từ 37,88 xuống 35,88 và trộn lẫn 8 dòng trang trước; nhưng khi có bộ lọc thời gian, phân loại đúng cảnh hồi tưởng tăng từ 1 lên 2 trên 2 trang, và macro-F1 tăng từ 0,489 lên 0,600. Bạn Nghĩa sẽ trình bày tầng cuối và lộ trình."
    )
    add_p(p4_vi, space_after=6)

    add_p("English — dùng khi được yêu cầu thuyết trình bằng tiếng Anh:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p4_en = (
        "Tier 3 is the core of our architecture, resolving pronoun instability and temporal context contamination.\n"
        "Data structure-wise, we formulate the entity ledger as a Directed Relational Pronoun Graph — DRPG G_t = (V, E_t). Each node stores character profiles: ID, verified gender, age group, and Yakuwarigo style. Each directed edge e_ij from speaker to listener explicitly stores Vietnamese address forms: self, target, third-person reference, and transient mood.\n"
        "Our graph update algorithm enforces state-transition control: permanent pronoun pairs are only overwritten upon verified Relational State-Transition Events such as confessions, marriage, or betrayal; transient emotions only update transient_mood, preserving long-term honorific consistency.\n"
        "To handle flashbacks, we design an OpenCV Black-Gutter detection algorithm: it profiles luminance across page margins and panel gutters, executing in just ~1 millisecond per page on a single CPU core, achieving an F1 of 0.68 across 21,204 Manga109 pages.\n"
        "When the black gutter triggers a temporal leap, the system executes our Context Stack algorithm: push(G_present) freezes the current graph state into a stack, and loads the historical snapshot G_past. Upon scene exit, pop(G_present) restores the present state, completely preventing adult honorifics from leaking into childhood memories. The primary metric is Pronoun Accuracy Rate (PAR).\n"
        "Our pilot experiment on Qwen2.5-1.5B proves that naive context is harmful: raw concatenation reduced chrF++ from 37.88 to 35.88 and generated 8 mixed lines; however, with temporal filtering, flashback classification accuracy rose from 1/2 to 2/2, and macro-F1 improved from 0.489 to 0.600. Nghia will conclude with Tier 4 and the roadmap."
    )
    add_p(p4_en, space_after=14)

    # ---------------- PHẦN 5 ----------------
    add_h("Phần 5 · Nguyễn Minh Nghĩa — Chi tiết Thuật toán Tầng 4, Lộ trình & Kết luận", level=2)
    add_p("Slide 8–10 · 3:40–4:45 (65 giây) · Nhận từ Huy, kết thúc toàn bài", italic=True, size=10, color=RGBColor(0x6B, 0x72, 0x80))
    add_p("Nhiệm vụ: Trình bày chi tiết thuật toán FIFO k, Sub-graph RAG, nén tóm tắt CoD, giải thuật Spatially-Constrained Decoding N_max; báo cáo tiến độ 11 tuần (đúng hạn, bước vào prototype Streamlit); chốt thông điệp 4 tầng 4 chỉ số và cảm ơn.", bold=True, size=10, color=RGBColor(0xD0, 0x31, 0x2D))

    add_p("Tiếng Việt — bản chính để tập:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p5_vi = (
        "Tầng 4 hoàn thiện kiến trúc bằng cách quản lý bộ nhớ làm việc và giải mã ràng buộc không gian.\n"
        "Thuật toán vận hành qua ba cơ chế phối hợp:\n"
        "Cơ chế một: Bộ đệm hàng đợi trượt FIFO lưu trữ k đơn vị thoại gần nhất. Nhóm không áp đặt kích thước k chủ quan mà xem k là một siêu tham số được tối ưu hóa bằng thực nghiệm quét lưới.\n"
        "Cơ chế hai: Thuật toán truy xuất đồ thị con — Sub-graph RAG. Thay vì nhồi văn bản dài, hệ thống trích xuất đồ thị con G_t[P_t] chỉ chứa các đỉnh và cạnh của nhân vật có mặt trên trang hiện tại. Chi phí ngữ cảnh giảm còn O(k + |đồ thị con|), tiết kiệm 80% đến 90% token và triệt tiêu hoàn toàn hiện tượng Lost-in-the-Middle.\n"
        "Cơ chế ba: Khi bộ đệm FIFO đầy, các đơn vị cũ bị đẩy ra được nén định kỳ thành tệp tóm tắt Chain of Density (CoD) để lưu giữ cốt truyện vĩ mô; chi tiết xưng hô vi mô không bao giờ bị nén mất vì đã được DRPG bảo toàn độc lập.\n"
        "Đặc biệt, tầng 4 triển khai Thuật toán Giải mã Ràng buộc Không gian: từ diện tích mặt nạ A_mask ở Tầng 1, hệ thống tính toán ngân sách âm tiết tối đa N_max = f(A_mask, font_size) và nhúng trực tiếp vào prompt giải mã của LLM, triệt tiêu hoàn toàn tỷ lệ tràn bóng thoại tiếng Việt (BOR%).\n"
        "Về lộ trình 11 tuần của môn học: Nhóm đã hoàn thành phân tích bài toán ở tuần 1–2; hoàn tất thiết kế kiến trúc, khảo sát công cụ và thí điểm ở tuần 3–5. Tuần 6–7 nhóm triển khai prototype mô phỏng Streamlit; tuần 8–9 tiến hành kiểm thử và đo benchmark; tuần 10–11 hoàn thiện báo cáo và video demo. Đề tài mở đường cho bộ dữ liệu chuẩn VietMantra-Bench đầu tiên cho dịch manga Nhật–Việt.\n"
        "Tóm lại: bốn tầng, bốn chỉ số, một kiến trúc điều phối toán học chặt chẽ. Nhóm em xin cảm ơn thầy cô và các bạn, sẵn sàng nhận câu hỏi phản biện ạ."
    )
    add_p(p5_vi, space_after=6)

    add_p("English — dùng khi được yêu cầu thuyết trình bằng tiếng Anh:", bold=True, size=11, color=RGBColor(0x1A, 0x1A, 0x1A), space_before=4)
    p5_en = (
        "Tier 4 completes the architecture by managing working memory and enforcing spatial decoding constraints.\n"
        "The algorithm operates through three synchronized mechanisms:\n"
        "Mechanism one: A sliding FIFO buffer holding the latest k dialogue units. We do not arbitrarily fix k; rather, k is treated as a hyperparameter optimized via empirical grid search.\n"
        "Mechanism two: Sub-graph RAG retrieval. Instead of concatenating long raw text, the algorithm extracts a sub-graph G_t[P_t] containing only the nodes and edges of characters present on the current page. Context cost drops to O(k + |sub-graph|), saving 80% to 90% of tokens and eliminating Lost-in-the-Middle attention dilution.\n"
        "Mechanism three: When the FIFO overflows, evicted units are periodically compressed into a Chain-of-Density (CoD) summary file to preserve macro-plot continuity; micro-level address forms are never lost because they are permanently safeguarded in the DRPG.\n"
        "Crucially, Tier 4 implements Spatially-Constrained Decoding: using the balloon mask area A_mask from Tier 1, it calculates a maximum syllable budget N_max = f(A_mask, font_size) and injects it into the LLM decoding prompt, completely preventing Vietnamese Bubble Overflow Rate (BOR%).\n"
        "Regarding our 11-week course roadmap: problem analysis was completed in weeks 1–2; architecture design, tool surveys, and pilot tests in weeks 3–5. In weeks 6–7, we build the Streamlit simulation prototype; weeks 8–9 will be dedicated to testing and benchmarks; weeks 10–11 will finalize the technical report and demo. This work lays the foundation for VietMantra-Bench, the first Japanese-Vietnamese manga translation benchmark.\n"
        "In summary: four tiers, four metrics, one mathematically grounded architecture. Thank you, professors and peers — we welcome your questions."
    )
    add_p(p5_en, space_after=14)

    # 3. Câu hỏi dự kiến
    add_h("3. Năm câu hỏi dự kiến và gợi ý trả lời phản biện ngắn", level=1)
    
    t2 = doc.add_table(rows=6, cols=3)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    q_headers = ["Câu hỏi / Question", "Gợi ý trả lời ngắn (VI)", "Short Answer (EN)"]

    for c_idx, title in enumerate(q_headers):
        cell = t2.cell(0, c_idx)
        cell.text = title
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.size = Pt(10)
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        set_cell_background(cell, "1A1A1A")
        set_cell_margins(cell, 120, 120, 150, 150)

    qa_data = [
        ("Tại sao thuật toán Tầng 1 lại dùng Panel-First DAG thay vì sort (x, y) đơn thuần?\nWhy use Panel-First DAG instead of simple (x, y) sorting?",
         "Sort tọa độ toàn cục (-x, y) dễ lấy bóng thoại ở khung dưới trước khung trên nếu chúng nằm lệch phải, làm đảo lộn câu hỏi–đáp. Dựng DAG phân cụm panel trước rồi duyệt Topo đảm bảo đúng 100% trật tự đọc khung của Manga, triệt tiêu sai số dây chuyền cho bước gán người nói.",
         "Global (-x, y) sorting easily picks a bubble in a lower panel before an upper panel if it sits further right, inverting question-answer pairs. Panel-First DAG topological sorting strictly follows manga panel geometry, eliminating cascade errors for speaker attribution."),
        
        ("Thuật toán phân tích Yakuwarigo ở Tầng 2 xử lý các câu hội thoại trung lập thế nào?\nHow does Yakuwarigo analysis handle neutral dialogue?",
         "Yakuwarigo không hoạt động đơn lẻ mà là một nhánh trong bộ ba tín hiệu lai ghép. Với câu trung tính không có trợ từ đặc trưng (~da, ~wa), hệ thống dựa vào vector hướng đuôi thoại Magiv2 và lịch sử người nói của các bóng thoại liền trước trong cùng khung tranh để suy luận.",
         "Yakuwarigo does not operate in isolation; it is one of three hybrid signals. For neutral lines without strong particles, the system relies on Magiv2 text-tail vectors and preceding speaker history within the same panel."),

        ("Vì sao không cố định kích thước bộ đệm FIFO k từ đầu?\nWhy not fix the FIFO size k in advance?",
         "Vì k là điểm đánh đổi trực tiếp giữa chi phí token và tính đầy đủ của ngữ cảnh; cần thử nghiệm quét lưới trên dữ liệu thật (Manga109) mới tìm được điểm cân bằng Pareto tối ưu, tránh giả định chủ quan.",
         "k directly trades token cost against context completeness; we will perform a grid-search on real data (Manga109) to find the empirical Pareto optimum rather than making arbitrary assumptions."),

        ("F1 = 0,68 cho phát hiện gutter đen có quá thấp không?\nIs F1 0.68 for black-gutter detection too low?",
         "Bộ dò OpenCV chạy siêu nhanh (~1ms/trang) và chỉ đóng vai trò cờ gợi ý cho cổng Context Stack Push/Pop chứ không tự kết luận hồi tưởng. Khi cờ bật, hệ thống kiểm tra thêm từ khóa thời gian trước khi push, bảo đảm an toàn dữ liệu trên 21.204 trang Manga109.",
         "The OpenCV detector is ultra-fast (~1ms/page) and serves as an advisory flag for the Context Stack gate rather than a final verdict. The system cross-verifies with temporal text cues before pushing, ensuring safety across 21,204 Manga109 pages."),

        ("Vì sao không dùng RAG vector hoặc LLM ngữ cảnh dài thay cho DRPG?\nWhy not use Vector RAG or long-context LLMs instead of DRPG?",
         "Truy xuất vector tìm tương đồng từ vựng nhưng làm đứt gãy dòng thời gian và không bắt được sự thay đổi xưng hô theo cốt truyện; LLM ngữ cảnh dài tốn token O(L^2) và bị Lost-in-the-Middle. DRPG lưu tường minh quan hệ có hướng và cập nhật có điều kiện.",
         "Vector retrieval matches lexical topics but breaks narrative flow and dynamic pronoun overrides; long-context LLMs cost quadratic tokens and suffer Lost-in-the-Middle. DRPG explicitly stores directed relations with conditional state-transition updates.")
    ]

    for r_idx, (q_t, vi_a, en_a) in enumerate(qa_data):
        row = t2.rows[r_idx + 1]
        bg_col = "F9FAFB" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate([q_t, vi_a, en_a]):
            cell = row.cells[c_idx]
            cell.text = val
            cell.paragraphs[0].runs[0].font.size = Pt(9.5)
            set_cell_background(cell, bg_col)
            set_cell_margins(cell, 100, 100, 120, 120)

    # 4. Ghi chú tập dượt
    add_h("4. Ghi chú tập dượt phản xạ nhóm", level=1)
    notes = [
        "Tập bấm giờ từng phần riêng rồi tập nối liền cả nhóm; ranh giới chuyển người trùng đúng ranh giới slide — người sau bắt lời ngay lập tức, không chào lại, không nói 'tiếp theo là…'.",
        "Các thuật ngữ và thông số thuật toán phải nói chậm, dứt khoát: Panel-First DAG, Kendall τ, Yakuwarigo (役割語), Speaker F1, DRPG G_t = (V, E_t), Context Stack Push/Pop, Sub-graph RAG, N_max.",
        "Nếu bị hội đồng cắt ngắn thời gian còn 3 phút: Phát bỏ ví dụ chi tiết, Giang nêu thẳng 4 tầng, Khoa chỉ nêu DAG và Yakuwarigo, Huy nêu DRPG và cờ gutter đen, Nghĩa nêu lộ trình và kết.",
        "Phần phản biện: Phát và Giang nhận câu tổng quan & ngôn ngữ; Khoa nhận câu Tầng 1–2; Huy nhận câu Tầng 3 và thực nghiệm; Nghĩa nhận câu Tầng 4, token và lộ trình."
    ]
    for n in notes:
        add_p(f"• {n}", size=10, color=RGBColor(0x37, 0x41, 0x51), space_after=3)

    doc.save(output_path)
    print(f"Successfully generated updated script: {output_path}")

if __name__ == '__main__':
    target = "/Users/crocsa/Desktop/realtime-manga-translator/docs/Kịch bản thuyết trình 5 phút - 5 thành viên (VI-EN).docx"
    create_script_document(target)
