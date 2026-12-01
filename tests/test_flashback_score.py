"""Kiểm thử tính điểm hồi tưởng (flashback_score, Algorithm 1)."""
import pytest

from src.data_model import Bubble, GutterResult, PageInput, SpeakerAssignment, is_narration
from src.tiers.flashback_score import (
    W_VISUAL,
    W_NARRATION_LOOKBACK,
    W_ADDRESS_SHIFT,
    W_SPEECH_LOOKBACK_WHITE,
    W_PRESENT_NO_LOOKBACK,
    ENTER_THRESHOLD,
    W_VISUAL_RETURN,
    W_PRESENT_NARRATION,
    W_PRESENT_ADDRESS,
    EXIT_THRESHOLD,
    FlashbackScore,
    lookback_matches,
    present_matches,
    has_flashback_evidence,
    score_entry,
    score_exit,
)


def _make_page(bubbles: list[Bubble], page_id: str = "p1") -> PageInput:
    return PageInput(
        page_id=page_id,
        source_title="Test",
        image_file="test.png",
        image_size={"w": 800, "h": 1200},
        reading_direction="RTL",
        bubbles=bubbles,
    )


def _make_gutter(black_flag: bool = False, page_id: str = "p1") -> GutterResult:
    return GutterResult(
        page_id=page_id,
        ring_dark_ratio=0.5 if black_flag else 0.1,
        gutter_dark_ratio=0.7 if black_flag else 0.1,
        black_gutter_flag=black_flag,
        time_cues=[],
        flashback_flag=black_flag,
    )


def test_black_only_no_text_cues_not_fired():
    """black only, no text cues -> score 1 (2-1), not fired."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="こんにちは")])
    gutter = _make_gutter(black_flag=True)
    res = score_entry(page, gutter, [], {}, {})
    assert res.score == 1
    assert res.fired is False
    assert ("visual:black_gutter", 2) in res.signals
    assert ("present_no_lookback", -1) in res.signals


def test_black_plus_narration_lookback_fired():
    """black + narration 十年前 -> 5, fired."""
    page = _make_page([
        Bubble("b1", 0, 0, 10, 10, text_ja="十年前", bubble_type="narration")
    ])
    gutter = _make_gutter(black_flag=True)
    res = score_entry(page, gutter, [], {}, {})
    assert res.score == 5
    assert res.fired is True
    assert ("visual:black_gutter", 2) in res.signals
    assert ("narration_lookback:b1:十年前", 3) in res.signals


def test_white_plus_narration_lookback_fired():
    """white + narration 数年前のお話 -> 3, fired (Manga109 MN109-06 case)."""
    page = _make_page([
        Bubble("b1", 0, 0, 10, 10, text_ja="数年前のお話", speaker="narrator")
    ])
    gutter = _make_gutter(black_flag=False)
    res = score_entry(page, gutter, [], {}, {})
    assert res.score == 3
    assert res.fired is True
    assert ("narration_lookback:b1:数年前", 3) in res.signals


def test_white_plus_speech_lookback_not_fired():
    """white + speech-bubble 子供の頃、俺も… -> -2, not fired."""
    page = _make_page([
        Bubble("b1", 0, 0, 10, 10, text_ja="子供の頃、俺も…", bubble_type="speech")
    ])
    gutter = _make_gutter(black_flag=False)
    res = score_entry(page, gutter, [], {}, {})
    assert res.score == -2
    assert res.fired is False
    assert any(sig[0].startswith("speech_lookback_white") and sig[1] == -2 for sig in res.signals)


def test_address_shift_entry():
    """address shift: ledger {('haru','kenta'): ['先生']}, observed {'b1': ['健太']} -> address_shift present."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="健太、行こう")])
    gutter = _make_gutter(black_flag=False)
    assignments = [
        SpeakerAssignment("b1", speaker="haru", addressee="kenta", confidence=0.9, source="heuristic")
    ]
    observed = {"b1": ["健太"]}
    ledger_terms = {("haru", "kenta"): ["先生"]}
    res = score_entry(page, gutter, assignments, observed, ledger_terms)
    assert any(sig[0] == "address_shift:haru->kenta" and sig[1] == 1 for sig in res.signals)


