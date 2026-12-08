# Evaluation: gold sets, labelling and results

[Back to the README](../README.md)

Two gold sets, each measuring one thing. People decide every label; an AI assistant drafted all address rows and the narration and time labels of 164 of the 200 spreads, and team members checked them:

| Set | Source | Measures | Label |
|---|---|---|---|
| `dataset/Manga109/flashback_gold.json` | Manga109, 5 series x 40 page spreads (200), the same shape as OpenMantra | flashback detection | `is_flashback` per page; `is_narration` and `time` (`present`/`flashback`) per bubble |
| `dataset/openmantra/address_gold.json` | OpenMantra, 5 series, 214 pages, 1,592 boxes | address terms | candidate boxes only: `speaker`, `listener` (directed), `self_terms`, `address_terms` (all acceptable forms), `needs_context`, `evidence_bubbles`, `time` |

- The flashback set has 5 series, chosen as the five of the original 25 with the most flashback-cue pages across the whole book: Hamlet, YumeNoKayoiji, BurariTessenTorimonocho, PrismHeart and UchiNoNyan'sDiary (`FLASHBACK_SERIES` in `scripts/build_gold_sets.py`). Each has 40 spreads: the pages already in the set, then half picked by flashback cues (dark gutters, time words such as 数年前) and half at random, so labels are not all positives (`selected_by` records which). New pages start with `is_flashback` empty and are left out of the metrics until labelled.
- An address box is a candidate when its English text has I/you/we (and forms like me/my/your/us), or its Japanese has a vocative, kinship term, title, first/second-person pronoun or a name with an honorific (`candidate_reason` records which). Bare names without an honorific are not detected.
- The Manga109 files are not in the repository (its terms forbid redistribution); the paths below exist only on machines that hold them. The team's page-level labels are in `dataset/Manga109/flashback_labels.csv`.
- Rebuild or extend both sets with `python scripts/build_gold_sets.py --manga109 "<Manga109 release folder>"`. Labels already filled in are kept.
- Speakers in the flashback set come from Manga109Dialog (human-annotated, CC BY 4.0, `speaker_source: "manga109dialog"`), about 86% of bubbles. The rest is narration, off-screen voices or sound text.
- Address rows marked `drafted_by: claude-draft` were drafted by an AI from the Japanese and English text. Each must be checked by a person (`human_verified: TRUE`) before it counts; report them as "AI-drafted, human-verified" with the share corrected.
- **`vi_gold_trans` is optional.** No metric needs a reference translation: scoring checks the system's line against the accepted terms, so leave it empty unless you want examples for the report.

Scoring (no reference translation needed):
1. Translate the address set with the pipeline: `python scripts/translate_openmantra.py --mode live --out results/om_ledger.json`, and the context-free baseline with `--address-mode none --out results/om_none.json`. `--mode local` uses the Local AI gateway.
2. Score each: `python scripts/score_address.py results/om_ledger.json` (add `--include-drafts` for a preview on unverified rows). It reports address-term accuracy, self-term accuracy, consistency per speaker→listener pair (the address word, ignoring lines without a term) and names kept (`dataset/openmantra/address_names.json`), each split by `needs_context`.

Results, 5 December 2026 (model `deepseek/deepseek-v4.1-flash-1017` via OpenRouter, reasoning off, oracle speakers, all 717 verified candidate rows of the 5 series, scored with the scorer of 3 December; the figures in the slides use this model). Outputs: `results/om_live_ledger.json`, `results/om_live_none.json` and their `_score.json`, kept in git together with the redraw cache `results/redraw_cache/` (the rest of `results/` is not). One run per setting. A first run of the same model, made before two small post-processing changes (the long-vowel mark is no longer counted as Japanese left in; kana the repair could not remove are cut), gave 44.1% / 10.3% on all rows, so expect about a point of spread between runs. The model used until 1 December was `anthropic/claude-haiku-5.5` (reasoning off, scored again with the current scorer, which gives slightly lower values than first reported); the table keeps it for comparison. Both passes together took 123 s with deepseek (268 s for its first run) against 5.4 minutes with Haiku.

