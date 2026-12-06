"""Session: the unchanged pipeline behind a background translate job. A stub translator stands in for the model."""
import copy
import threading
import time
from dataclasses import replace

import pytest

from src.mt.cache import _safe
from src.web.session import JobBusy, Session
from tests.conftest import StubTranslator

TOJ = "tojime_no_siora"


class BlockingStub(StubTranslator):
    """Waits on page_id until released; with release=None it raises there instead."""

    def __init__(self, release):
        super().__init__()
        self.page_id, self.release = None, release

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        if page.page_id == self.page_id:
            if self.release is None:
                raise RuntimeError("API down")
            self.release.wait(10)
        return super().translate_page(page, order, assignments, drpg, pack, decisions)


def seq_of(session, sid=TOJ):
    return [p.page_id for p in session.pages(sid)]


def blocked_job(make_session, cache=False, compare=False):
    """A job stuck on the third page; returns (session, seq, release event)."""
    release = threading.Event()
    stub = BlockingStub(release)
    session = make_session(stub, cache=cache, compare=compare)
    seq = seq_of(session)
    stub.page_id = seq[2]
    session.start_translate(TOJ, seq[3])
    while session.job.page_id != seq[2]:
        time.sleep(0.01)
    return session, seq, release


def test_nothing_is_translated_until_asked(session):
    assert session.runners(TOJ) is None
    assert session.translated(TOJ) == []
    assert session.job is None


def test_translate_runs_every_page_up_to_the_target_in_order(session, stub):
    seq = seq_of(session)
    session.start_translate(TOJ, seq[3])
    assert session.wait().state == "done"
    assert session.translated(TOJ) == seq[:4]
    assert stub.calls == 4  # one model call a page: a reader only sees the version with the ledger
    assert session.runners(TOJ)[1] is None


def test_explore_mode_also_translates_without_the_ledger(make_session, stub):
    session = make_session(stub, compare=True)
    seq = seq_of(session)
    session.start_translate(TOJ, seq[3])
    assert session.wait().state == "done"
    assert stub.calls == 8  # both runners, four pages
    assert [list(r.results) for r in session.runners(TOJ)] == [seq[:4], seq[:4]]


def test_turning_the_comparison_on_catches_up_only_the_run_without_the_ledger(session, stub):
    seq = seq_of(session)
    session.start_translate(TOJ, seq[2])
    session.wait()
    ledger = session.runners(TOJ)[0].results
    job = session.set_settings(replace(session.settings, compare=True), TOJ)
    assert job.kind == "compare" and session.wait().state == "done"
    assert stub.calls == 3 + 3  # the three pages once more, without the ledger only
    after = session.runners(TOJ)
    assert list(after[1].results) == seq[:3]
    assert all(after[0].results[p] is ledger[p] for p in seq[:3])  # the ledger run was not redone
    # reading on translates both versions of the next page
    session.start_translate(TOJ, seq[3])
    session.wait()
    assert stub.calls == 8 and list(session.runners(TOJ)[1].results) == seq[:4]


def test_turning_the_comparison_off_costs_nothing_and_keeps_the_pages(make_session, stub):
    session = make_session(stub, compare=True)
    seq = seq_of(session)
    session.start_translate(TOJ, seq[1])
    session.wait()
    before = stub.calls
    assert session.set_settings(replace(session.settings, compare=False), TOJ) is None
    assert stub.calls == before and session.translated(TOJ) == seq[:2]
    session.start_translate(TOJ, seq[2])  # the next page: the ledger run only
    session.wait()
    assert stub.calls == before + 1 and session.runners(TOJ)[1] is None


def test_both_versions_of_a_page_are_translated_at_the_same_time(make_session):
    meet = threading.Barrier(2)

    class MeetingStub(StubTranslator):
        def translate_page(self, *args, **kwargs):
            meet.wait(5)  # breaks, and fails the job, unless the other version's call is in flight too
            return super().translate_page(*args, **kwargs)

    session = make_session(MeetingStub(), compare=True)
    session.start_translate(TOJ, seq_of(session)[1])
    job = session.wait()
    assert (job.state, job.error) == ("done", None)


def test_stop_keeps_finished_pages_and_deletes_the_partial_page_cache(make_session, tmp_path):
    session, seq, release = blocked_job(make_session, cache=True)
    session.stop()
    assert session.wait().state == "stopped"
    assert session.translated(TOJ) == seq[:2]
    release.set()
    time.sleep(0.5)
    assert list((tmp_path / "cache").glob(f"{_safe(seq[2])}__*.json")) == []


