#set page(paper: "a4", margin: (x: 2.2cm, y: 2.2cm),
  footer: context [#set text(size: 9pt, fill: rgb("#555555")); Flashback algorithm: what changed #h(1fr) #counter(page).display()])
#set text(font: ("Libertinus Serif", "Yu Gothic"), size: 11pt, lang: "en")
#set par(justify: true, leading: 0.65em, spacing: 0.9em)
#let accent = rgb("#2F5F7A")
#let tint = rgb("#E3EBF0")
#let muted = rgb("#555555")
#let warn = rgb("#9A3B2C")
#show heading.where(level: 1): it => { v(0.8em); text(size: 15pt, weight: "bold", fill: accent, it.body); v(-0.5em); line(length: 100%, stroke: 0.8pt + accent); v(0.2em) }
#show heading.where(level: 2): it => block(above: 1em, below: 0.5em, text(size: 12pt, weight: "bold", fill: accent, it.body))
#show table: set par(justify: false)
#set table(stroke: 0.5pt + rgb("#BBBBBB"), inset: 5pt)
#show table.cell.where(y: 0): set text(weight: "bold")
#let ja(t) = text(font: "Yu Gothic", t)
#let note(body) = block(fill: tint, inset: 9pt, radius: 4pt, width: 100%, body)
#let code(t) = text(font: "Consolas", size: 9.5pt, t)

#align(center)[
  #text(size: 20pt, weight: "bold", fill: accent)[Algorithm 1 (flashback detection):\ what changed after tuning]
  #v(0.3em)
  #text(fill: muted)[Group Generation of Miracles · 1 December 2026]
]
#v(0.6em)

#note[*In short.* Two rule changes, tuned on the 200 labelled Manga109 pages, cut pages wrongly marked as flashback from *67 to 16*. Precision rose from *0.33 to 0.65*, recall fell from *0.60 to 0.55*, F1 rose from *0.43 to 0.59*. The dark-gutter detector, the thresholds (3 to enter, 3 to exit), the two-page grace and the ledger push/pop are unchanged.]

= 1. The algorithm before this change

