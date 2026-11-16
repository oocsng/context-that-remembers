# Re-translate page / series and unlock reader lock Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let the reader re-translate the current page or the whole selected chapter from scratch, and remove a single reader lock so that pair returns to its inferred pronouns.

**Architecture:** `CachingTranslator` gains a `refresh` set of page ids that skip the cache read and overwrite their files. The app sets that set from `st.session_state.refresh_pages`, resets the runners and replays history (pages before the refreshed one hit the cache). A per-lock button reuses the existing "rebuild runner" path.

**Tech Stack:** Python, Streamlit (>=1.40, `AppTest` for UI tests), pytest.

**Spec:** `docs/superpowers/specs/2026-11-16-retranslate-and-unlock-design.md`

## Global Constraints

- No emojis anywhere in `src/app.py` (`test_app_source_has_no_emoji` enforces it).
- UI labels are Vietnamese with diacritics, matching the existing sidebar. Page button: "Dịch lại trang này". Series button: "Dịch lại cả bộ". Lock remove button: "Bỏ khóa".
- Benchmark chapters (`detect_only`, `MockTranslator`) get neither re-translate button.
- When the cache checkbox is off the translator is not a `CachingTranslator`; the new code must not assume it is.
- `src/app.py` already has uncommitted edits from the user. Do not commit it; commit steps below stage only the files named. Tell the user at the end that `src/app.py` is left uncommitted.
- Run tests with `python -m pytest <path> -q`.

## Review Focus

1. Re-translate with the cache checkbox off: must still rebuild and re-call the model, no `AttributeError` on a plain translator (Task 3 test).
2. Model error during a re-translate: the half-built runners are discarded and `refresh_pages` does not linger (Task 3 test).
3. Re-translate on the first page of a chapter (nothing before it) works (Task 3 test).
4. Benchmark chapter: neither re-translate button is rendered (Task 3 test).
5. Removing one lock while another is active keeps the other lock applied (Task 2 test).

---

### Task 1: Force-refresh set in CachingTranslator

**Files:**
- Modify: `src/mt/cache.py` (`CachingTranslator.__init__`, `CachingTranslator.translate_page`)
- Test: `tests/test_mt_cache.py`

**Interfaces:**
- Produces: `CachingTranslator.refresh: set[str]` (default empty). A page whose `page.page_id` is in it never reads the cache and always writes its fresh answer.

- [ ] **Step 1: Write the failing test** in `tests/test_mt_cache.py`, using a `NumberedStub(CountingStub)` whose `translate_page` returns the parent's results with `vi_c1 = f"call {self.calls}"` for every bubble:

```python
def test_refreshed_page_misses_and_overwrites(chapter, tmp_path):
    inner = NumberedStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)                                   # call 1, stored
    cached.refresh = {"OM-tojime_no_siora-002"}
    run_page(chapter, cached)                                   # call 2, overwrites
    assert inner.calls == 2 and cached.hits == 0
    cached.refresh = set()
    again = run_page(chapter, cached)                           # hit on the NEW answer
    assert inner.calls == 2 and cached.hits == 1
    assert all(t.vi_c1 == "call 2" for t in again)
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1  # overwritten, not duplicated


def test_refresh_of_another_page_does_not_bypass_the_cache(chapter, tmp_path):
    inner = CountingStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)
    cached.refresh = {"OM-tojime_no_siora-003"}
    run_page(chapter, cached)
    assert inner.calls == 1 and cached.hits == 1
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_mt_cache.py -q`
Expected: the first new test FAILS (`inner.calls == 1`); the second may pass for the wrong reason, which is fine.

- [ ] **Step 3: Implement.** In `CachingTranslator.__init__` add `self.refresh: set[str] = set()`. In `translate_page` change the hit condition to `if path.exists() and page.page_id not in self.refresh:`. Nothing else changes: the existing write path (including the cancel-token path) already overwrites.

- [ ] **Step 4: Run to verify they pass**

Run: `python -m pytest tests/test_mt_cache.py -q`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add src/mt/cache.py tests/test_mt_cache.py
git commit -m "feat(cache): refresh set forces a fresh answer for chosen pages"
```

---

### Task 2: Remove a single reader lock

**Files:**
- Modify: `src/app.py` (the "Các khóa đang áp dụng" loop, currently around lines 314-317)
- Test: `tests/test_app_smoke.py`

**Interfaces:**
- Produces: sidebar button with key `f"btn_unlock_{spk}_{adr}_{scope}"` (for example `btn_unlock_Lene_Siora_present`), label "Bỏ khóa".

- [ ] **Step 1: Write the failing test** `test_unlock_removes_one_lock_and_restores_inferred_pronouns` in `tests/test_app_smoke.py`, following `test_reader_lock_rebuilds_history_and_clears_on_chapter_switch`: go to `PAGE9`, translate, apply lock Lene→Siora ("chị", "em ơi") and then lock Siora→Lene ("em", "chị ơi"). Then:

```python
at.button(key="btn_unlock_Lene_Siora_present").click().run()
assert not at.exception
assert at.session_state.locks == {("Siora", "Lene", "present"): ("em", "chị ơi")}
restored = next(d for d in at.session_state.runner.results[PAGE9].decisions
                if d.speaker == "Lene" and d.addressee == "Siora")
