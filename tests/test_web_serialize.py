"""JSON views: what the UI reads from the session. A stub translator stands in for the model."""
from src.chapter import ChapterRunner
from src.web.serialize import metrics_out, page_out, series_state_out, status_out
from src.web.series import IMG_DIR
from tests.conftest import StubTranslator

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


def test_translated_page_lines_carry_pair_source_and_both_runs(session):
    pid = lene_to_siora(session)
    translate(session, TOJ, pid)
    out = page_out(session, TOJ, pid)
    line = next(ln for ln in out.lines if ln.speaker_name == "Lene")
    assert len(line.pair) == 2
    assert line.source in {"locked", "ledger", "inferred", "neutral"}
    assert line.vi.startswith("[") and line.vi_base.startswith("[")
    assert out.tiers.k == 12 and "[TIME]" in out.tiers.prompt
    assert [b.n for b in sorted(out.bubbles, key=lambda b: b.n)] == [out.bubbles[i].n for i in out.tiers.order]


def test_missing_answer_is_flagged(make_session):
    class Dropping(StubTranslator):
        def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
            return super().translate_page(page, order, assignments, drpg, pack, decisions)[:-1]

    session = make_session(Dropping())
    pid = page_ids(session, TOJ)[0]
    translate(session, TOJ, pid)
    last = page_out(session, TOJ, pid).lines[-1]
    assert last.missing is True and last.vi == ""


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


def test_metrics_for_address_and_flashback_series(session):
    translate(session, TOJ, page_ids(session, TOJ)[1])
    m = metrics_out(session, TOJ)
    assert (m.pages_done, m.pages_total) == (2, 46)
    assert len(m.address["metrics"]) == 6 and m.flashback is None
    translate(session, UCHI)
    m = metrics_out(session, UCHI)
    assert m.flashback["tp"] >= 0 and m.address is None
    assert {"f1", "tau_mean", "tau_naive", "p50_ms", "p95_ms"} <= m.flashback.keys()


def test_status_has_settings_and_cache_counts(session):
    out = status_out(session)
    assert out.settings.k == 12 and out.model_error is None
    assert out.cache_calls is None and out.cache_hits is None
