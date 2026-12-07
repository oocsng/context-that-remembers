// Final presentation, CSC10014. Same look as the MVP deck (Algorithm_Overview_Slides.typ).
// One idea per slide, pictures and big numbers; the speakers carry the detail (Final_Presentation_Script.md).
// Build: typst compile "Final_Presentation_Slides.typ"
#import "@preview/fletcher:0.5.8": diagram, node, edge

#let accent = rgb("#2F5F7A")
#let tint = rgb("#E3EBF0")
#let muted = rgb("#555555")
#let warn = rgb("#9A3B2C")
#let soft = rgb("#F5E8E5")
#let grey = rgb("#9AA3A8")

#let page-footer = context [
  #set text(size: 14pt, fill: muted)
  #h(1fr) #counter(page).display()
]
#set page(width: 33.867cm, height: 19.05cm, margin: (x: 1.8cm, top: 1.3cm, bottom: 1.7cm), footer: page-footer)
#set text(font: ("Libertinus Serif", "Yu Gothic"), size: 22pt, lang: "en", fill: black)
#set par(leading: 0.55em, spacing: 0.8em)

#let ja(t) = text(font: "Yu Gothic", t)
#let slide(title, body) = {
  pagebreak(weak: true)
  text(size: 34pt, weight: "bold", fill: accent, title)
  v(-0.35em)
  line(length: 100%, stroke: 1.2pt + accent)
  v(0.3em)
  body
}
// Where a figure comes from: small, at the bottom of the slide.
#let source(body) = place(bottom + left, dy: 1.15cm, block(width: 26cm, text(size: 12pt, fill: muted, body)))
#let n(pos, body, hi: false, name: none, w: 5.2cm, fill: auto) = node(
  pos, align(center, body), width: w, inset: 10pt, corner-radius: 5pt,
  stroke: if hi { 1.8pt + accent } else { 0.9pt + grey },
  fill: if fill != auto { fill } else if hi { tint } else { white }, name: name,
)
#let card(head, body, color: accent, fill: tint) = block(width: 100%, fill: fill, inset: 14pt, radius: 6pt)[
  #text(size: 17pt, weight: "bold", fill: color, head)
  #v(-0.2em)
  #body
]
#let big(value, label, color: accent, size: 46pt) = align(center)[
  #text(size: size, weight: "bold", fill: color, value)\
  #v(-0.5em)
  #text(size: 19pt, fill: muted, label)
]
// Ring a balloon on a page picture; x, y, w, h are fractions of the picture.
#let ring(x, y, w, h, color) = place(top + left, dx: x * 100% - 1%, dy: y * 100% - 1%,
  ellipse(width: w * 100% + 2%, height: h * 100% + 2%, stroke: 3.5pt + color))
#let page-with-rings(file, height, color) = block(width: height * 830 / 1170, height: height, stroke: 0.6pt + grey)[
  #image(file, width: 100%, height: 100%)
  #ring(0.7505, 0.390, 0.165, 0.154, color)   // balloon 4
  #ring(0.7846, 0.6126, 0.1309, 0.1488, color) // balloon 10
  #ring(0.2241, 0.6124, 0.1094, 0.1361, color) // balloon 14
]

// ---------- 1. Title ----------
#set page(footer: none)
#grid(columns: (1fr, auto), column-gutter: 1.2cm, align: horizon,
  [
    #text(size: 16pt, fill: muted, tracking: 0.05em)[COMPUTATIONAL THINKING · CSC10014 · FINAL PRESENTATION]
    #v(0.2em)
    #text(size: 52pt, weight: "bold", fill: accent)[Context that remembers]
    #v(-0.2em)
    #line(length: 45%, stroke: 1.5pt + accent)
    #text(size: 27pt)[Who speaks to whom, and when:\ address terms in Japanese–Vietnamese manga]
    #v(1.4em)
    #text(size: 19pt)[*Group 2 · Generation of Miracles*\ Châu Tiến Phát · Ao Trường Giang · Hồ Anh Khoa\ Lê Nhật Huy · Nguyễn Minh Nghĩa]
    #v(0.3em)
    #text(size: 17pt, fill: muted)[Instructor: Lê Trung Hoàng, PhD · December 2026]
  ],
  block(stroke: 0.6pt + grey, image("assets/final/p5-with.jpg", height: 15.6cm)),
)
#place(bottom + left, dy: 1.15cm, text(size: 12pt, fill: muted)[Right: our app's reading view. _Tojime no Siora_ © 朽鷹みつき, OpenMantra (Hinami et al., 2021), CC BY-NC 4.0.])
#set page(footer: page-footer)

