"""Raw manga pages uploaded by the reader become a series the pipeline reads: OCR (sidecar), speakers (vision)."""
from __future__ import annotations

import io
import json
import os
import queue
import re
import shutil
import threading
import time
import uuid
from concurrent.futures import Future
from pathlib import Path

from PIL import Image

from src.localai.config import load_dotenv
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
    load_dotenv(ROOT / ".env")  # a fixed MVP_VISION_* line takes effect without a restart
    return propose_pages(pages, VisionClient(), errors)


def image_file(path: Path) -> str:
    """The annotation's image path: relative to IMG_DIR, absolute when on another Windows drive."""
    try:
        return Path(os.path.relpath(path, IMG_DIR)).as_posix()
    except ValueError:
        return Path(path).as_posix()


def translated_role(region: dict, proposed: str) -> str:
    """The role a region is translated as. Text inside a detected speech balloon is never sfx or a logo: the vision
    prompt says so, and the model still answers sfx at times (「あっ またっ」 on a 15-page upload), which dropped the
    line from the translation without a word. A balloon's title stays narration."""
    if region.get("kind") == "bubble" and proposed not in KEEP_ROLES:
        return "narration" if proposed == "decorative" else "dialogue"
    return proposed


def has_words(ja: str) -> bool:
    """A crest or an ornament read as "ーーー" has nothing to translate: leave the art alone."""
    return any(c.isalnum() and c not in "ーｰ" for c in ja)


def bubble_entry(region: dict, role: str, speaker: str | None = None, to: str | None = None,
                 source: str = "upload") -> dict:
    """The line the pipeline translates for a region. Without a speaker the source says who added it."""
    return {"bubble_id": region["id"], "bbox": {k: round(region["box"][k]) for k in ("x", "y", "w", "h")},
            "ja": region["ja"], "vi_gold": None, "reading_order_truth": None,
            "speaker": speaker, "addressee": to,
            "speaker_confidence": 0.75 if speaker else 0.0, "speaker_source": "vision" if speaker else source,
            "bubble_type": "narration" if role == "narration" else "speech"}


def build_series_json(sid: str, title: str, pages: list[dict]) -> dict:
    """The export_series format. pages: {file, width, height, regions, proposals} in reading order."""
    out = []
    for number, page in enumerate(pages, 1):
        regions, bubbles = [], []
        for region in page["regions"]:
            prop = page["proposals"].get(region["id"])
            asked = prop.role if prop else "dialogue"
            role = translated_role(region, asked)
            regions.append({**region, "role": role, **({"vision_role": asked} if role != asked else {})})
            if role not in KEEP_ROLES or not has_words(region["ja"]):
                continue
            bubbles.append(bubble_entry(region, role, prop.speaker if prop else None, prop.to if prop else None))
        w, h = page["width"], page["height"]
        out.append({"page_id": f"p{number:03d}", "source_title": title, "image_file": page["file"],
                    "image_size": {"w": w, "h": h, "width": w, "height": h},  # Tier 1 reads w and h
                    "reading_direction": "RTL", "is_flashback_truth": False, "frames": [],
                    "regions": regions, "bubbles": bubbles})
    return {"chapter_id": sid, "sequence": [p["page_id"] for p in out],
            "entities": [], "relations": [], "glossary": {}, "pages": out}


def skipped_regions(page: dict) -> list[dict]:
    """Regions of a saved page that carry words but are not translated (taken for sfx, a logo or nothing). Their
    art stays as drawn; the reader is told they were left, and can ask for them (include_region)."""
    kept = {b["bubble_id"] for b in page["bubbles"]}
    return [r for r in page.get("regions", []) if r["id"] not in kept and has_words(r["ja"])]


def _edit_page(path: Path, pid: str, edit):
    """edit(page) on one page of series.json, saved atomically; bubbles stay in region order."""
    data = json.loads(path.read_text(encoding="utf-8"))
    page = next((p for p in data["pages"] if p["page_id"] == pid), None)
    if page is None:
        raise KeyError(pid)
    result = edit(page)
    at = {r["id"]: i for i, r in enumerate(page["regions"])}
    page["bubbles"].sort(key=lambda b: at.get(b["bubble_id"], len(at)))
    _replace(path, json.dumps(data, ensure_ascii=False))
    return result


def include_region(path: Path, pid: str, rid: str) -> dict:
    """The reader asks for a region the page left untranslated: it becomes a line, as narration when it was taken
    for a title, else as dialogue. The vision model's role is kept beside it."""
    def edit(page):
        region = next((r for r in page["regions"] if r["id"] == rid), None)
        if region is None:
            raise KeyError(rid)
        if any(b["bubble_id"] == rid for b in page["bubbles"]):
            return region  # already a line: asking twice changes nothing
        if not has_words(region["ja"]):
            raise ValueError("Vùng này không có chữ để dịch.")
        role = "narration" if region["role"] == "decorative" else "dialogue"
        region.update(vision_role=region.get("vision_role", region["role"]), role=role, reader=True)
        page["bubbles"].append(bubble_entry(region, role, source="reader"))
        return region
    return _edit_page(path, pid, edit)


