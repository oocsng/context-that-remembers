"""Smoke tests for the Streamlit app. A stub translator stands in for the model, so no network is used."""
import re
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

from src.data_model import TranslationResult

APP_PATH = str(REPO_ROOT / "src" / "app.py")
TOJIME = "OpenMantra — tojime_no_siora"
TENCHO = "OpenMantra — tencho_isoro"
PAGE9 = "OM-tojime_no_siora-009"


class StubTranslator:
    """Writes the chosen address pair into the line, so the test sees what each run decided."""
    name = "stub"

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        return [TranslationResult(bubble_id=bid, vi_c1=f"[{' - '.join(decisions[bid].pair or ('-',))}] {bid}",
                                  vi_c0="", chosen_pronouns=None, source="stub") for bid in order]


def make_app(monkeypatch, build=lambda mode: StubTranslator()):
    monkeypatch.setattr("src.cli.build_translator", build)
    at = AppTest.from_file(APP_PATH, default_timeout=120)
    at.session_state["cb_cache"] = False  # keep test answers out of results/cache
    return at


def translate(at):
    at.button(key="btn_translate").click().run()
    return at


def test_nothing_is_translated_until_the_translate_button_is_clicked(monkeypatch):
    at = make_app(monkeypatch).run()
    assert not at.exception
    assert at.session_state.runner.results == {}  # first page only previewed
    assert not at.button(key="btn_translate").disabled
    at.button(key="btn_next").click().run()
    assert at.session_state.runner.results == {}  # navigating does not translate
    translate(at)
    assert not at.exception
    assert at.session_state.page_idx in at.session_state.runner.results
    assert at.run().button(key="btn_translate").disabled  # already translated: nothing left to click


def test_chapters_are_the_openmantra_and_benchmark_series_only(monkeypatch):
    at = make_app(monkeypatch).run()
    assert not at.exception
    chapters = at.selectbox(key="chapter_select").options
    assert chapters[:2] == [TOJIME, TENCHO]
    assert sum(c.startswith("Benchmark — ") for c in chapters) == 5
    assert len(chapters) == 7  # no hand-made demo, no gold-translation demo
    model = next(r for r in at.sidebar.radio if r.label == "Mô hình dịch")
    assert len(model.options) == 2 and "Offline" not in " ".join(model.options)


def test_navigation_and_chapter_switch(monkeypatch):
    at = make_app(monkeypatch).run()
    first = at.session_state.page_idx
    next(b for b in at.button if "Trang sau" in b.label).click().run()
    assert not at.exception
    assert at.session_state.page_idx != first
    assert at.selectbox(key="sel_page").value == at.session_state.page_idx  # the counter follows the button
    at.button(key="btn_prev").click().run()
    assert at.selectbox(key="sel_page").value == first
    at.selectbox(key="chapter_select").select(TENCHO).run()
    assert not at.exception
    assert at.session_state.page_idx.startswith("OM-tencho_isoro")


def test_lock_form_lists_entities_on_first_load(monkeypatch):
    at = make_app(monkeypatch).run()
    assert not at.exception
    # the form is drawn before the first page is read, so it lists the characters from the table
    for key in ("lock_spk", "lock_adr"):
        assert {"Lene", "Siora", "Bill", "Don"} <= set(at.selectbox(key=key).options)


def test_reader_lock_rebuilds_history_and_clears_on_chapter_switch(monkeypatch):
    at = make_app(monkeypatch).run()
    for _ in range(8):
        at.button(key="btn_next").click().run()
    translate(at)
    assert not at.exception
    assert at.session_state.page_idx == PAGE9
    previous_runner = at.session_state.runner

    at.selectbox(key="lock_spk").select("Lene")
    at.selectbox(key="lock_adr").select("Siora")
    at.text_input(key="lock_self").set_value("chị")
    at.text_input(key="lock_target").set_value("em ơi")
    at.button(key="btn_apply_lock").click().run()
    assert not at.exception
    assert at.session_state.runner is not previous_runner
    assert at.session_state.locks == {("Lene", "Siora", "present"): ("chị", "em ơi")}
    locked = next(d for d in at.session_state.runner.results[PAGE9].decisions
                  if d.speaker == "Lene" and d.addressee == "Siora")
    assert locked.source == "locked"
    assert locked.pair == ("chị", "em ơi")

    at.selectbox(key="chapter_select").select(TENCHO).run()
    assert not at.exception
    assert at.session_state.locks == {}


