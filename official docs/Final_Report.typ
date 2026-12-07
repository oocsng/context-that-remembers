#import "@preview/fletcher:0.5.8": diagram, node, edge

#let accent = rgb("#2F5F7A")
#let tint = rgb("#E3EBF0")
#let muted = rgb("#555555")
#let warn = rgb("#9A3B2C")

#set document(title: "Context that remembers: final report")
#set page(paper: "a4", margin: (x: 2.2cm, y: 2.2cm))
#set text(font: ("Libertinus Serif", "Yu Gothic"), size: 11pt, lang: "en")
#set par(justify: true, leading: 0.65em, spacing: 0.9em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => block(above: 1.4em, below: 0.9em, width: 100%, stroke: (bottom: 0.8pt + accent), inset: (bottom: 5pt), text(size: 15pt, weight: "bold", fill: accent, it))
#show heading.where(level: 2): it => block(above: 1.1em, below: 0.6em, text(size: 12pt, weight: "bold", fill: accent, it))
#show table: set par(justify: false)
#set table(stroke: 0.5pt + rgb("#BBBBBB"), inset: 5pt)
#show table.cell.where(y: 0): set text(weight: "bold")
#show figure.where(kind: table): set figure.caption(position: top)
#show figure: set block(breakable: false, above: 1.1em, below: 1.1em)
#show figure.caption: set text(size: 9.5pt, fill: muted)
#show raw: set text(font: ("Consolas", "DejaVu Sans Mono"), size: 9pt)
#show raw.where(block: true): it => block(fill: luma(246), inset: 9pt, radius: 4pt, width: 100%, breakable: false, align(left, it))
#let ja(t) = text(font: "Yu Gothic", lang: "ja", t)
#let note(body) = block(fill: tint, inset: 9pt, radius: 4pt, width: 100%, body)
#let tname(s) = text(size: 7.5pt, font: ("Consolas", "DejaVu Sans Mono"), s.replace("_", "_\u{200B}"))
#let todo(body) = block(stroke: 1pt + warn, inset: 9pt, radius: 4pt, width: 100%)[#text(fill: warn, weight: "bold")[TODO (team):] #body]

// ---------- result charts ----------
#let s1 = rgb("#257de0")
#let s2 = rgb("#f47230")
#let swatch(c, t) = box(width: 8pt, height: 8pt, fill: c, radius: 1pt) + h(4pt) + t + h(14pt)
#let bar(w, c) = box(width: w, height: 8pt, fill: c, radius: (right: 3pt))
#let barline(v, c) = bar(v * 0.08cm, c) + h(4pt) + text(size: 8.5pt)[#{ let s = str(v); if s.contains(".") { s } else { s + ".0" } }%]
#let pair(a, b) = stack(spacing: 2pt, barline(a, s1), barline(b, s2))
#let s1l = rgb("#bcd8f7")
#let seg(n, c) = if n > 0 { (box(width: n * 0.2cm, height: 11pt, fill: c),) } else { () }
#let truth(found, missed) = box(stack(dir: ltr, ..seg(found, s1), ..seg(missed, s1l))) + h(5pt) + text(size: 8.5pt, if found + missed == 0 [none] else [#found of #(found + missed) found])
#let false-bar(n) = box(stack(dir: ltr, ..seg(n, s2))) + h(5pt) + text(size: 8.5pt)[#n]
#let chart(legend, ..rows) = {
  set par(justify: false)
  set text(size: 9.5pt)
  align(left, stack(spacing: 8pt, legend, grid(columns: (5.6cm, 1fr), row-gutter: 9pt, align: (right + horizon, left + horizon), column-gutter: 7pt, ..rows)))
}

// ---------- title page ----------
#align(center)[
  #v(2.5cm)
  #text(fill: muted)[CSC10014 Computational Thinking · Final project report]
  #v(1cm)
  #text(size: 24pt, weight: "bold", fill: accent)[Context that remembers]
  #v(0.4em)
  #text(size: 14pt)[Address terms and flashbacks in Japanese-Vietnamese manga translation]
  #v(1.6cm)
  Instructor: Le Trung Hoang, PhD
  #v(0.6cm)
  Group 2, "Generation of Miracles"
  #v(0.4cm)
  #table(columns: (auto, auto), align: (left, left),
    [Student ID], [Name],
    [25127452], [Châu Tiến Phát],
    [25127317], [Ao Trường Giang],
    [25127077], [Hồ Anh Khoa],
    [25127198], [Lê Nhật Huy],
    [25127429], [Nguyễn Minh Nghĩa],
  )
  #v(1fr)
  December 2026
]
#pagebreak()

#set page(numbering: "1")
#counter(page).update(1)

#heading(level: 1, numbering: none, outlined: false)[Abstract]

Japanese manga dialogue often leaves out who is speaking to whom. Vietnamese needs a pair of address terms that depends on that relationship. Flashbacks add a second difficulty, because two characters may have addressed each other differently in the past. This report applies the seven problem-solving steps of CSC10014 to both problems.

The design keeps a directed ledger of address pairs, one for each speaker and listener, and scores every page to decide when a flashback starts and ends. During a flashback the present ledger is set aside and a temporary one is used. The system is implemented in Python with a web reader.

Main results:

- *Flashback detection*, on 200 hand-labelled Manga109 two-page spreads: precision 0.47, recall 0.55 and F1 0.50 under leave-one-series-out tuning (0.65, 0.55 and 0.59 on the pages it was tuned on). The held-out figure is likely still optimistic.
- *Address terms*, on 673 OpenMantra lines with speaker and listener taken from the labels: an accepted term appears in 44.3% of translations when the model receives the ledger, and in 9.1% when the earlier context is removed and the model is told to use the neutral pair. The ledger is filled mainly from character tables drafted by an AI assistant and approved by team members.

We report where the method fails and what these measurements do not cover.

#pagebreak()

#outline(title: [Contents], depth: 2, indent: auto)
#pagebreak()

= Problem analysis

== Motivation

A manga page carries much of its meaning in the picture: who speaks, to whom, and when. A bubble holds only a few words, and Japanese often omits the pronoun. Yoshimoto @yoshimoto studied zero pronouns in 94 sentences of simulated typed dialogue (not manga) and found that 51 of the 53 personal pronouns in the English translation corresponded to zero pronouns in the Japanese. In Vietnamese, by contrast, a speaker usually refers to themself and to the listener with terms that encode age, kinship, rank and closeness, and the pair from A to B differs from the pair from B to A.

@tab-example shows one Japanese sentence that needs three different Vietnamese lines. In this report a pair is written as self/listener, for example tớ/cậu.

#figure(
  table(columns: (1fr, 1fr), align: left,
    [Speaker and listener], [Natural Vietnamese for #ja[私はここで待っているよ。] ("I will wait here.")],
    [Mother to her 8-year-old daughter], [Mẹ ở đây chờ con.],
    [Boyfriend to girlfriend], [Anh ở đây chờ em.],
    [Girlfriend to boyfriend], [Em ở đây chờ anh.],
  ),
  caption: [One source sentence, three address pairs. The Vietnamese lines are illustrations written by the team, not system output.],
) <tab-example>

In the pilot for our proposal, the sentence-level translator NLLB-200 returned the same line, "Tôi sẽ đợi ở đây.", for all three relationships. The same pilot rendered an elder sister as a younger sister and lost a character's name. The pilot used 24 simulated situations written with AI help and was reviewed qualitatively without an independent rater, so it shows that these errors occur and says nothing about how often.

The consequence for a reader is that a wrong pair changes the relationship the story describes. A teacher and a student speak as thầy/em, while two childhood classmates speak as tớ/cậu. If a translator carries the present pair into a scene from ten years earlier, the page says something false about the past.

== Stakeholders

- Readers of Vietnamese manga translations, who need relationships to stay consistent from page to page.
- Translators and localizers, who want a first draft they can inspect, correct and lock.
- Authors and publishers, whose characterization is partly carried by how characters address each other.
- The team and course staff, who need results that can be checked and reproduced.

== Problem statements

=== Address terms

Given a line of Japanese dialogue that may omit both subject and object, determine who is speaking to whom and choose the Vietnamese pair that fits their relationship, consistently across the whole series. When the identity of a character is deliberately hidden by the author, the system should not guess it.

=== Flashbacks

Given the pages of a chapter in order, detect where the story moves into the past and where it returns, and keep the address pairs of each time period apart.

The second problem sets the context for the first: the system must know when a scene takes place before it can decide how two characters address each other in it.

== Input, output and constraints

#figure(
  table(columns: (1fr, 1fr), align: left,
    [Input], [Output],
    [Page image], [Scene label: present or flashback],
    [Bubble positions and shapes], [Who speaks to whom],
    [Japanese text from existing OCR], [Vietnamese address pair],
    [Character table with address rules], [Translated line, flagged "Needs Review" when unsure],
  ),
  caption: [Input and output defined in the proposal.],
) <tab-io>

In the evaluated configuration, bubble positions, Japanese text, speaker and listener are all read from dataset annotations. The system does not predict them.

