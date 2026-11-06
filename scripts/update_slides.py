import sys
import pptx
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_card(slide, left, top, width, height, bg_rgb, border_rgb):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_rgb
    if border_rgb:
        shape.line.color.rgb = border_rgb
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape

def add_header(slide, title_text, page_num_str):
    # Title box
    txBox = slide.shapes.add_textbox(457200, 347472, 11274552, 566928)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = 'Arial'
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

    # Page number box
    pgBox = slide.shapes.add_textbox(11503152, 6400800, 320040, 274320)
    ptf = pgBox.text_frame
    ptf.margin_left = ptf.margin_top = ptf.margin_right = ptf.margin_bottom = 0
    pp = ptf.paragraphs[0]
    pp.text = page_num_str
    pp.font.name = 'Arial'
    pp.font.size = Pt(12)
    pp.font.color.rgb = RGBColor(0x9A, 0xA0, 0xA6)

print("Slide helper defined!")
