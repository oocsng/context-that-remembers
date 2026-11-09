import sys
import pptx
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def add_tier1_2_slide_vn(prs):
    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    slide = prs.slides.add_slide(blank_layout)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Title
    tbox = slide.shapes.add_textbox(457200, 347472, 11274552, 566928)
    tf = tbox.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = "Tầng 1 & Tầng 2: thứ tự đọc topo và định danh vai nói lai ghép"
    p.font.name = "Arial"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

    # Page number
    pg = slide.shapes.add_textbox(11503152, 6400800, 320040, 274320)
    ptf = pg.text_frame
    ptf.margin_left = ptf.margin_top = ptf.margin_right = ptf.margin_bottom = 0
    pp = ptf.paragraphs[0]
    pp.text = "5"
    pp.font.name = "Arial"
    pp.font.size = Pt(12)
    pp.font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # ================= CARD LEFT (TẦNG 1) =================
    c1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 457200, 1115568, 5577840, 5029200)
    c1.fill.solid()
    c1.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    c1.line.color.rgb = RGBColor(0x2A, 0x2A, 0x2A)
    c1.line.width = Pt(1)

    # Header Tag Card 1
    t1_tag = slide.shapes.add_textbox(685800, 1260000, 5120640, 274320)
    tf1 = t1_tag.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0
    p = tf1.paragraphs[0]
    p.text = "TẦNG 1 — PHÂN ĐOẠN THỊ GIÁC & THỨ TỰ ĐỌC TOPO"
    p.font.name = "Arial"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0xD0, 0x31, 0x2D)

    # Body Card 1
    t1_body = slide.shapes.add_textbox(685800, 1580000, 5120640, 2800000)
    tfb1 = t1_body.text_frame
    tfb1.word_wrap = True
    tfb1.margin_left = tfb1.margin_top = tfb1.margin_right = tfb1.margin_bottom = 0

    def add_p(tf, text, font_size=11, bold=False, color=RGBColor(0x1A, 0x1A, 0x1A), space_after=Pt(4)):
        p = tf.add_paragraph() if tf.paragraphs[0].text else tf.paragraphs[0]
        p.text = text
        p.font.name = "Arial"
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.space_after = space_after
        return p

    add_p(tfb1, "Thuật toán Panel-First Topological DAG:", 11.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(4))
    add_p(tfb1, "• Tách cột chú thích mép: Lọc các hộp có h > 50% trang và w < 15% trang.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb1, "• Phân cụm panel: Nhập cụm theo giao đoạn dọc (single-linkage >= 30% h_min).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb1, "• Dựng DAG & duyệt Topo: Xây dựng đồ thị có hướng theo quy tắc Manga (phải sang trái, trên xuống dưới). Sắp xếp thứ tự panel trước, rồi mới xếp bóng thoại nội bộ panel theo -x_tâm.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(4))
    add_p(tfb1, "→ Triệt tiêu 100% lỗi đảo lộn câu hỏi – đáp của cách sort tọa độ toàn cục (-x, y).", 10.5, True, RGBColor(0xD0, 0x31, 0x2D), Pt(6))

    # Box highlight bên dưới Card 1
    sc1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 685800, 4480000, 5120640, 1420000)
    sc1.fill.solid()
    sc1.fill.fore_color.rgb = RGBColor(0xF6, 0xF6, 0xF4)
    sc1.line.fill.background()

    sct1 = slide.shapes.add_textbox(800000, 4580000, 4900000, 1220000)
    stf1 = sct1.text_frame
    stf1.word_wrap = True
    stf1.margin_left = stf1.margin_top = stf1.margin_right = stf1.margin_bottom = 0
    add_p(stf1, "Trích xuất mặt nạ diện tích bóng thoại A_mask (CVPR 2025):", 11, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(3))
    add_p(stf1, "Tính diện tích khả dụng thực tế để làm đầu vào ràng buộc ngân sách âm tiết N_max cho Tầng 4, giải quyết triệt để lỗi tràn bóng thoại.", 10.5, False, RGBColor(0x6B, 0x72, 0x80), Pt(4))
    add_p(stf1, "Thước đo chính: Kendall's tau đo tương quan thứ bậc trên Manga109.", 10.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(0))

    # ================= CARD RIGHT (TẦNG 2) =================
    c2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 6355080, 1115568, 5376672, 5029200)
    c2.fill.solid()
    c2.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    c2.line.color.rgb = RGBColor(0x2A, 0x2A, 0x2A)
    c2.line.width = Pt(1)

    # Header Tag Card 2
    t2_tag = slide.shapes.add_textbox(6583680, 1260000, 4919472, 274320)
    tf2 = t2_tag.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = "TẦNG 2 — ĐỊNH DANH NGƯỜI NÓI – NGƯỜI NGHE LAI GHÉP"
    p2.font.name = "Arial"
    p2.font.size = Pt(13)
    p2.font.bold = True
    p2.font.color.rgb = RGBColor(0xD0, 0x31, 0x2D)

    # Body Card 2
    t2_body = slide.shapes.add_textbox(6583680, 1580000, 4919472, 2800000)
    tfb2 = t2_body.text_frame
    tfb2.word_wrap = True
    tfb2.margin_left = tfb2.margin_top = tfb2.margin_right = tfb2.margin_bottom = 0

    add_p(tfb2, "Ba nguồn tín hiệu đa phương thức bổ trợ:", 11.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(4))
    add_p(tfb2, "1. Hình học đuôi thoại (Magiv2): Vector hướng đuôi nối trực tiếp tâm bóng thoại tới cơ thể nhân vật (hiệu quả cao khi đuôi rõ).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb2, "2. Vòng lặp Zero-Shot Iterative Fusion (ACM MM 2024): LLM đoán người nói -> lan truyền nhãn không gian -> huấn luyện tức thời bộ phân loại khuôn mặt (on-the-fly).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb2, "3. Phân tích Ngôn ngữ vai diễn (Yakuwarigo 役割語): Trích xuất trợ từ cuối câu & tự xưng (~ze/~daro cho nam; ~wa/~kashira cho nữ; ~jaro cho người già; ~desu wa cho tiểu thư) để 'cứu' bóng thoại khuyết đuôi, thoại nội tâm hoặc nhân vật ngoài khung.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(6))

    # Box highlight bên dưới Card 2
    sc2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 6583680, 4480000, 4919472, 1420000)
    sc2.fill.solid()
    sc2.fill.fore_color.rgb = RGBColor(0xF6, 0xF6, 0xF4)
    sc2.line.fill.background()

    sct2 = slide.shapes.add_textbox(6700000, 4580000, 4700000, 1220000)
    stf2 = sct2.text_frame
    stf2.word_wrap = True
    stf2.margin_left = stf2.margin_top = stf2.margin_right = stf2.margin_bottom = 0
    add_p(stf2, "Đầu ra chuẩn hóa cho Sổ thực thể DRPG Tầng 3:", 11, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(3))
    add_p(stf2, "Cung cấp cặp (speaker_id, addressee_id) kèm độ tin cậy và đặc trưng giọng, ngăn chặn sụp đổ dây chuyền do nhận diện sai vai nói.", 10.5, False, RGBColor(0x6B, 0x72, 0x80), Pt(4))
    add_p(stf2, "Thước đo chính: Speaker Attribution F1-Score trên Manga109Dialog (đối sánh SOTA > 75% ICME 2024).", 10.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(0))

    # Reorder slide to index 4 (slide 5)
    sldIdLst = prs.slides._sldIdLst
    slide_elem = sldIdLst[-1]
    sldIdLst.insert(4, slide_elem)