| Metric | Ledger (deepseek) | Without (deepseek) | Ledger (Haiku) | Without (Haiku) |
|---|---|---|---|---|
| Address term accepted, all (673 rows) | **44.3%** | 9.1% | 41.8% | 18.7% |
| ... only lines whose Japanese addresses the listener (72): a second-person word, a vocative, or a name with さん/くん | **98.6%** | 22.2% | 86.1% | 68.1% |
| ... needs context (659) | **43.7%** | 8.2% | 41.0% | 17.4% |
| ... line alone is enough (14) | **71.4%** | 50.0% | 78.6% | 78.6% |
| Self term accepted (715) | **40.8%** | 26.4% | 37.3% | 26.3% |
| Same address word for a speaker→listener pair every time (pairs with 2+ lines that contain a term: 28, 13, 29, 24) | **92.9%** | 69.2% | 79.3% | 66.7% |
| Names kept (58) | **93.1%** | 100.0% | 91.4% | 84.5% |
| Address term accepted, rows labelled `time: flashback` (22) | **68.2%** | 27.3% | 40.9% | 54.5% |

Per series, with vs without the ledger (deepseek): tojime 41.1% vs 7.9%, balloon_dream 37.9% vs 8.3%, tencho 52.6% vs 6.7%, boureisougi 46.0% vs 9.5%, rasetugari 44.1% vs 13.6%. Line by line, the ledger run is right on 241 of the 673 lines where the run without it is wrong, and wrong on 4 where it is right; on the 72-line subset the counts are 55 and 0 (exact sign test p < 0.001 for both; it treats lines as independent and says nothing about variation between runs). On the 651 present-day rows the ledger gives 43.5% against 8.4%. The ledger run misses 1 of the 72 subset lines; with Haiku (reasoning off) it missed 10, 7 of them by keeping the Japanese honorific ("Aikawa-san" where the labels want "anh Aikawa"). The 22 flashback rows are too few to read much into (15 accepted with the ledger against 6 without); Algorithm 1 still detects none of these OpenMantra flashbacks, so the present-day pair is used, or, for a pair the table gives only for the past, that row. The scorer counts a line only when it contains an accepted term, so lines that drop the pronoun count as misses. Most of the 673 rows do not address the listener in the Japanese at all ("うちの父親も目が悪かったんだ", my father's eyes were bad too): the speaker talks about themself, so a natural translation uses the right self term ("Bố chị cũng bị kém mắt") and no address term, and the first row counts it as a miss. Ao Trường Giang checked two random samples from the deepseek ledger run by hand (`manual-check/`). Of 30 lines scored as a miss, 25 were marked correct on the self term (a line that rightly drops it counts) and 23 had no term for the listener; of 30 lines with neither an accepted self term nor an accepted listener term, 28 read naturally (one checker, small samples).

Earlier Haiku runs (1 December, `results/` of the team machine, not in git) with the model's reasoning on and a `notes` field on every line: 45.5% with the ledger against 3.1% without on all rows, 86.1% against 4.2% on the subset; per series 55.0% vs 0.7% (tojime), 34.8% vs 3.8%, 56.3% vs 3.7%, 36.5% vs 3.6%, 43.2% vs 4.2%. With reasoning on the run without the ledger followed its neutral "tôi - bạn" instruction almost every time; with reasoning off the model often picks a natural term from the line itself, so the gap the ledger makes shrank from 42 to 23 points (Haiku) and is 35 points with deepseek. The code turns reasoning off on OpenRouter and asks for `notes` only when a line needs review. Per series with Haiku, reasoning off: tojime 44.4% vs 17.2%, balloon_dream 33.3% vs 22.0%, tencho 49.6% vs 7.4%, boureisougi 37.2% vs 13.9%, rasetugari 44.1% vs 35.6%. The model changed and the post-processing changed too, so the difference between the two models is not measured apart from them.

Local model, 2 December 2026 (`qwen/qwen3-vl-4b` in LM Studio through the Local AI gateway, same rows and oracle speakers; `results/om_local_*.json`). The second run adds prompt rule 8 (translate さん/くん/... into the listener's Vietnamese address term, "相川さん" -> "anh Aikawa"), which the Haiku runs above did not have:

| Metric | Ledger, before rule 8 | Without, before rule 8 | **Ledger, rule 8** | Without, rule 8 |
|---|---|---|---|---|
| Address term, all (673 rows) | 36.9% | 11.1% | **39.7%** | 13.2% |
| Address term, lines that address the listener (72) | 70.8% | 36.1% | **83.3%** | 37.5% |
| Self term (715) | 35.2% | 17.5% | 35.2% | 15.5% |
| Names kept (58) | 55.2% | 41.4% | 69.0% | 44.8% |

With rule 8 the ledger is right on 35 of the 72 lines where the run without it is wrong, and wrong on 2 where it is right (paired sign test p < 0.001); rule 8 itself fixed 10 of those lines and broke 1 (p = 0.012); on all 673 rows it fixed 57 and broke 38 (p = 0.06). The ledger adds more on the 4B model (+46 points on the 72 lines) than on Haiku (+18), which already gets many terms right without it. Both passes together took about 100 minutes, 10 series at a time.

Speed and accuracy changes, 2 December 2026 (PR #35, local model, same rows and oracle speakers, ledger runs; `results/om_local_ledger_v10*.json`, `_v11`, `om_8b*_ledger.json`). Shorter replies (bubble ids "1", "2"..., one-line JSON, empty `notes`) and an output cap of 300 + 200 tokens per bubble stop the small model looping for minutes: the same 3 series took 885 s before and 472 s after. Lines that break the page's own rules (a term outside the pair, a dropped "I" or "you" where the Japanese has one, a kept -san, Japanese left in, an empty line) are asked again, at most twice, and a fix is kept only if it passes. The prompt gets each character's Vietnamese name, and a table pair given only for the past now also serves the present when the present has none, and since 3 December only on pages in the present (the ledger and Algorithm 1 are unchanged: every page gets the same time label as before).

| Metric | Before, 4B | 2 Dec code, 4B (3 runs) | **3 Dec code, 4B** (3 runs) | 2 Dec code, `qwen/qwen3-vl-8b` (2 runs) |
|---|---|---|---|---|
| Address term, lines that address the listener (72) | 83.3% | 93.5% | **94.4%** | 95.8-98.6% |
| Self term (715) | 35.2% | 42.5% | **42.3%** | 37.3-38.5% |
| Names kept (58) | 69.0% | 74.1% | **74.1%** | 79.3% |
| Address term, all (673 rows) | 39.7% | 41.1% | 40.5% | 38.5-39.4% |
| Empty lines | 17 | 7-8 | 7-9 | 8-9 |

Self term beats the old run in each of the six 4B runs (p < 0.0001); with vs without the ledger: 234 rows better, 6 worse with the 2 December code, 208-215 better and 10-15 worse with the 3 December code (against its own comparison run, 11.0% on all rows). The 8B drops "I" and "you" where Japanese drops them, so it scores lower on the all-row metrics, and is about 2.7 times slower (1,720 s for all 5 series against about 630 s). Every fix came from reading misses on these rows and no held-out set exists, so the gains are optimistic. All figures on this page are scored with the scorer of 3 December 2026 (see below); the Haiku runs predate the later code changes and were rescored, not repeated. In 79 of the 715 self rows the character table's self term is not among the labelled ones (Mizuki to Jin "tớ" against tôi/em/mình, Don to Lene "tôi" against "ta"), so those rows cannot match; neither file was changed.

Changes of 3 December 2026 (`results/om_local_ledger_v12a-c.json`, `om_local_none_v12.json`; `qwen/qwen3-vl-4b`, LM Studio context 17,152, a gateway started with `python -m src.localai --port 8002 --no-external` so no answer comes from the paid API, five series in parallel; the ledger run took 619-654 s, the comparison run 358 s). Scorer: consistency compares the address word and ignores lines with no term (so "chị Lene" = "chị"), "anh ấy" / "cô ấy" is not the term, a name inside a longer name on the same line counts once, and bare 相川 is a listed name (52 names became 58). Code: the table fallback only serves pages in the present; the Tier 4 summary is built once per page from translated lines and cut on entry boundaries; the gateway checks names (one word of the Vietnamese name is enough); the guardrail vocabulary gains cô, cháu, mẹ, bố and flags lines that mix two pairs. An offline replay of the 5 series shows no address decision changes (the timeline fix is not exercised by OpenMantra) and that only the summary block of 205 of 214 ledger prompts differs; the six 4B runs show no change beyond the spread between runs. The name check failed 152 of 1,372 gateway calls (96 on that reason alone): with the paid fallback on, those calls would go to it.

The pipeline takes who speaks to whom as input, so `translate_openmantra.py` feeds the labelled speaker and listener (`--speakers gold`). Report this as an **oracle-speaker** setting: it measures the choice of Vietnamese pair once the speakers are known. The ledger also needs each series' **character table** (who is older, family, teacher/student...), the proposal's fourth input; without one it falls back to the peer pair "tớ - cậu" for almost everyone. `dataset/openmantra/characters.json` holds the tables for all five series: each character's facts plus one Vietnamese pair per speaker-to-listener pair. They were drafted by an AI from the English text and the page art, not copied from `address_gold`, and have been checked and approved by the person who labelled the series (Khoa for tojime, Huy for tencho, Nghia for balloon_dream, boureisougi and rasetugari). The drafter and the checkers have all seen the labels, so report the table as team-written, not independent. `--address-mode none` ignores the table.

Workflow (add `--set address` for the address set):
1. **Export to CSV:** `python tools/manage_benchmark.py --export-csv` writes `dataset/Manga109/flashback_gold.csv` (or `dataset/openmantra/address_gold.csv`). An empty cell means "not labelled yet".
2. **Annotate in a spreadsheet.** List fields take several values separated by `|`, e.g. `chị|chị ơi`. Set `human_verified` to `TRUE` once checked.
3. **Import back:** `python tools/manage_benchmark.py --import-csv`.
4. **Track progress:** `python tools/manage_benchmark.py --status`.

## 5.0 Labelling without knowing Japanese

Nobody needs to read Japanese. Each label has a way in:

- **Flashback (`is_flashback`, `time`):** decide mostly from the art: black or dark borders around panels, a faded or softer style, characters drawn younger, a sudden change of setting. For the words, point Google Lens (phone camera, or "Search image" in Chrome) at the page. The CSV's `time_words` column already flags time words, e.g. `十年前 = years ago`, `あの頃 = back then`, `そして今 = and now`.
- **Narration (`is_narration`):** purely visual. A rectangular caption with no tail is narration; a balloon with a tail, or a cloud for thoughts, is not.
- **Address set:** read the professional English translation (`text_en`). The real judgement, which Vietnamese pair fits these two people, is a Vietnamese one. The CSV's `ja_cues` column spells out the Japanese signals, e.g. `お姉ちゃん = elder sister`, `涼さん = name + polite`, `polite speech (desu/masu)`.

Japanese signals worth recognising by shape:

| You see | Meaning | Usually in Vietnamese |
|---|---|---|
| お姉ちゃん, お姉さん / お兄ちゃん, お兄さん | elder sister / elder brother | em – chị / em – anh |
| お母さん, ママ / お父さん, パパ | mother / father | con – mẹ / con – bố |
| 先輩 / 先生 | senior / teacher, doctor | em – anh/chị / em – thầy/cô |
| 部長, 社長, 課長 | department head, president, section chief | tôi – trưởng phòng, giám đốc... |
| 〜さん / 〜くん / 〜ちゃん / 〜様 | polite / boy, junior / cute, close / very formal | depends on age and relationship |
| 俺 / 僕 / 私 / あたし | I: rough male / boyish / neutral, polite / girlish | tao, tôi, tớ, mình, em... |
| お前 / てめえ / 貴様 | you: rough / very hostile / hostile | mày |
| あなた / あんた / 君 | you: polite / casual / to a junior | anh, chị, cậu, em... |
| です, ます at the end | polite speech | tôi – anh/chị/ông |

## 5.1 Field reference: `dataset/Manga109/flashback_gold.json`

One entry per page spread. **Filled by:** *source* = copied from Manga109, *script* = set by `build_gold_sets.py`, *person* = an annotator decides.

| Field | Level | Filled by | Meaning and how to judge it |
|---|---|---|---|
| `page_id` | page | script | Unique id, `MN109-<series>-<page>` (older pages may contain `FLASHBACK`; the name is not a label). |
| `book_title`, `page_index` | page | source | Manga109 series folder and page number in that series. |
| `image_file`, `image_size` | page | source | Path under `dataset/` and pixel size of the spread. |
| `reading_direction` | page | source | Always `RTL` (right to left). |
| `selected_by` | page | script | Why the page is in the set: `original` (first 50 pages), `cue` (picked for a dark gutter or a time word like 数年前), `random`. Report results by this too, since `cue` pages are richer in flashbacks. |
| **`is_flashback`** | page | **person** | **The flashback ground truth.** `TRUE` if the scene on the page is set in the story's past. `FALSE` for the present, and also for a dream, a daydream, or a character *telling* a past story in a present scene. Empty = not labelled yet; empty pages are left out of the metrics. If a flashback starts or ends mid-page, label the page by most of its panels and mark the bubbles with `time`. |
| `annotation_metadata` | page | tool | `annotator`, `status` (`pending_human_review` / `in_progress` / `verified`), `verified_at`, `page_notes`. Set by the CSV import. |
| `total_bubbles` | page | source | Number of text boxes on the page. |
| `bubble_id`, `reading_order`, `bbox` | bubble | source | Manga109 text id, reading order on the page, box `x, y, w, h`. |
| `ja_text` | bubble | source | Japanese text of the box (Manga109 transcription). |
| `vi_gold_trans` | bubble | optional | Reference translation. **Not used by any metric**; fill only for examples in the report. |
| `pronoun_ground_truth.speaker` | bubble | Manga109Dialog / person | Who says the line (Manga109 character name). About 86% comes from Manga109Dialog (`speaker_source: "manga109dialog"`); empty for narration, off-screen voices and sound text. |
| `pronoun_ground_truth.listener`, `pronoun_pair` | bubble | person (optional) | Who the line is addressed to and the Vietnamese pair. Not needed for the flashback metric; the address set measures this. |
| `speaker_source` | bubble | script | Where `speaker` came from, so imported and hand-set speakers can be told apart. |
| **`is_narration`** | bubble | **person** | `TRUE` for a narration box (a caption with no tail that tells the story, e.g. 十年前…). `FALSE` for speech and thought bubbles. Algorithm 1 gives +3 only for look-back words in narration, so this decides whether a flashback can fire. |
| **`time`** | bubble | **person** | `present` or `flashback` for that box. Only needed on pages that contain a flashback; leave empty elsewhere. |
| `human_verified`, `annotator_notes` | bubble | person | `TRUE` once a person has checked the row; free-text notes. |

## 5.2 Field reference: `dataset/openmantra/address_gold.json`

One entry per OpenMantra page; every text box is kept so earlier lines can serve as context.

| Field | Level | Filled by | Meaning and how to judge it |
|---|---|---|---|
| `page_id`, `book_title`, `page_index` | page | script | `OM-<series>-<page>`, OpenMantra series and page. |
| `image_file`, `image_size`, `reading_direction` | page | source | Path under `dataset/openmantra/`, pixel size, `RTL`. |
| `bubble_id`, `reading_order`, `bbox` | bubble | script | `<series>-<page>-<n>`, order on the page, box `x, y, w, h`. |
| `text_ja`, `text_en` | bubble | source | Japanese original and the professional English translation from OpenMantra. |
| `candidate` | bubble | script | `TRUE` if the box needs an address label. Only candidates are labelled and scored. |
| `candidate_reason` | bubble | script | Why it is a candidate: `en_pronoun` (I/me/my/you/your/we/us/our in the English) and/or `ja_cue` (a vocative, kinship term, title, first/second-person pronoun or name with an honorific in the Japanese). |
| **`gold.speaker`** | bubble | **person** | Who says the line. Use one spelling per character for the whole series. |
| **`gold.listener`** | bubble | **person** | Who the line is said **to**. Direction matters: A→B is a different row from B→A. Leave empty for monologue or thoughts with no addressee. |
| **`gold.self_terms`** | bubble | **person** | Every Vietnamese word the speaker could naturally use for **themself** here, e.g. `tôi|em`. List all forms a native speaker would accept, not just one. |
| **`gold.address_terms`** | bubble | **person** | Every Vietnamese word the speaker could use for the **listener**, e.g. `chị|cô|chị Lene`. Empty when there is no listener. Scoring counts the system's line as correct if it contains any one of these. |
| **`gold.needs_context`** | bubble | **person** | `TRUE` if a fluent translator could **not** pick the pair from this line alone (who, relationship or time comes from earlier lines). `FALSE` if the line itself fixes it (e.g. てめぇ → mày). This subset is where the ledger should help most. |
| **`gold.evidence_bubbles`** | bubble | **person** | Ids of **earlier** boxes that establish the relationship (a name, a vocative, a first meeting). Never a later box. |
| **`gold.time`** | bubble | **person** | `present` or `flashback`; the same pair can differ between the two (e.g. tớ–cậu as children, anh–em now). |
| `human_verified` | bubble | person | `TRUE` once a person has checked the row. Only verified rows are scored by default. |
| `annotator`, `notes` | bubble | person | Who checked it; free-text notes (uncertain speakers, alternative readings). |
| `drafted_by` | bubble | script | `claude-draft` if an AI pre-filled the `gold` fields. Check and fix these rows; in the report, say "AI-drafted, human-verified" and give the share that was corrected. |
