"""Relationships that change mid-story: a stage holds from its start page on, earlier pages keep the old one,
and cues that disagree with the ledger only ever become a question for the reader."""
import json

from src.chapter import ChapterRunner
from src.tiers.address_cues import extract_cues
from src.tiers.address_mapper import decide_address
from src.tiers.t3_drpg import DRPG, PROPOSAL_PAGES, Stage, stage_at

DEMO = "dataset/demo_flashback/annotations.json"


def decide(g, text="", page="p1", time="present", conf=0.95):
    return decide_address(g, page, "b1", "kenta", "ryo", extract_cues(text, ["健太", "涼"]), time, conf, 0.7)


def friends():
    g = DRPG()
    g.add_seed({"id": "kenta", "name_vi": "Kenta"})
    g.add_seed({"id": "ryo", "name_vi": "Ryo"})
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "tớ", "target": "cậu"})
    return g


def test_the_stage_in_effect_is_the_last_one_started():
    stages = [Stage(0, ("tớ", "cậu"), "table", "a"), Stage(5, ("anh", "em"), "table", "b")]
    assert stage_at(stages, 4).pair == ("tớ", "cậu")
    assert stage_at(stages, 5).pair == ("anh", "em")
    assert stage_at(stages[1:], 4) is None and stage_at(None, 9) is None


def test_a_lock_from_a_later_page_adds_a_stage_and_keeps_the_first():
    g = friends()
    g.lock_pair("kenta", "ryo", "tớ", "cậu")                                  # friends, from the start
    g.lock_pair("kenta", "ryo", "anh", "em", from_index=3, relation="lovers")  # from page 4 on
    g.page_index = 2
    assert decide(g).pair == ("tớ", "cậu")
    g.page_index = 3
    assert (decide(g).pair, decide(g).source) == (("anh", "em"), "locked")
    g.unlock_pair("kenta", "ryo", from_index=3)
    assert decide(g).pair == ("tớ", "cậu")
    assert [h["action"] for h in g.lock_history] == ["lock", "lock", "unlock"]  # the history is kept


def test_a_table_row_with_a_start_page_holds_from_that_page_only():
    g = friends()
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "anh", "target": "em", "relation": "lovers",
                 "from_page": "p6"}, from_index=5)
    g.page_index = 4
    assert (decide(g).pair, decide(g).source) == (("tớ", "cậu"), "ledger")
    g.page_index = 5
    d = decide(g)
    assert (d.pair, d.source, d.needs_review) == (("anh", "em"), "ledger", False)
    assert "từ trang p6" in d.evidence[0]
    assert g.get_edge("kenta", "ryo").self_pronoun == "anh"  # the ledger shows the new stage too
    view = g.stages_view()
    assert [(r["from_index"], r["relation"], r["started"]) for r in view] == [(5, "lovers", True)]


def test_a_present_stage_never_reaches_a_flashback():
    g = friends()
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "anh", "target": "em"}, from_index=1)
    g.page_index = 3
    g.push_snapshot("p4")  # back to the time before they were lovers
    assert decide(g, time="flashback").pair != ("anh", "em")


def test_a_reader_lock_beats_a_table_stage():
    g = friends()
    g.seed_edge({"speaker": "kenta", "addressee": "ryo", "self": "anh", "target": "em"}, from_index=1)
    g.lock_pair("kenta", "ryo", "tao", "mày")
    g.page_index = 2
    assert decide(g).source == "locked" and decide(g).pair == ("tao", "mày")


def test_disagreeing_cues_ask_the_reader_and_never_change_the_line():
    g = friends()
    line = "お兄ちゃん、待って！"  # a kinship cue: em - anh, not the ledger's tớ - cậu
    d = decide(g, line, page="p1")
    assert d.pair == ("tớ", "cậu") and d.source == "ledger"
    assert g.proposals() == []  # one page can be a mood or a joke
    for page in [f"p{i}" for i in range(2, PROPOSAL_PAGES + 1)]:
        assert decide(g, line, page=page).pair == ("tớ", "cậu")
    [p] = g.proposals(["p1", "p2", "p3"])
    assert (p["pair"], p["from_page"]) == (["em", "anh"], "p1")
    assert p["evidence"][:2] == ["p1/b1", "p2/b1"]


def test_cues_that_agree_or_an_unsure_speaker_ask_nothing():
    g = friends()
    for page in ("p1", "p2", "p3"):
        decide(g, "健太、行こうぜ", page=page)              # casual: agrees with tớ - cậu or is too weak
        decide(g, "お兄ちゃん", page=page, conf=0.4)        # an unsure speaker is no evidence
    assert g.proposals() == []


def _chapter_with(tmp_path, rows):
    data = json.loads(open(DEMO, encoding="utf-8").read())
    data["relations"] = data["relations"] + rows
    path = tmp_path / "annotations.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return ChapterRunner(path, "dataset")


def _pairs(runner, pid, pair=("kenta", "haru")):
    return [(d.source, d.pair) for d in runner.results[pid].decisions if (d.speaker, d.addressee) == pair]


def test_the_chapter_switches_the_pair_at_the_start_page(tmp_path):
    free = ChapterRunner(DEMO, "dataset")
    for pid in free.sequence:
        free.process_page(pid)
    seq = free.sequence
    used = [p for p in seq if _pairs(free, p)]
    assert len(used) >= 2, "the demo chapter must use the pair on several pages"
    start = used[1]
    runner = _chapter_with(tmp_path, [{"speaker": "kenta", "addressee": "haru", "self": "anh", "target": "em",
                                       "time": "present", "from_page": start, "relation": "lovers"}])
    for pid in seq:
        runner.process_page(pid)
    for pid in used:
        if seq.index(pid) < seq.index(start):
            assert _pairs(runner, pid) == _pairs(free, pid)  # before the change: exactly the run without it
        else:
            assert all(pair == ("anh", "em") for src, pair in _pairs(runner, pid)
                       if src == "ledger"), pid


def test_a_start_page_outside_the_chapter_is_never_applied(tmp_path):
    runner = _chapter_with(tmp_path, [{"speaker": "kenta", "addressee": "haru", "self": "anh", "target": "em",
                                       "from_page": "a-later-chapter-p1"}])
    assert runner.drpg.table_stages == {}
