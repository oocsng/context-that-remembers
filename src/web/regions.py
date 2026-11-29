"""Text regions of a page, and the page JPEG both the browser and the redraw sidecar get."""
from __future__ import annotations

import io
import json

from src.data_model import Bubble, PageInput
from src.page_image import open_page_image
from src.web import redraw_client
from src.web.series import IMG_DIR, Series

_cache: dict[tuple[str, str], list[dict]] = {}  # (sid, pid): dataset pages need one detector run each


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
        found = call("/detect", {"image": redraw_client.b64(page_jpeg(page))})
        _cache[key] = attach_balloons(page.bubbles, found["detections"])
    return _cache[key]
