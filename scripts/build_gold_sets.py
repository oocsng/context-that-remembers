"""Build or extend the two gold sets. Re-running never overwrites labels already filled in.

flashback_gold.json  Manga109, the FLASHBACK_SERIES below, PAGES_PER_SERIES spreads
                     each. New pages: half picked by flashback cues (dark gutters, time words),
                     half at random (fixed seed). Page images are copied to dataset/Manga109/images/.
address_gold.json    Every OpenMantra text box, kept as context. Boxes with an English I/you/we
                     pronoun or a Japanese address cue are flagged as candidates to label.

Usage (repo root):
  python scripts/build_gold_sets.py --manga109 "<path to Manga109_released_2026_05_21>"
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.tiers.address_cues import NAME_SUFFIXES, extract_cues  # noqa: E402
from src.tiers.gutter import TAU_A, TAU_C, TIME_CUE_PATTERNS, gutter_band_score, ring_dark_ratio  # noqa: E402

DATASET = ROOT / "dataset"
FLASHBACK = DATASET / "Manga109" / "flashback_gold.json"
ADDRESS = DATASET / "openmantra" / "address_gold.json"
OPENMANTRA = DATASET / "openmantra"
PAGES_PER_SERIES = 40
# 5 series, the same shape as OpenMantra: the five of the original 25 with the most flashback-cue
# pages across the whole book (UchiNoNyan'sDiary ties MariaSamaNihaNaisyo and is the demo chapter).
FLASHBACK_SERIES = ("BurariTessenTorimonocho", "Hamlet", "PrismHeart", "UchiNoNyan'sDiary", "YumeNoKayoiji")
EN_PRONOUN = re.compile(r"\b(I|me|my|mine|you|your|yours|we|us|our|ours)\b", re.IGNORECASE)
# Name + honorific as a vocative (健太くん、). Bare names need a cast list, which OpenMantra lacks.
SUFFIXED_NAME = re.compile(r"\w+(?:" + "|".join(map(re.escape, NAME_SUFFIXES)) + r")(?=[、，。！!？?…\s]|$)")
ADDRESS_GOLD_FIELDS = {"speaker": "", "listener": "", "self_terms": [], "address_terms": [],
                       "needs_context": None, "evidence_bubbles": [], "time": ""}


def _write(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ----------------------------------------------------------------- flashback set (Manga109)
def _xml_pages(xml_path: Path) -> dict[int, ET.Element]:
    return {int(p.get("index")): p for p in ET.parse(xml_path).getroot().iter("page")}


def _cue_score(page: ET.Element, image_path: Path) -> int:
    text = "".join(t.text or "" for t in page.iter("text"))
    score = sum(len(re.findall(p, text)) for p in TIME_CUE_PATTERNS)
    im = Image.open(image_path)
    im.draft("L", (500, 500))
    im = im.convert("L")
    im.thumbnail((500, 500))
    arr = np.asarray(im)
    if ring_dark_ratio(arr) > TAU_A and gutter_band_score(arr)[0] > TAU_C:
        score += 2
    return score


def _new_page(book: str, page: ET.Element, selected_by: str) -> dict:
    idx = int(page.get("index"))
    texts = list(page.iter("text"))
    return {
        "page_id": f"MN109-{book}-{idx:03d}",
        "book_title": book,
        "page_index": idx,
        "image_file": f"Manga109/images/{book}/{idx:03d}.jpg",
        "image_size": {"w": int(page.get("width")), "h": int(page.get("height"))},
        "reading_direction": "RTL",
        "is_flashback": None,  # unlabelled; excluded from flashback metrics until filled in
        "selected_by": selected_by,
        "annotation_metadata": {"annotator": "", "status": "pending_human_review",
                                "verified_at": None, "page_notes": ""},
        "total_bubbles": len(texts),
        "bubbles": [{
            "bubble_id": t.get("id"), "reading_order": i,
            "bbox": {"x": int(t.get("xmin")), "y": int(t.get("ymin")),
                     "w": int(t.get("xmax")) - int(t.get("xmin")),
                     "h": int(t.get("ymax")) - int(t.get("ymin"))},
            "ja_text": t.text or "", "vi_gold_trans": "",
            "pronoun_ground_truth": {"speaker": "", "listener": "", "pronoun_pair": ""},
            "is_narration": None, "time": "",
            "human_verified": False, "annotator_notes": "",
        } for i, t in enumerate(texts, 1)],
    }


def build_flashback(manga109: Path, pages_per_series: int = PAGES_PER_SERIES) -> list[dict]:
    pages = [p for p in json.loads(FLASHBACK.read_text(encoding="utf-8"))
             if p["book_title"] in FLASHBACK_SERIES]
    for p in pages:
        p.setdefault("selected_by", "original")
    for b in (b for p in pages for b in p["bubbles"]):
        b.setdefault("is_narration", None)  # narration box vs character speech
        b.setdefault("time", "")            # "present" | "flashback" per bubble
    books = sorted(FLASHBACK_SERIES)
    added = []
    for book in books:
        have = {p["page_index"] for p in pages if p["book_title"] == book}
        need = pages_per_series - len(have)
        if need <= 0:
            continue
        xml = _xml_pages(manga109 / "annotations" / f"{book}.xml")
        img_dir = manga109 / "images" / book
        pool = [i for i, pg in sorted(xml.items())
                if i > 0 and i not in have and any(True for _ in pg.iter("text"))
                and (img_dir / f"{i:03d}.jpg").exists()]
        scores = {i: _cue_score(xml[i], img_dir / f"{i:03d}.jpg") for i in pool}
        cued = sorted((i for i in pool if scores[i] > 0), key=lambda i: (-scores[i], i))
        picks = [(i, "cue") for i in cued[:(need + 1) // 2]]
        rest = [i for i in pool if i not in {i for i, _ in picks}]
        rng = random.Random(f"{book}-109")
        picks += [(i, "random") for i in rng.sample(rest, min(need - len(picks), len(rest)))]
        for i, how in sorted(picks):
            added.append(_new_page(book, xml[i], how))
            dest = DATASET / "Manga109" / "images" / book / f"{i:03d}.jpg"
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copy2(img_dir / f"{i:03d}.jpg", dest)
    pages += added
    pages.sort(key=lambda p: (p["book_title"], p["page_index"]))
    _write(FLASHBACK, pages)
    return pages


# ----------------------------------------------------------------- address set (OpenMantra)
def candidate_reasons(text_ja: str, text_en: str) -> list[str]:
    reasons = []
    if EN_PRONOUN.search(text_en or ""):
        reasons.append("en_pronoun")
    cues = extract_cues(text_ja or "")
    if cues.vocatives or cues.second_person or cues.self_terms or SUFFIXED_NAME.search(text_ja or ""):
        reasons.append("ja_cue")
    return reasons


def _covering_speaker(box: tuple, old_boxes: list, min_cover: float = 0.7) -> str | None:
    """Speaker of the old box covering >= min_cover of this box (the 2026 release re-drew boxes)."""
    area = max(1, (box[2] - box[0]) * (box[3] - box[1]))
    best, name = 0.0, None
    for ob, n in old_boxes:
        w = min(box[2], ob[2]) - max(box[0], ob[0])
        h = min(box[3], ob[3]) - max(box[1], ob[1])
        cover = max(0, w) * max(0, h) / area
        if cover > best:
            best, name = cover, n
    return name if best >= min_cover else None


def import_manga109dialog(manga109: Path, dialog_dir: Path = DATASET / "Manga109" / "manga109dialog") -> int:
    """Fill empty speakers in flashback_gold.json from Manga109Dialog (human-annotated, CC BY 4.0).

    Manga109Dialog ids refer to annotations.v2021.12.30; the gold set uses the 2026 release, whose
    text ids differ. Boxes are matched on page index + exact coordinates, then on identical text.
    Returns how many bubbles got a speaker.
    """
    pages = json.loads(FLASHBACK.read_text(encoding="utf-8"))
    filled = 0
    for book in sorted({p["book_title"] for p in pages}):
        old = ET.parse(manga109 / "annotations.v2021.12.30" / f"{book}.xml").getroot()
        names = {c.get("id"): c.get("name") for c in old.iter("character")}
        by_id = {e.get("id"): e for e in old.iter() if e.get("id")}
        text_page = {t.get("id"): int(pg.get("index")) for pg in old.iter("page") for t in pg.iter("text")}
        speaker_of = {}  # (page, key) -> character name, key = coordinates or text
        boxes_on: dict[int, list] = {}  # page -> [(old box, name)] for the overlap fallback
        for link in ET.parse(dialog_dir / f"{book}.xml").getroot().iter("speaker_to_text"):
            text, who = by_id.get(link.get("text_id")), by_id.get(link.get("speaker_id"))
            name = names.get(who.get("character")) if who is not None else None
            if text is None or not name:
                continue
            page = text_page[text.get("id")]
            box = tuple(int(text.get(k)) for k in ("xmin", "ymin", "xmax", "ymax"))
            speaker_of[(page, box)] = name
            speaker_of.setdefault((page, text.text or ""), name)
            boxes_on.setdefault(page, []).append((box, name))
        for p in (p for p in pages if p["book_title"] == book):
            for b in p["bubbles"]:
                gt = b["pronoun_ground_truth"]
                if gt["speaker"]:
                    continue  # never overwrite a label someone already set
                bb = b["bbox"]
                box = (bb["x"], bb["y"], bb["x"] + bb["w"], bb["y"] + bb["h"])
                name = (speaker_of.get((p["page_index"], box)) or speaker_of.get((p["page_index"], b["ja_text"]))
                        or _covering_speaker(box, boxes_on.get(p["page_index"], [])))
                if name:
                    gt["speaker"] = name
                    b["speaker_source"] = "manga109dialog"
                    filled += 1
    _write(FLASHBACK, pages)
    return filled


def build_address() -> list[dict]:
    old = {}
    if ADDRESS.exists():
        old = {b["bubble_id"]: b for p in json.loads(ADDRESS.read_text(encoding="utf-8"))
               for b in p["bubbles"]}
    source = json.loads((OPENMANTRA / "annotation.json").read_text(encoding="utf-8"))
    pages = []
    for book in source:
        title = book["book_title"]
        for page in book["pages"]:
            idx = page["page_index"]
            image_file = "openmantra/" + page["image_paths"]["ja"]
            w, h = Image.open(DATASET / image_file).size
            bubbles = []
            for i, t in enumerate(page["text"], 1):
                bid = f"{title}-{idx:03d}-{i:02d}"
                reasons = candidate_reasons(t.get("text_ja", ""), t.get("text_en", ""))
                b = {"bubble_id": bid, "reading_order": i,
                     "bbox": {"x": t["x"], "y": t["y"], "w": t["w"], "h": t["h"]},
                     "text_ja": t.get("text_ja", ""), "text_en": t.get("text_en", ""),
                     "candidate": bool(reasons), "candidate_reason": reasons,
                     "gold": dict(ADDRESS_GOLD_FIELDS), "human_verified": False,
                     "annotator": "", "notes": "", "drafted_by": ""}
                prev = old.get(bid)
                if prev:  # keep whatever the team already labelled
                    for k in ("gold", "human_verified", "annotator", "notes", "drafted_by"):
                        b[k] = prev.get(k, b[k])
                bubbles.append(b)
            pages.append({"page_id": f"OM-{title}-{idx:03d}", "book_title": title,
                          "page_index": idx, "image_file": image_file,
                          "image_size": {"w": w, "h": h}, "reading_direction": "RTL",
                          "bubbles": bubbles})
    _write(ADDRESS, pages)
    return pages


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manga109", type=Path, required=True,
                    help="local Manga109 release folder (contains annotations/ and images/)")
    args = ap.parse_args()
    fb = build_flashback(args.manga109)
    filled = import_manga109dialog(args.manga109)
    fb = json.loads(FLASHBACK.read_text(encoding="utf-8"))
    ad = build_address()
    print(f"Manga109Dialog: filled {filled} empty speakers")
    cand = sum(b["candidate"] for p in ad for b in p["bubbles"])
    print(f"flashback_gold.json: {len(fb)} pages, {len({p['book_title'] for p in fb})} series")
    print(f"address_gold.json:   {len(ad)} pages, "
          f"{sum(len(p['bubbles']) for p in ad)} boxes, {cand} candidates")


if __name__ == "__main__":
    main()