// ---------- 2. Problem ----------
#slide[One Japanese line, many right Vietnamese lines][
  #grid(columns: (1.35fr, 0.65fr), column-gutter: 1cm,
    [
      #diagram(
        node-stroke: 0.9pt, edge-stroke: 1.4pt, spacing: (1.1cm, 1.1cm),
        node((0,1), align(center, text(size: 28pt, ja[ここで待ってるよ。]) + [\ #text(size: 17pt, fill: muted)["I'll wait here."\ No subject, no listener.]]), inset: 14pt, corner-radius: 16pt, name: <b>),
        node((1,0), align(left)[#text(size: 24pt)[*Mẹ* chờ *con* ở đây.]\ #text(size: 16pt, fill: muted)[mother → child]], inset: 8pt, corner-radius: 5pt, name: <a1>),
        node((1,1), align(left)[#text(size: 24pt)[*Anh* chờ *em* ở đây.]\ #text(size: 16pt, fill: muted)[boyfriend → girlfriend]], inset: 8pt, corner-radius: 5pt, name: <a2>),
        node((1,2), align(left)[#text(size: 24pt)[*Em* chờ *thầy* ở đây.]\ #text(size: 16pt, fill: muted)[pupil → teacher]], inset: 8pt, corner-radius: 5pt, name: <a3>),
        edge(<b>, <a1>, "->"), edge(<b>, <a2>, "->"), edge(<b>, <a3>, "->"),
      )
      #v(0.6em)
      #block(width: 100%, fill: soft, inset: 12pt, radius: 6pt)[
        #text(fill: warn)[Line by line, all three become *"Tôi sẽ đợi ở đây."*]
      ]
    ],
    [
      #align(center, diagram(
        node-stroke: 0.9pt, edge-stroke: 1.4pt, spacing: (0cm, 1.3cm),
        n((0,0), [*Now*\ #text(size: 18pt)[teacher and pupil]\ #text(size: 26pt, fill: accent)[thầy – em]], w: 8cm, name: <p>),
        n((0,1), [*Ten years ago*\ #text(size: 18pt)[the same two, classmates]\ #text(size: 26pt, fill: accent)[tớ – cậu]], w: 8cm, hi: true, name: <f>),
        edge(<p>, <f>, "->", label: text(size: 17pt)[flashback], label-side: left),
      ))
      #v(0.4em)
      #align(center, text(size: 20pt)[The pair has a *direction*\ and depends on *when*.])
    ],
  )
  #source[Constructed example lines. The single translation is from our proposal pilot (NLLB-200, 24 situations).]
]

// ---------- 3. Our part ----------
#slide[Our part: who → whom, and when][
  #v(0.8em)
  #set text(size: 19pt)
  #align(center, diagram(
    node-stroke: 0.9pt, edge-stroke: 1.4pt, spacing: (0.55cm, 1cm),
    n((0,0), [Find\ balloons], w: 3.1cm, fill: luma(245), name: <d>),
    n((1,0), [Read the\ Japanese], w: 3.1cm, fill: luma(245), name: <o>),
    n((2,0), [*Who* speaks\ to whom?], w: 3.7cm, hi: true, name: <s>),
    n((3,0), [*When?*\ now\ or past], w: 3.5cm, hi: true, name: <t>),
    n((4,0), [*Ledger*\ A → B\ + proof], w: 3.7cm, hi: true, name: <l>),
    n((5,0), [*Pair*\ for the line], w: 3.5cm, hi: true, name: <p>),
    n((6,0), [Translate\ and draw], w: 3.1cm, fill: luma(245), name: <tr>),
    edge(<d>, <o>, "->"), edge(<o>, <s>, "->"), edge(<s>, <t>, "->"), edge(<t>, <l>, "->"), edge(<l>, <p>, "->"), edge(<p>, <tr>, "->"),
    node(enclose: (<s>, <p>), stroke: (paint: accent, thickness: 1.5pt, dash: "dashed"), inset: 12pt, corner-radius: 8pt),
  ))
  #v(0.2em)
  #grid(columns: (2fr, 4.3fr, 1fr), align: center,
    text(size: 17pt, fill: muted)[standard steps],
    text(size: 18pt, fill: accent, weight: "bold")[our address layer: 9 small modules, each tested on its own],
    [],
  )
  #v(1fr)
  #grid(columns: (1fr, 1fr, 1fr), column-gutter: 0.8cm,
    card[FLASHBACK SET][#text(size: 46pt, weight: "bold")[200] #text(size: 20pt)[spreads]\ #text(size: 17pt, fill: muted)[5 Manga109 series, labelled by us]],
    card[ADDRESS-TERM SET][#text(size: 46pt, weight: "bold")[717] #text(size: 20pt)[lines]\ #text(size: 17pt, fill: muted)[speaker, listener, every right term]],
    card[THE PRODUCT][#text(size: 30pt, weight: "bold")[A reader]\ #text(size: 17pt, fill: muted)[raw pages in, Vietnamese drawn into the balloons]],
  )
  #v(0.5em)
  #source[OpenMantra: 5 series, 214 pages (Hinami et al., 2021). Manga109: Aizawa et al., 2020.]
]

// ---------- 4. Two algorithms ----------
#slide[Decide *when* first, then pick the pair][
  #grid(columns: (1fr, 1fr), column-gutter: 1.2cm,
    [
      #text(size: 20pt, weight: "bold", fill: accent)[1 · Is this page a flashback?]
      #v(-0.2em)
      #grid(columns: (auto, 1fr), column-gutter: 0.6cm, align: horizon,
        block(width: 6.4cm, height: 4.53cm)[
          #image("assets/alg1_page.jpg", width: 100%, height: 100%)
          #place(top + left, rect(width: 20%, height: 100%, stroke: 3pt + warn, fill: none))
        ],
        [
          #set text(size: 19pt)
          #text(fill: accent, weight: "bold")[+2] dark border\
          #text(fill: accent, weight: "bold")[+3] #ja[十年前] "ten years ago"\
          #text(fill: warn, weight: "bold")[−2] past word only in speech\
          #v(0.2em)
          #box(fill: tint, inset: 8pt, radius: 4pt)[*score ≥ 3 → flashback*]
        ],
      )
      #v(0.4em)
      #align(center, diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (2.1cm, 0cm),
        n((0,0), [Present\ ledger], w: 3.6cm), n((1,0), [Flashback\ ledger], hi: true, w: 3.6cm), n((2,0), [Present\ restored], w: 3.6cm),
        edge((0,0), (1,0), "->", label: text(size: 17pt, weight: "bold")[push], label-side: left),
        edge((1,0), (2,0), "->", label: text(size: 17pt, weight: "bold")[pop], label-side: left),
      ))
      #align(center, text(size: 17pt, fill: muted)[The past never writes into the present.])
    ],
    [
      #text(size: 20pt, weight: "bold", fill: accent)[2 · Which pair? First match wins]
      #v(0.1em)
      #diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (0cm, 0.62cm),
        node((0,0), align(left)[*1* · Reader lock], width: 13.5cm, inset: 9pt, corner-radius: 5pt, name: <r1>),
        node((0,1), align(left)[*2* · Ledger pair, sure enough], width: 13.5cm, inset: 9pt, corner-radius: 5pt, name: <r2>),
        node((0,2), align(left)[*3* · Character table], width: 13.5cm, inset: 9pt, corner-radius: 5pt, name: <r3>),
        node((0,3), align(left)[*4* · Cue: #ja[お兄ちゃん] → em – anh], width: 13.5cm, inset: 9pt, corner-radius: 5pt, name: <r4>),
        node((0,4), align(left)[*5* · Neutral "tôi – bạn" + #text(fill: warn)[Needs Review]], width: 13.5cm, inset: 9pt, corner-radius: 5pt, stroke: 1.8pt + accent, fill: tint, name: <r5>),
        edge(<r1>, <r2>, "->"), edge(<r2>, <r3>, "->"), edge(<r3>, <r4>, "->"), edge(<r4>, <r5>, "->"),
      )
      #v(0.2em)
      #text(size: 18pt, fill: muted)[A guess is never saved, so it cannot spread to later pages.]
    ],
  )
  #source[Page: Manga109, _BurariTessenTorimonocho_, p. 91 (Aizawa et al., 2020). Weights tuned once on the 200 spreads (slide 7).]
]

// ---------- 5. Demo ----------
#slide[Same page, with our ledger and without it][
  #grid(columns: (auto, auto, 1fr), column-gutter: 0.6cm, align: top,
    [
      #align(center, text(size: 19pt, weight: "bold", fill: accent)[With the ledger])
      #v(-0.3em)
      #page-with-rings("assets/final/p5-with.jpg", 12.4cm, accent)
    ],
    [
      #align(center, text(size: 19pt, weight: "bold", fill: warn)[Without])
      #v(-0.3em)
      #page-with-rings("assets/final/p5-without.jpg", 12.4cm, warn)
    ],
    [
      #v(0.9cm)
      #text(size: 18pt, fill: muted)[Bill, a mafia thug, to Siora]
      #v(-0.1em)
      #block(width: 100%, fill: tint, inset: 12pt, radius: 6pt)[
        #set text(size: 21pt)
        Muốn *#text(fill: accent)[tao]* dùng súng bắn nát cái não điên của *#text(fill: accent)[mày]* không?
      ]
      #block(width: 100%, fill: soft, inset: 12pt, radius: 6pt)[
        #set text(size: 21pt)
        Muốn *#text(fill: warn)[tôi]* bắn nát cái đầu điên của *#text(fill: warn)[bạn]*…?
      ]
      #v(0.5em)
      #text(size: 19pt)[The ledger keeps *tao – mày* on every line he says to her.]
      #v(1.2em)
      #block(width: 100%, stroke: 1.5pt + accent, inset: 12pt, radius: 6pt)[
        #text(size: 20pt, weight: "bold", fill: accent)[Live demo →]\
        #text(size: 17pt)[upload · read · compare · ledger · lock]
      ]
    ],
  )
  #source[_Tojime no Siora_ p. 5 © 朽鷹みつき, OpenMantra, CC BY-NC 4.0. Both pages drawn by our app; deepseek-v4.1-flash-1017. Ringed: balloons 4, 10, 14.]
]