assert restored.source != "locked"
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_app_smoke.py::test_unlock_removes_one_lock_and_restores_inferred_pronouns -q`
Expected: FAIL (no such button key).

- [ ] **Step 3: Implement** in the locks loop: iterate over `list(st.session_state.locks.items())`, render each lock's existing caption beside a "Bỏ khóa" button in `st.columns([4, 1])`. On click: `st.session_state.locks.pop((s, a, sc), None)`, `st.session_state.runner = None`, `st.rerun()` (same path as "Áp dụng khóa").

- [ ] **Step 4: Run to verify it passes**

Run: `python -m pytest tests/test_app_smoke.py -q`
Expected: all pass, including `test_app_source_has_no_emoji`.

- [ ] **Step 5:** No commit (see Global Constraints).

---

### Task 3: Re-translate page and series

**Files:**
- Modify: `src/app.py` (page button beside "Dịch trang này" near line 357; series button in the second `with st.sidebar:` block, in the non-detect-only branch next to the "Chạy cả bộ ≈ …" caption; refresh handling just before the `try:` processing loop near line 386)
- Test: `tests/test_app_smoke.py`

**Interfaces:**
- Consumes: `CachingTranslator.refresh: set[str]` from Task 1.
- Produces: `st.session_state.refresh_pages: set[str]` (set by the buttons, popped by the processing step); button keys `btn_retranslate` (page) and `btn_retranslate_all` (series confirm button inside a `st.popover("Dịch lại cả bộ")` with a caption warning about about 2 calls per page).

- [ ] **Step 1: Write the failing tests** in `tests/test_app_smoke.py` (cache stays off, via `make_app`):

```python
def test_retranslate_page_drops_later_pages_and_replays(monkeypatch):
    at = make_app(monkeypatch).run()
    for _ in range(8):
        at.button(key="btn_next").click().run()
    translate(at)                                   # pages 1..9 translated
    for _ in range(4):
        at.button(key="btn_prev").click().run()     # now on page 5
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
    seq = at.session_state.runner.sequence
    assert set(at.session_state.runner.results) == set(seq)
    assert "refresh_pages" not in at.session_state


def test_retranslate_model_error_discards_runners_and_flag(monkeypatch):
    stub = FlakyStub()                              # StubTranslator subclass with `fail = False`;
    at = translate(make_app(monkeypatch, build=lambda mode: stub).run())  # translate_page raises RuntimeError("API down") when fail
    stub.fail = True
    at.button(key="btn_retranslate").click().run()
    assert at.session_state.runner is None and "refresh_pages" not in at.session_state


def test_benchmark_chapter_has_no_retranslate_buttons(monkeypatch):
    at = make_app(monkeypatch).run()
    at.selectbox(key="chapter_select").select(next(c for c in at.selectbox(key="chapter_select").options
                                                   if c.startswith("Benchmark"))).run()
    keys = {b.key for b in at.button}
    assert "btn_retranslate" not in keys and "btn_retranslate_all" not in keys
```

For the model-error test, copy the setup of the existing `test_model_error_discards_the_half_built_runners` (line 150) and trigger the error after the first successful translate by flipping a flag on the stub before clicking `btn_retranslate`.

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_app_smoke.py -k "retranslate or benchmark_chapter_has_no" -q`
Expected: the retranslate tests FAIL (no such buttons); the benchmark test may pass already.

- [ ] **Step 3: Implement** in `src/app.py`:
  - Page button (only when not `detect_only`, `disabled=page_id not in runner.results`): sets `st.session_state.refresh_pages = {page_id}`, truncates `st.session_state.history` to entries whose `seq.index(p) <= seq.index(page_id)`, sets `runner`/`base_runner` to `None`, `st.rerun()`. No translate flag is needed: the page stays in history, so the existing replay logic translates it on the next run.
  - Series confirm button (non-detect-only sidebar branch): sets `refresh_pages = set(runner.sequence)`, `history = []`, `run_all = True`, runners `None`, `st.rerun()`.
  - Before the `try:` loop: `refresh = st.session_state.pop("refresh_pages", set())`, then `if isinstance(translator, CachingTranslator): translator.refresh = refresh`. Add a `finally:` to that `try/except` that sets `translator.refresh = set()` when it is a `CachingTranslator`. The pop must run even when the translator is not caching.

- [ ] **Step 4: Run to verify they pass**

Run: `python -m pytest tests/test_app_smoke.py tests/test_mt_cache.py -q`
Expected: all pass. If `AppTest` cannot see the button inside the popover, replace the popover with a `st.checkbox("Xác nhận dịch lại cả bộ")` that enables the button, and set that checkbox in the series test.

- [ ] **Step 5: Run the whole suite**

Run: `python -m pytest -q`
Expected: no new failures (compare against failures on a clean `git stash` run if any appear).

---

## Self-review

- Spec coverage: goals 1 and 2 are Task 3 with Task 1; goal 3 is Task 2; the confirmation, detect-only exclusion and cache-off constraint are in Task 3; the stop/cancel path is untouched (the one known trade-off is a stop during refresh also deletes the old answer).
- Type consistency: `refresh` is a `set[str]` in Task 1 and in `refresh_pages` of Task 3; button keys are the same in the tests and in the interfaces.
- Not covered by a test: the `finally` reset of `CachingTranslator.refresh` in the app (the app tests run with the cache off), and cache-on behavior end to end. Both rely on Task 1's unit test plus a manual check.
