"""Scoring against accepted address terms, without reference translations."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("score_address", ROOT / "scripts" / "score_address.py")
sa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sa)


def box(bid, ja, spk, lis, self_t, addr_t, needs=True, verified=True, drafted=""):
    return {"bubble_id": bid, "text_ja": ja, "candidate": True, "human_verified": verified,
            "drafted_by": drafted, "gold": {"speaker": spk, "listener": lis, "self_terms": self_t,
                                            "address_terms": addr_t, "needs_context": needs,
                                            "evidence_bubbles": [], "time": "present"}}


GOLD = [{"book_title": "s", "bubbles": [
    box("b1", "レーネさん、待って", "Siora", "Lene", ["em", "tôi"], ["chị", "cô"]),
    box("b2", "ありがとう", "Siora", "Lene", ["em", "tôi"], ["chị", "cô"], needs=False),
    box("b3", "見えないのか", "Lene", "Siora", ["tôi"], ["cô"], verified=False, drafted="claude-draft"),
]}]
NAMES = {"s": {"レーネ": ["Lene", "Rene"]}}


def test_whole_word_match_only():
    assert sa.find_term("Chị đợi em với", ["chị", "cô"]) == "chị"
    assert sa.find_term("Tôi chịu thôi", ["chị"]) is None          # 'chị' inside 'chịu'
    assert sa.find_term("Nhanh lên", ["anh"]) is None              # 'anh' inside 'Nhanh'
    assert sa.find_term("Cảm ơn anh chủ tiệm", ["anh", "anh chủ tiệm"]) == "anh chủ tiệm"


def test_accuracy_consistency_and_names():
    out = {"b1": "Chị Lene, đợi em với!", "b2": "Cảm ơn cô.", "b3": "Cô không thấy à?"}
    r = sa.score(out, GOLD, NAMES)
    assert r["rows_scored"] == 2                                   # unverified draft left out
    assert r["address_accuracy"]["all"] == {"n": 2, "accuracy": 1.0}
    assert r["address_accuracy"]["needs_context"]["n"] == 1
    assert r["self_accuracy"]["all"]["accuracy"] == 0.5            # b2 has no self term
    assert r["consistency"] == {"pairs": 1, "n": 1, "accuracy": 0.0}  # chị then cô for the same pair
    assert r["names_kept"] == {"n": 1, "accuracy": 1.0}


def test_wrong_pair_and_drafts_flag():
    out = {"b1": "Em Lene, đợi tôi!", "b2": "Cảm ơn em.", "b3": "Cô không thấy à?"}
    r = sa.score(out, GOLD, NAMES, include_drafts=True)
    assert r["rows_scored"] == 3
    assert r["address_accuracy"]["all"]["accuracy"] == round(1 / 3, 4)  # only the draft row is right


def test_a_name_that_is_the_listener_may_become_an_address_term():
    # b1: Siora speaks to Lene and says her name; "Chị đợi em với" addresses Lene correctly without writing "Lene".
    r = sa.score({"b1": "Chị đợi em với!", "b2": "Cảm ơn cô."}, GOLD, NAMES)
    assert r["names_kept"] == {"n": 1, "accuracy": 1.0}


def test_a_listener_name_is_still_lost_when_no_address_term_replaces_it():
    r = sa.score({"b1": "Đợi tôi với!", "b2": "Cảm ơn cô."}, GOLD, NAMES)
    assert r["names_kept"] == {"n": 1, "accuracy": 0.0}


def test_a_name_that_is_not_the_listener_must_still_be_written():
    gold = [{"book_title": "s", "bubbles": [
        box("b9", "レーネが来た", "Siora", "Don", ["em"], ["anh"])]}]
    assert sa.score({"b9": "Anh Don, cô ấy đến rồi"}, gold, NAMES)["names_kept"]["accuracy"] == 0.0
    assert sa.score({"b9": "Anh Don, Lene đến rồi"}, gold, NAMES)["names_kept"]["accuracy"] == 1.0


def test_address_in_line_counts_only_rows_whose_japanese_addresses_the_listener():
    r = sa.score({"b1": "Chị đợi em với", "b2": "Cảm ơn nhiều"}, GOLD, NAMES)
    assert r["address_accuracy"]["all"] == {"n": 2, "accuracy": 0.5}  # "ありがとう" has no address, still counted
    assert r["address_in_line"]["all"] == {"n": 1, "accuracy": 1.0}   # only "レーネさん、待って"


def test_third_person_is_not_the_term():
    assert sa.find_term("Anh ấy đến rồi", ["anh"]) is None
    assert sa.find_term("Cô ấy nói vậy", ["cô"]) is None
    assert sa.find_term("Anh đến rồi", ["anh"]) == "anh"


def test_consistency_ignores_dropped_pronouns_and_the_name_after_the_term():
    gold = [{"book_title": "s", "bubbles": [
        box("c1", "レーネさん", "Siora", "Lene", [], ["chị Lene", "chị"]),
        box("c2", "ありがとう", "Siora", "Lene", [], ["chị Lene", "chị"]),
        box("c3", "待って", "Siora", "Lene", [], ["chị Lene", "chị"]),
        box("d1", "待って", "Siora", "Bill", [], ["anh"]),
        box("d2", "待って", "Siora", "Bill", [], ["anh"])]}]
    out = {"c1": "Chị Lene, đợi em!", "c2": "Cảm ơn nhé.", "c3": "Đợi chị với.", "d1": "Đợi đã.", "d2": "Nhanh lên."}
    r = sa.score(out, gold, {})
    # Lene: "chị Lene" and "chị" are one word, the line without a term says nothing; Bill: no line has a term
    assert r["consistency"] == {"pairs": 1, "n": 1, "accuracy": 1.0}


def test_a_name_inside_a_longer_name_is_counted_once():
    gold = [{"book_title": "s", "bubbles": [box("n1", "桜野ツバメが来た", "Siora", "Lene", [], ["chị"])]}]
    names = {"s": {"桜野ツバメ": ["Tsubame Sakurano"], "ツバメ": ["Tsubame"]}}
    assert sa.score({"n1": "Tsubame Sakurano đến."}, gold, names)["names_kept"] == {"n": 1, "accuracy": 1.0}