// ---------- 6. Results: address terms ----------
#let bar-row(label, sub, with, without) = {
  let full = 10.5cm
  grid(columns: (7.6cm, 1fr), column-gutter: 0.5cm, align: horizon,
    [#text(size: 21pt, weight: "bold")[#label]\ #text(size: 16pt, fill: muted)[#sub]],
    [
      #box(width: full * with / 100, height: 0.95cm, fill: accent, radius: (right: 3pt)) #h(0.2cm) #text(size: 26pt, weight: "bold", fill: accent)[#with%]\
      #v(-0.35em)
      #box(width: calc.max(full * without / 100, 2pt), height: 0.95cm, fill: grey, radius: (right: 3pt)) #h(0.2cm) #text(size: 26pt, weight: "bold", fill: muted)[#without%]
    ],
  )
}
#slide[With the ledger, the right term appears far more often][
  #v(0.3em)
  #text(size: 18pt)[#box(width: 0.6cm, height: 0.45cm, fill: accent) With the ledger #h(1cm) #box(width: 0.6cm, height: 0.45cm, fill: grey) Without (no context, told to stay neutral)]
  #v(0.5em)
  #grid(columns: (1fr, 7.6cm), column-gutter: 1cm, align: horizon,
    [
      #bar-row([All lines], [673 labelled lines], 44.3, 9.1)
      #v(0.9em)
      #bar-row([Lines that call the listener], [72 lines], 98.6, 22.2)
    ],
    [
      #block(width: 100%, fill: tint, inset: 16pt, radius: 6pt)[
        #align(center)[
          #text(size: 17pt, fill: muted)[Line by line, only one run is right]\
          #text(size: 54pt, weight: "bold", fill: accent)[241] #text(size: 30pt, fill: muted)[vs] #text(size: 54pt, weight: "bold", fill: muted)[4]\
          #text(size: 16pt, fill: muted)[ledger wins · sign test p < 0.001]
        ]
      ]
    ],
  )
  #v(0.6em)
  #text(size: 18pt, fill: muted)[Why only 44% overall: most lines call no one, and a natural translation drops the term.]
  #source[deepseek-v4.1-flash-1017 via OpenRouter, reasoning off, one run per setting, 5 Dec 2026. Speakers and listeners from our labels. Source: Final_Report §7.3.]
]