The project worked under these constraints. The scope is address terms, flashback isolation and a reader lock. Training OCR models and professional typesetting are outside it, and existing components are reused for OCR and text removal. No Vietnamese address labels or flashback labels existed, so the team had to label its own evaluation data. Analysis runs on a consumer CPU, while translation calls a third-party language model. The datasets restrict how page images may be used.

== What we measure

The proposal's evaluation plan listed five things to measure: correct address terms, names and titles kept, consistent address across lines, flashback precision and recall on 200 hand-labelled pages, and the effort a reader spends editing. We also check whether lines fit their bubbles and read naturally. @tab-summary in Section 7 collects the results. The input and output specification also set numeric goals for address terms, flashbacks and bubble fit; they were chosen without a measured baseline, and none is met.

== Related work

Hinami et al. @hinami built a fully automated manga translation system that uses information from the page image and released the OpenMantra evaluation set. Kaino et al. @kaino showed that context longer than a single speech bubble helps with omitted subjects in Japanese-English manga translation, and Lippmann et al. @lippmann studied which kinds of context help multimodal language models translate manga. Manga109 @manga109 provides page images with text and panel annotations, and Manga109Dialog @dialog adds speaker annotations. Kinsui's work on role language @kinsui describes how Japanese fiction signals a character's age, gender and social type through word choice. In our limited search, which was not a systematic review, we found no work that evaluates Vietnamese address pairs or the separation of flashback context.

= Decomposition

Computational thinking, in Wing's description @wing and in the course textbook @dejesus, starts by breaking a problem into parts that can be solved and checked separately. We split the task along the questions that must be answered before a line can be translated. @tab-modules lists the parts and the module that implements each one. Each module takes the output of earlier ones through a defined interface, so it can be tested and replaced separately.