def add_tier1_2_slide_en(prs):
    blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]
    slide = prs.slides.add_slide(blank_layout)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Title
    tbox = slide.shapes.add_textbox(457200, 347472, 11274552, 566928)
    tf = tbox.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = "Tier 1 & Tier 2: topological reading order and hybrid speaker attribution"
    p.font.name = "Arial"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

    # Page number
    pg = slide.shapes.add_textbox(11503152, 6400800, 320040, 274320)
    ptf = pg.text_frame
    ptf.margin_left = ptf.margin_top = ptf.margin_right = ptf.margin_bottom = 0
    pp = ptf.paragraphs[0]
    pp.text = "5"
    pp.font.name = "Arial"
    pp.font.size = Pt(12)
    pp.font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # ================= CARD LEFT (TIER 1) =================
    c1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 457200, 1115568, 5577840, 5029200)
    c1.fill.solid()
    c1.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    c1.line.color.rgb = RGBColor(0x2A, 0x2A, 0x2A)
    c1.line.width = Pt(1)

    t1_tag = slide.shapes.add_textbox(685800, 1260000, 5120640, 274320)
    tf1 = t1_tag.text_frame
    tf1.word_wrap = True
    tf1.margin_left = tf1.margin_top = tf1.margin_right = tf1.margin_bottom = 0
    p = tf1.paragraphs[0]
    p.text = "TIER 1 — VISUAL TOPOLOGY & READING ORDER"
    p.font.name = "Arial"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0xD0, 0x31, 0x2D)

    t1_body = slide.shapes.add_textbox(685800, 1580000, 5120640, 2800000)
    tfb1 = t1_body.text_frame
    tfb1.word_wrap = True
    tfb1.margin_left = tfb1.margin_top = tfb1.margin_right = tfb1.margin_bottom = 0

    def add_p(tf, text, font_size=11, bold=False, color=RGBColor(0x1A, 0x1A, 0x1A), space_after=Pt(4)):
        p = tf.add_paragraph() if tf.paragraphs[0].text else tf.paragraphs[0]
        p.text = text
        p.font.name = "Arial"
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.space_after = space_after
        return p

    add_p(tfb1, "Panel-First Topological DAG Algorithm:", 11.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(4))
    add_p(tfb1, "• Margin column filtering: Separates commentary boxes (h > 50% page, w < 15% page).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb1, "• Panel clustering: Groups boxes by vertical overlap (single-linkage >= 30% h_min).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb1, "• Panel DAG & Topo Sort: Builds directed acyclic graph following Manga reading geometry (RTL, TTB). Sorts panels first, then sorts bubbles inside each panel by -x_center.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(4))
    add_p(tfb1, "→ Completely eliminates Q&A inversion errors caused by naive global (-x, y) sorting.", 10.5, True, RGBColor(0xD0, 0x31, 0x2D), Pt(6))

    sc1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 685800, 4480000, 5120640, 1420000)
    sc1.fill.solid()
    sc1.fill.fore_color.rgb = RGBColor(0xF6, 0xF6, 0xF4)
    sc1.line.fill.background()

    sct1 = slide.shapes.add_textbox(800000, 4580000, 4900000, 1220000)
    stf1 = sct1.text_frame
    stf1.word_wrap = True
    stf1.margin_left = stf1.margin_top = stf1.margin_right = stf1.margin_bottom = 0
    add_p(stf1, "Bubble instance mask A_mask extraction (CVPR 2025):", 11, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(3))
    add_p(stf1, "Measures usable pixel area to enforce syllable budget N_max in Tier 4, preventing text overflow in vertical bubbles.", 10.5, False, RGBColor(0x6B, 0x72, 0x80), Pt(4))
    add_p(stf1, "Primary metric: Kendall's tau against human reading order on Manga109.", 10.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(0))

    # ================= CARD RIGHT (TIER 2) =================
    c2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 6355080, 1115568, 5376672, 5029200)
    c2.fill.solid()
    c2.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    c2.line.color.rgb = RGBColor(0x2A, 0x2A, 0x2A)
    c2.line.width = Pt(1)

    t2_tag = slide.shapes.add_textbox(6583680, 1260000, 4919472, 274320)
    tf2 = t2_tag.text_frame
    tf2.word_wrap = True
    tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
    p2 = tf2.paragraphs[0]
    p2.text = "TIER 2 — HYBRID SPEAKER–ADDRESSEE ATTRIBUTION"
    p2.font.name = "Arial"
    p2.font.size = Pt(13)
    p2.font.bold = True
    p2.font.color.rgb = RGBColor(0xD0, 0x31, 0x2D)

    t2_body = slide.shapes.add_textbox(6583680, 1580000, 4919472, 2800000)
    tfb2 = t2_body.text_frame
    tfb2.word_wrap = True
    tfb2.margin_left = tfb2.margin_top = tfb2.margin_right = tfb2.margin_bottom = 0

    add_p(tfb2, "Three complementary multimodal signals:", 11.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(4))
    add_p(tfb2, "1. Text-tail geometry (Magiv2): Vector direction linking bubble to character body (high confidence when tails exist).", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb2, "2. Zero-Shot Iterative Fusion (ACM MM 2024): LLM speaker prediction -> spatial label propagation -> on-the-fly face classifier training.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(3))
    add_p(tfb2, "3. Role language analysis (Yakuwarigo 役割語): Extracts sentence-ending particles & self-references (~ze/~daro for rough male; ~wa/~kashira for female; ~jaro for elderly; ~desu wa for noble) to rescue tail-less, inner thought, or off-screen lines.", 10.5, False, RGBColor(0x4B, 0x55, 0x63), Pt(6))

    sc2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 6583680, 4480000, 4919472, 1420000)
    sc2.fill.solid()
    sc2.fill.fore_color.rgb = RGBColor(0xF6, 0xF6, 0xF4)
    sc2.line.fill.background()

    sct2 = slide.shapes.add_textbox(6700000, 4580000, 4700000, 1220000)
    stf2 = sct2.text_frame
    stf2.word_wrap = True
    stf2.margin_left = stf2.margin_top = stf2.margin_right = stf2.margin_bottom = 0
    add_p(stf2, "Normalized output feeding Tier 3 DRPG:", 11, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(3))
    add_p(stf2, "Produces (speaker_id, addressee_id) pairs with confidence scores, preventing cascade errors from misattributed dialogue roles.", 10.5, False, RGBColor(0x6B, 0x72, 0x80), Pt(4))
    add_p(stf2, "Primary metric: Speaker Attribution F1-Score on Manga109Dialog (>75% ICME 2024 baseline).", 10.5, True, RGBColor(0x1A, 0x1A, 0x1A), Pt(0))

    sldIdLst = prs.slides._sldIdLst
    slide_elem = sldIdLst[-1]
    sldIdLst.insert(4, slide_elem)