def test_exit_visual_return_and_present_address():
    """exit: entered_with_visual=True, white page with no past word, present address -> 2+1+1 = 4, fired."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="先生、おはよう")])
    gutter = _make_gutter(black_flag=False)
    assignments = [
        SpeakerAssignment("b1", speaker="haru", addressee="kenta", confidence=0.9, source="heuristic")
    ]
    observed = {"b1": ["先生"]}
    present_terms = {("haru", "kenta"): ["先生"]}
    res = score_exit(page, gutter, True, assignments, observed, present_terms)
    assert res.score == 4
    assert res.fired is True
    assert ("visual_return", 2) in res.signals
    assert ("no_lookback", 1) in res.signals
    assert ("present_address:haru->kenta", 1) in res.signals


def test_exit_not_entered_with_visual_no_cues():
    """exit: entered_with_visual=False, white, no cues -> only no_lookback (1), not fired: grace decides."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="おはよう")])
    gutter = _make_gutter(black_flag=False)
    res = score_exit(page, gutter, False, [], {}, {})
    assert res.score == 1
    assert res.fired is False
    assert res.signals == [("no_lookback", 1)]


def test_exit_visual_return_alone_fires_on_a_page_without_past_words():
    """entered on a black page; a white page with no past word leaves at once (2+1)."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="おはよう")])
    res = score_exit(page, _make_gutter(black_flag=False), True, [], {}, {})
    assert res.fired is True


def test_exit_past_word_keeps_flashback():
    """a white page that still says 昔 gets no no_lookback point: visual_return alone (2) does not fire."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="昔の話だ")])
    res = score_exit(page, _make_gutter(black_flag=False), True, [], {}, {})
    assert res.score == 2 and res.fired is False


def test_vague_narration_lookback_needs_another_signal():
    """narration 昔── alone scores 2 (vague), not fired; with a black gutter 4, fired."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="昔──", bubble_type="narration")])
    white = score_entry(page, _make_gutter(black_flag=False), [], {}, {})
    assert ("narration_lookback_vague:b1:昔", 2) in white.signals
    assert white.score == 2 and white.fired is False
    black = score_entry(page, _make_gutter(black_flag=True), [], {}, {})
    assert black.score == 4 and black.fired is True


def test_explicit_narration_lookback_wins_over_a_vague_one():
    """a page with both 昔 and 三年前 in narration counts the explicit one (3)."""
    page = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="昔のこと", bubble_type="narration"),
                       Bubble("b2", 0, 0, 10, 10, text_ja="三年前の秋", bubble_type="narration")])
    res = score_entry(page, _make_gutter(black_flag=False), [], {}, {})
    assert ("narration_lookback:b2:三年前", 3) in res.signals
    assert res.fired is True


def test_bubble_positional_and_is_narration():
    """Bubble(...) constructed positionally with the old 6 positional args still works;
    is_narration true for speaker 'narrator' with bubble_type None, false when bubble_type == 'speech'.
    """
    b_old = Bubble("b1", 10, 20, 30, 40, "テキスト")
    assert b_old.bubble_type is None
    assert b_old.address_gold is None

    b_narrator = Bubble("b2", 10, 20, 30, 40, "テキスト", speaker="narrator")
    assert is_narration(b_narrator) is True

    b_speech = Bubble("b3", 10, 20, 30, 40, "テキスト", speaker="narrator", bubble_type="speech")
    assert is_narration(b_speech) is False

    b_explicit_narr = Bubble("b4", 10, 20, 30, 40, "テキスト", speaker="kenta", bubble_type="narration")
    assert is_narration(b_explicit_narr) is True


def test_has_flashback_evidence():
    gutter_black = _make_gutter(black_flag=True)
    gutter_white = _make_gutter(black_flag=False)
    page_no_cues = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="こんにちは")])
    page_cue = _make_page([Bubble("b1", 0, 0, 10, 10, text_ja="かつて")])

    assert has_flashback_evidence(page_no_cues, gutter_black) is True
    assert has_flashback_evidence(page_cue, gutter_white) is True
    assert has_flashback_evidence(page_no_cues, gutter_white) is False
