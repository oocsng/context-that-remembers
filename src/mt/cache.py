"""Disk cache for real model answers.

The key is a hash of the model name and the exact request messages, so any change to the page, the
context, a reader lock, k, theta or the prompt produces a new call; a cached answer is never stale.
Only successful answers are stored: errors propagate and are never cached.

run_cancellable lets the UI stop a page mid-translation: the page runs in a worker thread and, once
stopped, the cache files that page wrote are deleted and the worker can write nothing more.
"""
from __future__ import annotations

import contextvars
import hashlib
import json
import os
import re
import threading
import time
import uuid
from dataclasses import asdict
from pathlib import Path

from ..data_model import TranslationResult
from .translate_api import build_request_messages


def _safe(page_id: str) -> str:
    """Page id as a file-name stem (no path or glob characters)."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", page_id)


def _write_atomic(path: Path, data: str) -> None:
    """A crash mid-write must not leave half a file under the final name."""
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")  # one per call: two writers never share a temp file
    tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, path)


class Cancelled(RuntimeError):
    """Raised inside an abandoned worker so it stops before spending or storing anything more."""


class CancelToken:
    def __init__(self) -> None:
        self.cancelled = False
        self.written: list[Path] = []
        self.lock = threading.Lock()

    def cancel(self) -> None:
        with self.lock:
            self.cancelled = True
            for path in self.written:
                path.unlink(missing_ok=True)


# Set by run_cancellable inside its worker thread; CachingTranslator reads it, so an abandoned worker
# keeps its own token even after a new page has started.
cancel_token: contextvars.ContextVar[CancelToken | None] = contextvars.ContextVar("cancel_token", default=None)


def run_together(first, second):
    """Run both at once and return both results; the Stop token follows into the second thread."""
    context, box = contextvars.copy_context(), {}  # a new thread starts with an empty context

    def work():
        try:
            box["value"] = context.run(second)
        except BaseException as e:  # noqa: BLE001 - handed back to the caller's thread
            box["error"] = e

    other = threading.Thread(target=work, daemon=True)
    other.start()
    try:
        value = first()
    finally:
        other.join()
    if "error" in box:
        raise box["error"]
    return value, box["value"]


def run_cancellable(fn, tick, poll_s: float = 0.25):
    """Run fn() in a worker thread, calling tick(elapsed_s) while it runs.

    If tick raises (the web session raises Stopped from it when the user clicks Stop),
    the page's cache files are deleted and the exception propagates. The model request already in
    flight cannot be killed; its answer is dropped when it arrives.
    """
    token, box = CancelToken(), {}

    def work():
        cancel_token.set(token)
        try:
            box["value"] = fn()
        except BaseException as e:  # noqa: BLE001 - handed back to the caller's thread
            box["error"] = e

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    t0 = time.monotonic()
    try:
        while worker.is_alive():
            worker.join(poll_s)
            tick(time.monotonic() - t0)
    except BaseException:
        token.cancel()
        raise
    if "error" in box:
        raise box["error"]
    return box["value"]


class CachingTranslator:
    def __init__(self, inner, cache_dir: str | Path, backup_dir: str | Path | None = None) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.name = f"cached-{getattr(inner, 'name', 'translator')}"
        self.hits = 0
        self.calls = 0
        self.backup_dir = Path(backup_dir) if backup_dir else None  # nơi cất câu trả lời cũ khi dịch lại
        self._stamp: str | None = None  # thư mục sao lưu của lần dịch lại đang chạy: mỗi lần dịch lại chỉ một thư mục
        self._refresh: set[str] = set()
        self._asking: dict = {}  # one per request in flight: two identical requests are paid for once
        # shortcut: _asking is never pruned and the counters are unlocked; fine for one reader, revisit for a server

    @property
    def refresh(self) -> set[str]:
        """Page ids translated again from scratch: no cache read, the old answers go to the backup folder."""
        return self._refresh

    @refresh.setter
    def refresh(self, pages) -> None:
        self._refresh = set(pages)
        if not self._refresh:
            self._stamp = None  # the next re-translate opens a new backup folder
        if hasattr(self.inner, "refresh"):
            self.inner.refresh = self._refresh  # the API translator samples these pages at a new temperature

    def _paths(self, page, order, assignments, drpg, pack, decisions) -> tuple[Path, Path]:
        """(current path named after the page, legacy path = hash only). Old files are still read, but only
        files that carry a page id can be found again by page."""
        messages = build_request_messages(page, order, assignments, drpg, pack, decisions=decisions)
        model = getattr(self.inner, "model", self.inner.name)
        blob = json.dumps({"model": model, "messages": messages}, ensure_ascii=False, sort_keys=True)
        digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        return self.dir / f"{_safe(page.page_id)}__{digest}.json", self.dir / f"{digest}.json"

    def _backup(self, file: Path) -> None:
        if not (self.backup_dir and file.exists()):
            return
        self._stamp = self._stamp or time.strftime("%Y%m%d-%H%M%S")
        dest = self.backup_dir / self._stamp / file.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        n = 0
        while dest.exists():  # never overwrite an earlier backup
            n += 1
            dest = dest.with_name(f"{file.stem}.{n}.json")
        file.replace(dest)

    def evict(self, pages) -> None:
        """Move every cached answer of these pages (any context, any model) to the backup folder."""
        for pid in pages:
            for file in sorted(self.dir.glob(f"{_safe(pid)}__*.json")):
                self._backup(file)

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        if not order:  # no model call, so nothing to store or count
            return []
        path, legacy = self._paths(page, order, assignments, drpg, pack, decisions)
        token = cancel_token.get()
        # per token, so a restarted job never waits for a request that Stop abandoned
        with self._asking.setdefault((id(token), path.name), threading.Lock()):
            if token and token.cancelled:
                raise Cancelled()
            if page.page_id in self._refresh:
                for file in (path, legacy):  # evict() already took the files that carry a page id
                    self._backup(file)
            else:
                found = next((f for f in (path, legacy) if f.exists()), None)
                if found:
                    try:
                        cached = [TranslationResult(**{**d, "address_pair": tuple(d["address_pair"]) if d["address_pair"] else None})
                                  for d in json.loads(found.read_text(encoding="utf-8"))]
                    except (OSError, ValueError, KeyError, TypeError):  # a torn or damaged file is a miss: the write below replaces it
                        cached = None
                    if cached is not None:
                        self.hits += 1
                        return cached
            results = self.inner.translate_page(page, order, assignments, drpg, pack, decisions=decisions)
            self.calls += 1
            if any((r.notes or "").startswith("THIẾU") for r in results):  # the model left a line out: ask again next time
                return results
            data = json.dumps([asdict(r) for r in results], ensure_ascii=False)
            if token is None:
                _write_atomic(path, data)
                return results
            with token.lock:  # a stop that lands while the model was answering must keep nothing
                if token.cancelled:
                    raise Cancelled()
                _write_atomic(path, data)
                token.written.append(path)
            return results
