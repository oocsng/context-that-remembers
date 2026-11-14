"""Unit test thuần Python cho Tier 1 (thứ tự đọc) — không cần model."""
import pytest

from src.data_model import Bubble, PageInput
from src.tiers.t1_layout import (compute_reading_order, kendall_tau,
                                 naive_order)


def make_page(bubbles, direction="RTL", w=1000, h=1400):
    return PageInput(page_id="t", source_title="test", image_file="",
                     image_size={"w": w, "h": h}, reading_direction=direction,
                     bubbles=bubbles)


def test_kendall_tau_sanity():
    assert kendall_tau(["a", "b", "c"], ["a", "b", "c"]) == 1.0
    assert kendall_tau(["a", "b", "c"], ["c", "b", "a"]) == -1.0
    assert kendall_tau(["a", "b", "c"], ["b", "a", "c"]) == pytest.approx(1 / 3)


def test_reading_order_rtl_basic():
    """Bố cục 2 hàng chuẩn: phải-trước-trái, trên-trước-dưới."""
    bubs = [
        Bubble("b1", x=700, y=100, w=100, h=80, text_ja=""),
        Bubble("b2", x=200, y=100, w=100, h=80, text_ja=""),
        Bubble("b3", x=700, y=700, w=100, h=80, text_ja=""),
        Bubble("b4", x=200, y=700, w=100, h=80, text_ja=""),
    ]
    assert compute_reading_order(make_page(bubs)) == ["b1", "b2", "b3", "b4"]


def test_staggered_panels_beat_naive():
    """Hai panel so le (panel dưới bắt đầu cao hơn ở CỘT TRÁI): sort (-x, y)
    toàn trang sai, phân cụm panel đúng."""
    bubs = [
        # panel 1 (phía trên): hộp phải cao, hộp trái thấp hơn một chút
        Bubble("p1r", x=700, y=100, w=100, h=80, text_ja=""),
        Bubble("p1l", x=200, y=140, w=100, h=80, text_ja=""),
        # panel 2 (phía dưới): hộp phải bắt đầu THẤP HƠN hộp trái
        Bubble("p2l", x=200, y=500, w=100, h=80, text_ja=""),
        Bubble("p2r", x=700, y=560, w=100, h=80, text_ja=""),
    ]
    page = make_page(bubs)
    truth = ["p1r", "p1l", "p2l", "p2r"]
    # naive (-x, y) đẩy p2l lên trước p1l vì y nhỏ hơn.
    assert naive_order(bubs) != truth
    assert compute_reading_order(page) == truth


def test_margin_column_ordered_after_adjacent_panel():
    """Cột chú thích cao chạy dọc mép trái đọc SAU panel ngang phần trên."""
    bubs = [
        Bubble("col", x=30, y=80, w=50, h=900, text_ja=""),   # cột mép
        Bubble("top1", x=700, y=100, w=100, h=80, text_ja=""),
        Bubble("mid1", x=700, y=500, w=100, h=80, text_ja=""),
        Bubble("bot1", x=700, y=1000, w=100, h=80, text_ja=""),
    ]
    order = compute_reading_order(make_page(bubs))
    assert order == ["top1", "mid1", "col", "bot1"]


def test_ltr_direction():
    bubs = [
        Bubble("l", x=100, y=100, w=100, h=80, text_ja=""),
        Bubble("r", x=700, y=100, w=100, h=80, text_ja=""),
    ]
    assert compute_reading_order(make_page(bubs, direction="LTR")) == ["l", "r"]


def test_side_by_side_panels_are_read_panel_first():
    """OpenMantra tojime_no_siora p.3: a high bubble in the left panel must not jump ahead of the right panel."""
    frames = [{"x": 560, "y": 0, "w": 260, "h": 400},   # right panel
              {"x": 300, "y": 0, "w": 250, "h": 400},   # middle panel
              {"x": 0, "y": 0, "w": 290, "h": 400}]     # left panel
    bubs = [
        Bubble("right_top", x=700, y=40, w=60, h=110, text_ja=""),
        Bubble("left_high", x=150, y=40, w=60, h=140, text_ja=""),   # as high as right_top
        Bubble("right_low", x=650, y=200, w=70, h=160, text_ja=""),
        Bubble("middle", x=400, y=220, w=50, h=100, text_ja=""),
    ]
    page = make_page(bubs, w=820, h=1170)
    page.frames = frames
    assert compute_reading_order(page) == ["right_top", "right_low", "middle", "left_high"]
    page.frames = []                                     # without panels the old row rule still applies
    assert compute_reading_order(page)[:2] == ["right_top", "left_high"]


def test_overlapping_panels_fall_back_to_bubble_order():
    """An inset panel that cannot be cut apart is ordered like a page without panels."""
    frames = [{"x": 50, "y": 350, "w": 640, "h": 440}, {"x": 520, "y": 380, "w": 230, "h": 380}]
    bubs = [Bubble("inset", x=700, y=430, w=60, h=70, text_ja=""),
            Bubble("big", x=90, y=400, w=80, h=110, text_ja="")]
    page = make_page(bubs, w=824, h=1170)
    page.frames = frames
    assert compute_reading_order(page) == ["inset", "big"]
