"""Dựng annotation theo từng bộ truyện từ dataset/Manga109/flashback_gold.json.

Bộ benchmark vẫn đang được gán nhãn: chưa có vi_gold_trans, nên mỗi chương có chữ Nhật,
tọa độ, nhãn flashback và người nói/người nghe lấy từ Manga109Dialog (pronoun_ground_truth). Đọc lại file mỗi lần để nhãn mới tự hiện ra.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

XML_DIR = Path(__file__).resolve().parent.parent / "dataset" / "Manga109" / "annotations"


def _frames(book: str) -> dict[int, list[dict]]:
    """Khung tranh theo trang từ XML Manga109 (cùng hệ tọa độ trang đôi với bóng thoại)."""
    path = XML_DIR / f"{book}.xml"
    if not path.exists():
        return {}
    out = {}
    for page in ET.parse(path).getroot().iter("page"):
        out[int(page.get("index"))] = [
            {"x": int(f.get("xmin")), "y": int(f.get("ymin")),
             "w": int(f.get("xmax")) - int(f.get("xmin")), "h": int(f.get("ymax")) - int(f.get("ymin"))}
            for f in page.iter("frame")]
    return out


def _page(p: dict, frames: list[dict]) -> dict:
    def pgt(b: dict) -> dict:
        return b.get("pronoun_ground_truth") or {}
    return {
        "page_id": p["page_id"], "source_title": p["book_title"],
        "image_file": p["image_file"], "image_size": p["image_size"],
        "reading_direction": p["reading_direction"], "is_flashback_truth": p["is_flashback"],
        "frames": frames,
        "bubbles": [{
            "bubble_id": b["bubble_id"], "reading_order_truth": b["reading_order"],
            "bbox": b["bbox"], "ja": b["ja_text"], "vi_gold": b["vi_gold_trans"],
            "speaker": pgt(b).get("speaker") or None, "addressee": pgt(b).get("listener") or None,
            "speaker_confidence": 0.9 if pgt(b).get("speaker") else 0.0,
            # nhãn người gán (oracle, như người nói của OpenMantra): Tier 3 chưa tự phân biệt được dẫn chuyện
            "bubble_type": {True: "narration", False: "speech"}.get(b.get("is_narration")),
        } for b in p["bubbles"]],
    }


def export_series(gt_path: str | Path, out_dir: str | Path) -> dict[str, Path]:
    """Ghi mỗi bộ truyện thành một file annotation trong out_dir; trả về {tên bộ: đường dẫn}."""
    by_book: dict[str, list[dict]] = defaultdict(list)
    for p in json.loads(Path(gt_path).read_text(encoding="utf-8")):
        by_book[p["book_title"]].append(p)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for book, pages in sorted(by_book.items()):
        pages.sort(key=lambda p: p["page_index"])
        frames = _frames(book)
        data = {"chapter_id": book, "sequence": [p["page_id"] for p in pages],
                "entities": [], "relations": [], "glossary": {},
                "pages": [_page(p, frames.get(p["page_index"], [])) for p in pages]}
        paths[book] = out_dir / f"{book}.json"
        paths[book].write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return paths
