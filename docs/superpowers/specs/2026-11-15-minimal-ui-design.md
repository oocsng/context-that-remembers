# Minimal restyle of the Streamlit demo (design)

Size: small change (one file restyled, one config file added). Short design, no builder check.

## Intent and why
`src/app.py` is the demo UI shown to the CSC10014 class and graders. It runs on Streamlit's
default theme and is visually noisy: emojis in the title, tabs, buttons and every bubble line,
stacked coloured info/success/warning boxes, raw `st.json` dumps, and a macOS-only font path
that makes the reading-order numbers on the page image tiny on Windows. The user wants the
front end polished to look minimalistic.

Audience (user's answer): class demo / graders. The tier internals are the point of the demo,
so they stay visible; they only get quieter.

## Goals
- Quieter visuals; same information on screen, same controls, same behaviour.
- Calm theme: near-white background, neutral greys, one muted accent.

## Non-goals
- No restructuring of tabs, no hiding of knobs or tables behind toggles, no new features.

## Anti-goals
- Nothing that silently breaks on a Streamlit upgrade (no injected CSS on internal class names).
- Nothing that breaks `tests/test_app_smoke.py`.

## Constraints
- `requirements.txt` pins `streamlit>=1.40`; the code already uses `width="stretch"`, which
  implies a newer version, so theme options such as `baseRadius` are available.
- Smoke test matches the labels "Mô hình dịch" and "Trang sau", button keys, and reads
  translated lines through `at.markdown`; those must keep working.
- Never use emojis in anything written for this user.

## Approaches
- **A. Theme file + content cleanup (picked by user).** Built-in Streamlit features only;
  durable across upgrades. Streamlit's toolbar and default spacing remain.
- B. A plus a small injected CSS block (hide toolbar/Deploy, tighter spacing). Cleaner on a
  projector, but depends on Streamlit internal class names that can break on upgrade. Rejected.
- Also considered and dropped: a custom HTML component (breaks tests, far beyond "polish");
  hiding internals behind toggles (contradicts the grader audience).

## Design (approach A)
1. **New `.streamlit/config.toml`** with a `[theme]` section: light base, near-white
   `backgroundColor`, light-grey `secondaryBackgroundColor`, dark-grey `textColor`, one muted
   `primaryColor` (Translate button, sliders), `font = "sans serif"`, small `baseRadius`.
2. **Strip emojis in `src/app.py`**: `page_icon`, sidebar title, all buttons, the lock
   expander, tab labels, scene badges, the prefetch note, and per-bubble lines (drop the flag
   prefixes; JA line muted, VI line normal). Guardrail tick/warn icon becomes plain text shown
   only on failure. The C0/C1 diff marker becomes plain text.
3. **Demote commentary to captions**: flashback/return scene notes, the "press Translate"
   hint, the prefetch box, the C0/C1 explanation, the Tier 4 summary box. Keep real alerts
   (no-ledger warning, missing image warning, model/config errors) as alerts.
4. **Collapse raw JSON**: both `st.json(...)` calls in the metrics tab go inside a collapsed
   expander ("Dữ liệu thô"). Tables and metrics stay visible.
5. **Fix bubble-number font** (`app.py` around lines 324-328): replace the macOS `truetype`
   path with `ImageFont.load_default(size=22)`, loaded once before the loop. Keep the speaker
   colour palette (it encodes speaker identity) and outline width.

## Left to the builder
Exact hex values (neutral greys plus one muted accent) and exact caption wording.

## Verification
- `python -m pytest tests/test_app_smoke.py -q` passes in an env with streamlit installed.
- Run `streamlit run src/app.py` and check the sidebar, page selector, untranslated preview,
  and all four tabs on an OpenMantra chapter and a Manga109 chapter; bubble numbers legible.
- No emojis left in `src/app.py`.
- Review the running page with the /impeccable critique before calling it done.

## Open risks
- Streamlit is not installed in the current Python env, so neither the smoke tests nor the
  app have been run yet; the installed Pillow version (needed for `load_default(size=...)`,
  Pillow >= 10.1) is also unchecked.
