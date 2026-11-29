# Treatment: the ledger, step by step (motion/ledger)

A film in the interface-in-depth style of the intro. It follows the real pipeline (ChapterRunner.process_page) on Tojime no Siora pages 3 to 5, bubble by bubble, through two real runs of the same code. Every string on screen comes from the code, the app's UI or materials/pages.json (dumped by materials/pages.py).

- Run 1, empty ledger: the annotators' relation seeds switched off (character profiles kept, so Bill's profile still says giới tính: nam). Shows the ledger filling itself. Only the Siora → Bill entry is shown; the run also wrote three other entries on page 3 (Bill → Lene tớ – cậu, Lene → Bill tớ – cậu, Bill → Siora anh – tôi), all three different from the annotators' pairs, and the panel says so: "Run 1 wrote 4 rows on page 3. Only this one matches the annotators."
- Run 2, the app as it ships: the ledger starts from the 13 annotator pairs; new evidence is added to an entry that already exists.
- Format: 16:9 1920x1080, 30 fps, about 48 s, no narration. Track: Warm Luminance (121 bpm) from 57.89 s: full band 0 to 16, quiet 16 to 23.9 (the hero inference), drop at 23.94 (the ledger remembers), quiet 29.9 to 35.8 (run 2 seeds), build and full band to the end.
- Look: the app's dark tokens; source chips in the app's colours (Theo sổ green, Suy luận orange, Cần xem lại red). One OM.space world, fov 38: the page and chrome at the back, the work bench (headline, line card, cue chips, rule card, ledger panel) standing off in z on the right.
- Frame 0 is page 3 already lit (fade starts half-way); no signature.

## Rhythm sheet (film time, cuts on Warm Luminance downbeats)

| Stretch | Time | What happens (real data) | Camera |
|---|---|---|---|
| Hook | 0 to 4.1 | page 3, bubble 6 pulsing; "Watch the ledger fill in." | wide oblique, pushing in over the hook |
| Tier 1 | 4.1 to 8.07 | reading order badges 1 to 12 pop in order; "01 → … → 12 · τ = +1.000" | pull out to the whole app, three-quarter |
| Tier 2 | 8.07 to 12.03 | speaker → listener tags on the 7 labelled bubbles (Nhãn người gán, 0.90); ledger panel: "Sổ xưng hô đang dùng trống."; T3 NEW-EDGE Siora->Bill, row with — — | orbit to the bench |
| Bubble 5 | 12.03 to 16.0 | あのぉ: scan finds nothing → tôi – bạn, Cần xem lại, "không có tín hiệu vai"; ledger row stays — — | push to the line card |
| Bubble 6 | 16.0 to 23.94 | もしやトルティヤーノ一家の方でしょうか: でしょう lights (KEIGO_RE) → keigo; Bill | giới tính: nam; infer_pair → keigo → tôi – anh; 0.75 ≥ θ 0.70 → set_pair writes the row (Suy luận) | slow dolly down the bench |
| Page 4 | 23.94 to 29.89 | ここら一帯を仕切るトルティヤー一家の名が聞こえたので: no cue; get_edge(Siora, Bill) → tôi – anh, Theo sổ; "No cue in this line. The ledger remembers." | swing to page 4, then to the ledger |
| Run 2 | 29.89 to 33.85 | "Run 2 · as the app ships"; the 13 seeded pairs cascade in (Theo sổ) | wide on the bench |
| Page 5 | 33.85 to 41.79 | お前もしかして (Bill → Siora): お前 → second_person, rough, rough-male; update_edge adds お前 to ja_terms; get_edge → tao – mày, 0.90 | push to the line, then the row |
| End | 41.79 to end | Context that Remembers, credit | lands flat, slow push, fade out |
