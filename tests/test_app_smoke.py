"""Smoke tests for the Streamlit app. A stub translator stands in for the model, so no network is used."""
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
    at = make_app(monkeypatch, lambda mode: Boom()).run()
    assert not at.exception
    assert any("API down" in e.value for e in at.error)
    assert at.session_state.runner is None and at.session_state.base_runner is None