def add_region(path: Path, pid: str, found: dict) -> dict:
    """A region the detector missed, from a box the reader drew: found = {ja, box, members, bubble} (the sidecar's
    /read, the Japanese as the reader confirmed it). It becomes a line of dialogue with no speaker yet."""
    ja = found["ja"].strip()
    if not has_words(ja):
        raise ValueError("Chưa có chữ nào để dịch trong khung này.")

    def edit(page):
        numbers = [int(m.group(1)) for r in page["regions"] if (m := re.fullmatch(r"r(\d+)", r["id"]))]
        region = {"id": f"r{max(numbers, default=0) + 1}", "kind": "bubble" if found.get("bubble") else "free",
                  "box": found["box"], "members": found["members"] or [found["box"]], "score": 1.0,
                  "order": max((r["order"] for r in page["regions"]), default=-1) + 1, "ja": ja,
                  "role": "dialogue", "reader": True}
        if found.get("bubble"):
            region["bubble"] = found["bubble"]
        page["regions"].append(region)
        page["bubbles"].append(bubble_entry(region, "dialogue", source="reader"))
        return region
    return _edit_page(path, pid, edit)


def read_box(image: bytes, box: dict) -> dict:
    """The sidecar reads a box the reader drew: {ja, box, members, bubble}. Local, no model call."""
    return redraw_client.call("/read", {"image": redraw_client.b64(image), "box": box})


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


def _replace(path: Path, text: str) -> None:
    """Atomic write: a request reading the file sees the old version or the new one."""
    part = path.with_name(f"{path.name}.{uuid.uuid4().hex}.part")  # unique: concurrent writers of one file
    part.write_text(text, encoding="utf-8")
    for attempt in range(40):
        try:
            os.replace(part, path)
            return
        except PermissionError:  # Windows: a reader has the file open for a moment
            if attempt == 39:
                part.unlink(missing_ok=True)
                raise
            time.sleep(0.05)


def run_upload(sid: str, title: str, files, ocr, propose, publish, job, check_stop) -> None:
    """Save, OCR and ask for speakers. series.json is rewritten and published after every answered page,
    so reading starts before the upload ends. Stop or an error keeps those pages; with none, the folder goes."""
    folder = UPLOAD_DIR / sid
    folder.mkdir(parents=True)  # outside the try: never remove a folder this upload did not create
    title = title.strip() or f"Tải lên {time.strftime('%d/%m/%Y')}"
    pages, errors, ready = [], [], []  # ready: speaker answers, one per leading page
    todo, abort, taken = queue.SimpleQueue(), threading.Event(), 0

    def save(note=None):
        data = build_series_json(sid, title, [{**page, "proposals": props} for page, props in zip(pages, ready)])
        warnings = [w for w in (note, errors and f"Chưa đoán được người nói: {errors[0]}") if w]
        if warnings:
            data["warning"] = " ".join(warnings)
        _replace(folder / "series.json", json.dumps(data, ensure_ascii=False))
        publish(load_series(folder / "series.json"))
        job.done = len(ready)

    def unless_stopped():
        nonlocal taken
        while (item := todo.get()) is not None and not abort.is_set():
            check_stop()  # raised from the iterator, so a stop ends the vision calls too
            taken += 1
            yield item

    def answers():
        """One result per page, in order. Speakers are optional: without them a page is ready once read."""
        rest = unless_stopped()  # one iterator: once it has ended, asking it again does not wait on the queue
        try:
            yield from propose(rest, errors)
        except Exception as e:  # noqa: BLE001 - unconfigured or broken vision model
            check_stop()
            errors.append(str(e)[:200] or type(e).__name__)
        if not abort.is_set():
            yield from ({} for _ in range(taken - len(ready)))
            yield from ({} for _ in rest)

    guesses = Future()

    def guess():
        try:
            for props in answers():
                ready.append(props)
                save(None if len(ready) == len(files) else f"Chưa tải xong: mới có {len(ready)}/{len(files)} trang.")
            guesses.set_result(None)
        except BaseException as e:  # noqa: BLE001 - raised again where the result is read
            guesses.set_exception(e)

    try:
        # speakers are asked, still one page at a time and in order, while later pages are being read.
        # A daemon, not a pool: Python joins pool threads at exit, so closing the app would keep paying for calls.
        worker = threading.Thread(target=guess, daemon=True)
        worker.start()
        try:
            for name, data, _ext in files:
                check_stop()
                if guesses.done():
                    break  # it only ends early by failing: raised below
                job.page_id = Path(name).stem
                path = folder / name
                path.write_bytes(data)
                image = path.read_bytes()
                found = ocr(image)
                pages.append({"file": image_file(path), "width": found["width"], "height": found["height"],
                              "regions": found["regions"]})
                todo.put((image, found["regions"]))
            job.page_id = None
        except BaseException:
            abort.set()  # no more billed calls once the upload is over
            raise
        finally:
            todo.put(None)
            worker.join()
        guesses.result()
    except BaseException:
        if not job.done:  # nothing readable was published
            shutil.rmtree(folder, ignore_errors=True)
        else:
            save(f"Tải lên bị dừng: chỉ có {len(ready)}/{len(files)} trang.")
        raise
