# Minimal UI Restyle Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Streamlit demo look calm and minimal without hiding any tier internals.

**Architecture:** One new theme file (`.streamlit/config.toml`) plus content-level edits in the single
UI file `src/app.py`: alert boxes that are only commentary become captions, raw JSON goes into a
collapsed expander, emojis are removed, and the bubble-number font stops depending on a macOS path.
No injected CSS.

**Tech Stack:** Streamlit 1.67 (`streamlit.testing.v1.AppTest` for tests), Pillow 12.3, pytest.

**Spec:** `docs/superpowers/specs/2026-11-15-minimal-ui-design.md`

## Global Constraints

- Python with Streamlit: `C:/Users/segou/AppData/Local/Programs/Python/Python314/python.exe` (the default `python` on PATH has no Streamlit). Below, `$PY` means this path.
- Baseline: `$PY -m pytest tests/test_app_smoke.py -q` -> `8 passed`. It must stay green after every task.
- Do not commit. `src/app.py` and `tests/test_app_smoke.py` already hold the user's uncommitted work; a commit would mix it with this change. Leave everything in the working tree.
- No injected CSS, no `unsafe_allow_html` styling.
- No emojis anywhere in `src/app.py` (strings, `page_icon`, comments).
- Keep these labels verbatim (tests match them): radio "Mô hình dịch", button text containing "Trang sau". Keep every widget `key=`.
- Translated Vietnamese lines must still be rendered with `st.markdown` (tests read `at.markdown`).
- Keep as real alerts: the no-ledger `st.warning`, both missing-image `st.warning`s, both `st.error`s.
- Keep the speaker colour palette and outline width on the page image.
- Spec says `font = "sans serif"`; Streamlit 1.67 accepts `"sans-serif"`. Use `"sans-serif"`.

## Review Focus

1. A Manga109 flashback or return page: the scene state must still be readable on the reading tab now that the coloured box is a caption. Manual check in Task 3.
2. A bubble whose guardrail fails with no warning text: the reader must still see that it failed (the ok/warn icon is gone). Manual check in Task 3; the stub translator never fails a guardrail.
3. The Manga109 branch of the metrics tab (`st.json(summary)`) must also be collapsed. Covered by a test in Task 1.
4. Reading-order numbers on the page image must be legible on Windows (font fix). Manual check in Task 3.
5. Vietnamese diacritics must render cleanly in the themed font. Manual check in Task 3.

---

### Task 1: Commentary boxes become captions; raw JSON is collapsed

**Files:**
- Modify: `src/app.py` (lines ~247, 289-294, 370, 432, 438, 491, 506)
- Test: `tests/test_app_smoke.py`

**Interfaces:**
- Consumes: existing helpers `make_app(monkeypatch)` and `translate(at)` in `tests/test_app_smoke.py`.
- Produces: an expander labelled exactly `"Dữ liệu thô"` in the metrics tab, holding that tab's only `st.json`.

- [ ] **Step 1: Write the failing tests** (append to `tests/test_app_smoke.py`)

```python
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
```

- [ ] **Step 2: Run to verify they fail**

Run: `$PY -m pytest tests/test_app_smoke.py -q -k "commentary or raw_json"`
Expected: 3 FAILED (`at.info` non-empty; no "Dữ liệu thô" expander).

- [ ] **Step 3: Edit `src/app.py`**
- Preview hint (`st.info("Bấm **Dịch trang này**...")`) -> `st.caption(...)`, same text.
- Scene block (lines ~289-294): flashback and return branches become `st.caption` with the same text; the no-ledger `st.warning` branch is unchanged.
- Prefetch `st.success(...)` -> `st.caption(...)`.
- Tier 4 `st.info(runner.tier4.summary or ...)` -> `st.caption(...)`.
- C0/C1 explanation `st.info(...)` -> `st.caption(...)`.
- Both `st.json(scores)` and `st.json(summary)` -> wrapped in `with st.expander("Dữ liệu thô", expanded=False):`.

- [ ] **Step 4: Run the whole smoke suite**

Run: `$PY -m pytest tests/test_app_smoke.py -q`
Expected: `11 passed`.

### Task 2: Remove emojis; guardrail text; cross-platform bubble-number font

