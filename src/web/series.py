"""Series registry for the web frontend: which series exist and what the data lets each one do."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.benchmark_chapters import export_series
from src.openmantra import GOLD, ROOT, export_chapters

IMG_DIR = ROOT / "dataset"

# OpenMantra merges a sentence that runs through two balloons into one label with one box. The web chapters (not the scored
# gold, not the eval chapters) hold each balloon as its own bubble: (label, tail of its text, the tail's balloon).
# shortcut: one verified page (the detector and OCR found the left balloon in tojime_no_siora-008); add a row per case.
SPLIT_BALLOONS = [("tojime_no_siora-008-02", "スリーサイズは...", "スリーサイズは...", {"x": 322, "y": 62, "w": 66, "h": 132})]


def _split_balloons(paths: dict[str, Path]) -> None:
    for label, tail, ja, box in SPLIT_BALLOONS:
        path = paths.get(label.rsplit("-", 2)[0])
        if path is None:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for page in data["pages"]:
            for i, b in enumerate(page["bubbles"]):
                if b["bubble_id"] == label and b["ja"].endswith(tail):  # an edited dataset leaves the label as it is
                    b["ja"] = b["ja"][:-len(tail)]
                    page["bubbles"].insert(i + 1, {**b, "bubble_id": label + "b", "ja": ja, "bbox": box,
                                                   "reading_order_truth": None})
                    break
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@dataclass(frozen=True)
class Series:
    id: str
    title: str
    group: str
    path: Path
    pages: int
    translatable: bool
    flashback_labels: bool
    address_gold: bool
    speakers: tuple[str, ...]  # speaker ids of the annotation, sorted: the client colours bubbles from this list
    warning: str | None = None  # uploads only: why speakers are missing


def build_registry(out_root: Path, uploads_root: Path | None = None) -> dict[str, Series]:
    """Export every series under out_root; capability flags come from the exported data.
    Uploaded series under uploads_root come last; None means no uploads."""
    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    verified = {p["book_title"] for p in gold if any(b["human_verified"] for b in p["bubbles"])}
    books = list(dict.fromkeys(p["book_title"] for p in gold))  # first-seen order
    openmantra = export_chapters(Path(out_root) / "openmantra", books=books)
    _split_balloons(openmantra)
    found = [("OpenMantra", openmantra)]
    manga109 = ROOT / "dataset/Manga109/flashback_gold.json"
    if manga109.exists():  # local only: Manga109 forbids redistribution
        found.append(("Manga109", export_series(manga109, Path(out_root) / "manga109")))
    reg: dict[str, Series] = {}
    for group, paths in found:
        group_series = []
        for sid, path in paths.items():
            pages = json.loads(path.read_text(encoding="utf-8"))["pages"]
            group_series.append(Series(
                id=sid, title=sid.replace("_", " ")[:1].upper() + sid.replace("_", " ")[1:], group=group,
                path=path, pages=len(pages),
                translatable=any(b.get("speaker") for p in pages for b in p["bubbles"]),
                flashback_labels=any(p.get("is_flashback_truth") is True for p in pages),
                address_gold=group == "OpenMantra" and sid in verified,
                speakers=tuple(sorted({b["speaker"] for p in pages for b in p["bubbles"] if b.get("speaker")}))))
        # shortcut: stable sort keeps source order (OpenMantra gold order, Manga109 sorted ids) inside the translatable split
        group_series.sort(key=lambda s: not s.translatable)
        reg.update((s.id, s) for s in group_series)
    if uploads_root:
        from src.web.uploads import load_uploads  # uploads imports this module
        reg.update(load_uploads(uploads_root))
    return reg
