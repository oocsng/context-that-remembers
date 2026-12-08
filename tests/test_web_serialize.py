"""JSON views: what the UI reads from the session. A stub translator stands in for the model."""
import json

import pytest

from scripts.score_address import GOLD, NAMES, score as score_address
from src.chapter import ChapterRunner
from src.web.serialize import metrics_out, page_out, series_state_out, status_out
from src.web.series import IMG_DIR
from tests.conftest import MANGA109, StubTranslator

TOJ = "tojime_no_siora"
UCHI = "UchiNoNyan'sDiary"


def translate(session, sid, last=None):
    """Translate up to and including page id last (all pages when None)."""
    session.start_translate(sid, last)
    job = session.wait(120)
    assert job.state == "done", job.error


def page_ids(session, sid):
    return [p.page_id for p in session.pages(sid)]


def lene_to_siora(session):
    return next(p.page_id for p in session.pages(TOJ)
                if any(b.speaker == "Lene" and b.addressee == "Siora" for b in p.bubbles))


def test_untranslated_page_has_reading_order_and_no_lines(session):
    out = page_out(session, TOJ, page_ids(session, TOJ)[1])
    assert out.lines is None and out.tiers is None
    assert sorted(b.n for b in out.bubbles) == list(range(1, len(out.bubbles) + 1))
    assert out.width > 0 and out.height > 0
    assert (out.index, out.total, out.scene) == (1, 46, None)


def test_translated_page_lines_carry_pair_source_and_both_runs(make_session, stub):
    session = make_session(stub, compare=True)
    pid = lene_to_siora(session)
    translate(session, TOJ, pid)
    out = page_out(session, TOJ, pid)
    line = next(ln for ln in out.lines if ln.speaker_name == "Lene")
    assert len(line.pair) == 2
    assert line.source in {"locked", "ledger", "inferred", "neutral"}
    assert out.compared and line.vi.startswith("[") and line.vi_base.startswith("[")
    assert out.tiers.k == 12 and "[TIME]" in out.tiers.prompt
    assert [b.n for b in sorted(out.bubbles, key=lambda b: b.n)] == [out.bubbles[i].n for i in out.tiers.order]


def test_missing_answer_is_flagged(make_session):
    class Dropping(StubTranslator):
        def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
            return super().translate_page(page, order, assignments, drpg, pack, decisions)[:-1]

    session = make_session(Dropping(), compare=True)  # both versions, so both columns count the missing line
    pid = page_ids(session, TOJ)[0]
    translate(session, TOJ, pid)
    last = page_out(session, TOJ, pid).lines[-1]
    assert last.missing is True and last.vi == ""
    scores = metrics_out(session, TOJ).bubble_length
    assert scores.c0.blank == scores.c1.blank == 1


@pytest.mark.manga109
def test_manga109_names_fall_back_to_ids(session):
    ids = page_ids(session, UCHI)
    translate(session, UCHI, ids[4])
    lines = [ln for pid in ids[:5] for ln in page_out(session, UCHI, pid).lines]
    spoken = next(ln for ln in lines if ln.speaker)
    assert spoken.speaker_name == spoken.speaker
    assert any(ln.narration for ln in lines)


def test_lines_equal_a_direct_runner_run(session, registry):
    ids = page_ids(session, TOJ)[:3]
    translate(session, TOJ, ids[-1])
    s = session.settings
    direct = ChapterRunner(annotations_path=registry[TOJ].path, image_dir=IMG_DIR, k=s.k, exit_grace=s.grace,
                           timeline_gate=s.timeline_gate, theta=s.theta, translator=StubTranslator(),
                           address_mode="ledger")
    for pid in ids:
        direct.process_page(pid)
        want = {t.bubble_id: t.vi_c1 for t in direct.results[pid].translations}
        got = {ln.bubble_id: ln.vi for ln in page_out(session, TOJ, pid).lines}
        assert got == want


def test_needs_review_matches_the_runner_decisions(session):
    sid, pid = "tencho_isoro", "OM-tencho_isoro-011"  # holds a neutral pair, which the pipeline flags
    translate(session, sid, pid)
    runner = session.runners(sid)[0]
    wants = {d.bubble_id: d.needs_review for d in runner.results[pid].decisions}
    got = {ln.bubble_id: ln.needs_review for ln in page_out(session, sid, pid).lines}
    assert got == {bid: wants.get(bid, False) for bid in got}
    assert any(got.values()) and not all(got.values())