**Files:**
- Modify: `src/app.py` (lines ~39, 98, 122-149, 175, 213, 217, 229, 246, 276, 280-284, 304-329, 353-368, 370, 450)
- Test: `tests/test_app_smoke.py`

**Interfaces:**
- Consumes: nothing from Task 1 beyond its edited lines (drop the "⚡" from the prefetch caption here if Task 1 kept it).
- Produces: nothing new.

- [ ] **Step 1: Write the failing test** (add `import re` at the top of the test file)

```python
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\u25B6\u21A9\u21BA\uFE0F]")


def test_app_source_has_no_emoji():
    assert not EMOJI.findall(Path(APP_PATH).read_text(encoding="utf-8"))
```
(`→`, `τ`, `θ`, `≈`, `—`, `·`, `…` are outside these ranges and stay.)

- [ ] **Step 2: Run to verify it fails**

Run: `$PY -m pytest tests/test_app_smoke.py -q -k no_emoji`
Expected: FAILED, listing the emojis found.

- [ ] **Step 3: Edit `src/app.py`**
- `st.set_page_config`: drop the `page_icon` argument.
- Strip the emoji (and the space next to it) from: sidebar title, "Chạy cả bộ (điền cache)", "Reset phiên đọc", lock expander label, "Trang trước", "Trang sau", "Dịch trang này", the four tab labels, `badge_map` values (`"flashback"`, `"return to present"`), the prefetch caption, and the C0/C1 diff marker (`"lệch"`).
- Preview and reading tab: the Japanese line is `st.caption(b.text_ja)` (muted); the Vietnamese line is `st.markdown(display_line)` with no prefix. In the preview (untranslated) the Japanese lines stay `st.markdown(b.text_ja)`, since they are the only text there.
- Bubble header line (ledger on): drop `{icon}`; delete the `icon` variable. Replace the warnings caption with: when `ledger_on and g and (g.warnings or not g.ok)`, `st.caption("Guardrail: " + (" · ".join(g.warnings) or "không đạt"))`.
- Font: delete the `truetype("/System/Library/...")` try/except inside the loop; set `font = ImageFont.load_default(size=22)` once before `for b in page.bubbles:`.

- [ ] **Step 4: Run the whole smoke suite**

Run: `$PY -m pytest tests/test_app_smoke.py -q`
Expected: `12 passed`.

### Task 3: Theme file and visual verification

**Files:**
- Create: `.streamlit/config.toml`

**Interfaces:**
- Consumes: Tasks 1-2 complete.
- Produces: nothing.

- [ ] **Step 1: Create `.streamlit/config.toml`**

```toml
[theme]
base = "light"
primaryColor = "#2F5D8A"
backgroundColor = "#FCFCFB"
secondaryBackgroundColor = "#F4F4F2"
textColor = "#1F2328"
borderColor = "#E3E3DF"
font = "sans-serif"
baseRadius = "small"
```

- [ ] **Step 2: Check Streamlit accepts the config**

Run: `$PY -m streamlit config show | grep -A0 -E '^(primaryColor|font|baseRadius) ='` from the repo root.
Expected: the three values above are shown (not commented out), with no config warning on stderr.

- [ ] **Step 3: Run the app and look at it**

Run: `$PY -m streamlit run src/app.py --server.headless true` (background), open http://localhost:8501.
Check, on "OpenMantra — tojime_no_siora" and on a "Benchmark — " chapter:
- sidebar, page selector, untranslated preview, all four tabs render with no emojis;
- Review Focus 1: navigate to a flashback page in a Benchmark chapter; the scene caption says flashback;
- Review Focus 2: guardrail captions read "Guardrail: ..." where present;
- Review Focus 4: the reading-order numbers on the page image are legible;
- Review Focus 5: Vietnamese diacritics render cleanly.

- [ ] **Step 4: Design critique**

Invoke the `impeccable` skill in critique mode on the running page; fix only findings that fit the spec's goals and anti-goals (no CSS, no hidden internals). Re-run `$PY -m pytest tests/test_app_smoke.py -q` -> `12 passed`.

- [ ] **Step 5: Hand back without committing**

Report the changed files (`.streamlit/config.toml`, `src/app.py`, `tests/test_app_smoke.py`) and let the user decide how to commit them alongside their existing uncommitted work.
