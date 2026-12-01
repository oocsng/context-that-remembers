"""Run the pipeline over the OpenMantra address set and write {bubble_id: Vietnamese line} for score_address.py.

The pipeline takes "who speaks to whom" as input (it does not detect speakers from the image). OpenMantra has
no speaker labels of its own, so --speakers gold feeds the annotated speaker/listener: an oracle-speaker
setting that measures whether the right Vietnamese pair is chosen once the speakers are known. Name the
setting when reporting. --address-mode none removes the ledger and context: the baseline to compare against.

Usage (repo root):
  python scripts/translate_openmantra.py --mode live --out results/om_live_ledger.json
  python scripts/translate_openmantra.py --mode live --address-mode none --out results/om_live_none.json
  (the five series run side by side; the two commands can also run at the same time)
  python scripts/score_address.py results/om_live_ledger.json
Modes: live (MVP_API_* in the environment), local (Local AI gateway), offline (mock; no real translation).
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.chapter import ChapterRunner  # noqa: E402
from src.cli import build_translator  # noqa: E402

from src.openmantra import GOLD, to_chapter  # noqa: E402

DATASET = ROOT / "dataset"


def translate(books: list[str], translator, address_mode: str, speakers: str, work_dir: Path,
              workers: int = 1) -> dict[str, str]:
    """Series run side by side (pages inside a series stay in order: each page's context holds the earlier ones)."""
    pages = json.loads(GOLD.read_text(encoding="utf-8"))
    work_dir.mkdir(parents=True, exist_ok=True)

    def one(book: str) -> dict[str, str]:
        path = work_dir / f"{book}_{address_mode}.json"  # the two passes may run at the same time
        path.write_text(json.dumps(to_chapter(pages, book, speakers), ensure_ascii=False), encoding="utf-8")
        runner = ChapterRunner(path, DATASET, translator=translator, address_mode=address_mode)
        return {t.bubble_id: t.vi_c1 for pid in runner.sequence for t in runner.process_page(pid).translations}

    out: dict[str, str] = {}
    with ThreadPoolExecutor(workers) as pool:
        for part in pool.map(one, books):
            out.update(part)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=["offline", "live", "local"], default="live")
    ap.add_argument("--address-mode", choices=["ledger", "none"], default="ledger")
    ap.add_argument("--speakers", choices=["gold", "none"], default="gold",
                    help="gold = feed annotated speaker/listener (oracle); none = no speaker information")
    ap.add_argument("--books", default="tojime_no_siora,balloon_dream,tencho_isoro,boureisougi,rasetugari", help="comma-separated series")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    books = args.books.split(",")
    # One local model answers one page at a time, so parallel series would only queue up there.
    out = translate(books, build_translator(args.mode), args.address_mode, args.speakers,
                    ROOT / "results" / "openmantra_chapters", workers=1 if args.mode == "local" else len(books))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(out)} lines -> {args.out}  (mode={args.mode}, address_mode={args.address_mode}, speakers={args.speakers})")


if __name__ == "__main__":
    main()
