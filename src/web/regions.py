"""Text regions of a page, and the page JPEG both the browser and the redraw sidecar get."""
from __future__ import annotations

import hashlib
import io
import json
import shutil

from src.data_model import Bubble, PageInput
from src.mt.cache import _safe
from src.page_image import open_page_image
from src.web import redraw_client, uploads
from src.web.series import IMG_DIR, ROOT, Series

_cache: dict[tuple[str, str], list[dict]] = {}  # (sid, pid): dataset pages need one detector run each
REDRAW_CACHE = ROOT / "results" / "redraw_cache"  # sidecar answers take seconds: they outlive the tab and the server


def _stored(sid: str, pid: str, kind: str, make):
    """make()'s answer, kept on disk per page."""
    path = REDRAW_CACHE / _safe(sid) / f"{_safe(pid)}.{kind}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    value = make()
    path.parent.mkdir(parents=True, exist_ok=True)
    uploads._replace(path, json.dumps(value))
    return value


def forget(sid: str | None = None) -> None:
    """Drop the stored answers of one series, or of all of them."""
    for key in [k for k in list(_cache) if sid is None or k[0] == sid]:  # list(): request threads add keys meanwhile
        del _cache[key]
    folder = REDRAW_CACHE / _safe(sid) if sid else REDRAW_CACHE
    if folder.exists():
        shutil.rmtree(folder)


def page_jpeg(page: PageInput) -> bytes:
    buf = io.BytesIO()
    open_page_image(IMG_DIR, page).convert("RGB").save(buf, "JPEG", quality=88)
    return buf.getvalue()


def attach_balloons(bubbles: list[Bubble], detections: list[dict]) -> list[dict]:
    """One TextRegion per annotated bubble, inside the smallest detected balloon covering 80% of its box."""
    balloons = sorted((d["box"] for d in detections if d["cls"] == "bubble"), key=lambda a: a["w"] * a["h"])
    out = []
    for order, b in enumerate(bubbles):
        box = {"x": b.x, "y": b.y, "w": b.w, "h": b.h}
        region = {"id": b.bubble_id, "kind": "free", "box": box, "members": [box], "score": 1, "order": order}
        for a in balloons:
            w = min(b.x + b.w, a["x"] + a["w"]) - max(b.x, a["x"])
            h = min(b.y + b.h, a["y"] + a["h"]) - max(b.y, a["y"])
            if max(w, 0) * max(h, 0) >= 0.8 * b.w * b.h:
                region.update(kind="bubble", bubble=a)
                break
        out.append(region)
    return out


def page_regions(series: Series, page: PageInput, call=redraw_client.call) -> list[dict]:
    if series.group == "Tải lên":  # OCR already stored them at upload time
        data = json.loads(series.path.read_text(encoding="utf-8"))
        return next(p for p in data["pages"] if p["page_id"] == page.page_id)["regions"]
    key = (series.id, page.page_id)
    if key not in _cache:
        _cache[key] = _stored(*key, "regions", lambda: attach_balloons(
            page.bubbles, call("/detect", {"image": redraw_client.b64(page_jpeg(page))})["detections"]))
    return _cache[key]


def page_patches(series: Series, page: PageInput, ids: list[str], call=redraw_client.call) -> dict:
    """The sidecar's erased patches for these regions of the page."""
    digest = hashlib.sha256(json.dumps(ids).encode()).hexdigest()[:16]
    return _stored(series.id, page.page_id, f"patches-{digest}", lambda: call("/inpaint", {
        "image": redraw_client.b64(page_jpeg(page)),
        "regions": page_regions(series, page, call),
        "ids": ids}))
