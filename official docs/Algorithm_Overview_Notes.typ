#set page(paper: "a4", margin: (x: 2.2cm, y: 2.2cm),
  footer: context [#set text(size: 9pt, fill: rgb("#555555")); #h(1fr) #counter(page).display()])
#set text(font: ("Libertinus Serif", "Yu Gothic"), size: 11pt, lang: "en")
#set par(justify: true, leading: 0.65em, spacing: 0.9em)
#set heading(numbering: none)
#let accent = rgb("#2F5F7A")
#let tint = rgb("#E3EBF0")
#let muted = rgb("#555555")
#let warn = rgb("#9A3B2C")
#show heading.where(level: 1): it => { v(0.8em); text(size: 17pt, weight: "bold", fill: accent, it.body); v(-0.5em); line(length: 100%, stroke: 0.8pt + accent); v(0.2em) }
#show heading.where(level: 2): it => block(above: 1em, below: 0.5em, text(size: 12pt, weight: "bold", fill: accent, it.body))
#show table: set par(justify: false)
#let ja(t) = text(font: "Yu Gothic", t)
#let say(body) = block(fill: tint, inset: 9pt, radius: 4pt, width: 100%)[#text(weight: "bold")[Say: ] #body]
#let code(body) = text(size: 9.5pt, fill: muted, body)


#let slide-h(t) = { v(0.4em); text(size: 12pt, weight: "bold", fill: accent, t); v(-0.2em) }

#align(center)[
  #v(1.5cm)
  #text(size: 24pt, weight: "bold", fill: accent)[Context that remembers:\ choosing the right address terms]
  #v(0.5em)
  #text(size: 14pt)[Speaking script]
  #v(0.3em)
  #text(fill: muted)[MVP demo day · 23 November 2026]
]
#v(1cm)

#slide-h[Slide 1: Title]

Hey everyone, today we'll demo our MVP, but first a quick reminder of our scope. We focus on #strong[choosing the right address terms], specifically for Japanese manga.

#slide-h[Slide 2: One line, many translations]

Here is the problem. One Japanese line can have many correct translations, because the line often has no subject and no pronoun. This line, "I'll wait here", can be a mother talking to a child, two friends, or a pupil talking to a teacher. Each one needs a different Vietnamese pair.

On top of that, when the manga jumps into a flashback, the same two characters may need a different pair. If we reuse the present pair in the past, the translation is wrong, and readers notice immediately.

#slide-h[Slide 3: We don't touch the model]

So how do we tackle this? One thing to say up front: #strong[we don't train, fine-tune or modify the AI model at all.] The model stays as it is. Everything we built is ordinary Python functions around it. They work out who is talking to whom and when, and put that answer into the prompt. We also ask the model to reply in a fixed JSON format, with the pronouns it chose in their own field. Then we compare those pronouns with the pair we gave it, so a wrong answer is caught.

#slide-h[Slide 4: Read the address cues]

Step one is a function that reads the cues in the Japanese line. There are several kinds: how the speaker says "I", what they call the listener, family words like "older brother" or "mother", titles like "teacher" or "department head", and the politeness of the ending. In this example, "onii-chan" is a family word, so we already lean towards "em - anh".

#slide-h[Slide 5: Pick the address pair]

Next, the address picker decides the pair. It's a ladder, and it stops at the first step that works. First, the reader lock: the reader can fix a pair by hand in the app, and that always wins.

Second, the ledger, our memory of pairs we already settled for each speaker and listener. If we're confident enough, we reuse it, so the same two characters don't drift between pairs from page to page.

Third, the cues. We check them in a fixed order, and the first match wins: a family word, then a title, then polite speech, then casual speech. A confident result is saved to the ledger for the next page.

If none of these is reliable, we fall back to a neutral "tôi - bạn" and flag the line for review. We never save a neutral guess. Every step is a function with a fixed rule and a number, so we can trace why a pair was chosen.

#slide-h[Slide 6: Time scope]

The last piece is time. A dark border on a page is a hint of a flashback, but it's not enough by itself, so we score several signals. A past-time word in the narration counts the most when it names a time, like "ten years ago"; a vague one like "long ago" needs one more signal. When the score is high enough, we freeze the present book and open a temporary one for the flashback. When the flashback ends, we throw the temporary book away and the present is exactly as it was. So the childhood pair can never overwrite the adult pair.

That's the idea. Now let's see it live. #text(fill: muted)[(Leave the References slide up after the demo.)]

