"""Smoke test cho Streamlit App (Task 7)."""
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP_PATH = str(REPO_ROOT / "src" / "app.py")


def test_app_smoke_navigation_and_chapter_switch():
    at = AppTest.from_file(APP_PATH, default_timeout=120)
    # (1) Initial run has no exception
    at.run()
    assert not at.exception
    assert at.session_state.page_idx == "MN109-01"

    # (2) Click "Trang sau ⏭" once (page 2 processed)
    btn_next = next(b for b in at.button if "Trang sau" in b.label)
    btn_next.click().run()
    assert not at.exception
    assert at.session_state.page_idx == "MN109-02"

    # Switch chapter selectbox to Demo chapter
    ch_sel = next(s for s in at.sidebar.selectbox if any("Demo" in opt for opt in s.options))
    demo_opt = next(opt for opt in ch_sel.options if "Demo" in opt)
    ch_sel.select(demo_opt).run()
    assert not at.exception
    assert at.session_state.page_idx == "D-01"

    # (3) Switch back to Manga109
    ch_sel = next(s for s in at.sidebar.selectbox if any("Manga109" in opt for opt in s.options))
    nyan_opt = next(opt for opt in ch_sel.options if "Manga109" in opt)
    ch_sel.select(nyan_opt).run()
    assert not at.exception
    assert at.session_state.page_idx == "MN109-01"


def test_lock_form_lists_entities_on_first_load():
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    assert not at.exception
    node_ids = list(at.session_state.runner.drpg.nodes)
    assert node_ids
    assert at.selectbox(key="lock_spk").options == node_ids
    assert at.selectbox(key="lock_adr").options == node_ids


def test_reader_lock_rebuilds_history_and_clears_on_chapter_switch():
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    chapters = at.selectbox(key="chapter_select").options
    demo = next(option for option in chapters if "Demo" in option)
    manga109 = next(option for option in chapters if "Manga109" in option)
    at.selectbox(key="chapter_select").select(demo).run()
    assert not at.exception
    assert "kenta" in at.selectbox(key="lock_spk").options
    assert "haru" in at.selectbox(key="lock_adr").options
    for _ in range(3):
        at.button(key="btn_next").click().run()
    assert not at.exception
    assert at.session_state.page_idx == "D-04"
    previous_runner = at.session_state.runner

    at.selectbox(key="lock_spk").select("kenta")
    at.selectbox(key="lock_adr").select("haru")
    at.text_input(key="lock_self").set_value("thầy")
    at.text_input(key="lock_target").set_value("Haru")
    at.button(key="btn_apply_lock").click().run()
    assert not at.exception
    bubbles_seen = sum(len(r.order) for r in at.session_state.runner.results.values())
    assert at.session_state.runner is not previous_runner
    assert at.session_state.runner.results["D-01"].scene_label == "present"
    assert at.session_state.locks == {("kenta", "haru", "present"): ("thầy", "Haru")}
    locked = next(d for d in at.session_state.runner.results["D-01"].decisions
                  if d.speaker == "kenta" and d.addressee == "haru")
    assert locked.source == "locked"
    assert locked.pair == ("thầy", "Haru")

    at.selectbox(key="chapter_select").select(manga109).run()
    assert not at.exception
    assert at.session_state.page_idx == "MN109-01"
    assert at.session_state.locks == {}
    assert bubbles_seen == 10



def test_ledger_switch_shows_simulated_baseline_lines():
    at = AppTest.from_file(APP_PATH, default_timeout=120).run()
    demo = next(o for o in at.selectbox(key="chapter_select").options if "Demo" in o)
    at.selectbox(key="chapter_select").select(demo).run()
    for _ in range(5):
        at.button(key="btn_next").click().run()
    assert not at.exception
    assert at.checkbox(key="cb_ledger").value is True

    runner = at.session_state.runner
    page_id = at.session_state.page_idx
    differing = [t for t in runner.results[page_id].translations if t.vi_c0 != t.vi_c1]
    assert differing, "trang demo phải có ít nhất một câu C0 khác C1"
    shown_on = " ".join(m.value for m in at.markdown)
    assert differing[0].vi_c1 in shown_on

    at.checkbox(key="cb_ledger").uncheck().run()
    assert not at.exception
    assert at.session_state.runner is runner  # bật/tắt không dựng lại runner
    shown_off = " ".join(m.value for m in at.markdown)
    assert differing[0].vi_c0 in shown_off
    assert differing[0].vi_c1 not in shown_off
    assert "[Needs Review]" not in shown_off