// ---------- 7. Results: flashbacks ----------
#slide[Tuning cut false alarms by 76%][
  #v(1fr)
  #grid(columns: (1fr, 1fr, 1fr), column-gutter: 1cm,
    card(fill: tint)[FALSE ALARMS, 200 SPREADS][#big([67 → 16], [after one round of tuning], size: 40pt)],
    card(fill: tint)[F1][#big([0.43 → 0.59], [0.50 on a held-out series], size: 40pt)],
    card(fill: tint)[SPEED][#big([15.7 ms], [per page on one CPU], size: 40pt)],
  )
  #v(1.4em)
  #block(width: 100%, fill: soft, inset: 14pt, radius: 6pt)[
    #text(fill: warn)[*20 of 25 misses* show the past only through drawing style or what people talk about: no signal we compute can see it.]
  ]
  #v(1fr)
  #source[Manga109, 5 series × 40 spreads, labels by the team. Precision 0.33 → 0.65, recall 0.60 → 0.55. Source: Final_Report §7.2, Flashback_Algorithm_Changes.pdf.]
]

// ---------- 8. Against our targets ----------
#let miss = text(fill: warn, weight: "bold")[✗ not met]
#slide[Against our own targets: honest results][
  #grid(columns: (1.2fr, 0.8fr), column-gutter: 1cm,
    [
      #set text(size: 21pt)
      #table(
        columns: (1fr, auto, auto), stroke: (x, y) => if y > 0 { (top: 0.6pt + luma(200)) }, inset: (y: 11pt, x: 6pt),
        align: (left + horizon, right + horizon, right + horizon),
        text(fill: muted, size: 17pt)[TARGET], text(fill: muted, size: 17pt)[RESULT], [],
        [Right address pair > 90%], [*44.3%*], miss,
        [Past scenes found > 95%], [*recall 0.55*], miss,
        [Lines fit their balloon > 98%], [*83.7%*], miss,
        [Reads naturally], [*28 / 30*], text(fill: muted, size: 17pt)[sample],
      )
    ],
    [
      #block(width: 100%, fill: accent, inset: 16pt, radius: 6pt)[
        #set text(fill: white)
        #text(size: 50pt, weight: "bold")[658 / 673]\
        #text(size: 20pt)[pairs came from the character table we approved.]
        #v(0.4em)
        #text(size: 19pt)[So we showed the translator *uses* a pair well. Finding the pair *alone* is the next step.]
      ]
    ],
  )
  #source[Bubble fit: 1,586 translated lines, estimated from the box area, 83.6% without the ledger. Reads naturally: 30 random lines with no pronoun, checked by hand. Source: Final_Report §7.]
]

