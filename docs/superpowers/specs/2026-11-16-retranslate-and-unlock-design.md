# Re-translate page / series and unlock reader lock - short design

Small change to the demo app (`src/app.py`, `src/mt/cache.py`).

## Intent
After a reader lock is applied and later removed, or when a cached model answer is bad (missing
bubbles, malformed output), the reader needs to discard that cached answer and translate again from
scratch, for the current page or for the whole selected series (the chapter picked in "Chon chuong",
the set "Chay ca bo" runs). The reader also needs to remove one lock so that pair returns to the
pronouns the system inferred.

## Goals
1. Button "Dich lai trang nay": the current page's cached answers (ledger and no-ledger) are replaced by
   a fresh model call.
2. Button "Dich lai ca bo": same for every page of the selected chapter, behind a confirmation
   (about 2 model calls per page).
3. A remove button on each line of "Cac khoa dang ap dung": deletes that one lock and rebuilds.

## Non-goals / anti-goals
- No per-bubble re-translate, no undo, no persistence of locks across sessions.
- No automatic re-translation of later pages. A refreshed page must never leave the stale old answer
  as the thing the reader sees.
- No cleanup of orphaned cache files (they are harmless; keys never collide).

## Constraints (from the code)
- Cache files are keyed by sha256(model + exact request messages), so files cannot be looked up by
  page. Each page makes two requests (ledger and "none" runner).
- Tier 4 context contains earlier pages' Vietnamese text, so refreshing page N changes the prompts of
  pages after N; their old cached answers no longer match.
- Runner state is sequential, so a refresh means rebuilding the runner and replaying history; replayed
  pages before N hit the cache.
- When the cache checkbox is off, the translator is not a `CachingTranslator`; every run is already
  fresh and the refresh flag has nothing to do.
- Benchmark (detect-only) chapters use `MockTranslator`; the new buttons are not offered there.

## Approaches
- **A. Force-refresh set in `CachingTranslator` (chosen).** Pages in the set skip the cache read and
  overwrite their files. No bookkeeping, survives restarts, covers both runners.
- B. Record which files each page wrote and delete them. Same result, needs an index that is lost on
  restart.
- C. Turn the cache off for one run. Does not overwrite the stored bad answer, so it returns later.
- Later pages: (i) re-translate all already-read pages after N (consistent, costly) vs (ii) keep only
  pages up to N and let later pages translate on demand (cheap, matches current behaviour). Chosen: (ii).

## Design
- `CachingTranslator.refresh: set[str]`. In `translate_page`, a hit requires
  `path.exists() and page.page_id not in self.refresh`; otherwise call the model and overwrite. The
  existing stop/cancel path still deletes what the page wrote.
- App, page button (next to "Dich lai trang nay", enabled once the page is translated): set
  `st.session_state.refresh_pages = {page_id}`, drop history entries after this page, set
  runner/base_runner to None, rerun, and treat the click like "Dich trang nay" so the page is
  translated at once.
- App, series button (sidebar, inside a confirm popover): `refresh_pages = set(seq)`, history cleared,
  `run_all = True`, runners reset, rerun.
- Before the processing loop, if the translator is a `CachingTranslator`, load `refresh` from
  `refresh_pages`; clear both in a `finally` so an error cannot leave pages marked for refresh.
- Unlock: per-lock button pops the key from `st.session_state.locks`, sets runner to None, reruns
  (same path "Ap dung khoa" already uses). Prompts return to the originals, so a page translated before
  the lock comes straight from cache.

## Left to the builder
Exact Vietnamese labels, widget keys and layout (follow existing sidebar style, no emojis); whether the
confirmation is a popover or a checkbox, whichever the installed Streamlit supports.

## Proof
- `tests/test_mt_cache.py`: a refreshed page misses and overwrites; other pages still hit.
- `tests/test_app_smoke.py` (AppTest): unlock removes one lock and keeps others; page re-translate calls
  the model again for the current page only and drops later pages from history.