def update_page_numbers(prs):
    # Update page numbers on slides 5 to 10
    # slide index 0 is slide 1
    # slide index 1 is slide 2 (num 2)
    # slide index 2 is slide 3 (num 3)
    # slide index 3 is slide 4 (num 4)
    # slide index 4 is slide 5 (new slide, num 5)
    # slide index 5 is slide 6 (was 5, update to 6)
    # slide index 6 is slide 7 (was 6, update to 7)
    # slide index 7 is slide 8 (was 7, update to 8)
    # slide index 8 is slide 9 (was 8, update to 9)
    # slide index 9 is slide 10 (was 9, add or update to 10)
    
    # Update slide 6 (was 5):
    s6 = prs.slides[5]
    for sh in s6.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == "5":
            sh.text_frame.text = "6"
            sh.text_frame.paragraphs[0].font.name = "Arial"
            sh.text_frame.paragraphs[0].font.size = Pt(12)
            sh.text_frame.paragraphs[0].font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # Update slide 7 (was 6):
    s7 = prs.slides[6]
    for sh in s7.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == "6":
            sh.text_frame.text = "7"
            sh.text_frame.paragraphs[0].font.name = "Arial"
            sh.text_frame.paragraphs[0].font.size = Pt(12)
            sh.text_frame.paragraphs[0].font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # Update slide 8 (was 7):
    s8 = prs.slides[7]
    for sh in s8.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == "7":
            sh.text_frame.text = "8"
            sh.text_frame.paragraphs[0].font.name = "Arial"
            sh.text_frame.paragraphs[0].font.size = Pt(12)
            sh.text_frame.paragraphs[0].font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # Update slide 9 (was 8):
    s9 = prs.slides[8]
    for sh in s9.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == "8":
            sh.text_frame.text = "9"
            sh.text_frame.paragraphs[0].font.name = "Arial"
            sh.text_frame.paragraphs[0].font.size = Pt(12)
            sh.text_frame.paragraphs[0].font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

    # Update slide 10 (was 9):
    s10 = prs.slides[9]
    has_num = False
    for sh in s10.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() in ["9", "10"]:
            sh.text_frame.text = "10"
            has_num = True
    if not has_num:
        pg = s10.shapes.add_textbox(11503152, 6400800, 320040, 274320)
        ptf = pg.text_frame
        ptf.margin_left = ptf.margin_top = ptf.margin_right = ptf.margin_bottom = 0
        pp = ptf.paragraphs[0]
        pp.text = "10"
        pp.font.name = "Arial"
        pp.font.size = Pt(12)
        pp.font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

print("Slide builder ready!")