// ---------- 9. Reflection and next ----------
#slide[What computational thinking gave us, and what is next][
  #grid(columns: (1fr, 1fr, 1fr, 1fr), column-gutter: 0.6cm,
    card[DECOMPOSITION][#text(size: 19pt)[9 modules: every decision replayed alone]],
    card[PATTERNS][#text(size: 19pt)[dark border, #ja[十年前], #ja[お兄ちゃん], #ja[俺] → cues]],
    card[ABSTRACTION][#text(size: 19pt)[a relationship = one directed edge + its proof]],
    card[ALGORITHMS][#text(size: 19pt)[score ≥ 3 → flashback; first match wins]],
  )
  #v(0.8em)
  #text(size: 22pt, weight: "bold", fill: accent)[Next]
  #v(-0.2em)
  #grid(columns: (1fr, 1fr, 1fr), column-gutter: 0.8cm,
    block(width: 100%, stroke: 1.2pt + accent, inset: 14pt, radius: 6pt)[*Learn who speaks while reading*\ #text(size: 18pt, fill: muted)[no hand labels; ask the reader when unsure]],
    block(width: 100%, stroke: 1.2pt + accent, inset: 14pt, radius: 6pt)[*Relationships that change*\ #text(size: 18pt, fill: muted)[built: the translator flags rivals → lovers, the reader confirms; next: a real story]],
    block(width: 100%, stroke: 1.2pt + accent, inset: 14pt, radius: 6pt)[*Start mid-series*\ #text(size: 18pt, fill: muted)[a series sheet with sources, no spoilers]],
  )
  #v(0.6em)
  #text(size: 18pt, fill: muted)[Lesson: fix the metric first, change one thing at a time, keep a test set apart.]
]

// ---------- 10. Summary ----------
#set page(footer: none)
#grid(columns: (1.15fr, 0.85fr), column-gutter: 1cm, align: horizon,
  [
    #text(size: 16pt, fill: muted, tracking: 0.05em)[SUMMARY]
    #v(0.2em)
    #text(size: 40pt, weight: "bold", fill: accent)[A translator that remembers who speaks to whom, and when, and shows its evidence.]
    #v(1em)
    #text(size: 22pt)[Thank you. We welcome your questions.]
  ],
  block(stroke: 0.6pt + grey, inset: 8pt, radius: 6pt)[
    #image("assets/final/ledger-graph.png", width: 100%)
    #align(center, text(size: 15pt, fill: muted)[The ledger of _Tojime no Siora_ in our app: each edge is a directed pair with its proof.])
  ],
)

// ---------- Backup ----------
#set page(footer: context [
  #set text(size: 14pt, fill: muted)
  #h(1fr) B#counter(page).display()
])
#counter(page).update(1)

#slide[Backup · from the MVP (23 Nov) to the final][
  #set text(size: 19pt)
  #table(
    columns: (4.5cm, 1fr, 1.6fr), stroke: (x, y) => if y > 0 { (top: 0.6pt + luma(200)) }, inset: (y: 9pt, x: 6pt),
    text(fill: muted)[], text(fill: muted, size: 16pt)[MVP], text(fill: muted, size: 16pt)[FINAL],
    [*Interface*], [Streamlit page], [Reader: Read · Compare · Context · Metrics; locks with history],
    [*Page*], [coloured boxes], [Vietnamese drawn into the balloons (OCR, erase, lettering)],
    [*Input*], [labelled pages only], [raw page upload; speakers guessed by a vision model],
    [*Model*], [Claude Haiku], [DeepSeek V4.1 Flash; local models (LM Studio, Ollama)],
    [*Data*], [24 simulated situations], [200 labelled spreads + 717 labelled lines],
    [*Tests*], [manual checks], [Python, web and image-service tests; CI on every pull request],
  )
]

