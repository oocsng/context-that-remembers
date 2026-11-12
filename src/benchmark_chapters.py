"""Dựng annotation theo từng bộ truyện từ dataset/Manga109/flashback_gold.json.

Bộ benchmark vẫn đang được gán nhãn: chưa có vi_gold_trans hay người nói, nên mỗi chương
chỉ có chữ Nhật, tọa độ và nhãn flashback. Đọc lại file mỗi lần để nhãn mới tự hiện ra.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


def _page(p: dict) -> dict:
    return {
        "page_id": p["page_id"], "source_title": p["book_title"],
        "image_file": p["image_file"], "image_size": p["image_size"],
        "reading_direction": p["reading_direction"], "is_flashback_truth": p["is_flashback"],
        "bubbles": [{
            "bubble_id": b["bubble_id"], "reading_order_truth": b["reading_order"],
            "bbox": b["bbox"], "ja": b["ja_text"], "vi_gold": b["vi_gold_trans"],
            "speaker": None, "addressee": None, "speaker_confidence": 0.0,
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
        data = {"chapter_id": book, "sequence": [p["page_id"] for p in pages],
                "entities": [], "relations": [], "glossary": {}, "pages": [_page(p) for p in pages]}
        paths[book] = out_dir / f"{book}.json"
        paths[book].write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return paths
