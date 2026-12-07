# Context that Remembers: Address Terms and Flashbacks in Japanese - Vietnamese Manga Translation

**Course:** Computational Thinking (CSC10014)  
**Team:** Generation of Miracles (Châu Tiến Phát, Ao Trường Giang, Hồ Anh Khoa, Lê Nhật Huy, Nguyễn Minh Nghĩa)  
**Date:** December 2026  

[English](#english) | [Tiếng Việt](#tiếng-việt)

---

<a name="english"></a>
## English Version

### 1. Project Overview

Translating Japanese manga into Vietnamese presents two critical challenges that conventional machine translation models fail to address:

1. **Radical Zero-Anaphora in Japanese (>70% of dialogue lines):** Japanese dialogue frequently omits grammatical subjects and objects. Conversely, Vietnamese strictly mandates directed kinship and social address pairs ($A \rightarrow B \neq B \rightarrow A$) reflecting age, hierarchy, and familial ties. When lacking contextual grounding, standard machine translation models either default to impersonal, robotic "tôi - bạn" pairs or guess arbitrary pronouns that distort character personalities.
2. **Visual Narrative Shifts (Flashbacks):** Manga communicates temporal shifts via visual grammar (such as dark gutters, gradient panel borders, and wavy panel frames) rather than explicit textual indicators. Feeding sequential chapter text into LLMs leads to severe **Context Contamination**, where current relationship dynamics (such as superior - subordinate) erroneously leak into childhood flashback scenes (where characters were close friends).

This project addresses these challenges by designing a state-aware dynamic memory architecture combining multimodal visual cue detection with an **Address Ledger Stack** grounded in Computational Thinking principles.

---

### 2. Mapping to the Four Pillars of Computational Thinking

- **Decomposition:** Dividing the end-to-end pipeline into distinct, modular stages: page & text filtering (removing cover pages, non-story art, sound effects) $\rightarrow$ right-to-left (RTL) reading order reconstruction $\rightarrow$ temporal scene state check (Present vs. Flashback) $\rightarrow$ speaker-addressee attribution $\rightarrow$ constrained translation generation.
- **Pattern Recognition:** Identifying layout patterns (dark page surrounds / *kuro-beta*, tail-less speech bubbles, temporal keyword cues) and character voice patterns (sentence-final pragmatic particles / *shūjoshi*: `~ze`, `~wa`, `~jaro`).
- **Abstraction:** Compressing millions of raw pixels into an **Address Ledger** tracking only three essential facts:
  1. Communicative dyad: Who speaks to whom ($u \rightarrow v$).
  2. Temporal state: Active timeline anchor (Present or Flashback).
  3. Resolved address term pair and supporting grounding evidence.
- **Algorithm Design:**
  - *Algorithm 1 (Dark Gutter Detector):* A lightweight pixel-luminance analysis algorithm detecting flashback boundaries on CPU (about 1 ms for the dark-border measurement alone; the whole analysis step has a median of 15.7 ms per page over the 200 labelled pages, see the report).
  - *Algorithm 2 (Ledger Stack & Address Resolver):* A stack-based mechanism (Push/Pop) saving and restoring address ledgers across temporal transitions, ensuring address terms align with each character's historical timeline.

---

### 3. Repository Structure

```text
├── README.md                              # Project overview and repository documentation
│
├── official docs/                         # Official project documents (PDF)
│   ├── FINAL GROUP PROPOSAL.pdf           # Official 15-page project presentation slide deck
│   ├── How_to_Run_the_App.pdf             # Vietnamese guide to running the app (remote and local model, page upload)
│   ├── JapaneseVietnameseLinguisticSpecifics.pdf # Linguistic foundation survey (Yoshimoto 1988)
│   ├── Deep research.pdf                  # Vietnamese research and market survey on address terms and narrative breaks
│   ├── Manga_Page_Input_Specification.pdf # Geometric specifications for Manga109 page layouts
│   ├── Algorithm_Overview_Notes.pdf / _Slides.pdf # MVP demo-day speaking notes and slides
│   ├── Final_Report.pdf                   # Final report: method, measurements, limits
│   ├── Final_Presentation_Slides.pdf      # Final-term slides: 10 slides + 4 backup (demo, results, reflection)
│   ├── Final_Presentation_Script.md       # 5-10 minute script for 1-2 speakers (Vietnamese), demo steps, Q&A
│   ├── Flashback_Algorithm_Changes.pdf    # What changed in Algorithm 1 after tuning on the 200 labelled pages
│   └── mvp_finetune_log.md                # Every tuned parameter, with before/after measurements (Vietnamese)
│
├── problem/                               # Formal scientific problem definition (2-page PDF)
│   └── problem.pdf                        # Formatted monochrome publication-ready PDF
│
├── input-output/                          # Streamlined Input / Output specifications (1-page PDF)
│   └── input_output.pdf                   # Compact I/O data flow table and concrete example
│
├── dataset/                               # Two hand-labelled gold sets (see section 5)
│   ├── Manga109/                          # Everything from Manga109
│   │   ├── images/                        # Page spreads used by flashback_gold.json (200), plus one used by annotations_mvp.json
│   │   ├── annotations/                   # Manga109 XML annotations for the 5 series
│   │   ├── flashback_gold.json / .csv     # Flashback set: 5 series x 40 spreads
│   │   └── annotations_mvp.json           # Hand-built Uchi no Nyan's Diary chapter for the demo
│   └── openmantra/                        # Everything from OpenMantra, CC BY-NC 4.0 (see CITATION.md there)
│       ├── images/, annotation.json       # Original OpenMantra pages and annotations
│       ├── address_gold.json / .csv       # Address-term set: 5 series, 214 pages
│       └── address_names.json             # Names per series for the "names kept" metric
│
├── tools/                                 # Annotation & benchmark utilities
│   └── manage_benchmark.py                # Two-way CSV export/import & progress tracking CLI
│
├── src/                                   # The pipeline (Python)
│   ├── chapter.py                         # ChapterRunner: Tier 1 -> 4, translation, guardrails, page by page
│   ├── tiers/                             # Reading order, speakers, address ledger (DRPG), FIFO buffer,
│   │                                      #   dark-gutter detector (gutter.py), flashback score (flashback_score.py)
│   ├── mt/                                # Translators (remote API, mock), disk cache, vision speaker guess
│   ├── localai/                           # Local model gateway with fallback to the remote API
│   └── web/                               # FastAPI app behind the web UI (python -m src.web)
├── web/                                   # Web UI source (React + TypeScript); the build is in src/web/static/
├── redraw/                                # Node sidecar: bubble detection, OCR, erasing Japanese, drawing Vietnamese
├── scripts/                               # Gold-set builders, translate_openmantra.py, score_address.py, evaluations
├── tests/                                 # pytest suite (no model or network needed)
├── results/                               # Run outputs and the model cache (not in git, except the demo caches and om_live_* results)
│
└── archive/                               # Archived legacy documents (early Chrome Extension / UX scope)
    ├── Persona.pdf                        # Legacy user persona study
    ├── References.pdf                     # Legacy references and acceptance targets
    └── Benchmark_Data_Set_And_UX.pdf      # Legacy bilingual reading UX specification
```

---

### 4. Key References

1. Aizawa, K., et al. (2020). *Building a Manga Dataset "Manga109" with Annotations for Multimedia Applications*. IEEE MultiMedia.
2. Kinsui, S. (2003). *Vācharu Nihongo: Yakuwarigo no Nazo* (The Mystery of Role Language). Tokyo: Iwanami Shoten.
3. Yoshimoto, K. (1988). *Identifying zero pronouns and analyzing summary sentences in Japanese dialogue*. Proc. of COLING 1988.
4. Lippmann, P., Skublicki, K., Tanner, J., Ishiwatari, S., & Yang, J. (2025). *Context-informed machine translation of manga using multimodal large language models*. Proc. of COLING 2025, pp. 3444-3464.

---

### 5. Manual Ground-Truth Annotation Workflow

Two gold sets, each measuring one thing, labelled by people (labels an AI fills in would make the evaluation circular):

| Set | Source | Measures | Label |
|---|---|---|---|
| `dataset/Manga109/flashback_gold.json` | Manga109, 5 series x 40 page spreads (200), the same shape as OpenMantra | flashback detection | `is_flashback` per page; `is_narration` and `time` (`present`/`flashback`) per bubble |
| `dataset/openmantra/address_gold.json` | OpenMantra, 5 series, 214 pages, 1,592 boxes | address terms | candidate boxes only: `speaker`, `listener` (directed), `self_terms`, `address_terms` (all acceptable forms), `needs_context`, `evidence_bubbles`, `time` |

- The flashback set has 5 series, chosen as the five of the original 25 with the most flashback-cue pages across the whole book: Hamlet, YumeNoKayoiji, BurariTessenTorimonocho, PrismHeart and UchiNoNyan'sDiary (`FLASHBACK_SERIES` in `scripts/build_gold_sets.py`). Each has 40 spreads: the pages already in the set, then half picked by flashback cues (dark gutters, time words such as 数年前) and half at random, so labels are not all positives (`selected_by` records which). New pages start with `is_flashback` empty and are left out of the metrics until labelled.
- An address box is a candidate when its English text has I/you/we (and forms like me/my/your/us), or its Japanese has a vocative, kinship term, title, first/second-person pronoun or a name with an honorific (`candidate_reason` records which). Bare names without an honorific are not detected.
- Rebuild or extend both sets with `python scripts/build_gold_sets.py --manga109 "<Manga109 release folder>"`. Labels already filled in are kept.
- Speakers in the flashback set come from Manga109Dialog (human-annotated, CC BY 4.0, `speaker_source: "manga109dialog"`), about 86% of bubbles. The rest is narration, off-screen voices or sound text.
- Address rows marked `drafted_by: claude-draft` were drafted by an AI from the Japanese and English text. Each must be checked by a person (`human_verified: TRUE`) before it counts; report them as "AI-drafted, human-verified" with the share corrected.
- **`vi_gold_trans` is optional.** No metric needs a reference translation: scoring checks the system's line against the accepted terms, so leave it empty unless you want examples for the report.

Scoring (no reference translation needed):
1. Translate the address set with the pipeline: `python scripts/translate_openmantra.py --mode live --out results/om_ledger.json`, and the context-free baseline with `--address-mode none --out results/om_none.json`. `--mode local` uses the Local AI gateway.
2. Score each: `python scripts/score_address.py results/om_ledger.json` (add `--include-drafts` for a preview on unverified rows). It reports address-term accuracy, self-term accuracy, consistency per speaker→listener pair (the address word, ignoring lines without a term) and names kept (`dataset/openmantra/address_names.json`), each split by `needs_context`.

Results, 5 December 2026 (model `deepseek/deepseek-v4.1-flash-1017` via OpenRouter, reasoning off, oracle speakers, all 717 verified candidate rows of the 5 series, scored with the scorer of 3 December; the demo cache and the figures in the slides use this model). Outputs: `results/om_live_ledger.json`, `results/om_live_none.json` and their `_score.json`, kept in git together with the demo caches `results/cache/` and `results/redraw_cache/` (the rest of `results/` is not). One run per setting. A first run of the same model, made before two small post-processing changes (the long-vowel mark is no longer counted as Japanese left in; kana the repair could not remove are cut), gave 44.1% / 10.3% on all rows, so expect about a point of spread between runs. The model used until 1 December was `anthropic/claude-haiku-5.5` (reasoning off, scored again with the current scorer, which gives slightly lower values than first reported); the table keeps it for comparison. Both passes together took 123 s with deepseek (268 s for its first run) against 5.4 minutes with Haiku.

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

#### 5.0 Labelling without knowing Japanese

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

#### 5.1 Field reference: `dataset/Manga109/flashback_gold.json`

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

#### 5.2 Field reference: `dataset/openmantra/address_gold.json`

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

---

<a name="tiếng-việt"></a>
## Bản Tiếng Việt

### 1. Tổng quan đề tài

Dịch truyện tranh manga từ tiếng Nhật sang tiếng Việt gặp phải rào cản lớn khi áp dụng các mô hình dịch máy truyền thống:

1. **Tiếng Nhật thường xuyên lược bỏ đại từ (>70% câu thoại):** Ngược lại, tiếng Việt bắt buộc phải sử dụng cặp xưng hô thân tộc có hướng ($A \rightarrow B \neq B \rightarrow A$) phân cấp theo vai vế, tuổi tác. Việc thiếu ngữ cảnh khiến AI thường dịch thành "tôi - bạn" vô cảm hoặc đoán bừa đại từ làm sai lệch tính cách nhân vật.
2. **Cốt truyện manga thường xuyên đan xen hồi tưởng (Flashback):** Sự chuyển dịch thời gian được mã hóa bằng ký hiệu hình ảnh (rãnh đen, viền lượn sóng) thay vì câu chữ. AI đọc cả chương truyện thường bị lẫn lộn ngữ cảnh (Context Contamination), mang cách xưng hô hiện tại (sếp - tôi) áp đặt vào phân cảnh thời thơ ấu (cậu - tớ).

Đề tài giải quyết bài toán trên bằng cách xây dựng cơ chế quản lý ngữ cảnh có nhận thức thời gian (State-Aware Memory), kết hợp thị giác máy tính và biểu diễn tri thức dạng sổ cái xưng hô (Address Ledger Stack).

---

### 2. Ánh xạ 4 trụ cột Tư duy tính toán (Computational Thinking)

- **Phân rã (Decomposition):** Bóc tách quy trình thành các bước độc lập: lọc trang bìa/âm thanh tượng thanh $\rightarrow$ sắp xếp thứ tự đọc chuẩn Manga RTL $\rightarrow$ kiểm tra mốc thời gian (hiện tại vs hồi tưởng) $\rightarrow$ xác định người nói $\rightarrow$ dịch thuật có điều kiện ràng buộc.
- **Nhận dạng mẫu (Pattern Recognition):** Nhận diện mẫu rãnh tranh màu đen (*kuro-beta*), ô thoại không đuôi, từ ngữ chỉ thời gian và các hạt trợ từ đuôi câu biểu thị cá tính (*shūjoshi*: `~ze`, `~wa`, `~jaro`).
- **Trừu tượng hóa (Abstraction):** Rút gọn không gian dữ liệu hàng triệu điểm ảnh thành **Sổ cái xưng hô (Address Ledger)** chỉ lưu 3 dữ kiện cốt lõi:
  1. Ai nói với ai ($u \rightarrow v$).
  2. Mốc thời gian nào (Hiện tại hay Hồi tưởng).
  3. Cặp đại từ xưng hô tương ứng và bằng chứng xác thực.
- **Thiết kế thuật toán (Algorithm Design):**
  - *Thuật toán 1 (Dark Gutter Detector):* Đo độ sáng rãnh tranh để phát hiện phân cảnh hồi tưởng trên CPU (khoảng 1 ms cho riêng phép đo viền tối; cả bước phân tích trung vị 15,7 ms/trang trên 200 trang đã gán nhãn, xem báo cáo).
  - *Thuật toán 2 (Ledger Stack & Address Resolver):* Cơ chế lưu và khôi phục sổ cái qua ngăn xếp (Stack Push/Pop) khi chuyển đổi dòng thời gian, đảm bảo xưng hô chuẩn xác theo từng mốc lịch sử nhân vật.

---

### 3. Quy trình gán nhãn thủ công (Human Annotation Workflow)

Để nhóm chủ động tạo ground-truth đánh giá xưng hô và hồi tưởng mà không phụ thuộc vào AI:
1. **Xuất sang bảng tính Excel/CSV:** Chạy `python tools/manage_benchmark.py --export-csv` (sinh file `dataset/Manga109/flashback_gold.csv`, bộ hồi tưởng 200 trang). Thêm `--set address` cho bộ xưng hô (`dataset/openmantra/address_gold.csv`). Chi tiết hai bộ ở mục 5 bản tiếng Anh.
2. **Điền thông tin thẩm định:** Mở file CSV trong Microsoft Excel hoặc Google Sheets để phân chia công việc:
   - `vi_gold_trans` (câu dịch chuẩn) là **tùy chọn**: không chỉ số nào cần nó, việc chấm điểm dùng tập xưng hô chấp nhận được.
   - Khai báo vai trò người nói (`speaker`), người nghe (`listener`), và cách xưng hô tiếng Việt: bộ xưng hô dùng `self_terms` / `address_terms` (ví dụ `tớ`, `cậu`); bộ hồi tưởng có `pronoun_pair` tùy chọn (ví dụ `cậu - tớ`).
   - Đổi `human_verified` thành `TRUE` và ghi tên người duyệt (`annotator`).
3. **Đồng bộ ngược lại JSON:** Chạy `python tools/manage_benchmark.py --import-csv` để cập nhật tự động vào benchmark JSON.
4. **Theo dõi tiến độ hoàn thành:** Chạy `python tools/manage_benchmark.py --status`.

Tham khảo repository về manga-ocr: https://github.com/kha-white/manga-ocr/tree/master

---

## MVP Prototype (Plan C): pipeline 4 tầng quản lý ngữ cảnh

**Bản demo web** (Plan C):
Tier 1 thứ tự đọc → Tier 2 người nói → Tier 3 DRPG + hồi tưởng → Tier 4 FIFO/tóm
tắt → dịch → guardrails, chạy trên các bộ truyện có sẵn trong `dataset/`; mọi bản
dịch do mô hình thật tạo ra (Remote API hoặc Local), không có chế độ offline.

### Chạy nhanh

**Windows:** cài [Python](https://www.python.org/downloads/) (3.10 trở lên, tick "Add python.exe to PATH") và [Node.js](https://nodejs.org/) 24, rồi bấm đúp `setup.bat` một lần (tải thư viện và model, rồi hỏi dịch bằng API từ xa hay model cục bộ: API thì chọn nhà cung cấp (DeepSeek, OpenRouter hoặc API tương thích OpenAI khác) và dán khoá; cục bộ thì chọn [Ollama](https://ollama.com) hoặc [LM Studio](https://lmstudio.ai), nhập cổng và tên model (Ollama: setup tự tải model), có thể chọn thêm model đọc ảnh cục bộ trên cùng server để đoán người nói ở trang tải lên, `start.bat` tự chạy gateway; cuối cùng hỏi đọc và xoá chữ bằng CPU hay card đồ hoạ rời. Không cần tự sửa file; chạy lại `setup.bat` và chọn "start over" để làm lại từ đầu, file cũ đổi tên thành `.env.old`). Từ đó chạy bằng `start.bat`.

Cài thủ công:

```bash
pip install -r requirements.txt

# 1) UI demo (mở trình duyệt ở 127.0.0.1:8000): dịch bằng mô hình thật (Remote API hoặc Local),
#    khoá API của mô hình đặt trong .env, xem bên dưới
python -m src.web          # sửa giao diện: cd web && npm install && npm run dev

# 2) Chạy headless toàn chapter + xuất báo cáo results/mvp_offline_run.json
python3 -m src.cli            # thử: --k 8 | --k 20 để quét FIFO

# 3) Test (không cần model hay mạng)
python3 -m pytest -q                    # 4 tầng, Local AI, cache, web API, upload
(cd web && npm ci && npm test)          # giao diện
(cd redraw && npm ci && npm test)       # sidecar OCR/vẽ lại
```

### Demo thật: có ledger vs không ledger

Demo không còn chế độ offline hay bản dịch giả lập. Mọi dòng tiếng Việt do một mô hình thật tạo ra. Khi đọc, mỗi trang được dịch **một lần**, có ledger (bảng nhân vật + ngữ cảnh 4 tầng). Bản không ledger (`address_mode="none"`, baseline thật, cùng mô hình) chỉ được dịch khi bật **Dịch đối chiếu** trong chế độ Khám phá, để so sánh; khi đó mỗi trang tốn hai lượt gọi.

**Chế độ đọc và chế độ Khám phá.** Mặc định ứng dụng là một trình đọc: trang đã dịch có chữ Việt vẽ lên tranh, "Hiện chữ Nhật" cho xem tranh gốc nguyên vẹn (không khung), không có bảng lời thoại hay các chế độ xem khác. Công tắc **Khám phá** (góc phải thanh công cụ, nhớ lại lần sau) hiện phần phía sau: khung và nhãn cặp xưng hô trên tranh gốc, bảng lời thoại, công tắc Sổ xưng hô, các chế độ So sánh / Ngữ cảnh / Số liệu và nhãn hồi tưởng của người gán. Ở So sánh và Số liệu, nút "Dịch đối chiếu N trang · ~$x" dịch thêm bản không sổ cho các trang đã đọc (giá ước tính theo chi phí trung bình đã đo một lượt gọi; trang có trong cache thì không tốn phí), rồi các trang đọc sau đó được dịch cả hai bản. Tắt lại trong Cài đặt thì không gọi gì thêm.

```bash
cp .env.example .env       # Remote: điền MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL
                           # Local: chạy `python3 -m src.localai`
python -m src.web         # chọn mô hình trong Cài đặt (Remote API hoặc Local)
```

1. Thanh bên liệt kê các bộ truyện. Cả 5 bộ OpenMantra dịch được (đo xưng hô, có bảng nhân vật); 5 bộ Manga109 (đo hồi tưởng) cũng dịch được. Nút ở đầu thanh công cụ đóng/mở thanh bên (nhớ lại lần sau). Cài đặt (mô hình, cache, θ, k, số trang làm mượt, timeline gate, giao diện sáng/tối) mở bằng nút bánh răng hoặc `Ctrl+,`; dấu **?** cạnh các mục giải thích ngắn từng thông số.
2. Bấm "Dịch cả bộ" (góc dưới trái thanh bên, hoặc mũi tên cạnh "Dịch trang") để điền cache trước khi trình bày (≈ 1 lần gọi mô hình mỗi trang, 2 khi bật Dịch đối chiếu; nút ghi cả chi phí ước tính khi nhà cung cấp báo giá; có nút "Dừng" khi đang chạy). Nút màu xanh là bấm được; đang chạy thì chuyển xám và không bấm được. Trang hoặc bộ đã dịch xong thì nút đổi thành "Dịch lại trang…" / "Dịch lại cả bộ…" và hỏi lại trước khi chạy. Câu trả lời lưu ở `results/cache/`; cùng một yêu cầu thì không gọi lại, đổi k, θ, khóa xưng hô hay ngữ cảnh thì tự gọi lại.
3. Trang đã dịch hiện **tiếng Việt vẽ thẳng lên tranh** (cần sidecar, xem "Upload và vẽ lại"). Bấm "Hiện chữ Nhật" (phím J) để xem tranh gốc; trong chế độ Khám phá mỗi bong bóng được tô màu theo người nói và gắn nhãn cặp xưng hô, cùng màu đó hiện ở danh sách lời thoại bên phải. Phóng to trang bằng nút − / % / + ở góc dưới phải, hoặc phím `+`, `-`, `0` (vừa khung); đổi Nhật/Việt vẫn giữ nguyên chỗ đang xem. Bật/tắt công tắc **Sổ xưng hô** để xem hai lần chạy (có sổ / không sổ; cần trang đã dịch đối chiếu); chế độ "So sánh" xếp hai bản cạnh nhau (C0 vs C1); "Ngữ cảnh" hiện Tier 1-4, đồ thị sổ và gói ngữ cảnh đưa vào lời nhắc.
4. Chế độ "Số liệu" hiển thị tỷ lệ câu vừa bóng sau khi dịch: C1 trên các trang đã dịch, C0 khi đã dịch đối chiếu (cả hai trên cùng các trang đó). Bước kiểm độ dài ước lượng số ký tự vừa bóng theo diện tích. Tỷ lệ bằng số câu vừa bóng chia cho số câu có bản dịch. Câu tràn và câu trống được đếm riêng. OpenMantra có thêm số liệu xưng hô và giữ tên riêng (chấm bằng `scripts/score_address.py` trên nhãn đã kiểm tra, cả hai cột trên cùng các trang đã dịch đối chiếu). Manga109 có thêm precision, recall và F1 hồi tưởng.

Để chấm độ dài lại trên JSON đã lưu mà không gọi mô hình, chạy `python scripts/score_bubble_length.py results/om_ledger.json results/om_none.json --annotations dataset/openmantra/address_gold.json`. Tham số `--out` ghi thêm JSON thống kê và chi tiết từng câu tràn.

#### Khóa xưng hô, dịch lại và bộ nhớ đệm

- **Khoá và bỏ khoá:** chọn một dòng thoại rồi bấm "Khoá cặp…" để ép cặp xưng hô; mỗi khoá có nút "Bỏ khoá" riêng trong chế độ "Ngữ cảnh" (mục "Khoá của người đọc"). Gỡ một khóa thì đôi nhân vật đó quay về cặp do sổ hoặc suy luận quyết định, các khóa khác giữ nguyên.
- **Quan hệ đổi giữa truyện** (kẻ thù thành người yêu, bạn thành thù…): khi dịch, mô hình được hỏi thêm (quy tắc 9 của lời nhắc) dòng nào cho thấy quan hệ giữa người nói và người nghe vừa đổi; nó trả về quan hệ mới và cặp xưng hô mới. Ứng dụng không tự áp dụng: khi người đọc tới trang được đánh dấu, chế độ đọc hiện thẻ hỏi trên trang, và chế độ "Ngữ cảnh" hiện cùng câu hỏi ở mục "Quan hệ có thể đã đổi" (vd "Ken → Aya: đang tao - mày, từ trang 40 gợi ý anh - em (người yêu)"). "Áp dụng từ trang N" tạo khoá từ trang đó (các trang trước giữ cặp cũ, chỉ dịch lại từ trang N); "Không đổi" bỏ câu hỏi. Dấu hiệu kinship/chức danh trái với sổ trên 2 trang cũng tạo câu hỏi như trước. Đo ngày 6/12 với DeepSeek V4.1 Flash trên 10 bộ demo: lần chạy đầu (414 trang) không đánh dấu dòng nào (thử trên một trang tỏ tình dựng sẵn, quy tắc 9 bản đầu khiến mô hình chép lại cặp cũ); sửa lời nhắc xong, lần chạy thứ hai (395 trang, dừng ở trang 21/40 của YumeNoKayoiji khi khoá API hết hạn mức) không đánh dấu dòng nào ở 5 bộ OpenMantra (nhãn không có quan hệ đổi, nên mọi câu hỏi ở đó đều là báo nhầm) và đánh dấu 9 dòng tỏ tình / cầu hôn ở các bộ Manga109. 9 dòng đó không thành câu hỏi: nhãn Manga109 không có người nghe, nên app không dùng cặp xưng hô cho dòng nào ở các bộ này, và một câu hỏi cũng không đổi được bản dịch. Trên trang dựng sẵn, DeepSeek báo đúng 3/3 lời tỏ tình và 0/3 câu cãi nhau. Model cục bộ qwen3-vl-8b không làm được (0/2); thêm ví dụ vào lời nhắc thì nó chỉ chép ví dụ.
- **Dịch lại trang này…** (nút chính khi trang đã dịch, hoặc trong menu cạnh nút đó; có hộp xác nhận): bỏ câu trả lời đã cache của trang đang xem và dịch mới hoàn toàn. Các trang phía sau bị cắt khỏi lịch sử (ngữ cảnh của chúng đã đổi) và dịch lại khi bấm tới. Mục chỉ bật sau khi trang đã được dịch. "Đọc lại từ trang đầu" xoá lịch sử đọc nhưng giữ cache.
- **Dịch lại cả bộ…:** như trên cho mọi trang của bộ đang chọn, có hộp xác nhận (≈ 1 lần gọi mô hình mỗi trang, 2 khi bật Dịch đối chiếu).
- **Bản cũ không bị xóa.** Mọi tệp cache của các trang dịch lại được chuyển vào `results/cache_backup/<ngày-giờ>/`, mỗi lần bấm một thư mục, không ghi đè bản sao lưu đã có. Muốn lấy lại thì chép các tệp đó về `results/cache/`.
- **Dịch mới thật sự.** Trang dịch lại dùng nhiệt độ lấy mẫu ngẫu nhiên 0,5 đến 0,9 (các trang khác 0,3), để cùng một lời nhắc không trả lại bản y hệt. Việc này áp dụng cả khi tắt cache.
- **Tên tệp cache** là `<mã trang>__<băm>.json`, nên tìm lại được mọi bản của một trang. Tệp cache cũ chỉ có `<băm>.json` vẫn được dùng nhưng không tìm ra theo trang (không được sao lưu khi dịch lại theo trang).
- **Xoá toàn bộ bộ nhớ đệm…** (cuối Cài đặt, có hộp xác nhận): xoá `results/cache/` và `results/redraw_cache/`; mọi bộ trở về chưa dịch ngay, lần dịch sau gọi lại mô hình từ đầu (có thể tốn phí) và vẽ lại từ đầu. Giữ khoá xưng hô và `results/cache_backup/`. Không tự dịch lại, bị khoá khi đang dịch, không hoàn tác được.
- **Đổi `.env`** (địa chỉ, khóa hoặc tên mô hình) thì ứng dụng tự dựng lại translator ở lần chạy kế tiếp, không cần khởi động lại.
- **Chi phí từng lượt gọi.** Mỗi lượt gọi mô hình (dịch, hỏi lại, đọc ảnh) ghi số token và số tiền bị tính (OpenRouter trả về khi được hỏi) vào `results/usage_log.jsonl` (git bỏ qua). Cài đặt hiện số lượt gọi và số tiền từ lúc mở app. `python -m scripts.cost_probe --series <mã bộ> [--ledger-only]` đo một bộ không dùng cache (tốn phí thật). Đo ngày 5/12 trên bộ tải lên 15 trang (DeepSeek V4.1 Flash 1017, 1 lượt, không cache): trước là 30 lượt gọi, $0,0111, 98 s; chỉ bản có sổ là 15 lượt, $0,0065, 83 s. Lời nhắc lớn nhất 4.249 token, rất xa mốc 100k token mà từ đó Haiku 5.5 tính gấp 5 lần.
- **Demo từ cache, không cần mạng.** Khoá cache gồm tên mô hình, lời nhắc và cài đặt. Cache của bản demo được làm ấm bằng `MVP_API_MODEL=deepseek/deepseek-v4.1-flash-1017:floor` (OpenRouter; `:floor` chọn nhà cung cấp rẻ nhất), `MVP_TRANSLATOR` không đặt là `local` (mặc định là `live`) và cài đặt mặc định (k=12, θ=0.7, grace=2, timeline gate bật): đổi một trong số đó là trượt cache. Cache của cả 10 bộ (414 trang, 851 tệp, 3,3 MB) được commit sẵn ở `results/cache/` (thư mục `results/` bị `.gitignore`, các tệp này được thêm bằng `git add -f`), nhưng cache này làm trước quy tắc 9 của lời nhắc (quy tắc 9 đã vào `main`) nên không còn khớp: clone về phải làm ấm lại một lần; muốn dịch lại từ đầu thì bấm "Dịch cả bộ" cho từng bộ (khoảng 30–45 phút, khoảng 0,3 USD). Đã kiểm tra ngày 5/12 (trước quy tắc 9): đặt `MVP_API_BASE` vào một cổng không có dịch vụ rồi dịch lại cả 10 bộ vẫn xong, 0 lần gọi mô hình. Ảnh vẽ lại (`results/redraw_cache/`, 414 trang, 8 MB) cũng được commit sẵn; nó chỉ khớp khi bản dịch và ảnh trang không đổi, nếu không thì sidecar OCR/vẽ lại cục bộ dựng lại ở lần mở trang (vài giây, không cần mạng).
- **Chữ Nhật còn sót trong bản dịch**: dòng còn kana sau hai lần hỏi lại thì bị cắt kana, dòng còn kanji được giữ và guardrail báo "CÒN CHỮ NHẬT". Dấu kéo dài `ー` không tính là chữ Nhật.
- **Bong bóng nhãn gộp**: OpenMantra gộp câu chạy qua hai bong bóng vào một nhãn; bản web tách trang 8 của tojime_no_siora (`SPLIT_BALLOONS` trong `src/web/series.py`) thành hai bong bóng. Nhãn chấm điểm không đổi. Bộ tải lên không dùng nhãn: mọi vùng bộ dò thấy đều thành bong bóng.

Giới hạn cần nêu khi báo cáo (với các bộ có sẵn; bộ tải lên xem mục "Upload và vẽ lại"): người nói/người nghe và chữ/hộp thoại lấy từ nhãn (oracle, không chạy OCR); tóm tắt Tier 4 là tóm tắt trích xuất theo quy tắc, không dùng LLM; số liệu chỉ có giá trị cho mô hình và cấu hình vừa chạy; bộ Manga109 có người nói (Manga109Dialog) nhưng không có nhãn cặp xưng hô nên không đo xưng hô; hồi tưởng chỉ đo trên Manga109 (xem `official docs/Flashback_Algorithm_Changes.pdf`).

### Upload và vẽ lại

Bấm **Tải trang lên** ở thanh bên, đặt tên (không bắt buộc) và chọn ảnh trang tiếng Nhật: tối đa 40 trang, mỗi ảnh 20 MB, PNG, JPEG hoặc WebP, xếp theo số trong tên tệp. Ứng dụng đọc chữ (OCR), đồng thời hỏi model đọc ảnh ai đang nói cho các trang đã đọc xong (lần lượt từng trang, một lần gọi mỗi trang, có tính phí).

Bộ xuất hiện trong nhóm "Tải lên" **ngay khi trang đầu xong**, rồi dài dần: đọc và dịch được trong lúc các trang sau còn đang tải (dịch bắt đầu tính phí từ lúc đó). Bấm "Dịch cả bộ" lúc này thì lượt dịch đợi và dịch tiếp các trang mới cho đến khi tải xong. Bấm "Dừng" ở phần tải lên, hoặc lỗi giữa chừng, thì **giữ lại các trang đã xong** (thanh bên ghi còn thiếu); chưa trang nào xong thì không còn gì. Khi bật Dịch đối chiếu, hai bản dịch của mỗi trang (có sổ / không sổ) được gọi cùng lúc.

- Ảnh và kết quả đọc nằm ở `results/uploads/<mã bộ>/` (git bỏ qua).
- Xoá bộ đã tải lên bằng nút thùng rác cạnh tên bộ: xoá cả bộ cùng ảnh trên máy, **không hoàn tác được**. Không xoá được từng trang. Nút bị khoá khi đang dịch, và với bộ đang tải lên.
- Nếu Windows còn giữ tệp lúc xoá, thư mục `results/uploads/<mã bộ>.deleted/` có thể còn lại: xoá tay.
- Người nói do model đoán và chữ do OCR đọc, nên có thể sai; không dùng bộ tải lên để lấy số liệu.

OCR, đánh dấu và vẽ lại trang chạy trong một sidecar Node ở `redraw/` (cần cài Node, CI dùng bản 24). Vẽ tiếng Việt lên tranh áp dụng cho **mọi bộ**, không chỉ bộ tải lên:

```bash
cd redraw && npm install && npm run models   # chỉ lệnh này tải model (khoảng 160 MB), ứng dụng không tự tải
cd .. && python -m src.web                   # tự khởi động sidecar và tắt nó khi thoát (nếu tiến trình Python bị ép tắt, tiến trình node có thể vẫn chạy ở cổng 8788)
```

- Thiếu Node hoặc model thì web vẫn chạy và chế độ đọc tiếng Nhật có sẵn vẫn dùng được; các chức năng cần sidecar báo "Chưa cài OCR/vẽ lại: chạy npm run models trong redraw/".
- Sidecar đang chạy sẵn thì phải khởi động lại sau `npm run models` hoặc sau khi mã trong `redraw/` thay đổi: ứng dụng dùng lại tiến trình đang nghe ở cổng 8788.
- Đoán người nói cần `MVP_VISION_API_BASE`, `MVP_VISION_API_KEY`, `MVP_VISION_MODEL` trong `.env` (model đọc được ảnh; `setup.bat` ghi ba dòng này khi chọn model đọc ảnh cục bộ, hoặc dùng khoá OpenRouter). Thiếu thì vẫn upload được, nhưng bộ không có người nói và dòng cảnh báo hiện ở thanh bên. Điền xong thì xoá bộ đó và tải lên lại. `REDRAW_URL` (mặc định `http://127.0.0.1:8788`) là địa chỉ sidecar. Xem `.env.example`.
- Trang đã xoá chữ Nhật được lưu ở `results/redraw_cache/` (git bỏ qua, trừ cache demo đã commit sẵn): mở lại, tải lại trang hay khởi động lại app đều không phải chờ.
- Xoá chữ Nhật trên card rời (Windows): chọn card đồ hoạ ở câu hỏi cuối của `setup.bat` (hoặc thêm `INPAINT_DEVICE=dml` vào `.env`) rồi khởi động lại app và sidecar. Trên RTX 3070 Laptop, mỗi trang mất 1,5-1,9 giây thay vì 8-16 giây trên CPU.
- Đọc chữ (OCR) cũng chạy trên card khi có `INPAINT_DEVICE=dml`; chỉ cần `OCR_DEVICE` (`dml` hoặc `cpu`) khi muốn khác. Trên RTX 3070 Laptop, đọc chữ 40 trang mất 52 giây thay vì khoảng 160 giây; 540/554 câu giống hệt bản đọc bằng CPU.

Ghi công:

- Baberu OCR (Apache-2.0). Trained with the Manga109-s dataset (courtesy of the authors; http://www.manga109.org)
- Comic text and bubble detector (ogkalu, Apache-2.0)
- MI-GAN (Picsart, MIT)
- Patrick Hand font (OFL)

### Local AI: dịch trên máy, chỉ fallback API ngoài khi rớt cổng chất lượng

Model cục bộ (Ollama, Qwen2.5) phục vụ mọi câu; API ngoài chỉ bị tính tiền khi
model nhỏ vi phạm một trong 7 kiểm tra (sót chữ Nhật, thiếu bong bóng, tràn
bong bóng, sai glossary…). Từ 3/12 kiểm tra tên riêng hoạt động thật (trước đó đọc nhầm trường, không bao giờ chạy): khoảng 11% số lượt gọi bị đánh rớt vì lý do này hoặc lý do khác, nên khi bật API ngoài sẽ tốn thêm tiền. Đo benchmark thì chạy gateway với `--no-external`. Gateway nói giao thức OpenAI nên MVP không sửa code.

```bash
./scripts/setup_local_ai.sh     # lần đầu: cài Ollama + model (~1.9GB) + deps
python3 -m src.localai          # terminal 1: gateway :8001
python3 -m src.cli --mode local # terminal 2: MVP qua Local AI
```

LM Studio: nạp model với context length ít nhất 16384. Các luồng chạy song song chia nhau context, nên `qwen/qwen3-vl-8b` ở mặc định 10240 báo "Context size has been exceeded" ở trang dài và gateway trả 503.

### Kiểm tra tự động (CI)

`.github/workflows/ci.yml` chạy trên mọi pull request và trên `main` sau khi gộp:

| Job | Chạy |
|---|---|
| `python` | `pytest` |
| `web` | lint, test, build, và so `src/web/static/` với bản vừa build |
| `redraw` | typecheck, test (không cần model) |

- Sửa gì trong `web/` hoặc `redraw/packages/` thì chạy `cd web && npm run build` rồi commit luôn `src/web/static/`, nếu không job `web` báo đỏ.
- CI chỉ báo xanh hay đỏ, **không chặn được nút Merge** (repo private gói miễn phí không đặt được required checks). Đừng gộp khi còn đỏ.

### Cấu trúc

```
src/
  web/                  # FastAPI (python -m src.web): API, upload, gọi sidecar; static/ là bản build giao diện
  chapter.py            # ChapterRunner: điều phối Tier 1->4 -> dịch -> guardrails
  cli.py                # chạy offline/toàn chapter, xuất results JSON (--mode offline|live|local)
  data_model.py         # dataclass dùng chung
  metrics.py            # Kendall τ, pronoun C0/C1, guardrail, flashback P/R/F1, p50/p95
  guardrails.py         # Bước 7: độ dài / glossary / nhất quán đại từ / chữ Nhật còn sót
  tiers/
    t1_layout.py        # thứ tự đọc: phân cụm panel + RTL (τ = 0.94 trên 10 trang)
    t2_speaker.py       # người nói: annotation + rule Yakuwarigo (bằng chứng giới tính)
    t3_drpg.py          # DRPG + đóng băng hồi tưởng + push/pop ngăn xếp ngữ cảnh
    t4_buffer.py        # FIFO k + tóm tắt dài hạn + truy xuất đồ thị con
    gutter.py           # bộ dò gutter A+C + cue lời thoại thời gian
    flashback_score.py  # Thuật toán 1: điểm vào/ra hồi tưởng (đã tinh chỉnh 12/2026, xem official docs/Flashback_Algorithm_Changes.pdf)
  mt/
    translate_mock.py   # offline-deterministic (gold + giả lập C0)
    translate_api.py    # adapter API tương thích OpenAI (đọc .env)
    cache.py            # cache đĩa theo trang, sao lưu bản cũ khi dịch lại, hủy trang đang dịch
    speakers.py         # model đọc ảnh đoán người nói cho trang tải lên (MVP_VISION_*)
  localai/              # Local AI Gateway: local-first + fallback + train LoRA
    gateway.py          #   server FastAPI tương thích OpenAI (:8001)
    router.py           #   định tuyến local → quality gate → API ngoài
    quality.py          #   7 kiểm tra chất lượng bản dịch
    train/build_dataset.py  # sinh dữ liệu LoRA TÁI DÙNG prompt pipeline thật
web/                    # mã giao diện React + TypeScript (Vite)
redraw/                 # sidecar Node: tìm bong bóng, OCR, xoá chữ Nhật, vẽ chữ Việt
.github/workflows/      # CI
dataset/
  Manga109/             # images/, annotations/, flashback_gold.json, annotations_mvp.json (chương Nyan gán tay)
  openmantra/           # ảnh + annotation OpenMantra, address_gold.json, address_names.json
  lora/                 # dữ liệu huấn luyện sinh từ build_dataset.py
tests/                  # pytest (không cần model hay mạng); test giao diện ở web/src/, sidecar ở redraw/
results/                # báo cáo chạy CLI (mvp_offline_run.json, localai_gateway_log.jsonl)
  cache/                #   câu trả lời của mô hình, tên tệp <mã trang>__<băm>.json (git bỏ qua, trừ cache demo đã commit sẵn)
  cache_backup/<giờ>/   #   câu trả lời cũ bị thay khi bấm "Dịch lại" (git bỏ qua)
official docs/mvp_finetune_log.md  # nhật ký chi tiết mọi finetune/tinh chỉnh từ công cụ có sẵn
scripts/build_annotations.py  # cũ: dựng annotations_mvp.json từ nhãn trang MN109-01..10, KHÔNG chạy được trên flashback_gold.json hiện tại
scripts/setup_local_ai.sh     # cài Ollama + model (lần đầu)
scripts/train_lora.sh         # LoRA mlx-lm + fuse (Apple Silicon)
```

### Minh bạch về mức hiện thực

- Với các bộ có sẵn, Tier 1-2 dùng annotation thay mô hình thị giác (quyết định
  scoping Plan C); trọng tâm AI nằm ở Tier 3-4 + prompt dịch. Chỉ bộ tải lên mới
  dùng OCR và model đọc ảnh.
- Không fine-tune trọng số mô hình nào trong MVP: chi tiết đầy đủ trong
  `official docs/mvp_finetune_log.md` (kể cả mọi tham số đã tinh chỉnh và số đo trước/sau).

---

## Quản lý xưng hô & Hồi tưởng (Address Terms & Flashbacks MVP)

Hai lệnh chính:

```bash
# 1) Đánh giá đa trục 3 cấu hình trên 2 chương (demo & nyan)
.venv/Scripts/python scripts/address_flashback_eval.py

# 2) Chạy pipeline CLI trên chương demo (Kenta)
.venv/Scripts/python -m src.cli --annotations dataset/demo_flashback/annotations.json --out results/demo_run.json
```
