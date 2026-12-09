# Context that Remembers

Japanese-to-Vietnamese manga translation that keeps track of who is speaking to whom, and when.

[![CI](https://github.com/oocsng/context-that-remembers/actions/workflows/ci.yml/badge.svg)](https://github.com/oocsng/context-that-remembers/actions/workflows/ci.yml)

[Final report](official%20docs/Final_Report.pdf) | [Slides](official%20docs/Final_Presentation_Slides.pdf) | [Trailer](video/intro.mp4) | [Hướng dẫn tiếng Việt](docs/guide.vi.md) | [Evaluation](docs/evaluation.md)

A mafia confrontation. Without the ledger the threats come out with *tôi* and *bạn*, the neutral pair you might use with a stranger. With it they come out with *tao* and *mày*, the rough pair the scene calls for. The address words are circled in red.

| Without the address ledger | With it |
|:---:|:---:|
| <img src="docs/assets/p5-without-marked.jpg" width="400" alt="Manga page translated without the ledger; circled address words: tôi, bạn, tôi, Bạn"> | <img src="docs/assets/p5-with-marked.jpg" width="400" alt="The same page translated with the ledger; circled address words: tao, mày, tao, Mày"> |

<sub>Page from <i>Tojime no Siora</i> © 朽鷹みつき, from the <a href="https://github.com/mantra-inc/open-mantra-dataset">OpenMantra dataset</a> (CC BY-NC 4.0). Translated and redrawn by this app; red circles added.</sub>

## The problem

Japanese dialogue often leaves out the subject and the listener. Vietnamese needs a pair of address terms that depends on who is talking to whom, and the pair from A to B differs from the pair from B to A. A flashback adds a second difficulty: the same two characters may have addressed each other differently in the past.

## How it works

The system keeps a directed **address ledger** with one entry per speaker and listener. Each page is scored for flashback signals (dark gutters, time words). During a flashback the present ledger is set aside and a temporary one is used. The translator receives the chosen pair for every line, and a reader can correct and lock any pair. The report's sections 2 to 5 map this onto the four pillars of computational thinking: decomposition, pattern recognition and abstraction, and algorithm design.

```mermaid
flowchart LR
    A[Page and text] --> B[Reading order]
    B --> C[Speaker and listener]
    C --> D{Flashback?}
    D -- present or flashback --> E[(Address ledger)]
    E --> F[Choose address pair]
    F --> G[Translate with a language model]
    G --> H[Checks]
    H --> I[Vietnamese drawn on the page]
```

## Results

| Measure | Result |
|---|---|
| Accepted address term, all 673 lines | 44.3% with the ledger, 9.1% without |
| Same, on the 72 lines that address the listener | 98.6% with the ledger, 22.2% without |
| Flashback detection, 200 spreads | precision 0.47, recall 0.55, F1 0.50 |
| Lines that fit their bubble (estimate) | 83.7% |
| Names kept, 58 names | 93.1% with the ledger, 100% without |

Read these with their conditions:

- Speaker and listener come from the dataset labels, not from a model. The DeepSeek figures come from one run each.
- Most address pairs come from character tables drafted by an AI assistant and approved by team members who had seen the labels. The comparison run removes more than the ledger.
- The 72-line subset was defined after seeing the results.
- The flashback figures are a leave-one-series-out estimate recorded in the tuning notes and likely optimistic.

Method, error analysis and limits are in the [final report](official%20docs/Final_Report.pdf).

## Quick start

Needs [Python](https://www.python.org/downloads/) 3.10 or later, [Node.js](https://nodejs.org/) 24, and a translation model: a remote OpenAI-compatible API or a local server (Ollama or LM Studio). The repository ships no cached translations, so a fresh clone calls the model.

**Windows:** run `setup.bat` once, then `start.bat`.

**Manual:**

```bash
pip install -r requirements.txt
cp .env.example .env                     # set the API address, key and model
(cd redraw && npm install && npm run models)   # OCR and redraw models, about 160 MB
python -m src.web                        # http://127.0.0.1:8000
```

Tests need no model or network:

```bash
python -m pytest -q
(cd web && npm ci && npm test)
(cd redraw && npm ci && npm test)
```

## Repository layout

| Path | Contents |
|---|---|
| `src/` | Python pipeline (`chapter.py`, `tiers/`, `mt/`), local model gateway, web API |
| `web/` | React and TypeScript interface; the build is committed in `src/web/static/` |
| `redraw/` | Node service: bubble detection, OCR, text removal, lettering |
| `tests/` | Python test suite |
| `scripts/`, `tools/` | Gold-set builders, scoring, evaluation runs, annotation tool |
| `dataset/` | Gold sets and their source data (Manga109 files stay local) |
| `results/` | Saved evaluation outputs and the redraw cache |
| `manual-check/` | Hand checks of 30-line samples |
| `official docs/` | Report, slides, scripts, proposal, specifications |
| `docs/` | Vietnamese guide and evaluation notes |
| `problem/`, `input-output/` | Problem statement and input/output specification |
| `video/` | Project trailer |

## Data and licences

Manga109 page images, annotations and page crops are **not in this repository**, because its terms forbid redistribution. A fresh clone has the five OpenMantra series. On a machine that holds the Manga109 files under `dataset/Manga109/`, the app also lists the five Manga109 series and their tests run. Our page-level flashback labels are in [flashback_labels.csv](dataset/Manga109/flashback_labels.csv).

- [Manga109](http://www.manga109.org/): academic use only, no public redistribution ([citation](dataset/Manga109/CITATION.md)).
- [Manga109Dialog](dataset/Manga109/manga109dialog/CITATION.md): speaker annotations, CC BY 4.0.
- [OpenMantra](dataset/openmantra/CITATION.md): CC BY-NC 4.0, non-commercial use only.
- Trailer (`video/intro.mp4`): pages from the OpenMantra series *Tojime no Siora* (© 朽鷹みつき) and *Balloon Dream*, CC BY-NC 4.0.
- Fonts: Inter and Patrick Hand, SIL Open Font License 1.1 ([licence texts](web/public/fonts/)).
- Libraries bundled in the built web app: [third-party notices](web/public/third-party-notices.txt).
- Models used by `redraw/` are downloaded at setup, not stored here: Baberu OCR (Apache-2.0; trained with the Manga109-s dataset, courtesy of the authors), comic text and bubble detector by ogkalu (Apache-2.0), MI-GAN by Picsart (MIT). All terms, including GPL-3.0 for comic-text-detector, are in [licenses.ts](redraw/server/src/licenses.ts).

### Source code licence

The team's own source code is under the [PolyForm Noncommercial License 1.0.0](LICENSE): free to use, change and share for noncommercial purposes. Commercial use needs written permission from the team; ask by opening an issue in this repository. The licence does not cover the datasets, manga pages (including pages shown in documents and the video), fonts, models or third-party libraries, which keep their own terms, or the team's documents.

## Team

Group 2, "Generation of Miracles": Tien Phat Chau, Truong Giang Ao, Anh Khoa Ho, Nhat Huy Le, Minh Nghia Nguyen.
Computational Thinking (CSC10014), December 2026. Instructor: Trung Hoang Le, PhD.

## Key references

1. Aizawa, K., et al. (2020). *Building a Manga Dataset "Manga109" with Annotations for Multimedia Applications*. IEEE MultiMedia.
2. Hinami, R., Ishiwatari, S., Yasuda, K., & Matsui, Y. (2021). *Towards fully automated manga translation*. AAAI 2021.
3. Kinsui, S. (2003). *Vācharu Nihongo: Yakuwarigo no Nazo*. Tokyo: Iwanami Shoten.
4. Yoshimoto, K. (1988). *Identifying zero pronouns in Japanese dialogue*. Proc. of COLING 1988.
5. Lippmann, P., Skublicki, K., Tanner, J., Ishiwatari, S., & Yang, J. (2025). *Context-informed machine translation of manga using multimodal large language models*. Proc. of COLING 2025, pp. 3444-3464.
