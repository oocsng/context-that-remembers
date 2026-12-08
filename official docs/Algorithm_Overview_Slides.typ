#import "@preview/fletcher:0.5.8": diagram, node, edge

#let accent = rgb("#2F5F7A")
#let tint = rgb("#E3EBF0")
#let muted = rgb("#555555")
#let warn = rgb("#9A3B2C")

#set page(
  width: 33.867cm, height: 19.05cm,
  margin: (x: 1.8cm, top: 1.3cm, bottom: 1.9cm),
  footer: context [
    #set text(size: 18pt, fill: muted)
    #h(1fr) #counter(page).display()
  ],
)
#set text(font: ("Libertinus Serif", "Yu Gothic"), size: 22pt, lang: "en", fill: black)
#set par(leading: 0.6em, spacing: 0.8em)

#let ja(t) = text(font: "Yu Gothic", t)
#let g(j, e) = box[#ja(j) #text(size: 18pt, fill: muted)[#e]#h(0.7em)]
#let slide(title, body) = {
  pagebreak(weak: true)
  text(size: 36pt, weight: "bold", fill: accent, title)
  v(-0.3em)
  line(length: 100%, stroke: 1.2pt + accent)
  v(0.5em)
  body
}
#let n(pos, body, hi: false, name: none, w: 7cm) = node(
  pos, align(center, body), width: w, inset: 10pt, corner-radius: 5pt,
  stroke: if hi { 1.8pt + accent } else { 0.9pt + muted },
  fill: if hi { tint } else { white }, name: name,
)

// ---------- 1. Title ----------
#set page(footer: none)
#v(1fr)
#text(size: 48pt, weight: "bold", fill: accent)[Context that remembers:\ choosing the right address terms]
#v(0.4em)
#line(length: 40%, stroke: 1.5pt + accent)
#v(0.4em)
#text(size: 28pt)[Japanese cues, a relationship ledger and a timeline gate]
#v(1.5em)
#text(size: 22pt, fill: muted)[MVP demo day · 23 November 2026]
#v(1.5fr)
#set page(footer: context [
  #set text(size: 18pt, fill: muted)
  #h(1fr) #counter(page).display()
])