def test_ledger_switch_shows_the_real_baseline_run(monkeypatch):
    at = make_app(monkeypatch).run()
    for _ in range(8):
        at.button(key="btn_next").click().run()
    translate(at)
    assert not at.exception
    runner, base = at.session_state.runner, at.session_state.base_runner
    assert base.address_mode == "none" and runner.address_mode == "ledger"
    ledger_lines = {t.bubble_id: t.vi_c1 for t in runner.results[PAGE9].translations}
    base_lines = {t.bubble_id: t.vi_c1 for t in base.results[PAGE9].translations}
    differing = [b for b in ledger_lines if ledger_lines[b] != base_lines[b]]
    assert differing, "with the character table, some lines must get a different pair than the baseline"
    bid = differing[0]
    shown_on = " ".join(m.value for m in at.markdown)
    assert ledger_lines[bid] in shown_on and base_lines[bid] not in shown_on

    at.checkbox(key="cb_ledger").uncheck().run()
    assert not at.exception
    assert at.session_state.runner is runner  # toggling the view does not rebuild anything
    shown_off = " ".join(m.value for m in at.markdown)
    assert base_lines[bid] in shown_off and ledger_lines[bid] not in shown_off
    everything = [e.value for els in (at.markdown, at.warning, at.info, at.caption) for e in els]
    assert "giả lập" not in " ".join(everything)


def test_missing_model_config_shows_an_error_and_does_not_fall_back(monkeypatch):
    def no_config(mode):
        raise RuntimeError("Chưa cấu hình MVP_API_BASE / MVP_API_KEY")
    at = make_app(monkeypatch, no_config).run()
    assert not at.exception
    assert any("Chưa cấu hình" in e.value for e in at.error)
    assert at.session_state.runner is None  # nothing was translated


def test_model_error_discards_the_half_built_runners(monkeypatch):
    class Boom(StubTranslator):
        def translate_page(self, *args, **kwargs):
            raise RuntimeError("API down")
    at = translate(make_app(monkeypatch, lambda mode: Boom()).run())
    assert not at.exception
    assert any("API down" in e.value for e in at.error)
    assert at.session_state.runner is None and at.session_state.base_runner is None


def test_commentary_is_captions_not_alert_boxes(monkeypatch):
    at = make_app(monkeypatch).run()
    assert not at.info  # untranslated preview hint is a caption
    translate(at)
    assert not at.exception
    assert not at.info and not at.success  # scene/prefetch/C0-C1/Tier 4 notes are captions
    at.checkbox(key="cb_ledger").uncheck().run()
    assert at.warning  # the no-ledger warning stays a real alert


@pytest.mark.parametrize("chapter", [TOJIME, "benchmark"])
def test_raw_json_is_collapsed(monkeypatch, chapter):
    at = make_app(monkeypatch).run()
    if chapter == "benchmark":
        box = at.sidebar.selectbox(key="chapter_select")
        box.select(next(o for o in box.options if o.startswith("Benchmark — "))).run()
    translate(at)
    assert not at.exception
    raw = [e for e in at.expander if e.label == "Dữ liệu thô"]
    assert len(raw) == 1 and len(raw[0].json) == len(at.json) == 1


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\u25B6\u21A9\u21BA\uFE0F]")


def test_app_source_has_no_emoji():
    assert not EMOJI.findall(Path(APP_PATH).read_text(encoding="utf-8"))

def test_new_session_recovers_when_results_folder_was_deleted(monkeypatch):
    at = make_app(monkeypatch).run()
    assert not at.exception
    for f in (REPO_ROOT / "results" / "openmantra_chapters").glob("*.json"):
        f.unlink()  # all_chapters() is cached, so it must notice the files are gone
    assert not make_app(monkeypatch).run().exception  # new session, same process-wide cache


def test_benchmark_chapter_detects_flashbacks_without_calling_the_model(monkeypatch):
    def no_model(mode):
        raise AssertionError("the model must not be built for a benchmark chapter")

    at = make_app(monkeypatch, no_model).run()
    box = at.sidebar.selectbox(key="chapter_select")
    box.select(next(o for o in box.options if o.startswith("Benchmark — "))).run()
    translate(at)
    assert not at.exception and not at.error
    assert at.session_state.runner.results  # Tier 1-3 ran and produced scene labels


def test_stop_button_cancels_a_run_all(monkeypatch):
    at = make_app(monkeypatch).run()
    at.session_state["run_all"] = True  # as left behind by an interrupted "Chạy cả bộ"
    at.sidebar.button(key="btn_stop").click().run()
    assert not at.exception
    assert at.session_state.run_all is False
    assert at.session_state.runner.results == {}  # nothing was translated


