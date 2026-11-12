"""Run the pipeline over the OpenMantra address set and write {bubble_id: Vietnamese line} for score_address.py.

The pipeline takes "who speaks to whom" as input (it does not detect speakers from the image). OpenMantra has
no speaker labels of its own, so --speakers gold feeds the annotated speaker/listener: an oracle-speaker
setting that measures whether the right Vietnamese pair is chosen once the speakers are known. Name the
setting when reporting. --address-mode none removes the ledger and context: the baseline to compare against.

Usage (repo root):
  python scripts/translate_openmantra.py --mode live --out results/om_live_ledger.json
  python scripts/translate_openmantra.py --mode live --address-mode none --out results/om_live_none.json
  python scripts/score_address.py results/om_live_ledger.json
Modes: live (MVP_API_* in the environment), local (Local AI gateway), offline (mock; no real translation).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.chapter import ChapterRunner  # noqa: E402
from src.cli import build_translator  # noqa: E402

GOLD = ROOT / "dataset" / "openmantra" / "address_gold.json"
DATASET = ROOT / "dataset"


def to_chapter(pages: list[dict], book: str, speakers: str) -> dict:
    """One OpenMantra series in the pipeline's annotation format."""
    def bubble(b: dict) -> dict:
        g = b["gold"]
        known = speakers == "gold" and g["speaker"] and (b["human_verified"] or b.get("drafted_by"))
        return {"bubble_id": b["bubble_id"], "reading_order_truth": b["reading_order"], "bbox": b["bbox"],
                "ja": b["text_ja"], "vi_gold": "",
                "speaker": g["speaker"] if known else None,
                "addressee": (g["listener"] or None) if known else None,
                "speaker_confidence": 0.9 if known else 0.0}
    series = [p for p in pages if p["book_title"] == book]
    return {"chapter_id": book, "sequence": [p["page_id"] for p in series],
            "entities": [], "relations": [], "glossary": {},
            "pages": [{"page_id": p["page_id"], "source_title": book, "image_file": p["image_file"],
                       "image_size": p["image_size"], "reading_direction": p["reading_direction"],
                       "is_flashback_truth": None, "bubbles": [bubble(b) for b in p["bubbles"]]}
                      for p in series]}


def translate(books: list[str], translator, address_mode: str, speakers: str, work_dir: Path) -> dict[str, str]:
    pages = json.loads(GOLD.read_text(encoding="utf-8"))
    work_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, str] = {}
    for book in books:
        path = work_dir / f"{book}.json"
        path.write_text(json.dumps(to_chapter(pages, book, speakers), ensure_ascii=False), encoding="utf-8")
        runner = ChapterRunner(path, DATASET, translator=translator, address_mode=address_mode)
        for pid in runner.sequence:
            for t in runner.process_page(pid).translations:
                out[t.bubble_id] = t.vi_c1
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=["offline", "live", "local"], default="live")
    ap.add_argument("--address-mode", choices=["ledger", "none"], default="ledger")
    ap.add_argument("--speakers", choices=["gold", "none"], default="gold",
                    help="gold = feed annotated speaker/listener (oracle); none = no speaker information")
    ap.add_argument("--books", default="tojime_no_siora,tencho_isoro", help="comma-separated series")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = translate(args.books.split(","), build_translator(args.mode), args.address_mode, args.speakers,
                    ROOT / "results" / "openmantra_chapters")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(out)} lines -> {args.out}  (mode={args.mode}, address_mode={args.address_mode}, speakers={args.speakers})")


if __name__ == "__main__":
    main()