// ---------- 2. Problem ----------
#slide[One line, many correct translations][
  #grid(columns: (1.25fr, 0.75fr), column-gutter: 1cm,
    [
      #set text(size: 20pt)
      #diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (1.4cm, 1.5cm),
        node((0,1), align(center, text(size: 26pt, ja[ここで待ってるよ。]) + [\ #text(size: 18pt, fill: muted)["I will wait here."]]), inset: 12pt, corner-radius: 14pt, name: <b>),
        node((1,0), align(left)[Mẹ chờ con ở đây.\ #text(size: 18pt, fill: muted)[mother to child]], inset: 8pt, corner-radius: 5pt, name: <a1>),
        node((1,1), align(left)[Tớ chờ cậu ở đây.\ #text(size: 18pt, fill: muted)[friend to friend]], inset: 8pt, corner-radius: 5pt, name: <a2>),
        node((1,2), align(left)[Em chờ thầy ở đây.\ #text(size: 18pt, fill: muted)[pupil to teacher]], inset: 8pt, corner-radius: 5pt, name: <a3>),
        edge(<b>, <a1>, "->"), edge(<b>, <a2>, "->"), edge(<b>, <a3>, "->"),
      )
    ],
    [
      #set text(size: 20pt)
      #align(center, diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (0cm, 1.1cm),
        n((0,0), [*Present*\ Hana to manager\ #text(fill: accent)[tôi - trưởng phòng]], w: 8cm, name: <p>),
        n((0,1), [*Flashback*\ same two, as children\ #text(fill: accent)[tớ - cậu]], w: 8cm, name: <f>),
        edge(<p>, <f>, "->", label: text(size: 18pt)[time shift], label-side: left),
      ))
      #v(0.4em)
      #block(width: 100%, stroke: 1.2pt + warn, inset: 10pt, radius: 5pt)[#text(fill: warn)[No time scope: "trưởng phòng" leaks.]]
    ],
  )
]

// ---------- 3. Model untouched ----------
#slide[We don't touch the model][
  #set text(size: 22pt)
  #align(center, diagram(
    node-stroke: 0.9pt, edge-stroke: 1.5pt, spacing: (1.3cm, 2.6cm),
    n((0,0), [*Python code*\ #text(size: 18pt)[cues · ledger · time]], w: 6cm, hi: true, name: <a>),
    n((1,0), [*Prompt*\ #text(size: 18pt)[rules + lines + pair]], w: 6cm, name: <b>),
    n((2,0), [*LLM*\ #text(size: 18pt)[weights unchanged]], w: 6cm, name: <c>),
    n((3,0), [*JSON list*\ #text(size: 18pt)[fixed format]], w: 6cm, name: <d>),
    n((3,1), [*Check*\ #text(size: 18pt)[pronouns match?]], w: 6cm, hi: true, name: <k>),
    edge(<a>, <b>, "->"), edge(<b>, <c>, "->"), edge(<c>, <d>, "->"), edge(<d>, <k>, "->"),
    edge(<a>, (0,1), <k>, "->", stroke: (dash: "dashed", paint: accent, thickness: 1.5pt), label: text(size: 18pt, fill: accent)[our pair], label-side: right, label-pos: 0.3),
  ))
  #v(0.2em)
  #block(fill: tint, inset: 12pt, radius: 5pt, width: 100%)[
    #set text(size: 20pt)
    #raw(lang: none, "[{\"bubble_id\": \"…\", \"translation_vi\": \"…\", \"chosen_pronouns\": \"em - anh\"}]")
  ]
]

// ---------- 4. Cues ----------
#slide[Read the address cues in the Japanese line][
  #grid(columns: (1fr, 1.15fr), column-gutter: 1cm,
    [
      #align(center, text(size: 20pt, fill: muted)["Big brother, I'll wait here."])
      #v(0.2em)
      #align(center, diagram(
        node-stroke: none, edge-stroke: 1.5pt + accent, spacing: (0.1cm, 1.8cm),
        node((0,0), text(size: 20pt, ja[お兄ちゃん]), name: <t1>),
        node((1,0), text(size: 20pt, ja[、ここで待ってる]), name: <t2>),
        node((2,0), text(size: 20pt, ja[よ。]), name: <t3>),
        node(enclose: (<t1>, <t2>, <t3>), stroke: 0.9pt + black, inset: 12pt, corner-radius: 16pt),
        node((0,1), align(center)[#ja[お兄ちゃん]\ #text(size: 18pt, fill: muted)[vocative:\ older brother]], stroke: 0.9pt + muted, inset: 8pt, corner-radius: 5pt, name: <c1>),
        node((2,1), align(center)[#ja[よ]\ #text(size: 18pt, fill: muted)[register:\ casual ending]], stroke: 0.9pt + muted, inset: 8pt, corner-radius: 5pt, name: <c2>),
        edge(<t1>, <c1>, "->", shift: 0pt),
        edge(<t3>, <c2>, "->", shift: 0pt),
      ))
      #v(0.5em)
      #block(fill: tint, inset: 12pt, radius: 5pt, width: 100%)[
        #set text(size: 22pt)
        *kinship → em - anh*
      ]
    ],
    [
      #set text(size: 20pt)
      #table(
        columns: (4.6cm, 1fr), stroke: none, inset: (y: 7pt), align: (left + horizon, left + horizon),
        text(fill: accent, weight: "bold")[Self term], [#g[俺][I, rough] #g[私][I, neutral]],
        text(fill: accent, weight: "bold")[Second person], [#g[お前][you, rough] #g[あなた][you, polite]],
        text(fill: accent, weight: "bold")[Kinship], [#g[兄さん][brother] #g[母さん][mother]],
        text(fill: accent, weight: "bold")[Title], [#g[先生][teacher] #g[部長][department head]],
        text(fill: accent, weight: "bold")[Name + suffix], [#g[涼さん][name + polite]],
        text(fill: accent, weight: "bold")[Register], [#g[です・ます][polite] #g[よ・ね][casual]],
        text(fill: accent, weight: "bold")[Voice], [#g[かしら・わよ][female] #g[じゃ・わし][elderly]],
      )
    ],
  )
]

// ---------- 5. Address picker ----------
#slide[Pick the address pair][
  #grid(columns: (0.7fr, 1.3fr), column-gutter: 1cm,
    [
      #set text(size: 24pt)
      #diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (0cm, 0.9cm),
        node((0,0), align(left)[*1. Reader lock* · 1.0], width: 9.5cm, inset: 9pt, corner-radius: 5pt, name: <r1>),
        node((0,1), align(left)[*2. Ledger pair* · ≥ 0.7], width: 9.5cm, inset: 9pt, corner-radius: 5pt, name: <r2>),
        node((0,2), align(left)[*3. Cues* · ≥ 0.7 → saved], width: 9.5cm, inset: 9pt, corner-radius: 5pt, name: <r3>),
        node((0,3), align(left)[*4. Neutral* "tôi - bạn"\ #text(size: 20pt)[[Needs Review] · not saved]], width: 9.5cm, inset: 9pt, corner-radius: 5pt, stroke: 1.8pt + accent, fill: tint, name: <r4>),
        edge(<r1>, <r2>, "->"), edge(<r2>, <r3>, "->"), edge(<r3>, <r4>, "->"),
      )
    ],
    [
      #set text(size: 22pt)
      *Cue → pair* (first match wins)
      #table(
        columns: (3.2cm, 1fr, 2.4cm), stroke: (x, y) => if y > 0 { (top: 0.5pt + luma(190)) }, inset: (y: 8pt, x: 5pt),
        align: (left + horizon, left + horizon, right + horizon),
        [Kinship], [#g[お兄ちゃん][older brother]\ → #box[em - anh]], [0.9],
        [Title], [#g[部長][dept. head]\ → #box[tôi - trưởng phòng]], [0.85],
        [Keigo], [tôi - anh / chị], [0.75],
        [Mirror], [reuse / swap pair], [#box[≤ 0.8]],
        [Casual], [tớ - cậu · tao - mày], [0.72],
      )
    ],
  )
]

// ---------- 6. Time scope ----------
#slide[Time scope: keep the past out of the present book][
  #grid(columns: (0.85fr, 1.15fr), column-gutter: 1cm,
    [
      #block(width: 12.8cm, height: 9.05cm)[
        #image("assets/alg1_page.jpg", width: 100%)
        #place(top + left, rect(width: 20%, height: 100%, stroke: 3pt + warn, fill: none))
        #place(top + left, dx: 31%, dy: 2%, box(fill: white, inset: 4pt, text(size: 18pt, fill: warn, weight: "bold")[dark border / gutter]))
        #place(top + left, dx: 20%, dy: 6.5%, line(length: 1.05cm, stroke: 3pt + warn))
        #place(top + left, dx: 20% + 1.05cm, dy: 6.5% - 7pt, polygon(fill: warn, (0pt, 0pt), (12pt, 7pt), (0pt, 14pt)))
      ]
      #text(size: 18pt, fill: muted)[_BurariTessenTorimonocho_ p. 91 © 佐佐木あつし, Manga109 (Aizawa et al., 2020)]
      #v(0.2em)
      #text(size: 20pt)[Dark alone (+2) never enters.]
    ],
    [
      #set text(size: 20pt)
      *Enter if score ≥ 3*
      #table(
        columns: (1.8cm, 1fr), stroke: none, inset: (y: 4pt), align: (right + horizon, left + horizon),
        text(fill: accent, weight: "bold")[+2], [dark border / gutter],
        text(fill: accent, weight: "bold")[+3], [narration names a time, e.g. #g[十年前][ten years ago]],
        text(fill: accent, weight: "bold")[+2], [narration vague past word, e.g. #g[昔][long ago]],
        text(fill: warn, weight: "bold")[−2], [past word in speech only],
        text(fill: warn, weight: "bold")[−1], [no past word],
        text(fill: accent, weight: "bold")[+1], [pair clashes with ledger],
      )
      *Exit ≥ 3:* +2 white page · +1 no past word · +3 #g[現在][now] · +1 pair
      #v(0.3em)
      #align(center, diagram(
        node-stroke: 0.9pt, edge-stroke: 1.3pt, spacing: (2.4cm, 0cm),
        n((0,0), [Present\ book], w: 3.6cm), n((1,0), [Temporary book\ #text(size: 18pt)[present frozen]], hi: true, w: 4.6cm), n((2,0), [Present book\ #text(size: 18pt)[restored]], w: 3.6cm),
        edge((0,0), (1,0), "->", label: text(size: 18pt, weight: "bold")[PUSH], label-side: left),
        edge((1,0), (2,0), "->", label: text(size: 18pt, weight: "bold")[POP], label-side: left),
      ))
    ],
  )
]

// ---------- 7. References ----------
#slide[References][
  #set text(size: 22pt)
  #set par(spacing: 1.1em)
  #enum(
    [Aizawa, K., et al. (2020). _Building a Manga Dataset "Manga109" with Annotations for Multimedia Applications_. IEEE MultiMedia.],
    [Kinsui, S. (2003). _Vācharu Nihongo: Yakuwarigo no Nazo_ (The Mystery of Role Language). Tokyo: Iwanami Shoten.],
    [Yoshimoto, K. (1988). _Identifying zero pronouns and analyzing summary sentences in Japanese dialogue_. Proc. of COLING 1988.],
    [Lippmann, P., Skublicki, K., Tanner, J., Ishiwatari, S., & Yang, J. (2025). _Context-informed machine translation of manga using multimodal large language models_. Proc. of COLING 2025, pp. 3444-3464.],
  )
]
