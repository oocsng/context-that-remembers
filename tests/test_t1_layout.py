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
