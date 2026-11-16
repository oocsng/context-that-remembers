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
import threading
import time
from dataclasses import asdict
from pathlib import Path

from ..data_model import TranslationResult
from .translate_api import build_request_messages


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


def run_cancellable(fn, tick, poll_s: float = 0.25):
    """Run fn() in a worker thread, calling tick(elapsed_s) while it runs.

    If tick raises (Streamlit interrupts the script at its next UI call when the user clicks Stop),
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
    def __init__(self, inner, cache_dir: str | Path) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.name = f"cached-{getattr(inner, 'name', 'translator')}"
        self.hits = 0
        self.calls = 0
        self.refresh: set[str] = set()  # page ids that skip the cache read and overwrite their answer

    def _path(self, page, order, assignments, drpg, pack, decisions) -> Path:
        messages = build_request_messages(page, order, assignments, drpg, pack, decisions=decisions)
        model = getattr(self.inner, "model", self.inner.name)
        blob = json.dumps({"model": model, "messages": messages}, ensure_ascii=False, sort_keys=True)
        return self.dir / (hashlib.sha256(blob.encode("utf-8")).hexdigest() + ".json")

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        path = self._path(page, order, assignments, drpg, pack, decisions)
        token = cancel_token.get()
        if token and token.cancelled:
            raise Cancelled()
        if path.exists() and page.page_id not in self.refresh:
            self.hits += 1
            items = json.loads(path.read_text(encoding="utf-8"))
            return [TranslationResult(**{**d, "address_pair": tuple(d["address_pair"]) if d["address_pair"] else None})
                    for d in items]
        results = self.inner.translate_page(page, order, assignments, drpg, pack, decisions=decisions)
        self.calls += 1
        data = json.dumps([asdict(r) for r in results], ensure_ascii=False)
        if token is None:
            path.write_text(data, encoding="utf-8")
            return results
        with token.lock:  # a stop that lands while the model was answering must keep nothing
            if token.cancelled:
                raise Cancelled()
            path.write_text(data, encoding="utf-8")
            token.written.append(path)
        return results