def test_model_error_keeps_finished_pages(make_session):
    stub = BlockingStub(None)
    session = make_session(stub)
    seq = seq_of(session)
    stub.page_id = seq[2]
    session.start_translate(TOJ, seq[3])
    job = session.wait()
    assert job.state == "error" and job.error.startswith(f"Lỗi khi dịch trang {seq[2]}")
    assert session.translated(TOJ) == seq[:2]


def test_missing_model_config_is_an_error_not_a_fallback(registry, tmp_path):
    def missing(mode):
        raise RuntimeError("thiếu MVP_API_KEY")
    session = Session(registry, build_translator=missing, cache_dir=tmp_path / "c", backup_dir=tmp_path / "b")
    session.start_translate(TOJ, seq_of(session)[0])
    job = session.wait()
    assert job.state == "error" and job.error == "Không dùng được mô hình đã chọn: thiếu MVP_API_KEY"
    assert session.model_error() == job.error


def test_settings_change_replays_translated_pages(session, stub):
    seq = seq_of(session)
    session.start_translate(TOJ, seq[2])
    session.wait()
    before = stub.calls
    assert session.set_settings(replace(session.settings, theta=0.8), TOJ).kind == "replay"
    assert session.wait().state == "done"
    assert session.translated(TOJ) == seq[:3]
    assert stub.calls == before + 3


def test_going_back_to_used_settings_costs_no_model_calls(make_session, stub):
    session = make_session(stub, cache=True)
    seq = seq_of(session)
    session.start_translate(TOJ, seq[2])
    session.wait()
    s = session.settings
    session.set_settings(replace(s, theta=0.8), TOJ)
    session.wait()
    calls = stub.calls
    session.set_settings(s, TOJ)
    session.wait()
    assert stub.calls == calls
    assert session.translated(TOJ) == seq[:3]


def test_settings_change_without_a_series_drops_every_series(session):
    session.start_translate(TOJ, seq_of(session)[0])
    session.wait()
    new = replace(session.settings, theta=0.8)
    assert session.set_settings(new, None) is None
    assert session.settings == new
    assert all(session.translated(sid) == [] for sid in session.registry)


def lene_siora_lines(session):
    out = []
    for r in session.runners(TOJ)[0].results.values():
        by_bid = {t.bubble_id: t.vi_c1 for t in r.translations}
        out += [by_bid[d.bubble_id] for d in r.decisions
                if (d.speaker, d.addressee, d.time_label) == ("Lene", "Siora", "present")]
    return out


def test_lock_is_applied_and_replayed(session):
    pages = session.pages(TOJ)
    first = next(p.page_id for p in pages if any((b.speaker, b.addressee) == ("Lene", "Siora") for b in p.bubbles))
    session.start_translate(TOJ, first)
    session.wait()
    original = lene_siora_lines(session)
    assert original and not any(line.startswith("[tao - mày]") for line in original)
    assert session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present").kind == "replay"
    assert session.wait().state == "done"
    assert session.locks(TOJ) == {("Lene", "Siora", "present", ""): ("tao", "mày")}
    assert all(line.startswith("[tao - mày]") for line in lene_siora_lines(session))
    session.remove_lock(TOJ, "Lene", "Siora", "present")
    session.wait()
    assert lene_siora_lines(session) == original


def test_a_lock_from_a_later_page_is_a_new_stage_and_earlier_pages_cost_nothing(make_session, stub, tmp_path):
    session = make_session(stub, cache=True)
    pages = [p.page_id for p in session.pages(TOJ)
             if any((b.speaker, b.addressee) == ("Lene", "Siora") for b in p.bubbles)]
    assert len(pages) >= 2, "Tojime must have the pair on two pages for this test"
    start = pages[1]
    session.start_translate(TOJ, start)
    session.wait()
    before = {pid: [t.vi_c1 for t in session.runners(TOJ)[0].results[pid].translations] for pid in pages[:2]}
    calls = stub.calls
    session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present", from_page=start)
    assert session.wait().state == "done"
    runner = session.runners(TOJ)[0]
    assert [t.vi_c1 for t in runner.results[pages[0]].translations] == before[pages[0]]  # the old stage holds
    vi = {t.bubble_id: t.vi_c1 for t in runner.results[start].translations}
    lines = [vi[d.bubble_id] for d in runner.results[start].decisions
             if (d.speaker, d.addressee, d.time_label) == ("Lene", "Siora", "present")]
    assert lines and all(line.startswith("[tao - mày]") for line in lines)
    assert stub.calls - calls == 1  # only the start page asked the model again; the pages before were cached
    with pytest.raises(ValueError):
        session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present", from_page="nope")


