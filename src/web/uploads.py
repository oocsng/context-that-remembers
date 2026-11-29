"""Raw manga pages uploaded by the reader become a series the pipeline reads: OCR (sidecar), speakers (vision)."""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import time
from pathlib import Path

from PIL import Image

from src.mt.speakers import KEEP_ROLES, VisionClient, propose_pages
from src.openmantra import ROOT
from src.web import redraw_client
from src.web.series import IMG_DIR, Series

UPLOAD_DIR = ROOT / "results" / "uploads"
MAX_BYTES = 20 * 1024 * 1024
MAX_PAGES = 40
EXTENSIONS = {"PNG": "png", "JPEG": "jpg", "MPO": "jpg", "WEBP": "webp"}  # MPO: a camera JPEG


def check_count(n: int) -> None:
    if not 0 < n <= MAX_PAGES:
        raise ValueError(f"Mỗi lần tải lên cần từ 1 đến {MAX_PAGES} ảnh.")


def _natural(name: str) -> list:
    """2.png before 10.png. The odd parts of the split are the digit runs."""
    return [int(t) if i % 2 else t.lower() for i, t in enumerate(re.split(r"(\d+)", name))]


def validate(files: list[tuple[str, bytes]]) -> list[tuple[str, bytes, str]]:
    """(saved name, bytes, extension) in the order of the original names, which never reach the disk."""
    check_count(len(files))
    out = []
    for number, (name, data) in enumerate(sorted(files, key=lambda f: _natural(f[0])), 1):
        if len(data) > MAX_BYTES:
            raise ValueError(f"Ảnh {name} lớn hơn {MAX_BYTES // (1024 * 1024)} MB.")
        try:
            with Image.open(io.BytesIO(data)) as im:
                ext = EXTENSIONS[im.format]
                im.verify()
            with Image.open(io.BytesIO(data)) as im:
                im.load()  # verify() lets a truncated JPEG through
        except Exception:  # noqa: BLE001 - Pillow raises many types, DecompressionBombError among them
            raise ValueError(f"{name} không phải ảnh PNG, JPEG hoặc WebP đọc được.") from None
        out.append((f"p{number:03d}.{ext}", data, ext))
    return out


def sidecar_ocr(image: bytes) -> dict:
    return redraw_client.call("/ocr", {"image": redraw_client.b64(image)})


def vision_propose(pages, errors: list[str]):
    return propose_pages(pages, VisionClient(), errors)


def image_file(path: Path) -> str:
    """The annotation's image path: relative to IMG_DIR, absolute when on another Windows drive."""
    try:
        return Path(os.path.relpath(path, IMG_DIR)).as_posix()
    except ValueError:
        return Path(path).as_posix()


def build_series_json(sid: str, title: str, pages: list[dict]) -> dict:
    """The export_series format. pages: {file, width, height, regions, proposals} in reading order."""
    out = []
    for number, page in enumerate(pages, 1):
        regions, bubbles = [], []
        for region in page["regions"]:
            prop = page["proposals"].get(region["id"])
            role = prop.role if prop else "dialogue"
            regions.append({**region, "role": role})
            # a crest or an ornament read as "ーーー" has nothing to translate: leave the art alone
            if role not in KEEP_ROLES or not any(c.isalnum() and c not in "ーｰ" for c in region["ja"]):
                continue
            speaker = prop.speaker if prop else None
            bubbles.append({
                "bubble_id": region["id"], "bbox": {k: round(region["box"][k]) for k in ("x", "y", "w", "h")},
                "ja": region["ja"], "vi_gold": None, "reading_order_truth": None,
                "speaker": speaker, "addressee": prop.to if prop else None,
                "speaker_confidence": 0.75 if speaker else 0.0, "speaker_source": "vision" if speaker else "upload",
                "bubble_type": "narration" if role == "narration" else "speech"})
        w, h = page["width"], page["height"]
        out.append({"page_id": f"p{number:03d}", "source_title": title, "image_file": page["file"],
                    "image_size": {"w": w, "h": h, "width": w, "height": h},  # Tier 1 reads w and h
                    "reading_direction": "RTL", "is_flashback_truth": False, "frames": [],
                    "regions": regions, "bubbles": bubbles})
    return {"chapter_id": sid, "sequence": [p["page_id"] for p in out],
            "entities": [], "relations": [], "glossary": {}, "pages": out}


def load_series(path: Path) -> Series:
    data = json.loads(path.read_text(encoding="utf-8"))
    pages = data["pages"]
    return Series(id=path.parent.name, title=pages[0]["source_title"], group="Tải lên", path=path, pages=len(pages),
                  translatable=True, flashback_labels=False, address_gold=False,
                  speakers=tuple(sorted({b["speaker"] for p in pages for b in p["bubbles"] if b["speaker"]})),
                  warning=data.get("warning"))


def load_uploads(root: Path) -> dict[str, Series]:
    found = {}
    for path in sorted(Path(root).glob("*/series.json"), key=lambda p: p.stat().st_mtime):
        if path.parent.suffix == ".deleted":  # a delete that could not remove every file
            continue
        try:
            found[path.parent.name] = load_series(path)
        except (OSError, ValueError, KeyError, IndexError, TypeError):  # a damaged upload must not stop the app
            print(f"Bỏ qua bộ tải lên bị hỏng: {path}")
    return found


def run_upload(sid: str, title: str, files, ocr, propose, job, check_stop) -> Series:
    """Save, OCR, ask for speakers, write series.json. Any exception removes the whole folder."""
    folder = UPLOAD_DIR / sid
    folder.mkdir(parents=True)  # outside the try: never remove a folder this upload did not create
    try:
        pages, images = [], []
        for name, data, _ext in files:
            check_stop()
            job.page_id = Path(name).stem
            path = folder / name
            path.write_bytes(data)
            image = path.read_bytes()
            found = ocr(image)
            pages.append({"file": image_file(path), "width": found["width"], "height": found["height"],
                          "regions": found["regions"]})
            images.append((image, found["regions"]))
            job.done += 1

        def unless_stopped():
            for item in images:
                check_stop()  # raised from the iterator, so a stop ends the vision calls too
                yield item
                job.done += 1  # the next page is asked for once this one is answered

        job.page_id, errors = None, []
        try:
            proposals = propose(unless_stopped(), errors)
        except Exception as e:  # noqa: BLE001 - speakers are optional: the upload stays readable without them
            check_stop()
            errors.append(str(e)[:200] or type(e).__name__)
            proposals = [{} for _ in pages]
        check_stop()
        job.done = job.total  # an unconfigured vision model takes no page
        for page, props in zip(pages, proposals, strict=True):
            page["proposals"] = props
        data = build_series_json(sid, title.strip() or f"Tải lên {time.strftime('%d/%m/%Y')}", pages)
        if errors:
            data["warning"] = f"Chưa đoán được người nói: {errors[0]}"
        out = folder / "series.json"
        out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return load_series(out)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
