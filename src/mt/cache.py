"""Disk cache for real model answers.

The key is a hash of the model name and the exact request messages, so any change to the page, the
context, a reader lock, k, theta or the prompt produces a new call; a cached answer is never stale.
Only successful answers are stored: errors propagate and are never cached.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from ..data_model import TranslationResult
from .translate_api import build_request_messages


class CachingTranslator:
    def __init__(self, inner, cache_dir: str | Path) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.name = f"cached-{getattr(inner, 'name', 'translator')}"
        self.hits = 0
        self.calls = 0

    def _path(self, page, order, assignments, drpg, pack, decisions) -> Path:
        messages = build_request_messages(page, order, assignments, drpg, pack, decisions=decisions)
        model = getattr(self.inner, "model", self.inner.name)
        blob = json.dumps({"model": model, "messages": messages}, ensure_ascii=False, sort_keys=True)
        return self.dir / (hashlib.sha256(blob.encode("utf-8")).hexdigest() + ".json")

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        path = self._path(page, order, assignments, drpg, pack, decisions)
        if path.exists():
            self.hits += 1
            items = json.loads(path.read_text(encoding="utf-8"))
            return [TranslationResult(**{**d, "address_pair": tuple(d["address_pair"]) if d["address_pair"] else None})
                    for d in items]
        results = self.inner.translate_page(page, order, assignments, drpg, pack, decisions=decisions)
        self.calls += 1
        path.write_text(json.dumps([asdict(r) for r in results], ensure_ascii=False), encoding="utf-8")
        return results
