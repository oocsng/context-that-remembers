"""Lịch sử đổi xưng hô theo trang: mỗi lần người đọc đổi cặp xưng hô và dịch lại một trang, app ghi lại
cặp trước/sau và các câu trước/sau để xem lại, so sánh và dùng lại cặp cũ. Chỉ là bản ghi; cache dịch
(src/mt/cache.py) vẫn là nơi giữ câu trả lời của model.

File mặc định results/pair_history.json (results/ không được commit); đổi bằng biến môi trường MVP_PAIR_HISTORY.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_ENTRIES = 500  # chỉ giữ các bản ghi mới nhất để file không phình mãi


def history_path(path: str | Path | None = None) -> Path:
    return Path(path or os.environ.get("MVP_PAIR_HISTORY") or ROOT / "results" / "pair_history.json")


def load(path: str | Path | None = None) -> list[dict]:
    f = history_path(path)
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def add(entry: dict, path: str | Path | None = None) -> dict:
    """Ghi thêm một bản ghi (có thêm giờ ghi); trả về bản ghi đã lưu."""
    f = history_path(path)
    entry = {**entry, "at": entry.get("at") or time.strftime("%Y-%m-%d %H:%M:%S")}
    entries = (load(f) + [entry])[-MAX_ENTRIES:]
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)  # ghi xong mới thay, không để lại file dở nếu bị ngắt
    return entry


def for_page(chapter: str, page_id: str, path: str | Path | None = None) -> list[dict]:
    """Các bản ghi của một trang trong một chương, mới nhất trước."""
    return [e for e in reversed(load(path)) if e.get("chapter") == chapter and e.get("page_id") == page_id]


def changed_lines(entry: dict) -> list[tuple[str, str, str]]:
    """(bubble_id, câu trước, câu sau) cho những câu khác nhau giữa hai bản."""
    before, after = entry.get("before", {}).get("lines", {}), entry.get("after", {}).get("lines", {})
    return [(bid, before.get(bid, ""), vi) for bid, vi in after.items() if before.get(bid, "") != vi]
