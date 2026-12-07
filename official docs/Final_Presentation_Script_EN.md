# Final presentation script (English)

Deck: `Final_Presentation_Slides.pdf`. Times are for the 7.5-minute version (about 7 minutes, with spare).
Lines marked `✂` can be cut for a 5-minute slot. Speaker A: slides 1-5 and demo. Speaker B: slides 6-9.

## Before going on stage

1. Run `start.bat`, open `http://127.0.0.1:8000` in Chrome or Edge, zoom 100%, notifications off.
2. Check `.env` (`MVP_API_MODEL=deepseek/deepseek-v4.1-flash-1017:floor`, `MVP_VISION_MODEL=anthropic/claude-haiku-5.5`) and an OpenRouter balance above $1.
3. **Tab 1:** **Tải trang lên** (upload pages), pick these from `dataset/Manga109/images/UchiNoNyan'sDiary/`: `000 001 002 003 004 006 007 009 013 018 019 022 023 024 026`. Wait for OCR, press **Dịch cả bộ** (translate all). Leave page 2 open in **Đọc** (read).
4. **Tab 2:** open *Tojime no Siora*, page 5. Turn on **Khám phá** (explore), open **So sánh** (compare), press **Dịch đối chiếu 5 trang** (translate the comparison) once. It does not run by itself.

---

## 1. Title (0:20)

**Say:**
> Good morning. We are Group 2, Generation of Miracles. Our project is a manga translator that remembers who is speaking to whom, and when. The page on the right was translated and redrawn by our app.

**Next:** "Why is that hard? Look at one line."

## 2. One Japanese line, many Vietnamese lines (0:35)

**Point:** the Japanese bubble, then the three arrows, then the right column.

**Say:**
> This line means "I'll wait here". It has no subject and no listener. Vietnamese has to choose: mother to child, boyfriend to girlfriend, or pupil to teacher.
> `✂` Translated line by line, all three become "Tôi sẽ đợi ở đây".
> Time matters too. A teacher and pupil today may have been classmates ten years ago, and in that flashback they should say "tớ – cậu". So address has a direction, and it depends on time.

**Next:** "Here is the part we built for this."

## 3. Our part (0:45)

**Point:** the grey boxes at both ends, then the dashed box.

**Say:**
> Finding balloons, reading the Japanese, translating and drawing make it a usable product. We use existing models for much of that. Our main work is inside the dashed box. We find who speaks to whom, decide whether the page is present or past, record each directed pair in a ledger with its evidence, and pick the pair for each line. It is nine modules, so each decision can be replayed alone.
> To measure it, we labelled 200 two-page spreads for flashbacks and 717 lines for address terms.

**Next:** "Two decisions matter most."

## 4. When picks the ledger, then pick the pair (0:55)

**Point:** left half, then the push/pop diagram, then the ladder from 1 to 5.

**Say:**
> Once we know who is speaking, we ask when. Each page gets a score. A dark border adds 2, which is not enough alone, because night scenes are dark too. A caption such as "ten years ago" adds 3. A score of 3 or more means flashback.
> `✂` A past word that appears only in speech takes 2 away: the character is talking about the past, not showing it.
> A flashback gets its own ledger, so the past never overwrites the present.
> Then we pick the pair, and the first match wins: the reader's lock, the ledger, the character table, then a cue in the line, such as "onii-chan". If nothing matches, we use the neutral "tôi – bạn" and mark the line for review. A guess like that is never saved.

**Next:** "Here is what this changes on a real page."

## 5. Demo (2:00)

**Point:** the three rings on both pages.

**Say:**
> This is the same page twice. Bill, a mafia thug, is threatening Siora. With the ledger he says "tao – mày", which is rough and fits him. Without it, his threat to shoot comes out as the polite "tôi – bạn". Let's look at the app.

| Step | Click | Say |
|---|---|---|
| 1 | Tab 1, **Đọc** | "These are raw pages with no hand labels. The app read them, guessed the speakers and drew Vietnamese into the balloons." |
| 2 `✂` | **Khám phá**, pick a line, show **Ai nói?** (who speaks?) | "Each line shows its speaker and where the pair came from. The reader can correct it." |
| 3 | Tab 2, **So sánh** | "Both versions side by side: with the ledger and without." |
| 4 | **Ngữ cảnh** (context), the ledger graph | "Each arrow is one directed pair, with its evidence." |
| 5 `✂` | **Khoá cặp…** (lock pair), point at **Từ trang 5 trở đi** (from page 5 on), press Esc | "The reader's lock beats every other source." |