The proposal listed initial weights "to be tuned on 200 hand-labelled pages": dark gutter +2, address terms that clash with the ledger +1, a past word only in a speech bubble on a white page −2, enter at 3 points. The implementation (#code("src/tiers/flashback_score.py"), November 2026) added the narration signal and an exit score:

#table(columns: (auto, 1fr, auto), align: (left, left, center),
  [Step], [Signal], [Points],
  [Enter], [dark border and dark gutters on the page], [+2],
  [Enter], [past word in a narration box (any of 13 patterns: #ja[十年前], #ja[数年前], #ja[当時], #ja[昔], #ja[あの日], #ja[その日], #ja[思い出], #ja[かつて]...)], [+3],
  [Enter], [past word only in speech, white page], [−2],
  [Enter], [no past word anywhere on the page], [−1],
  [Enter], [a pair's address terms clash with the ledger], [+1],
  [Exit], [white page after entering on a dark one], [+2],
  [Exit], [present word in narration (#ja[現在], #ja[今では], #ja[あれから]...)], [+3],
  [Exit], [a pair uses its present-day address terms], [+1],
  [Exit], [no flashback evidence for more than 2 pages (grace)], [leave],
)
Enter at 3 points or more, exit at 3 points or more. While in a flashback, the present ledger is frozen (PUSH) and restored on exit (POP).

= 2. What went wrong on the 200 labelled pages

Run offline over the flashback gold set (5 series × 40 pages, 55 flashback pages after the December label fixes), the old rules marked *67 of 145 present-day pages* as flashback (precision 0.33). Two causes, found by reading every wrong page:

+ *Vague past words in narration.* Any past word in narration was worth +3, enough to enter on its own. But a narrator in the present uses vague words all the time: #ja[昔──] ("long ago") opening a legend in _YumeNoKayoiji_, #ja[むかしむかしのおはなしです] ("a once-upon-a-time tale") in _Hamlet_, #ja[あの日以来] ("since that day") and #ja[その日は千葉で1泊] (a travel diary) in _PrismHeart_. The true flashbacks mostly name the distance in time: #ja[七年前――], #ja[三年前の秋], #ja[今から一年前の夏], #ja[当時]. YumeNoKayoiji has no flashback page at all and had 29 false ones.
+ *No way out after a dark page.* A flashback entered on a dark page left only when a white page scored 3, but "white page" alone was worth 2. In _Hamlet_ a dark page with #ja[昔] in its narration (p. 56, labelled present) opened a "flashback" that lasted to p. 166: each white page scored only 2 toward the exit, and most later pages had a past word in some box, which holds the grace open.

= 3. The changes

#table(columns: (auto, 1fr, auto, auto), align: (left, left, center, center),
  [Step], [Signal], [Before], [Now],
  [Enter], [narration names a distance in time: #ja[〜年前] (any number, also #ja[数年前], #ja[多年前]) or #ja[当時]], [+3], [+3],
  [Enter], [narration has only a vague past word: #ja[昔], #ja[むかし], #ja[あの日], #ja[その日], #ja[あの頃], #ja[思い出], #ja[かつて], #ja[子供の頃]...], [+3], [*+2*],
  [Exit], [white page with no past word in any box (new; mirrors the −1 on entry)], [—], [*+1*],
)

- A vague word now needs one more signal to enter: a dark page (2 + 2 = 4) or an address-term clash (2 + 1 = 3). When a page has both kinds, the explicit one counts.
- A flashback that started on a dark page now ends on the first white page with no past word (2 + 1 = 3). A white page that still mentions the past keeps it open, and the two-page grace still applies.
- New signal names in the event trace: #code("narration_lookback_vague:<bubble>:<word>") and #code("no_lookback").
- Code: #code("src/tiers/flashback_score.py") (#code("W_NARRATION_LOOKBACK_VAGUE"), #code("EXPLICIT_LOOKBACK"), #code("W_EXIT_NO_LOOKBACK")). Tests: #code("tests/test_flashback_score.py"), 4 new.

= 4. Results

Offline run (no translation model needed), dark-gutter detector on the real page images, narration and speakers from the labels.

#table(columns: (1fr, auto, auto, auto, auto, auto, auto), align: (left, center, center, center, center, center, center),
  table.header([Series (flashback pages)], [P before], [P now], [R before], [R now], [False alarms before], [now]),
  [BurariTessenTorimonocho (16)], [1.00], [1.00], [0.44], [0.44], [0], [0],
  [Hamlet (6)], [0.10], [0.00], [0.33], [0.00], [19], [2],
  [PrismHeart (3)], [0.17], [0.22], [1.00], [0.67], [15], [7],
  [UchiNoNyan'sDiary (30)], [0.84], [0.91], [0.70], [0.70], [4], [2],
  [YumeNoKayoiji (0)], [0.00], [0.00], [—], [—], [29], [5],
  [*All 200 pages (55)*], [*0.33*], [*0.65*], [*0.60*], [*0.55*], [*67*], [*16*],
)
F1 over all pages: 0.43 before, 0.59 now. "—": no flashback page, so recall is undefined.

== Each change on its own, and what we did not adopt

#table(columns: (1fr, auto, auto, auto, auto), align: (left, center, center, center, center),
  [Rules], [Precision], [Recall], [F1], [False alarms],
  [Before], [0.33], [0.60], [0.43], [67],
  [Vague narration word +2 only], [0.49], [0.58], [0.53], [33],
  [Exit +1 for no past word only], [0.34], [0.60], [0.43], [65],
  [*Both (adopted)*], [*0.65*], [*0.55*], [*0.59*], [*16*],
  [Both, grace 3 pages (not adopted)], [0.65], [0.58], [0.62], [17],
  [Both, only narration or dark pages hold the grace (not adopted)], [0.74], [0.47], [0.58], [9],
)
We kept the two-page grace from the proposal: three pages gains 2 true pages on this set, within noise. Letting only narration or dark pages hold a flashback open removes 7 more false alarms but loses 4 true pages of the BurariTessen childhood arc, whose flashback pages mention the past only in speech.

== How far to trust these numbers

- *Tuned and measured on the same 200 pages.* We read the wrong pages before choosing the rules. As a check, we picked the best of 24 rule settings on four series and scored the fifth, for each series in turn: overall precision 0.47, recall 0.55, F1 0.50. That is lower than 0.59, so part of the gain is fitted to this set. Every one of the five rounds chose the vague-word change, the main one.
- *Labels.* Narration and #code("time") labels on the Manga109 pages were drafted by an AI and checked by one team member; page labels were corrected in December (15 _Hamlet_ pages to present, 4 _BurariTessen_ pages to flashback).
- *Recall is limited by the cues.* 20 of the 25 missed flashback pages have neither a dark gutter nor a past word in narration, so these rules cannot find them. _Hamlet_ now finds none of its 6 flashback pages.
- *Sampled pages.* Each series is 40 sampled pages, not a whole volume, so "the next page" can be several pages later in the book.
- *OpenMantra.* The OpenMantra address set has 22 rows labelled #code("time: flashback") (balloon_dream, boureisougi, rasetugari). Algorithm 1 marks none of those pages as flashback, so the present-day ledger is used there. In the live runs (1 December 2026) the ledger picked an accepted address term on 13.6% of these rows against 27.3% without it with the model's reasoning on, and 40.9% against 54.5% with it off; on present-day rows the ledger wins (46.7% against 2.6%, and 42.1% against 17.8%). In the final deepseek run (5 December 2026, reasoning off) the ledger picked an accepted term on 68.2% of these rows against 27.3% without it, and on present-day rows 43.5% against 8.4%; of the 22 rows that is 15 and 6 lines, and no flashback page was detected, so this is not evidence of flashback isolation either. Flashback isolation is therefore not yet shown on OpenMantra.
- *A vision model as one more signal (tried, not adopted).* We asked `qwen/qwen3-vl-4b` (run locally) whether each of the 200 pages is a flashback, giving it the page image and its text. Alone it found 47 of the 55 flashback pages but also flagged 90 of the 145 present pages (precision 0.34). Added to the score with weight 1 to 3 on entry and 0 to 2 on exit, F1 fell from 0.59 to between 0.49 and 0.51 in every setting, and its stated confidence (almost always 0.95) did not separate right from wrong answers. A stronger vision model may do better; it was not tested because the API key had no credit left.
- The two hand-built demo chapters (#code("dataset/demo_flashback"), the Nyan chapter) still score flashback F1 1.0 with the new rules.

= 5. Reproduce

#code("python -m pytest tests/test_flashback_score.py") checks the rules. The numbers come from running #code("ChapterRunner") over the series written by #code("src/benchmark_chapters.export_series(\"dataset/Manga109/flashback_gold.json\", ...)") and reading #code("summarize_run(...)[\"flashback_detection\"]")#[.] In the web app, the Metrics view of each Manga109 series shows the same precision, recall and F1 once the series is translated.