def test_active_edges_carry_names_and_terms(session):
    pid = lene_to_siora(session)
    translate(session, TOJ, pid)
    edge = next(e for e in page_out(session, TOJ, pid).tiers.active
                if (e.speaker_name, e.addressee_name) == ("Lene", "Siora"))
    assert (edge.self_term, edge.target_term, edge.source, edge.flashback) == ("chị", "em", "ledger", False)
    assert page_out(session, TOJ, pid).tiers.frozen == []


def test_prefetched_is_next_page_only_where_the_job_prefetched(session):
    ids = page_ids(session, TOJ)
    translate(session, TOJ, ids[2])
    assert page_out(session, TOJ, ids[2]).prefetched == ids[3]
    assert page_out(session, TOJ, ids[0]).prefetched is None


def test_series_state_strip_and_locks(session):
    ids = page_ids(session, TOJ)
    translate(session, TOJ, ids[1])
    state = series_state_out(session, TOJ)
    assert len(state.strip) == 46 and state.translated == 2
    assert [i.translated for i in state.strip[:3]] == [True, True, False]
    session.add_lock(TOJ, "Lene", "Siora", "em", "chị", "present")
    session.wait(120)
    lock = series_state_out(session, TOJ).locks[0]
    assert (lock.speaker_name, lock.addressee_name) == ("Lene", "Siora")
    assert (lock.self_term, lock.target_term, lock.scope) == ("em", "chị", "present")


def test_relationship_questions_until_answered(session):
    ids = page_ids(session, TOJ)
    translate(session, TOJ, ids[3])
    drpg = session.runners(TOJ)[0].drpg
    assert series_state_out(session, TOJ).proposals == []  # Tojime's cues raise none (scripts/probe_relationship_proposals.py)
    for pid in ids[1:3]:  # as if お兄ちゃん had appeared on two pages
        drpg.note_contradiction("Lene", "Siora", "present", ("em", "anh"), pid, "b1")
    [q] = series_state_out(session, TOJ).proposals
    assert (q.speaker_name, q.addressee_name, q.pair, q.from_page, q.from_number) == (
        "Lene", "Siora", ["em", "anh"], ids[1], 2)
    assert q.evidence == [f"{ids[1]}/b1", f"{ids[2]}/b1"]
    session.dismiss_proposal(TOJ, "Lene", "Siora", "present", ["em", "anh"])
    assert series_state_out(session, TOJ).proposals == []  # "no": nothing translated, the question goes away


def test_a_translator_flag_on_one_page_is_a_question_with_its_relation(session):
    ids = page_ids(session, TOJ)
    translate(session, TOJ, ids[3])
    session.runners(TOJ)[0].drpg.note_change("Lene", "Siora", "present", ("em", "anh"), "người yêu", ids[2], "b1")
    [q] = series_state_out(session, TOJ).proposals
    assert (q.pair, q.from_page, q.relation) == (["em", "anh"], ids[2], "người yêu")
    session.dismiss_proposal(TOJ, "Lene", "Siora", "present", ["em", "anh"])
    assert series_state_out(session, TOJ).proposals == []


def test_a_lock_from_the_first_page_of_a_question_answers_it(session):
    ids = page_ids(session, TOJ)
    translate(session, TOJ, ids[3])
    for pid in ids[1:3]:
        session.runners(TOJ)[0].drpg.note_contradiction("Lene", "Siora", "present", ("em", "anh"), pid, "b1")
    session._state[TOJ].locks[("Lene", "Siora", "present", ids[1])] = ("em", "anh")  # what "Áp dụng" sends
    assert series_state_out(session, TOJ).proposals == []


def test_reading_mode_has_no_version_without_the_ledger(session):
    pid = page_ids(session, TOJ)[1]  # the first two pages have rows in the address gold
    translate(session, TOJ, pid)
    out = page_out(session, TOJ, pid)
    assert not out.compared and out.lines and all(ln.vi and ln.vi_base == "" for ln in out.lines if not ln.missing)
    m = metrics_out(session, TOJ)
    assert m.pages_compared == 0 and m.address["rows_scored"] > 0
    assert all(r["without"] is None for r in m.address["metrics"])