**If it fails:** upload not ready or no network, do everything on Tab 2. App silent for 10 seconds, go back to slide 5 and present from the two pictures.

**Hand over:** "My teammate will show what we measured."

## 6. Address terms (0:35)

**Point:** top pair of bars, bottom pair, the 241 box, then the grey note.

**Say:**
> On 673 labelled lines, an accepted term for the listener appears 44.3% of the time with the ledger, and 9.1% without. Speakers and listeners came from our labels, so this tests translation, not speaker finding.
> On the 72 lines where the Japanese addresses the listener, it is 98.6% against 22.2%.
> Comparing line by line, only the ledger run was right on 241 lines, and only the other run on 4.
> Why only 44% overall? Most lines call no one. Natural Vietnamese adds no term there, but our scorer still counts a miss.

**Next:** "Now the flashbacks."

## 7. Flashbacks (0:25)

**Say:**
> One round of tuning cut false alarms from 67 to 16, and F1 rose from 0.43 to 0.59. That 0.59 is on the pages we tuned on. Tuning on four series and testing on the fifth gives 0.50. Analysis takes 15.7 milliseconds a page.
> Our weak point: 20 of 25 misses show the past only through art style or dialogue, which our cues cannot see.

**Next:** "So what did we learn?"

## 8. Computational thinking and next steps (1:00)

**Point:** the four cards left to right, then the three boxes.

**Say:**
> Decomposition: nine modules, so we can trace an error to one step. Pattern recognition: dark borders, time words and ways of calling someone become cues. Abstraction: a relationship is one directed edge with its proof. Algorithms: a score threshold, and first match wins.
> Next, we want to learn who speaks while reading, asking the reader when unsure. Relationships also change. The app already asks before applying a new pair, and we still need to test it on a real story. Last, we want readers to be able to start mid-series without spoilers.

## 9. Summary (0:15)

**Say:**
> A translator that remembers who speaks to whom, and when, and shows its evidence. Thank you. We welcome your questions.

## 10 and backups (not spoken)

| Slide | Open when asked |
|---|---|
| References | Sources and licences |
| B1 | What changed since the MVP? |
| B2 | Where does this number come from? |
| B3 | How do I run it? Is it an extension? |
| B4 | What if a relationship changes? |

---

## Likely questions

**Is 44.3% too low?**
It counts every labelled line, including lines that call no one. On the 72 lines that address the listener it is 98.6%. That subset was defined after the runs.

**Are all misses dropped terms?**
No. In a hand check of 30 misses, 23 had no term for the listener and 25 were right on the self term. One checker, small sample.

**What does 241 against 4 mean?**
Same 673 lines in both runs: 241 right only with the ledger, 4 only without, 57 in both, 371 in neither. p < 0.001 by an exact sign test, which treats lines as independent.

**Is the baseline unfair, since it was told to stay neutral?**
That instruction is a large part of the gap. With an earlier model (Claude Haiku, reasoning off) the baseline often picked a natural term itself, and the result was 41.8% against 18.7%.

**Who wrote the character tables?**
An AI assistant drafted them and team members approved them, after seeing the labels. 658 of 673 pairs came from them. So the result shows the translator uses a given pair well, not that the system discovers relationships by itself.

**Where do speakers come from?**
In the benchmark, from labels. On uploaded pages a vision model guesses them, and we have not formally measured that.

**Is F1 0.59 reliable?**
It is on the tuning pages. On an unseen series it is 0.50 (precision 0.47, recall 0.55), and that is probably still optimistic.

**Why not use a vision model for flashbacks?**
We tried Qwen3-VL 4B locally: it found 47 of 55 past spreads but also flagged 90 of 145 present ones.

**Is it a browser extension?**
No. It is a web app that runs on your own machine.

**What does it cost?**
About $0.025 for the 15-page demo set.

**Why is some Japanese left on the page?**
We only erase and redraw text inside balloons. Sound effects drawn over the art are left alone.