#figure(
  table(columns: (1.5fr, 1.6fr, 1.4fr), align: left,
    [Question], [Part], [Module],
    [In what order are bubbles read?], [Panel-first, right-to-left ordering], [#raw("tiers/t1_layout.py")],
    [Who speaks to whom?], [Speaker and listener assignment], [#raw("tiers/t2_speaker.py")],
    [What does the line itself reveal?], [Address and role cues], [#raw("tiers/address_cues.py")],
    [Is the page in the past?], [Dark-gutter detector and flashback score], [#raw("tiers/gutter.py"), #raw("tiers/flashback_score.py")],
    [What is known about this pair?], [Address ledger with push and pop], [#raw("tiers/t3_drpg.py")],
    [Which pair should be used?], [Address resolver], [#raw("tiers/address_mapper.py")],
    [What context does the translator need?], [Recent lines and summary], [#raw("tiers/t4_buffer.py")],
    [What is the Vietnamese line?], [Constrained translation], [#raw("mt/translate_api.py")],
    [Is the output usable?], [Length, glossary, pronoun and leftover-Japanese checks], [#raw("guardrails.py")],
  ),
  caption: [Decomposition of the problem into modules under #raw("src/"). One class, #raw("ChapterRunner"), calls them page by page.],
) <tab-modules>

The order matters most between time and address: the flashback state is decided before any pair is chosen, so a pair is always looked up in the ledger of the correct time period. The proposal also gave a practical reason to avoid asking one model to do everything. In a single run on 8 hand-made pages, a small language model did not label the return to the present in either of 2 cases, and its output format failed once (8 of 8 correct, then 7 of 8) after earlier pages were added to its input.

The implementation differs from the proposal's five stages in two places. The first stage, which dropped covers, blank pages and sound effects, was not built as a separate step; the evaluation sets supply selected pages and text boxes. Speaker assignment reads the dataset annotations in place of a model that follows bubble tails.

= Pattern recognition and abstraction

== Patterns that signal a flashback

Authors mark a move into the past both visually and in words. A dark page surround and dark gutters between panels are one drawing convention for memories. Narration boxes may name a time (#ja[十年前], "ten years ago") or use vaguer past words (#ja[昔], "long ago"). Neither signal is reliable alone, which led to three working hypotheses in the proposal:

- A dark surround together with "ten years ago" indicates a flashback.
- "When I was a child" inside a speech bubble on a white page is usually a story told in the present.
- A dark background during something like a power cut shows night, not the past.

For the visual part, the proposal measured how well a simple test finds dark page surrounds on Manga109 and obtained F1 0.68, against a reference derived from panel boxes. This measures detection of dark surrounds only. It is not a flashback score.

== Patterns that signal a relationship

Japanese leaves other traces of the relationship even when pronouns are absent: kinship words used as names, titles, honorific suffixes, polite verb forms, rough or casual sentence endings, and role language @kinsui. The system extracts these cues with regular expressions and maps the strongest ones to default Vietnamese pairs (@tab-cues).

#figure(
  table(columns: (1.6fr, 1.6fr, 1.2fr), align: left,
    [Japanese cue], [Meaning], [Default pair],
    [#ja[お姉ちゃん] / #ja[お兄ちゃん]], [elder sister / elder brother], [em/chị, em/anh],
    [#ja[お母さん] / #ja[お父さん]], [mother / father], [con/mẹ, con/bố],
    [#ja[先生] / #ja[先輩]], [teacher / senior], [em/thầy or cô, em/anh or chị],
    [#ja[部長], #ja[社長]], [department head, company president], [tôi/trưởng phòng, tôi/giám đốc],
    [#ja[です], #ja[ます]], [polite speech], [tôi/anh or chị],
    [rough speech, for example #ja[ぜ]], [rough, between peers], [tao/mày],
    [casual speech or a name with suffix], [casual, between peers], [tớ/cậu],
  ),
  caption: [Cues and default pairs. These are defaults that context and the character table override.],
) <tab-cues>

== What is kept and what is discarded

A page is millions of pixels, but choosing an address pair needs very little of it. The central data structure is a directed relational pronoun graph (called the ledger in this report). Its nodes are characters, with gender recorded only when there is evidence for it. Each directed edge from a speaker to a listener holds:

- the speaker's self term and the term for the listener,
- the time period the pair belongs to,
- a confidence value, and
- the evidence that supports it, such as a page and bubble.

Line art, fonts, furigana and faces are discarded. "Unknown" is a valid value: the system records no pair when it cannot justify one. @lst-edge shows an entry from the team's character table.

#figure(
  [#raw(block: true, lang: "json", "{\"speaker\": \"Siora\", \"addressee\": \"Lene\",\n \"self\": \"em\", \"target\": \"chị\",\n \"politeness\": \"nhỏ tuổi hơn, lịch sự, biết ơn\",\n \"time\": \"present\"}")],
  caption: [One directed relation (abridged) from #raw("dataset/openmantra/characters.json"). The reverse direction is a separate entry with chị/em.],
  kind: raw,
) <lst-edge>

The proposal intended to discard the text of earlier pages. The implementation keeps a first-in, first-out buffer of 12 recent lines and a short rule-based summary, because the translator needs some continuity that the ledger alone does not carry.

= Algorithm design

== Flashback score

Each page gets two image measurements on a copy reduced to at most 500 by 500 pixels. _A_ is the share of dark pixels in a ring covering the outer 4% of the page. _C_ is the share of dark area among the uniform horizontal and vertical bands that separate panels. The page has a dark gutter when _A_ is above 0.30 and _C_ is above 0.50.

Outside a flashback the system computes an entry score, and inside one it computes an exit score (@tab-weights). A dark gutter alone scores 2 and the threshold is 3, so darkness by itself never starts a flashback.

#figure(
  table(columns: (auto, 1fr, auto), align: (left, left, center),
    [Score], [Signal], [Points],
    [Entry], [Dark gutter], [+2],
    [Entry], [Narration names a distance in time (a number of years ago, or #ja[当時])], [+3],
    [Entry], [Narration has only a vague past word], [+2],
    [Entry], [Past word only in speech, page without dark gutter], [−2],
    [Entry], [No past word anywhere on the page], [−1],
    [Entry], [A line's address terms clash with the ledger], [+1],
    [Exit], [Page without dark gutter, after entering on a dark one], [+2],
    [Exit], [Present-time word in narration], [+3],
    [Exit], [Page without dark gutter and without past words], [+1],
    [Exit], [A line uses the pair's present-day terms], [+1],
  ),
  caption: [Current signals and weights. Both thresholds are 3 points.],
) <tab-weights>

A flashback also ends, whatever the exit score, once more than two consecutive pages show neither a dark gutter nor a past word.

The weights changed once, after the 200 labelled pages were run. The proposal had one narration weight of +3 for any past word. A narrator who comments on the present or tells a legend also uses vague words, so vague words were lowered to +2, and a page without a dark gutter or any past word was given +1 toward the exit, mirroring the −1 it already had on entry. Section 7 reports both versions. The proposal's visual signal also covered tone changes, which are not implemented. @alg-flashback gives the whole procedure.

#figure(
  kind: "algorithm", supplement: [Algorithm],
  ```text
  Input:  pages in reading order; for each page its image, its bubbles
          (Japanese text, narration or speech) and speaker -> listener
  State:  in_flashback = false, entered_dark = false, quiet = 0

  dark_gutter(image):
    g = image in grayscale, shrunk to fit 500 x 500 pixels
    A = share of pixels darker than 100 in the ring of the outer 4%
    inside the ring, label every row and every column of g:
        D if >= 90% of it is dark, W if >= 90% is white (>= 200), else C
    bands = runs of D or W, at least 1% long, with C on both sides
    C = area of D bands / area of all bands   (0 if there is no band)
    return A > 0.30 and C > 0.50

  entry_score(page, dark):
    s = 0
    if dark:                                                 s += 2
    if a narration box names a distance in time (N年前, 当時): s += 3
    elif a narration box has only a vague past word (昔, あの日): s += 2
    elif a speech bubble has a past word and not dark:       s -= 2
    if no bubble on the page has a past word:                s -= 1
    if a line's address words share none with the ledger's
       words for that speaker -> listener:                   s += 1
    return s

  exit_score(page, dark):
    s = 0
    if entered_dark and not dark:                            s += 2
    if a narration box has a present word (現在, 今では):    s += 3
    if not dark and no bubble has a past word:               s += 1
    if a line uses a word of the present ledger for its pair: s += 1
    return s

  for each page:
    dark = dark_gutter(page.image)
    if not in_flashback:
        if entry_score(page, dark) >= 3:
            PUSH(page)                                 // Algorithm 2
            in_flashback = true; entered_dark = dark; quiet = 0
    else:
        if dark or some bubble has a past word: quiet = 0
        else:                                   quiet = quiet + 1
        if exit_score(page, dark) >= 3 or quiet > 2:
            POP(page)                                  // Algorithm 2
            in_flashback = false; quiet = 0
    label the page "flashback" if in_flashback, else "present"
  ```,
  caption: [Flashback score and the page loop. Each signal is counted at most once per page.],
) <alg-flashback>

== Saving and restoring the ledger

Flashbacks are handled as a stack. On entry (push), the present ledger is stored unchanged and a temporary ledger is opened, seeded only with relations that the character table marks as belonging to the past or to any time. On exit (pop), the temporary ledger is discarded and the stored one is restored. Recent lines from the flashback are also removed from the buffer, so they cannot influence the translation of later pages. Moving to another series resets all memory (@alg-stack).

#figure(
  kind: "algorithm", supplement: [Algorithm],
  ```text
  State:  ledger: map (speaker -> listener) -> address pair with evidence
          stack = [], buffer = recent lines, each tagged with its time label

  PUSH(page):
    stack.push(ledger)                        // stored unchanged
    ledger = empty map
    for each relation r in the character table:
        if r.time is "flashback" or "any":
            ledger[r.speaker -> r.listener] = r.pair
    // lines read from now on are tagged "flashback"

  POP(page):
    if stack is empty: return
    ledger = stack.pop()                      // temporary ledger discarded
    remove from buffer every line tagged "flashback"

  PRESENT_LEDGER():
    return stack[0] if stack is not empty, else ledger

  on the first page of another series:
    if in_flashback: POP(page)
    ledger = new ledger seeded from the new character table
    stack = [], buffer = empty, in_flashback = false, quiet = 0
  ```,
  caption: [Saving and restoring the ledger. PUSH costs one pass over the table's relations; POP takes constant time apart from filtering the short buffer.],
) <alg-stack>

== Address resolver

For every bubble with a known speaker and listener, the resolver tries sources in a fixed order and stops at the first one that applies (@alg-resolver).

#figure(
  kind: "algorithm", supplement: [Algorithm],
  ```text
  decide(speaker, listener, cues, time):
    if speaker or listener is unknown, or speaker is the narrator:
        return no pair
    if the reader locked a pair for speaker -> listener at this time:
        return that pair
    if the character table starts a new stage for this pair by this page:
        write that pair to the ledger and return it
    e = ledger[speaker -> listener]
    if time is present and e has no pair:
        e = table row for this pair from the other time, confidence 0.75
    if e has a pair:
        c = min(speaker confidence, e.confidence)
        if c >= 0.7: return e.pair
    else:
        (pair, rule confidence) = first matching rule of the table below
        c = min(speaker confidence, rule confidence)
        if c >= 0.7:
            ledger[speaker -> listener] = pair, with its evidence
            return pair
    return tôi/bạn, flagged Needs Review
  ```,
  caption: [Address resolver.],
) <alg-resolver>

Inference applies the first matching rule in @tab-rules. A pair below the threshold is never written to the ledger, so an uncertain guess cannot spread to later pages. The threshold 0.7 and the rule confidences were set by hand and have not been tuned on data.

#figure(
  table(columns: (1.2fr, 2fr, 1fr), align: left,
    [Rule, in order], [Result], [Confidence],
    [Kinship word], [Pair for that word], [0.90],
    [Title], [Pair for that title; lower when gender decides it and is unknown], [0.60 to 0.85],
    [Polite verb forms], [tôi/anh or chị; neutral when gender is unknown], [0.75 or 0.50],
    [Reverse edge exists], [Reuse a symmetric pair, or swap a hierarchical one], [at most 0.75 or 0.80],
    [Rough, casual or name], [tao/mày or tớ/cậu; lower when ages differ], [0.72 or 0.50],
  ),
  caption: [Inference rules of the resolver.],
) <tab-rules>

== Constrained translation and checks

The translator receives the page's lines together with the chosen pair for each, the character information and recent lines. The glossary is not sent to the translator and is only checked afterwards. The translator is instructed in Vietnamese to use exactly the given pair, to use tôi/bạn for lines flagged Needs Review, to keep lines short, and to return JSON. The temperature is 0.3, and a reply that is not valid JSON is requested again up to two times. Four checks then run on the output: an estimate of whether the line fits the bubble (300 square pixels per character, with a minimum allowance of 8 characters), glossary compliance, whether a pronoun that appears in the line matches the chosen pair, and whether Japanese or Chinese characters are left.

== Relationships that change <sec-relchange>

A relationship can change during a story: rivals become lovers, friends fall out. The ledger therefore keeps stages: a pair locked by the reader, or a character-table row, can start at a page, and each page uses the last stage that has started by then, so the pages before the change keep the old pair.

The app proposes a new stage in two ways and never applies one by itself:

- A kinship word or title that disagrees with the ledger on two different pages raises a question. Tone alone is not used: rough or polite endings raised 17 questions on the five OpenMantra series, which contain no relationship change.
- The translator is also asked (rule 9 of the prompt) to mark a line that shows the relationship changing, with the new relation and the new pair. One such line is enough to raise a question, because the model has read the event itself (a confession, a proposal).

When the reader reaches that page, the question appears on the page being read (and in the context view). The reader either locks the new pair from that page, which translates again only that page and the later ones, or dismisses it. @sec-relrun reports what this found.

== Cost

The analysis steps are cheap. Image measurement is linear in the number of pixels of the reduced copy, which is bounded. Ordering the bubbles on a page is at most quadratic in the number of bubbles, which is small. The resolver does a constant number of dictionary lookups per bubble. A push builds a ledger from the seed relations, and a pop restores a stored reference. The translation request dominates the running time (see Section 6).

= Representation

@fig-pipeline shows the flow of one page through the system, @fig-flashback the flashback logic, and @fig-resolver the address resolver.

#let n(pos, body, w: 4.6cm, fill: white) = node(pos, align(center, { set par(justify: false); text(size: 9.5pt, body) }), width: w, stroke: 0.8pt + accent, fill: fill, corner-radius: 3pt)
#let l(body) = text(size: 9pt, body)

#figure(
  diagram(spacing: (14mm, 7mm), edge-stroke: 0.8pt,
    n((0,0), [Page image and annotations]),
    n((0,1), [Reading order]),
    n((0,2), [Speaker and listener]),
    n((0,3), [Cues and dark gutter]),
    n((0,4), [Flashback score\ push or pop the ledger], fill: tint),
    n((1,4), [Address ledger], fill: tint),
    n((0,5), [Address resolver], fill: tint),
    n((1,5), [Character table and reader locks]),
    n((0,6), [Context pack: pairs,\ recent lines, summary]),
    n((0,7), [Translator (language model)]),
    n((0,8), [Checks]),
    n((0,9), [Vietnamese lines, scene label, flags]),
    edge((0,0), (0,1), "->"), edge((0,1), (0,2), "->"), edge((0,2), (0,3), "->"),
    edge((0,3), (0,4), "->"), edge((0,4), (0,5), "->"), edge((0,5), (0,6), "->"),
    edge((0,6), (0,7), "->"), edge((0,7), (0,8), "->"), edge((0,8), (0,9), "->"),
    edge((0,4), (1,4), "<->"), edge((1,4), (0,5), "<->"), edge((1,5), (0,5), "->"), edge((1,5), (1,4), "->", l[seeds]),
  ),
  caption: [Processing of one page.],
) <fig-pipeline>

#figure(
  diagram(spacing: (16mm, 11mm), edge-stroke: 0.8pt,
    n((0,0), [Next page], w: 4cm),
    n((0,1), [In a flashback?], w: 4cm, fill: tint),
    n((-1,2), [Entry score ≥ 3?], w: 4cm),
    n((1,2), [Exit score ≥ 3, or more than 2 pages without evidence?], w: 5cm),
    n((-1,3), [Push: store present ledger, open temporary one], w: 4.6cm, fill: tint),
    n((1,3), [Pop: discard temporary ledger, restore present one], w: 4.6cm, fill: tint),
    n((0,4), [Resolve pairs with the current ledger], w: 4.6cm),
    edge((0,0), (0,1), "->"),
    edge((0,1), (-1,2), "->", l[no]),
    edge((0,1), (1,2), "->", l[yes]),
    edge((-1,2), (-1,3), "->", l[yes]),
    edge((1,2), (1,3), "->", l[yes]),
    edge((-1,2), (0,4), "->", l[no]),
    edge((1,2), (0,4), "->", l[no]),
    edge((-1,3), (0,4), "->", bend: -20deg),
    edge((1,3), (0,4), "->", bend: 20deg),
  ),
  caption: [Flashback state, evaluated once per page.],
) <fig-flashback>

#figure(
  diagram(spacing: (18mm, 8mm), edge-stroke: 0.8pt,
    n((0,0), [Speaker and listener known?]),
    n((1,0), [No pair], w: 4cm),
    n((0,1), [Reader lock for this time?]),
    n((1,1), [Use locked pair], w: 4cm, fill: tint),
    n((0,2), [Table starts a new stage\ by this page?]),
    n((1,2), [Use the new pair\ and record it], w: 4.6cm, fill: tint),
    n((0,3), [Ledger has the pair?]),
    n((1,3), [Confidence ≥ 0.7: use it\ otherwise: neutral, flag], w: 4.6cm, fill: tint),
    n((0,4), [Present page and the table\ has a pair for the other time?]),
    n((1,4), [Confidence ≥ 0.7 (at most 0.75):\ use it, otherwise: neutral, flag], w: 4.9cm, fill: tint),
    n((0,5), [A rule infers a pair\ with confidence ≥ 0.7?]),
    n((1,5), [Use it and record it], w: 4cm, fill: tint),
    n((0,6), [Neutral pair, Needs Review], fill: tint),
    edge((0,0), (1,0), "->", l[no]), edge((0,0), (0,1), "->", l[yes]),
    edge((0,1), (1,1), "->", l[yes]), edge((0,1), (0,2), "->", l[no]),
    edge((0,2), (1,2), "->", l[yes]), edge((0,2), (0,3), "->", l[no]),
    edge((0,3), (1,3), "->", l[yes]), edge((0,3), (0,4), "->", l[no]),
    edge((0,4), (1,4), "->", l[yes]), edge((0,4), (0,5), "->", l[no]),
    edge((0,5), (1,5), "->", l[yes]), edge((0,5), (0,6), "->", l[no]),
  ),
  caption: [Address resolver, evaluated once per bubble.],
) <fig-resolver>

= Implementation

== Components

The pipeline is written in Python. Translation uses a model served through an OpenAI-compatible interface; the final evaluation and the demo used #raw("deepseek/deepseek-v4.1-flash-1017") through OpenRouter; earlier runs used #raw("anthropic/claude-haiku-5.5") through OpenRouter and, after that account ran out of credit, #raw("qwen/qwen3-vl-4b") and #raw("qwen/qwen3-vl-8b") run locally in LM Studio. A mock translator lets the pipeline and its tests run with no network access.

A FastAPI server (#raw("python -m src.web")) serves a React and TypeScript interface. A reader can open a series, translate it page by page, compare output with and without the ledger, inspect the context and ledger, lock an address pair, and view metrics. Locks take priority over every other source in the resolver. Readers can also upload their own pages.

A separate Node service in #raw("redraw/") handles images: it detects speech bubbles, runs OCR on uploaded pages, erases the Japanese text with an inpainting model (MI-GAN or LaMa) and draws the Vietnamese lines. All models are pretrained. For uploaded pages, speakers are guessed by a vision-capable model when one is configured; these guesses can be wrong and uploads are never used for the reported figures.

After translation, a line that still contains Japanese or Chinese characters is asked again, up to twice. The long-vowel mark #ja[ー] is not counted as Japanese (until 5 December it was, which cost two useless asks for every drawn-out sound). Kana that survive both asks are cut from the line; kanji are kept, because cutting them would break the sentence, and the guardrail flags the line with "CÒN CHỮ NHẬT". In the web reader, an OpenMantra label that merges a sentence running through two balloons into one box is split into one bubble per balloon, so that both balloons are translated and erased; this is done for one verified page (page 8 of tojime_no_siora) and only in the reader, so the scored labels and the evaluation chapters keep the single row. In the stored detections for the 214 OpenMantra pages, 1,532 of the reader's 1,593 text boxes (the 1,592 labels plus the split one) lie inside a detected balloon; the other 61 are treated as text outside a balloon. A scan of all 414 labelled pages also found about four places in OpenMantra with dialogue that no label covers (about 2% of its 214 pages). Uploaded pages do not depend on labels, because every region the detector finds becomes a bubble.

An optional gateway in #raw("src/localai/") sends requests to a local model first and falls back to the remote service when quality checks fail. If a local answer fails a quality check and the remote service also fails, the local answer is kept. The check that a name in the Japanese appears in the translation read a field that the translator never sends, so it never fired until 3 December; it now works and marks about 11% of calls as failing, so with the remote fallback switched on it sends more lines to the paid service. It includes scripts for LoRA fine-tuning. No model weights were fine-tuned for the system evaluated here. On Windows, #raw("setup.bat") asks whether to translate with a remote service (DeepSeek, OpenRouter or another OpenAI-compatible one) or a local server (Ollama or LM Studio), whether a local vision model guesses speakers on uploaded pages, and whether text is read and erased on the CPU or a graphics card, and writes the answers to the configuration file.

== Testing and continuous integration

On 1 December 2026 all automated tests passed: 331 Python tests, 47 web interface tests and 73 image service tests. After the changes of 2 December and the fixes of 3 December, 366 Python tests, 48 web interface tests and 74 image service tests passed; after the changes of 5 December, 369 Python tests passed (the web interface and image service tests were not run again). On 7 December 2026, 438 Python tests, 58 web interface tests and 80 image service tests passed. A GitHub Actions workflow runs on every pull request and on the main branch. It runs the Python tests; lints, tests and builds the web interface and checks that the committed build matches; and type-checks and tests the image service. The workflow reports failures but cannot block a merge on the repository's plan.

@tab-tests lists twelve of these tests, chosen to cover Algorithms 1 to 3, the dark-gutter measurement and three of the checks on the output (length, glossary and pronouns). Each runs on a small hand-made input with a known answer; all twelve pass on the code of 7 December 2026.

#figure(
  table(columns: (auto, 1.4fr, 1.5fr, 1.25fr), align: (left, left, left, left),
    [Part], [Input], [Expected result], [Test],
    [Algorithm 1], [Dark gutter, no past word on the page], [Entry score 1 (+2 −1); no flashback], [#tname("test_black_only_no_text_cues_not_fired")],
    [Algorithm 1], [Dark gutter and the narration #ja[十年前]], [Score 5; the flashback starts], [#tname("test_black_plus_narration_lookback_fired")],
    [Algorithm 1], [White page, #ja[子供の頃] only in a speech bubble], [Score −2; no flashback], [#tname("test_white_plus_speech_lookback_not_fired")],
    [Algorithm 1], [Narration #ja[昔] on a white page, then on a dark page], [Score 2, no flashback; score 4, flashback], [#tname("test_vague_narration_lookback_needs_another_signal")],
    [Dark gutter], [Synthetic page with black margins and gutters], [A > 0.30, C > 0.50, gutter flag set], [#tname("test_gutter_detector_fires_on_black_margin")],
    [Algorithm 2], [Ledger holds tao/mày; PUSH, em/chị written, POP], [tao/mày hidden during the flashback and restored after; em/chị discarded], [#tname("test_flashback_freeze_and_pop_restores_edge")],
    [Algorithm 3], [Ledger tớ/cậu; reader locks tôi/anh (present) and em/anh (flashback); speaker confidence 0.1], [The lock wins with confidence 1.0; em/anh inside the flashback; the ledger again after unlocking], [#tname("test_locks_override_ledger_persist_and_respect_scope")],
    [Algorithm 3], [#ja[姉ちゃん] with speaker confidence 0.5, or an empty line with 0.95], [tôi/bạn flagged Needs Review; nothing written to the ledger], [#tname("test_uncertain_inference_never_writes")],
    [Length check], [Box of 100 × 100 pixels (limit 33 characters); a short line and a line of 60 characters], [The first fits, the second overflows], [#tname("test_length_guardrail")],
    [Glossary check], [#ja[ノラボス] with the glossary entry Nora Boss; translations "Nora Boss đến rồi" and "Norabosu đến rồi"], [The first passes; the second is flagged as missing the term], [#tname("test_glossary_guardrail_case_insensitive")],
    [Pronoun check], [Pair tao/mày; "Ra đây mau, Nana!", "Tôi bảo bạn ra đây!" and "Mày ra đây mau!"], [Pass (no pronoun); flagged (pronouns off the pair); pass], [#tname("test_pronoun_guardrail_ignores_prodrop")],
    [Word match], [Look for "ta" in "của ta thôi", "tan biến" and "bắt được"], [Found only in "của ta thôi"], [#tname("test_contains_token_word_boundary")],
  ),
  caption: [Selected test cases from the Python test suite.],
) <tab-tests>

== Running time

Over the 200 flashback pages, run offline on one development machine with no translation request, the whole analysis took a median of 15.7 ms per page (95th percentile 17.6 ms). This includes loading the image, which took a median of 9.4 ms when measured on its own. The proposal reported about 1 ms per page for the dark-gutter flag. Our dark-border measurement alone has a median of 1.1 ms after the image is loaded, but the full step is much slower than 1 ms. The project notes record that a change including turning off the model's reasoning mode reduced the two evaluation passes over OpenMantra from about 80 minutes to 5.4 minutes; we did not repeat that timing. The same change also asked for notes only on lines needing review and ran the five series in parallel, so the reduction cannot be credited to one of the three. With the local 4-billion-parameter model on one consumer GPU, the two passes over OpenMantra took about 100 minutes with ten series running at once.

= Evaluation and reflection

The two main questions each have their own hand-labelled set: whether the system finds flashbacks (@sec-flash) and whether the translations use an accepted Vietnamese address term (@sec-address). @tab-summary collects the results. Four terms recur:

- *Ledger run*: the full system.
- *Comparison run*: the same translator without the ledger pairs, character information and earlier lines, told to use tôi/bạn.
- *Oracle speaker*: who speaks to whom is copied from the labels, not predicted.
- *72-row subset*: the lines whose Japanese itself addresses the listener.

== Method

=== Flashback set

Five Manga109 series @manga109, 40 two-page spreads each, for 200 spreads and 3,528 text boxes. The rest of this report also calls a spread a page. Two team members each labelled 100 spreads as present or flashback; 55 spreads are flashbacks. On 1 December 2026, the day the tuned weights were committed, 19 of these labels were corrected: 15 Hamlet spreads from flashback to present and 4 BurariTessenTorimonocho spreads from present to flashback. Narration and time labels of 164 spreads were drafted by an AI assistant and checked by one team member; those of the other 36 were labelled by hand. About 86% of the speaker labels come from Manga109Dialog @dialog. The pages are a sample from each series, so consecutive pages in the set may be far apart in the book. The score reads the narration labels and the transcribed Japanese text from the annotations, which a deployed system would have to predict.

=== Address set

Five OpenMantra series @hinami with 214 pages and 1,592 text boxes. 717 boxes that need an address decision were labelled with speaker, listener and accepted Vietnamese terms by three team members. Every row was first drafted by a Claude model and then verified by a person. For the first 310 rows the drafts are preserved in version control, and verification changed 51 of them (16.5%). For the other 407 rows the drafts were not kept separately, so the share corrected is not known.

=== Metrics

Address accuracy is the share of lines whose translation contains an accepted term for the listener (673 rows have a listener and such a term). Self-term accuracy is the same for the speaker's term (715 rows). Consistency is the share of speaker and listener pairs with at least two lines that contain an accepted term in which every such line uses the same address word. A line without a term says nothing and is ignored, and "chị Lene" counts as "chị". The number of pairs therefore depends on the run (13 to 31). A term followed by "ấy" ("anh ấy") is a third person and does not count. Names kept is the share of 58 names that survive translation; a name inside a longer name on the same line (ツバメ in 桜野ツバメ) is counted once. We changed the scorer on 3 December 2026 (it counted a pair as inconsistent as soon as one line dropped the pronoun, so 34 of the 36 pairs failed; it matched "anh ấy"; it counted overlapping names twice; and bare 相川 was not a listed name) and recomputed every figure in this section from the saved outputs of each run. Flashback detection is scored per page with precision, recall and F1.

=== Configurations

The "ledger" run gives the translator everything described in Section 4. The comparison run removes the character cards, relations, pair list, summary and recent lines, and also instructs the model to use tôi/bạn. It still receives the lines of the current page, the system prompt and the time label. One rule of that prompt also discourages tôi/bạn between people who are not strangers, which pulls against the neutral instruction. The run is therefore a stripped pipeline told to stay neutral, and the difference between the two runs cannot be attributed to the ledger alone. Both runs receive the labelled speaker and listener (an oracle-speaker setting). Each remote-model configuration was run once; the local-model runs of @sec-speed were repeated.

== Flashback detection <sec-flash>

#figure(
  table(columns: (1fr, auto, auto, auto, auto), align: (left, center, center, center, center),
    [Version, tuned and measured on the same 200 pages], [Precision], [Recall], [F1], [False pages],
    [Before the change], [0.33], [0.60], [0.43], [67],
    [Vague words lowered to +2 only], [0.49], [0.58], [0.53], [33],
    [Exit signal +1 only], [0.34], [0.60], [0.43], [65],
    [Both changes (current)], [0.65], [0.55], [0.59], [16],
  ),
  caption: [Effect of the two weight changes. These are in-sample figures. All four rows were reproduced for this report on 7 December 2026.],
) <tab-flash>

Because the weights were chosen on these pages, 0.65, 0.55 and 0.59 overstate how well they would do on new pages. The tuning notes also report a leave-one-series-out estimate, in which the best of 24 weight settings is chosen on four series and tested on the fifth: precision 0.47, recall 0.55, F1 0.50. We did not re-run this estimate, since no script for it is kept in the repository. It is the better estimate of the two and is still likely to be optimistic, because the 24 settings were designed after looking at errors on all five series.

#figure(
  table(columns: (1.8fr, auto, auto, auto, auto, auto), align: (left, center, center, center, center, center),
    [Series (current weights, in-sample)], [Found], [Missed], [False], [Precision], [Recall],
    [BurariTessenTorimonocho], [7], [9], [0], [1.00], [0.44],
    [Hamlet], [0], [6], [2], [0.00], [0.00],
    [PrismHeart], [2], [1], [7], [0.22], [0.67],
    [UchiNoNyan'sDiary], [21], [9], [2], [0.91], [0.70],
    [YumeNoKayoiji], [0], [0], [5], [0.00], [none to find],
    [All], [30], [25], [16], [0.65], [0.55],
  ),
  caption: [Flashback detection per series.],
) <tab-series>

#figure(
  {
    set par(justify: false)
    set text(size: 9.5pt)
    align(left, stack(spacing: 8pt,
      swatch(s1)[Found] + swatch(s1l)[Missed] + swatch(s2)[False detection],
      grid(columns: (4.4cm, 8cm, 1fr), row-gutter: 9pt, column-gutter: 7pt, align: (right + horizon, left + horizon, left + horizon),
        [], [*True flashback pages*], [*Wrongly flagged*],
        [BurariTessenTorimonocho], truth(7, 9), false-bar(0),
        [Hamlet], truth(0, 6), false-bar(2),
        [PrismHeart], truth(2, 1), false-bar(7),
        [UchiNoNyan'sDiary], truth(21, 9), false-bar(2),
        [YumeNoKayoiji], truth(0, 0), false-bar(5),
      )))
  },
  kind: image,
  caption: [Left: each series' real flashback pages, split into found and missed. Right: present pages wrongly flagged. Same scale on both sides. In-sample figures with the current weights, using labelled narration and text.],
) <fig-series>

The overall score hides large differences (@fig-series). One series supplies 21 of the 30 correct detections, none of Hamlet's six flashback pages is found, and every detection in YumeNoKayoiji is false. Of the 25 missed pages, 20 have neither a dark gutter nor a past word in narration. No current signal can open a flashback on such a page, which is found only if a flashback is already open. Finding these scenes needs other evidence, such as how characters are drawn or what the dialogue refers to.

We tested one such source of evidence. A vision-language model, #raw("qwen/qwen3-vl-4b") run locally, was shown each of the 200 spreads with its text and asked whether it is a flashback. Alone it found 47 of the 55 flashback spreads but also flagged 90 of the 145 present ones (precision 0.34), apparently reading period settings and dark scenes as the past. Added to the score with a weight of 1 to 3 on entry and 0 to 2 on exit, it lowered F1 from 0.59 to between 0.49 and 0.51 in every setting tried, and its stated confidence (almost always 0.95) did not separate right from wrong answers. It was not adopted. A stronger vision model was not tested. Longer or restricted grace periods were also tried (F1 0.62 and 0.58) and not adopted. On the OpenMantra pages, the detector marks no page at all, including those with lines labelled as flashback.

== Address terms <sec-address>

#figure(
  table(columns: (1fr, auto, auto), align: (left, center, center),
    [Metric (oracle speaker and listener, one run each)], [Ledger], [Comparison],
    [Address term accepted, all 673 rows], [44.3%], [9.1%],
    [Rows needing context (659)], [43.7%], [8.2%],
    [Rows where the line alone is enough (14)], [71.4%], [50.0%],
    [Subset: Japanese line addresses the listener (72)], [98.6%], [22.2%],
    [Rows labelled flashback (22)], [68.2%], [27.3%],
    [Rows labelled present (651)], [43.5%], [8.4%],
    [Self term accepted (715)], [40.8%], [26.4%],
    [Consistent pair (28 and 13 pairs)], [92.9%], [69.2%],
    [Names kept (58)], [93.1%], [100.0%],
  ),
  caption: [Address results of #raw("deepseek/deepseek-v4.1-flash-1017") with the model's reasoning off, which is the current configuration (run of 5 December 2026, scored with the scorer of 3 December 2026). The comparison run removes the context built from earlier analysis and instructs the neutral pair.],
) <tab-address>

#figure(
  chart(
    swatch(s1)[Ledger] + swatch(s2)[Comparison],
    [All rows (673)], pair(44.3, 9.1),
    [Line addresses the listener (72), subset defined afterwards], pair(98.6, 22.2),
    [Rows labelled present (651)], pair(43.5, 8.4),
    [Rows labelled flashback (22)], pair(68.2, 27.3),
    [Self term accepted (715)], pair(40.8, 26.4),
    [Names kept (58)], pair(93.1, 100.0),
  ),
  kind: image,
  caption: [Share of rows with an accepted term (last row: names kept). Speaker and listener are taken from labels, one run each. The comparison run removes the context from earlier analysis and instructs the neutral pair.],
) <fig-address>

@fig-address shows the main rows of @tab-address. The 72-row subset counts lines that contain a second-person word, a vocative or a name with an honorific. We defined it after seeing the results, so it describes where the errors are and should not replace the figure for all rows.

Because both runs translate the same lines, they can be compared line by line. On all 673 rows the ledger run is right on 241 lines where the comparison is wrong, and the reverse holds for 4 lines; on the 72-row subset the counts are 55 and 0. An exact two-sided sign test on these counts gives p < 0.001 in both cases. The test treats lines as independent and says nothing about variation between runs of the model.

The model used until 1 December was #raw("anthropic/claude-haiku-5.5") (the Haiku figures here are scored again with the current scorer, which gives slightly lower values than first reported). With its reasoning off it gave 41.8% against 18.7% on all rows and 86.1% against 68.1% on the subset. An earlier pair of Haiku runs with the reasoning on, which also asked for a note on every line, gave 45.5% against 3.1% on all rows and 86.1% against 4.2% on the subset. In those runs the comparison followed its neutral instruction almost every time. With reasoning off the model often chose a natural term from the line itself, and the gap on all rows fell from 42 to 23 points; with deepseek it is 35 points. The model and the post-processing changed between these runs, so their effects cannot be separated.

A first deepseek run of the same code, made before two small post-processing changes, gave 44.1% against 10.3%, so one run is accurate to about a point. Per series, the deepseek runs gave 41.1% against 7.9% (tojime), 37.9% against 8.3% (balloon_dream), 52.6% against 6.7% (tencho), 46.0% against 9.5% (boureisougi) and 44.1% against 13.6% (rasetugari).

=== Where the pairs came from

To see what the 44.3% measures, we replayed the resolver offline on the same labels. The resolver does not read the translator's output, so the replay reproduces the decisions of the live run (@tab-source).

#figure(
  table(columns: (1.5fr, auto, auto, auto, auto), align: (left, center, center, center, center),
    [Source of the pair], [Rows], [Given term is accepted], [Ledger run], [Comparison],
    [Character table], [658], [99.2%], [44.5%], [9.0%],
    [Inferred from cues], [3], [66.7%], [66.7%], [0.0%],
    [Neutral fallback], [12], [0.0%], [25.0%], [16.7%],
  ),
  caption: [Source of the pair for the 673 scored rows, computed for this report by replaying the resolver with the code of 5 December and scoring the deepseek runs with the scorer of 3 December. "Given term is accepted" checks the listener term handed to the translator against the labels; the last two columns are address accuracy in each run.],
) <tab-source>

For 658 of the 673 rows the pair came from the character table, and the listener term in that table is accepted by the labels 99.2% of the time. The tables were drafted by an AI assistant from the English text and page art and then approved by team members, all of whom had seen the labels. At least one entry (how two characters address Don) was changed after that check to a term the labels accept, so the 99.2% is not independent evidence. The result therefore does not show that the system can work out relationships by itself, and the inference rules decided only 3 scored rows. The accuracy mostly reflects how often the translator puts the supplied listener term into its line.

=== Error analysis <sec-errors>

Most of the 673 lines do not address the listener in Japanese. In #ja[うちの父親も目が悪かったんだ] ("my father had bad eyes too") the speaker talks about their own family, so a natural translation, "Bố chị cũng bị kém mắt", uses the correct self term and no term for the listener, and the metric counts it as a miss. Ao Trường Giang checked two random samples from the deepseek ledger run by hand (#raw("manual-check/"), drawn with a fixed seed). Of 30 of the 375 lines that the scorer counted as a miss, 25 were marked correct on the self term (a line that rightly drops it counts) and 23 contained no term for the listener; 22 were both. Of 30 of the 194 lines that contain neither an accepted self term nor an accepted listener term (drawn from the 177 not already in the first sample), 28 read naturally. One person marked each line, so the samples show what kind of error the metric counts rather than give an exact rate.

On the 72 rows that do address the listener, the Haiku ledger run with reasoning off missed 10, and 7 of them keep the Japanese honorific, for example "Aikawa-san" where the labels expect "anh Aikawa"; the deepseek ledger run misses 1 of the 72. @sec-local tests a prompt rule aimed at these errors.

Under the scorer used until 2 December, consistency was 5.6% in both Haiku runs: a pair counted as inconsistent as soon as one of its lines had no accepted term, which was the case for 34 of the 36 pairs (a pair has a median of 9 lines), and "chị Lene" and "chị" counted as different terms. The scorer now ignores lines without a term and compares the address word; on the Haiku runs it finds 23 of 29 pairs uniform with the ledger and 16 of 24 in the comparison run (79.3% and 66.7%). We made this change after seeing the results.

On the 22 rows labelled as flashback the ledger run is right on 15 and the comparison on 6 (68.2% against 27.3%). The detector finds none of these scenes, so this is not evidence of flashback isolation: 21 of the rows receive a pair from the character table (19 of them through the fallback to a row from the other time period, @sec-speed, where the present has none), and 1 a pair inferred from cues. In the earlier Haiku runs, made before that fallback, the ledger run was worse than the comparison on these rows (40.9% against 54.5%).

== Local model and the honorific rule <sec-local>

After the remote account ran out of credit, both runs were repeated with #raw("qwen/qwen3-vl-4b"), a 4-billion-parameter model served locally by LM Studio, with the same labels, configurations and scorer. A second pair of runs added rule 8 to the translator's instructions: a name with a Japanese honorific (#ja[さん], #ja[くん], #ja[ちゃん], #ja[様], #ja[先輩], #ja[先生], or #ja[屋さん] after a trade) is rendered with the listener's Vietnamese term from the bubble's pair, so #ja[相川さん] with the pair em/anh becomes "anh Aikawa" (@tab-local).

#figure(
  table(columns: (1.6fr, auto, auto, auto, auto), align: (left, center, center, center, center),
    [Metric (oracle speakers, one run each)], [Ledger], [Comparison], [Ledger, rule 8], [Comparison, rule 8],
    [Address term accepted, all 673 rows], [36.9%], [11.1%], [39.7%], [13.2%],
    [Subset: line addresses the listener (72)], [70.8%], [36.1%], [83.3%], [37.5%],
    [Self term accepted (715)], [35.2%], [17.5%], [35.2%], [15.5%],
    [Names kept (58)], [55.2%], [41.4%], [69.0%], [44.8%],
  ),
  caption: [Address results with the local model, before and after rule 8, scored with the scorer of 3 December 2026.],
) <tab-local>

Line by line, rule 8 fixed 10 of the 72 subset lines in the ledger run and broke 1 (sign test p = 0.012), and on all rows it fixed 57 and broke 38 (p = 0.06, not significant). With rule 8 the ledger run is right on 35 subset lines where the comparison is wrong and wrong on 2 where it is right (p < 0.001). Rule 8 was written after reading the misses on these 72 rows and was tested on the same rows, so its effect on new text may be smaller. It was not tested with the remote model.

The small model makes more mistakes overall: 17 empty lines against 6 for the remote model (all six are bubbles with no text in the labels), and 69.0% of names kept against 93.1%. The ledger adds more to it, however. On the subset it raises the share from 37.5% to 83.3% with the local model and from 22.2% to 98.6% with the remote one (deepseek).

== Speed and repair with the local model <sec-speed>

The 4-billion-parameter model sometimes looped inside one JSON string for seven or eight minutes. Five changes followed. None changes the ledger or Algorithm 1; the last one adds a source to the resolver.

- Shorter replies: bubbles are numbered "1", "2" and so on instead of their long ids, the reply is one line of JSON, and the free-text note is left empty unless a line needs review.
- A cap on the reply of 300 tokens plus 200 per bubble, and a higher temperature when a malformed reply is asked again.
- A check of every line against the page's own rules: a term outside the bubble's pair, a missing "I" or "you" where the Japanese has one, a kept honorific, Japanese left in, an English or empty line. Broken lines are asked again at most twice, and a new line replaces the old one only if it passes.
- Each character's Vietnamese name, including a family or given name alone, is sent with the page.
- When the ledger has no complete pair for the speaker and listener, the resolver uses the table's row from the other time period (confidence 0.75) before it guesses from one line's politeness. It applies only to pages in the present: inside a flashback a present-time row never takes the place of a cue-based guess (a change of 3 December; the detector finds no flashback page in OpenMantra, so no decision of these runs differs). It is never written into the ledger, and every page receives the same time label as before.

#figure(
  table(columns: (2fr, 1fr, 1fr, 1fr, 1fr), align: (left, center, center, center, center),
    [Metric (oracle speakers, ledger runs)], [Before, 4B], [2 Dec code, 4B (3 runs)], [3 Dec code, 4B (3 runs)], [2 Dec code, 8B (2 runs)],
    [Subset: line addresses the listener (72)], [83.3%], [93.5%], [94.4%], [95.8 to 98.6%],
    [Self term accepted (715)], [35.2%], [42.5%], [42.3%], [37.3 to 38.5%],
    [Names kept (58)], [69.0%], [74.1%], [74.1%], [79.3%],
    [Address term accepted, all 673 rows], [39.7%], [41.1%], [40.5%], [38.5 to 39.4%],
    [Empty lines], [17], [7 to 8], [7 to 9], [8 to 9],
  ),
  caption: [The local model before and after the changes, scored with the scorer of 3 December 2026. The 4B three-run columns give means, except empty lines (range); the 8B column gives the range of two runs. The 3 December column is a new set of three runs with the code of that day, 4B model in LM Studio with a context of 17,152 tokens; the 8B model is #raw("qwen/qwen3-vl-8b").],
) <tab-speed>

On the same three series the 4B model took 472 s instead of 885 s. The self term improved over the earlier run in each of the six 4B runs (sign test p < 0.0001); the address term on all rows did not change beyond run-to-run variation (39.7 to 42.4% over the six runs). With the code of 2 December, the run with the ledger beat the comparison on 234 rows and lost on 6; with the code of 3 December, on 208 to 215 rows and lost on 10 to 15 against its own comparison run (11.0% on all rows). The 8B model leaves out "I" and "you" where the Japanese does, which reads naturally but lowers the all-row figures, and it took about 2.7 times as long. About 79 of the 715 self rows are lost where the character table and the labels disagree, for example Mizuki to Jin, "tớ" in the table against tôi, em or mình in the labels; neither was changed.

The code of 3 December makes four changes:

- The table fallback applies only to pages in the present, so a present-time row can no longer replace a cue-based guess inside a flashback.
- The summary of earlier pages is built once per page, with the translation of each line and cut on entry boundaries (units pushed out by a page longer than the buffer wait for their translation, and half a header at the start of the summary is gone).
- The gateway checks that a name in the Japanese appears in the translation (one word of the Vietnamese name is enough).
- The guardrail vocabulary gains cô, cháu, mẹ and bố and flags a line that mixes the expected pair with another pair.

An offline replay of all five series with a stub translator, before and after, shows what the benchmark can see of this. No address decision of the 428 page runs changes, so the benchmark does not exercise the timeline fix. The prompts of 205 of the 214 pages of the ledger run change, only in the summary block (15 pages had an empty quoted line in the summary before and none now), and the prompts of the comparison run, which has no summary, are identical. The guardrail change only affects warnings. The name check marked 152 of 1,372 gateway calls as failing, 96 of them for that reason alone; the runs used a gateway without the paid fallback, so the answers were kept, and with the fallback on those calls would go to it. The six 4B runs show no change in the scores that exceeds the spread between runs (@tab-speed), so these changes are neither shown to help nor to hurt on this benchmark.

== Relationship changes <sec-relrun>

On 6 December DeepSeek V4.1 Flash translated the 10 demo series twice to test the questions of @sec-relchange.

- The first run (414 pages) marked no line. On a constructed confession, the first wording of rule 9 made the model repeat the current pair.
- After the wording was fixed, the second run (395 pages; it stopped at page 21 of 40 of YumeNoKayoiji when the API key reached its limit) marked no line in the five OpenMantra series, where any question would be false, and 9 confession or proposal lines in the Manga109 series.
- None of the 9 became a question. Manga109 labels name no listener, so in this unattended run the app gave no address pair to any line of those series; a question needs the reader to name the listener first.
- On constructed pages DeepSeek marked 3 of 3 confessions and 0 of 3 quarrels. The local qwen3-vl-8b model marked none (0 of 2), and with examples in the prompt it copied the examples.

Whether the translator finds changes in a real story is not measured.

== Bubble fit <sec-fit>

The length check of Section 4 (300 square pixels of the labelled text box per character, at least 8 characters) was applied to the saved outputs of the two final DeepSeek runs with #raw("scripts/score_bubble_length.py"), without calling the model again. Of the 1,592 lines, 6 came back empty in both runs and are left out. With the ledger, 1,327 of the remaining 1,586 lines fit (83.7%) and 259 are too long; in the comparison run, 1,326 fit (83.6%) and 260 are too long. The ledger makes no difference to length. The check is an estimate from the area of the box; it does not measure the text as drawn on the page.

An earlier measurement with the same script used translations saved on 20 November 2026 for the first 20 pages of tojime_no_siora (187 bubbles), under three of the configurations compared at that time (@tab-fit-early). About 77% of lines fit in all three. On the 175 bubbles translated in all three configurations they differ by one to three lines, so the context given to the translator has little effect on length. These translations come from older code and an older model and cover only part of one series, so they are not comparable with the figures above.

#figure(
  table(columns: (1.6fr, auto, auto, auto, auto), align: (left, center, center, center, center),
    [Configuration (20 November 2026)], [Fit / translated], [Fit rate], [Too long], [Empty],
    [No context (C0)], [134 / 175], [76.6%], [41], [12],
    [Recent lines only, buffer of 12], [144 / 187], [77.0%], [43], [0],
    [Full context (C1)], [145 / 187], [77.5%], [42], [0],
  ),
  caption: [Bubble fit on the first 20 pages of tojime_no_siora, from an earlier run.],
) <tab-fit-early>

== Evaluation criteria of the course

#figure(
  table(columns: (auto, 1fr), align: left,
    [Criterion], [Assessment],
    [Accuracy], [Measured: flashback detection and address terms],
    [Efficiency], [Measured: about 16 ms of analysis per page; translation time depends on the external model],
    [Robustness], [Partly tested: automated tests, fallback to the neutral pair, repair of model replies. Accuracy under OCR or speaker errors is not measured],
    [Usability], [Not measured with users. The interface supports inspection and locking],
    [Scalability], [Not measured beyond series of a few dozen pages],
    [Maintainability], [Modules with separate tests and continuous integration; not measured otherwise],
    [Value], [Not measured. No reader or translator study was run],
  ),
  caption: [The project against the course's evaluation criteria.],
) <tab-criteria>

== Summary of results

#figure(
  table(columns: (1fr, 1.8fr), align: left,
    [Measure], [Result],
    [Address terms], [Listener term accepted in 44.3% of all lines, and in 98.6% of the lines that address the listener (subset defined afterwards). Details in @tab-address; local model in @sec-speed],
    [Flashback detection], [Precision 0.47, recall 0.55, F1 0.50 with one series held out (@sec-flash)],
    [Bubble fit], [83.7% of 1,586 lines with the ledger, 83.6% without (@sec-fit)],
    [Natural reading], [28 of 30 sampled lines without an accepted term, one checker (@sec-errors)],
    [Names kept], [93.1% of 58 names; titles not measured],
    [Consistent address], [92.9% of 28 pairs],
    [Reader edit effort], [Not measured; no user study],
  ),
  caption: [Main results.],
) <tab-summary>

A language model will make some mistakes however good it is, so the reader can check and lock pairs.

== Limitations

- Speaker and listener are taken from labels. With predicted speakers the address results would very probably be lower.
- Flashback detection uses labelled narration boxes and transcribed text.
- The character tables that supply most pairs were drafted by an AI assistant and approved by people who had seen the labels, and at least one entry was changed to agree with them.
- All address labels began as drafts by a Claude model, and the translator of the earlier Haiku runs is also a Claude model (the final runs use a DeepSeek model). A shared preference between the two could raise the scores of those runs, and human verification reduces this risk without removing it.
- The comparison run differs from the ledger run in more than the ledger.
- Each remote-model configuration ran once, so the variation between runs of that model is unknown; the local-model runs in @sec-speed were repeated (3 runs for the 4B model, 2 for the 8B model). The sign tests compare lines within one pair of runs and do not cover it.
- Rule 8 and the changes in @sec-speed were written after reading the errors on these rows and were measured on the same rows; their effect was compared with the local models only, and the final DeepSeek runs also include them. The scorer was also changed after the first results (consistency, third person, overlapping names, 相川); the Haiku runs predate the later code changes and were rescored, not repeated.
- The flashback weights were tuned on the only labelled set, and no separate test set exists. The course guidance that test data must not be used in other phases is not satisfied for flashback detection.
- Both sets are small: five series each.
- No labelled series contains a relationship change, so detection of a change (@sec-relrun) is measured only as false questions on the labelled sets and on a few constructed pages. Series without listener labels get no address pair until the reader names the listener, so a change there cannot be applied without that step.

== Reflection

Decomposition helped with testing and diagnosis. Because time, ledger and resolver are separate, the replay in @tab-source could show where each pair came from, and the flashback errors could be traced to individual signals. Abstracting a page to a few signals and a relationship to one directed edge made every decision inspectable. The same abstraction sets the limit seen in the flashback results: pages that mark the past only through drawing style or content are invisible to it.

Three things should be done differently. The success metrics should be fixed in detail before any run; the address metric penalizes lines that rightly omit a pronoun, and this was noticed only afterwards. The comparison should change one thing, by keeping all other context and removing only the ledger. A held-out set should be labelled before tuning starts, with consecutive pages, so that entry, exit and grace behaviour are tested as they occur in reading.

= Conclusion and future work

We designed and built a system that records who addresses whom, is designed to keep flashback address pairs apart from present ones, and lets a reader correct and lock each choice. With labelled narration and text, flashback detection reaches an F1 of 0.50 under leave-one-series-out tuning (taken from the tuning notes, not re-run, and likely optimistic), and it fails completely on some series. With correct speakers and a character table, an accepted address term appears in 44.3% of lines against 9.1% for a stripped run told to stay neutral, and most of that information comes from the table. With a small model run locally and a rule that translates Japanese honorifics, the figures are 39.7% and 13.2%, and 83.3% against 37.5% on lines that address the listener; the later speed and repair changes brought the local 4B figures to about 41% and 94% on those lines and halved the run time. The detector found no flashback page in OpenMantra, so the separation of past and present pairs has not been tested on translated lines.

The next steps follow from the errors: predict speakers and measure the loss against the oracle setting; compare against a run that removes only the ledger; add visual and dialogue evidence for flashbacks that have no dark gutter or time word (a small vision-language model did not help, Section 7.2); test the honorific rule on new text and with the remote model; and measure with readers how much editing the output needs; label a series in which a relationship changes and measure how many changes the translator flags.

#bibliography(bytes("
yoshimoto:
  type: article
  title: Identifying zero pronouns in Japanese dialogue
  author: Yoshimoto, Kei
  date: 1988
  page-range: 779-784
  url: https://aclanthology.org/C88-2159/
  parent:
    type: proceedings
    title: Proceedings of COLING 1988, volume 2
manga109:
  type: article
  title: Building a manga dataset \"Manga109\" with annotations for multimedia applications
  author: [\"Aizawa, Kiyoharu\", \"Fujimoto, Azuma\", \"Otsubo, Atsushi\", \"Ogawa, Toru\", \"Matsui, Yusuke\", \"Tsubota, Koki\", \"Ikuta, Hikaru\"]
  date: 2020
  page-range: 8-18
  serial-number:
    doi: 10.1109/MMUL.2020.2987895
  parent:
    type: periodical
    title: IEEE MultiMedia
    volume: 27
    issue: 2
hinami:
  type: article
  title: Towards fully automated manga translation
  author: [\"Hinami, Ryota\", \"Ishiwatari, Shonosuke\", \"Yasuda, Kazuhiko\", \"Matsui, Yusuke\"]
  date: 2021
  url: https://arxiv.org/abs/2012.14271
  parent:
    type: proceedings
    title: Proceedings of the AAAI Conference on Artificial Intelligence
dialog:
  type: article
  title: \"Manga109Dialog: a large-scale dialogue dataset for comics speaker detection\"
  author: [\"Li, Yingxuan\", \"Aizawa, Kiyoharu\", \"Matsui, Yusuke\"]
  date: 2024
  url: https://arxiv.org/abs/2306.17469
  parent:
    type: proceedings
    title: IEEE International Conference on Multimedia and Expo (ICME)
kaino:
  type: article
  title: Utilizing longer context than speech bubbles in automated manga translation
  author: [\"Kaino, Hiroto\", \"Sugihara, Soichiro\", \"Kajiwara, Tomoyuki\", \"Ninomiya, Takashi\", \"Tanner, Joshua B.\", \"Ishiwatari, Shonosuke\"]
  date: 2024
  page-range: 17337-17342
  url: https://aclanthology.org/2024.lrec-main.1505/
  parent:
    type: proceedings
    title: Proceedings of LREC-COLING 2024
lippmann:
  type: article
  title: Context-informed machine translation of manga using multimodal large language models
  author: [\"Lippmann, Philip\", \"Skublicki, Konrad\", \"Tanner, Joshua\", \"Ishiwatari, Shonosuke\", \"Yang, Jie\"]
  date: 2025
  page-range: 3444-3464
  url: https://aclanthology.org/2025.coling-main.232/
  parent:
    type: proceedings
    title: Proceedings of the 31st International Conference on Computational Linguistics (COLING 2025)
kinsui:
  type: book
  title: \"Vācharu nihongo: yakuwarigo no nazo\"
  author: Kinsui, Satoshi
  date: 2003
  publisher: Iwanami Shoten
  location: Tokyo
wing:
  type: article
  title: Computational thinking
  author: Wing, Jeannette M.
  date: 2006
  page-range: 33-35
  serial-number:
    doi: 10.1145/1118178.1118215
  parent:
    type: periodical
    title: Communications of the ACM
    volume: 49
    issue: 3
dejesus:
  type: book
  title: Applied computational thinking with Python
  author: [\"de Jesús, Sofía\", \"Martinez, Dayrene\"]
  date: 2020
  publisher: Packt Publishing
"), title: [References], style: "ieee", full: true)

#heading(level: 1, numbering: none)[Statement on the use of AI]

AI tools were used in the following ways.

- Language models translate the lines: the final evaluation and the demo used a DeepSeek model, and earlier runs used a Claude model and Qwen models run locally.
- A Claude model drafted all address labels, which team members then verified.
- An AI assistant drafted the narration and time labels of 164 of the 200 flashback spreads, checked by one team member.
- An AI assistant drafted the character tables, which team members approved.
- An AI assistant wrote prompt rule 8, ran the local-model evaluation and tested the vision-language model as a flashback signal.
- Pilot test cases in the proposal were written with AI help.
- AI coding assistants, mainly Claude Code, wrote most of the code. Team members decided each change, read the code, ran the tests and corrected it.
- This report was drafted by an AI assistant (Claude Code) from the repository, the project documents and the course material. The assistant also re-ran the tests, the scoring and the offline flashback run, computed the replay, consistency and draft-correction figures, and drew the diagrams and charts.
- On 7 December Claude Code fact-checked the report against the code and saved results, corrected figures and wording, redrew @fig-series, updated the resolver and pipeline diagrams and reorganized parts of the text.

Each member checked the sections that describe their own work, and Châu Tiến Phát reviewed the final version.

#pagebreak(weak: true)
#heading(level: 1, numbering: none)[Team contributions]

Completion is the share of each member's assigned tasks that they finished, as agreed by the team. Tasks come from the team's task board (weeks 1 to 5), the repository and the task list of the final week.

#table(columns: (auto, auto, 1fr, auto), align: (left, left, left, center),
  [Student ID], [Name], [Assigned tasks], [Completion],
  [25127452], [Châu Tiến Phát], [Coordinate Phase 1 (problem analysis, scope, system boundaries, milestone packaging); review academic papers with Nghĩa; pillars 1 and 2 of the proposal; Python 4-tier MVP built on Huy's prototype; role-cue extractor, flashback score on Huy's detector, gated address ledger, pipeline integration and ablation script; narration and time labels for 36 flashback pages; pseudocode of Section 4, AI statement and assembly of the final report], [100%],
  [25127317], [Ao Trường Giang], [Survey of Japanese-Vietnamese linguistic specifics; context and motivation of the proposal; flashback labels for 100 spreads; repeat the two 30-line checks of Section 7 by hand; project logbook; collect the question-and-answer set for the defence], [100%],
  [25127077], [Hồ Anh Khoa], [Search for existing problems and benchmarks, pilot benchmark of 24 situations; user persona, use cases and output specification; survey of existing tools and browser extensions; address labels for 160 lines; measure how many translated lines fit their bubbles and add the test-case table of Section 6], [100%],
  [25127198], [Lê Nhật Huy], [First prototype (story memory with directed address terms and reader locks, pronoun accuracy check) that the MVP grew from; flashback gutter study on all 21,204 Manga109 half pages, which gave the detector and thresholds of Algorithm 1; Japanese-Vietnamese address and ellipsis research; script of the proposal talk, pillars 3 and 4 and both algorithms in the talk; per-page address override, demo theme, bug fixes; address labels for 150 lines; final slides and script], [100%],
  [25127429], [Nguyễn Minh Nghĩa], [10-page pilot benchmark and user-interaction requirements; review academic papers with Phát; problem statement and input/output specification; datasets and labelling tools; web app, page upload and redraw, local model support, CI, evaluation and documentation; flashback labels for 100 spreads and address labels for 407 lines; code freeze, offline demo and backup video], [100%],
)