def test_metrics_for_address_and_flashback_series(make_session, stub):
    session = make_session(stub, compare=True)
    translate(session, TOJ, page_ids(session, TOJ)[1])
    m = metrics_out(session, TOJ)
    assert (m.pages_done, m.pages_total, m.pages_compared) == (2, 46, 2)
    assert len(m.address["metrics"]) == 6 and m.flashback is None
    assert m.bubble_length.c1.provided == m.bubble_length.c0.provided == sum(
        len(p.bubbles) for p in session.pages(TOJ)[:2])
    # same numbers as scoring a direct ledger run and a direct no-ledger run (what the former Streamlit app computed)
    gold, names = json.loads(GOLD.read_text(encoding="utf-8")), json.loads(NAMES.read_text(encoding="utf-8"))
    s = session.settings
    scores = []
    for mode in ("ledger", "none"):
        direct = ChapterRunner(annotations_path=session.registry[TOJ].path, image_dir=IMG_DIR, k=s.k,
                               exit_grace=s.grace, timeline_gate=s.timeline_gate, theta=s.theta,
                               translator=StubTranslator(), address_mode=mode)
        for pid in page_ids(session, TOJ)[:2]:
            direct.process_page(pid)
        scores.append(score_address({t.bubble_id: t.vi_c1 for r in direct.results.values() for t in r.translations},
                                    gold, names))
    rate = lambda r: {"accuracy": r["accuracy"], "n": r["n"]} if r["n"] else None  # noqa: E731
    want = [(sc["address_accuracy"]["all"], sc["address_accuracy"]["needs_context"],
             sc["address_accuracy"]["no_context"], sc["self_accuracy"]["all"], sc["consistency"], sc["names_kept"])
            for sc in scores]
    assert m.address["rows_scored"] == scores[0]["rows_scored"] > 0
    assert [r["label"] for r in m.address["metrics"]] == [
        "Địa chỉ đúng — tất cả", "Địa chỉ đúng — cần ngữ cảnh", "Địa chỉ đúng — không cần ngữ cảnh",
        "Tự xưng đúng — tất cả", "Nhất quán theo cặp người nói→người nghe", "Giữ đúng tên riêng"]
    assert [r["with"] for r in m.address["metrics"]] == [rate(x) for x in want[0]]
    assert [r["without"] for r in m.address["metrics"]] == [rate(x) for x in want[1]]
    if not MANGA109:
        return
    translate(session, UCHI)
    m = metrics_out(session, UCHI)
    assert m.flashback["tp"] >= 0 and m.address is None
    assert m.bubble_length is not None
    assert {"f1", "tau_mean", "tau_naive", "p50_ms", "p95_ms"} <= m.flashback.keys()


def test_metric_without_rows_is_none(session):
    translate(session, TOJ, page_ids(session, TOJ)[0])  # first page has no speaker: nothing to score
    m = metrics_out(session, TOJ).address
    assert m["rows_scored"] == 0
    assert all(r["with"] is None and r["without"] is None for r in m["metrics"])


def test_status_has_settings_and_cache_counts(session):
    out = status_out(session)
    assert out.settings.k == 12 and out.model_error is None
    assert out.cache_calls is None and out.cache_hits is None


def test_who_is_asked_who_speaks():
    from src.data_model import SpeakerAssignment
    from src.web.serialize import speaker_unsure

    def a(spk, adr, conf, src):
        return SpeakerAssignment(bubble_id="b", speaker=spk, addressee=adr, confidence=conf, source=src)
    assert speaker_unsure(a(None, None, 0.0, "none"), False, 0.7)              # nobody named
    assert speaker_unsure(a("(girl)", "Yuki", 0.5, "vision"), False, 0.7)      # a guess below θ
    assert speaker_unsure(a("(girl)", None, 0.75, "vision"), False, 0.7)       # a guess with no listener
    assert not speaker_unsure(a("(girl)", "Yuki", 0.75, "vision"), False, 0.7)
    assert not speaker_unsure(a("Lene", None, 1.0, "annotation"), False, 0.7)  # a labelled monologue
    assert not speaker_unsure(a("Lene", None, 1.0, "reader"), False, 0.7)      # the reader already said
    assert not speaker_unsure(a(None, None, 0.0, "none"), True, 0.7)           # narration
    assert not speaker_unsure(a("narrator", None, 0.5, "heuristic"), False, 0.7)  # a title the labels give the narrator
    assert not speaker_unsure(None, False, 0.7)


def test_series_state_lists_the_people_to_pick(session):
    translate(session, TOJ, page_ids(session, TOJ)[2])
    people = {p.id for p in series_state_out(session, TOJ).people}
    assert {"Lene", "Siora"} <= people and "narrator" not in people