#slide[Backup · where each number comes from][
  #set text(size: 17pt)
  #table(
    columns: (1fr, 1.1fr, 1.3fr), stroke: (x, y) => if y > 0 { (top: 0.6pt + luma(200)) }, inset: (y: 8pt, x: 6pt),
    text(fill: muted, size: 15pt)[FIGURE], text(fill: muted, size: 15pt)[SOURCE], text(fill: muted, size: 15pt)[CONDITIONS],
    [44.3 / 9.1%, 98.6 / 22.2%], [`results/om_live_*_score.json`], [deepseek-v4.1-flash-1017, oracle speakers, 1 run, 5 Dec],
    [241 vs 4 lines], [Final_Report §7.3], [exact sign test, lines as independent],
    [658 / 673 from the table], [Final_Report §7.3], [offline replay of the resolver],
    [83.7% fit], [Final_Report §7, `score_bubble_length.py`], [box-area estimate, 1,586 lines],
    [F1 0.59, held out 0.50], [Final_Report §7.2], [in-sample; held-out from tuning notes],
    [15.7 ms / page], [Final_Report §6.3], [200 spreads, one CPU, no model call],
    [98 s, \$0.025 for 15 pages], [our run, app log], [OpenRouter, RTX 4060 laptop for OCR and erase],
  )
]

#slide[Backup · run it yourself][
  #v(0.6em)
  #grid(columns: (1fr, 1fr, 1fr), column-gutter: 0.8cm,
    card[1 · SETUP.BAT (ONCE)][#text(size: 19pt)[installs Python and Node packages and the pinned OCR / erase models; choose a remote API or a local model]],
    card[2 · START.BAT][#text(size: 19pt)[opens `127.0.0.1:8000` in any browser]],
    card[3 · READ][#text(size: 19pt)[10 bundled series open from the cache with no model call; uploads are translated live]],
  )
  #v(1fr)
  #text(size: 18pt, fill: muted)[A web app on your own machine and a research tool (compare, inspect, lock). Not yet a browser extension or a hosted site. Guide: Huong_dan_chay_app.pdf.]
]

#slide[Backup · the app asks before a relationship changes][
  #grid(columns: (1.25fr, 1fr), column-gutter: 0.8cm,
    block(stroke: 0.6pt + grey, image("assets/final/relationship-popup-page.png", width: 100%)),
    [
      #image("assets/final/relationship-popup.png", width: 100%)
      #v(0.4em)
      #text(size: 19pt)[The translator flagged _"shall we date too?"_: switch from #strong[tớ – cậu] to #strong[anh – em]?]
      #v(0.3em)
      #text(size: 19pt)[Nothing changes until the reader answers. Here she seems to slap him, so _"no change"_ may be right.]
    ],
  )
  #source[One try with DeepSeek V4.1 Flash; listeners and the starting pair set by hand. Page: Manga109, _PrismHeart_, spread 83, page 36 in the app (Aizawa et al., 2020).]
]