def test_unlock_removes_one_lock_and_restores_inferred_pronouns(monkeypatch):
    at = make_app(monkeypatch).run()
    for _ in range(8):
        at.button(key="btn_next").click().run()
    translate(at)
    for spk, adr, self_p, target_p in (("Lene", "Siora", "chị", "em ơi"), ("Siora", "Lene", "em", "chị ơi")):
        at.selectbox(key="lock_spk").select(spk)
        at.selectbox(key="lock_adr").select(adr)
        at.text_input(key="lock_self").set_value(self_p)
        at.text_input(key="lock_target").set_value(target_p)
        at.button(key="btn_apply_lock").click().run()
    assert len(at.session_state.locks) == 2

    at.button(key="btn_unlock_Lene_Siora_present").click().run()
    assert not at.exception
    assert at.session_state.locks == {("Siora", "Lene", "present"): ("em", "chị ơi")}
    restored = next(d for d in at.session_state.runner.results[PAGE9].decisions
                    if d.speaker == "Lene" and d.addressee == "Siora")
    assert restored.source != "locked"


class FlakyStub(StubTranslator):
    fail = False

    def translate_page(self, *args, **kwargs):
        if self.fail:
            raise RuntimeError("API down")
        return super().translate_page(*args, **kwargs)


def test_retranslate_page_drops_later_pages_and_replays(monkeypatch):
    at = make_app(monkeypatch).run()
    for _ in range(8):
        at.button(key="btn_next").click().run()
    translate(at)  # pages 1..9 translated
    for _ in range(4):
        at.button(key="btn_prev").click().run()  # now on page 5
    page5 = at.session_state.page_idx
    at.button(key="btn_retranslate").click().run()
    assert not at.exception
    assert page5 in at.session_state.runner.results
    assert PAGE9 not in at.session_state.runner.results
    assert at.session_state.history[-1] == page5
    assert "refresh_pages" not in at.session_state


def test_retranslate_first_page_works(monkeypatch):
    at = translate(make_app(monkeypatch).run())
    at.button(key="btn_retranslate").click().run()
    assert not at.exception
    assert at.session_state.page_idx in at.session_state.runner.results


def test_retranslate_all_runs_every_page(monkeypatch):
    at = translate(make_app(monkeypatch).run())
    at.button(key="btn_retranslate_all").click().run()
    assert not at.exception
    assert set(at.session_state.runner.results) == set(at.session_state.runner.sequence)
    assert "refresh_pages" not in at.session_state


def test_retranslate_model_error_discards_runners_and_flag(monkeypatch):
    stub = FlakyStub()
    at = translate(make_app(monkeypatch, build=lambda mode: stub).run())
    stub.fail = True
    at.button(key="btn_retranslate").click().run()
    assert at.session_state.runner is None and "refresh_pages" not in at.session_state
    assert at.error  # the failure is shown, not swallowed


def test_benchmark_chapter_has_no_retranslate_buttons(monkeypatch):
    at = make_app(monkeypatch).run()
    bench = next(c for c in at.selectbox(key="chapter_select").options if c.startswith("Benchmark"))
    at.selectbox(key="chapter_select").select(bench).run()
    assert not at.exception
    keys = {b.key for b in at.button}
    assert "btn_retranslate" not in keys and "btn_retranslate_all" not in keys


class LoggingStub(StubTranslator):
    def __init__(self):
        self.log = []

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        self.log.append(page.page_id)
        return super().translate_page(page, order, assignments, drpg, pack, decisions=decisions)


def make_cached_app(monkeypatch, tmp_path, stub):
    """The real cache and backup logic, pointed at a temp folder so test answers stay out of results/."""
    import src.mt.cache as cache_mod

    class TmpCache(cache_mod.CachingTranslator):
        def __init__(self, inner, cache_dir, backup_dir=None):
            super().__init__(inner, tmp_path / "cache", tmp_path / "backup")

    monkeypatch.setattr(cache_mod, "CachingTranslator", TmpCache)
    at = make_app(monkeypatch, build=lambda mode: stub)
    at.session_state["cb_cache"] = True
    return at.run()


def test_retranslate_page_with_cache_on_calls_the_model_only_for_that_page(monkeypatch, tmp_path):
    stub = LoggingStub()
    at = make_cached_app(monkeypatch, tmp_path, stub)
    for _ in range(2):
        at.button(key="btn_next").click().run()
    translate(at)  # pages 1..3, ledger + no-ledger run each
    page3, before = at.session_state.page_idx, len(stub.log)
    assert not at.button(key="btn_retranslate").disabled  # enabled right after the page was translated
    at.button(key="btn_retranslate").click().run()
    assert not at.exception
    assert stub.log[before:] == [page3, page3]  # pages 1-2 replay from cache; page 3 is called for both runs
    assert at.session_state.translator.refresh == set()
    assert not at.button(key="btn_retranslate").disabled  # and again right after the retranslate


