"""Unit test guardrails + bộ dò gutter (ảnh tổng hợp)."""
import numpy as np
from PIL import Image

from src.data_model import Bubble, PageInput, TranslationResult
from src.guardrails import check_bubble, contains_token, uses_any_pronoun
from src.metrics import BubbleLengthScore, score_bubble_lengths
from src.tiers.t3_drpg import RelationEdge
from src.tiers.gutter import detect_flashback


def bubble(w=300, h=300, ja="お前は誰だ"):
    return Bubble("b1", 0, 0, w, h, text_ja=ja)


def translation(vi):
    return TranslationResult("b1", vi_c1=vi, vi_c0=vi, chosen_pronouns=None,
                             source="mock")


def test_length_guardrail():
    small = bubble(w=100, h=100)          # ~33 ký tự tối đa
    ok = check_bubble(small, translation("Câu ngắn."), None, {})
    long = check_bubble(small, translation("X" * 60), None, {})
    assert ok.length_ok and not long.length_ok


def test_bubble_length_score_uses_guardrail_limit_and_excludes_blank_lines():
    small = bubble(w=100, h=100)
    lines = ["Có.", "a" * 33, "b" * 34, "", " " * 34]
    checked = [(text, check_bubble(small, translation(text), None, {}).length_ok) for text in lines]
    assert [ok for _, ok in checked] == [True, True, False, True, False]
    assert score_bubble_lengths(checked) == BubbleLengthScore(5, 3, 2, 1, 2, 2 / 3)
    assert score_bubble_lengths(checked[-2:]) == BubbleLengthScore(2, 0, 0, 0, 2, None)


def test_guardrail_flags_japanese_left_in_the_translation():
    big = bubble(w=300, h=300)
    flagged = check_bubble(big, translation("Khí của 璋 đang bị hút"), None, {})
    assert any(w.startswith("CÒN CHỮ NHẬT") and "璋" in w for w in flagged.warnings)
    assert not any("CÒN CHỮ NHẬT" in w for w in check_bubble(big, translation("Này, Hiroyaーー"), None, {}).warnings)


def test_glossary_guardrail_case_insensitive():
    b = bubble(ja="ノラボスが来た")
    r = check_bubble(b, translation("Nora Boss đến rồi"), None,
                     {"ノラボス": "Nora Boss"})
    assert r.glossary_ok
    r2 = check_bubble(b, translation("Norabosu đến rồi"), None,
                      {"ノラボス": "Nora Boss"})
    assert not r2.glossary_ok


def test_pronoun_guardrail_ignores_prodrop():
    edge = RelationEdge(speaker="sen", addressee="nana",
                        self_pronoun="tao", target_pronoun="mày")
    # Câu tỉnh lược (không dùng đại từ nào) -> không phạt.
    r = check_bubble(bubble(), translation("Ra đây mau, Nana!"), edge, {})
    assert r.pronoun_ok
    # Có dùng đại từ nhưng lệch cặp chốt -> phạt.
    r2 = check_bubble(bubble(), translation("Tôi bảo bạn ra đây!"), edge, {})
    assert not r2.pronoun_ok
    # Dùng đúng cặp chốt -> đạt.
    r3 = check_bubble(bubble(), translation("Mày ra đây mau!"), edge, {})
    assert r3.pronoun_ok


def test_contains_token_word_boundary():
    assert contains_token("của ta thôi", "ta")
    assert not contains_token("tan biến", "ta")
    assert not contains_token("bắt được", "ta")
    assert uses_any_pronoun("Tôi đi")
    assert not uses_any_pronoun("Trời trong xanh")


def _synth_page(dark_gutter: bool) -> Image.Image:
    """Trang 2x2 panel có mực loang bên trong; dark_gutter=True thì tô đen
    viền + gutter (kiểu trang hồi tưởng)."""
    w, h = 400, 560
    rng = np.random.default_rng(42)
    arr = np.full((h, w), 255, dtype=np.uint8)
    panels = [(40, 40, 150, 220), (230, 40, 130, 220),
              (40, 320, 150, 200), (230, 320, 130, 200)]
    for x0, y0, pw, ph in panels:
        arr[y0:y0 + ph, x0:x0 + pw] = 0            # viền panel dày 10px
        inner = arr[y0 + 10:y0 + ph - 10, x0 + 10:x0 + pw - 10]
        speckle = rng.random(inner.shape) < 0.08    # mực loang ~8% như tranh thật
        inner[speckle] = 0
    if dark_gutter:
        arr[:20, :] = 0; arr[-20:, :] = 0
        arr[:, :20] = 0; arr[:, -20:] = 0
        arr[260:320, :] = 0   # gutter ngang đen chạm panel trên/dưới
        arr[:, 190:230] = 0   # gutter dọc đen chạm panel trái/phải
    return Image.fromarray(arr)


def test_gutter_detector_fires_on_black_margin(tmp_path):
    img = _synth_page(dark_gutter=True)
    p = tmp_path / "fb.jpg"
    img.save(p)
    page = PageInput(page_id="x", source_title="t", image_file="fb.jpg",
                     image_size={"w": 400, "h": 560}, reading_direction="RTL",
                     bubbles=[])
    res = detect_flashback(page, tmp_path)
    assert res.ring_dark_ratio > 0.3
    assert res.gutter_dark_ratio > 0.5
    assert res.black_gutter_flag


def test_gutter_detector_quiet_on_white_page(tmp_path):
    img = _synth_page(dark_gutter=False)
    p = tmp_path / "plain.jpg"
    img.save(p)
    page = PageInput(page_id="x", source_title="t", image_file="plain.jpg",
                     image_size={"w": 400, "h": 560}, reading_direction="RTL",
                     bubbles=[])
    res = detect_flashback(page, tmp_path)
    assert not res.black_gutter_flag
    assert not res.flashback_flag


def test_time_cue_fires_flashback(tmp_path):
    img = _synth_page(dark_gutter=False)
    p = tmp_path / "cue.jpg"
    img.save(p)
    from src.data_model import Bubble
    page = PageInput(page_id="x", source_title="t", image_file="cue.jpg",
                     image_size={"w": 400, "h": 560}, reading_direction="RTL",
                     bubbles=[Bubble("b1", 0, 0, 10, 10,
                                     text_ja="数年前のお話")])
    res = detect_flashback(page, tmp_path)
    assert res.time_cues and res.flashback_flag  # cue lời thoại đủ bật cờ


def test_mixed_pairs_and_new_kinship_words_in_the_guardrail():
    from src.guardrails import stray_pronouns, uses_any_pronoun
    assert stray_pronouns("Em đợi, tao đi đây.", ["em", "anh"]) == ["tao"]
    assert stray_pronouns("Em đợi anh.", ["em", "anh"]) == []
    assert stray_pronouns("Cô giáo đến, chúng ta đi, một mình em.", ["em", "anh"]) == []  # compounds are not pronouns
    assert uses_any_pronoun("Mẹ ơi, cháu về rồi") and not uses_any_pronoun("Con mèo đang ngủ")