def test_series_state_is_separate(session):
    session.start_translate(TOJ, seq_of(session)[0])
    session.wait()
    session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present")
    session.wait()
    assert session.translated("tencho_isoro") == [] and session.locks("tencho_isoro") == {}


def test_retranslate_page_drops_later_pages(make_session, stub, tmp_path):
    session = make_session(stub, cache=True)
    seq = seq_of(session)
    session.start_translate(TOJ, seq[3])
    session.wait()
    session.start_translate(TOJ, seq[1], refresh="page")
    assert session.wait().state == "done"
    assert session.translated(TOJ) == seq[:2]
    assert list((tmp_path / "backup").rglob(f"{_safe(seq[1])}__*.json"))


def test_retranslate_all_runs_every_page(session):
    session.start_translate(TOJ, None, refresh="all")
    assert session.wait().state == "done"
    assert session.translated(TOJ) == seq_of(session)


def test_detection_only_series_never_builds_the_model(registry, tmp_path):
    def never(mode):
        raise AssertionError("model built")
    # every bundled series has speakers now, so fake one without
    registry = {**registry, "balloon_dream": replace(registry["balloon_dream"], translatable=False)}
    session = Session(registry, build_translator=never, cache_dir=tmp_path / "c", backup_dir=tmp_path / "b")
    seq = seq_of(session, "balloon_dream")
    session.start_translate("balloon_dream", seq[1])
    assert session.wait().state == "done"
    assert session.translated("balloon_dream") == seq[:2]


def test_changes_are_refused_while_a_job_runs(make_session):
    session, seq, release = blocked_job(make_session)
    try:
        for call in (lambda: session.start_translate(TOJ, seq[3]),
                     lambda: session.set_settings(replace(session.settings, k=8), TOJ),
                     lambda: session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present"),
                     lambda: session.remove_lock(TOJ, "Lene", "Siora", "present"),
                     lambda: session.reset(TOJ)):
            with pytest.raises(JobBusy):
                call()
    finally:
        release.set()
        session.wait()


def test_reset_drops_translations_and_locks(session):
    session.start_translate(TOJ, seq_of(session)[0])
    session.wait()
    session.add_lock(TOJ, "Lene", "Siora", "tao", "mày", "present")
    session.wait()
    session.reset(TOJ)
    assert session.runners(TOJ) is None and session.translated(TOJ) == [] and session.locks(TOJ) == {}


def test_published_pages_never_change_after_publishing(make_session):
    """Snapshots share finished pages: later pages, and a later job, must leave them as they were."""
    session, seq, release = blocked_job(make_session, compare=True)  # pages 0 and 1 published, job waits on page 2
    old = session.runners(TOJ)
    kept = [copy.deepcopy(r.results) for r in old]
    release.set()
    assert session.wait().state == "done"
    session.start_translate(TOJ, seq[5])
    assert session.wait().state == "done"
    assert session.translated(TOJ) == seq[:6]
    for runner, before in zip(old, kept):
        assert list(runner.results) == seq[:2]
        assert runner.results == before


def test_a_confirmed_speaker_beats_the_label_and_earlier_pages_cost_nothing(make_session, stub):
    session = make_session(stub, cache=True)
    ids = [p.page_id for p in session.pages(TOJ)]
    session.start_translate(TOJ, ids[3])
    session.wait()
    page = next(p for p in session.pages(TOJ) if p.page_id == ids[3])
    bid = next(b.bubble_id for b in page.bubbles if b.speaker not in (None, "narrator"))
    calls = stub.calls
    assert session.confirm_speaker(TOJ, ids[3], bid, "Lene", "Siora").kind == "replay"
    assert session.wait().state == "done"
    [a] = [a for a in session.runners(TOJ)[0].results[ids[3]].speakers if a.bubble_id == bid]
    assert (a.speaker, a.addressee, a.source, a.confidence) == ("Lene", "Siora", "reader", 1.0)
    assert stub.calls - calls == 1  # only the confirmed page asked again
    assert session.speakers(TOJ) == {(ids[3], bid): ("Lene", "Siora")}
    session.remove_speaker(TOJ, ids[3], bid)
    session.wait()
    [a] = [a for a in session.runners(TOJ)[0].results[ids[3]].speakers if a.bubble_id == bid]
    assert a.source != "reader"
    with pytest.raises(ValueError):
        session.confirm_speaker(TOJ, ids[3], "nope", "Lene", None)