def test_translate_button_is_disabled_right_after_the_page_is_translated(monkeypatch):
    at = translate(make_app(monkeypatch).run())
    assert at.button(key="btn_translate").disabled  # no extra interaction needed
    assert not at.button(key="btn_retranslate").disabled


def test_retranslate_all_backs_up_every_old_answer_in_one_folder(monkeypatch, tmp_path):
    stub = LoggingStub()
    at = make_cached_app(monkeypatch, tmp_path, stub)
    for _ in range(2):
        at.button(key="btn_next").click().run()
    translate(at)  # pages 1..3 -> 6 cache files (ledger + no-ledger each)
    old = sorted(p.name for p in (tmp_path / "cache").glob("*.json"))
    assert len(old) == 6
    at.button(key="btn_retranslate_all").click().run()
    assert not at.exception
    folders = list((tmp_path / "backup").iterdir())
    assert len(folders) == 1  # one folder for the whole action, however long it took
    assert sorted(p.name for p in folders[0].glob("*.json")) == old  # every old answer, ledger files of pages 2+ too


def go_to_page9(at):
    for _ in range(8):
        at.button(key="btn_next").click().run()
    return translate(at)


def pick_pair(at, prefix):
    box = at.selectbox(key="ov_pair")
    box.select_index(next(i for i, o in enumerate(box.options) if o.startswith(prefix))).run()


def page9_lines(at):
    res = at.session_state.runner.results[PAGE9]
    return {t.bubble_id: t.vi_c1 for t in res.translations}


def test_override_pair_calls_the_model_only_for_this_page_and_records_history(monkeypatch, tmp_path):
    hist = tmp_path / "history.json"
    monkeypatch.setenv("MVP_PAIR_HISTORY", str(hist))
    stub = LoggingStub()
    at = go_to_page9(make_cached_app(monkeypatch, tmp_path, stub))
    assert at.session_state.page_idx == PAGE9
    old = page9_lines(at)
    before_calls = len(stub.log)

    pick_pair(at, "Lene → Siora")
    assert at.button(key="btn_pair_override").disabled  # nothing chosen yet
    at.pills(key="ov_preset").set_value("tao – mày").run()
    at.button(key="btn_pair_override").click().run()
    assert not at.exception
    assert stub.log[before_calls:] == [PAGE9]  # pages 1-8 replay from cache; only page 9 (ledger run) calls the model
    assert at.session_state.locks_from[("Lene", "Siora", "present")] == PAGE9
    new = page9_lines(at)
    changed = [b for b in new if new[b] != old[b]]
    assert changed and all("tao - mày" in new[b] for b in changed)

    saved = [e for e in __import__("src.pair_history", fromlist=["x"]).load(hist)]
    assert len(saved) == 1 and saved[0]["page_id"] == PAGE9
    assert saved[0]["before"]["pair"] == "chị - em" and saved[0]["after"]["pair"] == "tao - mày"
    assert saved[0]["before"]["lines"] == old and saved[0]["after"]["lines"] == new
    assert at.session_state.override_view["after"]["pair"] == "tao - mày"


def test_override_history_reuse_and_revert_cost_no_model_calls(monkeypatch, tmp_path):
    monkeypatch.setenv("MVP_PAIR_HISTORY", str(tmp_path / "history.json"))
    stub = LoggingStub()
    at = go_to_page9(make_cached_app(monkeypatch, tmp_path, stub))
    original = page9_lines(at)
    pick_pair(at, "Lene → Siora")
    at.pills(key="ov_preset").set_value("tao – mày").run()
    at.button(key="btn_pair_override").click().run()
    changed = page9_lines(at)
    calls = len(stub.log)

    at.button(key="btn_pair_revert").click().run()  # back to what the system inferred: cached original answer
    assert not at.exception
    assert page9_lines(at) == original and len(stub.log) == calls
    assert ("Lene", "Siora", "present") not in at.session_state.locks

    at.button(key="btn_pair_reuse_0").click().run()  # use the history entry again: cached too
    assert not at.exception
    assert page9_lines(at) == changed and len(stub.log) == calls


def test_override_is_disabled_for_the_pair_already_in_use_and_hidden_without_ledger(monkeypatch, tmp_path):
    monkeypatch.setenv("MVP_PAIR_HISTORY", str(tmp_path / "history.json"))
    at = go_to_page9(make_cached_app(monkeypatch, tmp_path, LoggingStub()))
    pick_pair(at, "Lene → Siora")  # Lene -> Siora currently uses chị - em
    at.pills(key="ov_preset").set_value("chị – em").run()
    assert at.button(key="btn_pair_override").disabled
    at.checkbox(key="cb_ledger").uncheck().run()
    assert not any(b.key == "btn_pair_override" for b in at.button)  # the panel needs the ledger run
