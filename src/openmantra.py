"""OpenMantra address set -> the pipeline's annotation format (shared by the evaluation script and the demo app).

The pipeline takes "who speaks to whom" as input. OpenMantra has no speaker labels of its own, so
speakers="gold" feeds the annotated speaker/listener: an oracle-speaker setting.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLD = ROOT / "dataset" / "openmantra" / "address_gold.json"
CHARACTERS = ROOT / "dataset" / "openmantra" / "characters.json"
SOURCE = ROOT / "dataset" / "openmantra" / "annotation.json"  # original release; has the panel frames
NAMES = ROOT / "dataset" / "openmantra" / "address_names.json"
BOOKS = ("tojime_no_siora", "tencho_isoro")  # the series with checked address labels and a character table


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
    def truth(p: dict):
        times = {b["gold"]["time"] for b in p["bubbles"]}
        return True if "flashback" in times else False if "present" in times else None
    series = [p for p in pages if p["book_title"] == book]
    table = json.loads(CHARACTERS.read_text(encoding="utf-8")).get(book, {})  # series without a table stay empty
    frames = {p["page_index"]: p.get("frame", []) for b in json.loads(SOURCE.read_text(encoding="utf-8"))
              if b["book_title"] == book for p in b["pages"]}
    return {"chapter_id": book, "sequence": [p["page_id"] for p in series],
            "entities": table.get("entities", []), "relations": table.get("relations", []), "glossary": {},
            "pages": [{"page_id": p["page_id"], "source_title": book, "image_file": p["image_file"],
                       "image_size": p["image_size"], "reading_direction": p["reading_direction"],
                       "is_flashback_truth": truth(p), "frames": frames.get(p["page_index"], []),
                       "bubbles": [bubble(b) for b in p["bubbles"]]}
                      for p in series]}


def export_chapters(out_dir: str | Path, books=BOOKS, speakers: str = "gold") -> dict[str, Path]:
    """Write each series as an annotation file the ChapterRunner can load; returns {book: path}."""
    pages = json.loads(GOLD.read_text(encoding="utf-8"))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for book in books:
        paths[book] = out_dir / f"{book}.json"
        paths[book].write_text(json.dumps(to_chapter(pages, book, speakers), ensure_ascii=False), encoding="utf-8")
    return paths
