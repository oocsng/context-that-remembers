"""What every model call cost: requests, tokens and dollars, counted per purpose.

OpenRouter returns `usage` (tokens, and the charged `cost` when asked with usage.include) on every
answer. Other OpenAI-compatible servers return tokens only; their cost stays 0 here.
The counters live in this process; each call is also appended to results/usage_log.jsonl.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "results" / "usage_log.jsonl"

# Haiku 5.5 (and others) bill the whole request at a higher rate from this prompt size on (OpenRouter
# "overrides.min_prompt_tokens"). A request should never get near it: it means the context grew unbounded.
PRICE_STEP_TOKENS = 100_000


@dataclass
class Tally:
    requests: int = 0
    prompt_tokens: int = 0
    cached_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    max_prompt_tokens: int = 0
    by_purpose: dict = field(default_factory=dict)  # purpose -> [requests, prompt, completion, cost]

    def add(self, purpose: str, prompt: int, cached: int, completion: int, cost: float) -> None:
        self.requests += 1
        self.prompt_tokens += prompt
        self.cached_tokens += cached
        self.completion_tokens += completion
        self.cost_usd += cost
        self.max_prompt_tokens = max(self.max_prompt_tokens, prompt)
        row = self.by_purpose.setdefault(purpose, [0, 0, 0, 0.0])
        row[0] += 1
        row[1] += prompt
        row[2] += completion
        row[3] += cost


_lock = threading.Lock()
_tally = Tally()


def record(purpose: str, model: str, body: dict, page_id: str | None = None) -> None:
    """Count one answer. body is the parsed JSON reply; a reply without usage counts as one request."""
    usage = body.get("usage") if isinstance(body, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    prompt = int(usage.get("prompt_tokens") or 0)
    completion = int(usage.get("completion_tokens") or 0)
    details = usage.get("prompt_tokens_details") or {}
    cached = int(details.get("cached_tokens") or 0) if isinstance(details, dict) else 0
    cost = float(usage.get("cost") or 0.0)
    with _lock:
        _tally.add(purpose, prompt, cached, completion, cost)
    if prompt >= PRICE_STEP_TOKENS:
        print(f"[usage] {purpose} prompt {prompt} tokens: over the {PRICE_STEP_TOKENS} price step")
    log = LOG  # read at call time: the tests point it elsewhere; None logs nothing
    if log is None:
        return
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "purpose": purpose, "model": model,
                                "page": page_id, "prompt": prompt, "cached": cached,
                                "completion": completion, "cost": cost}) + "\n")
    except OSError:
        pass  # the log is best-effort; a full disk must not fail a page


def snapshot() -> dict:
    with _lock:
        d = asdict(_tally)
        d["by_purpose"] = {k: list(v) for k, v in _tally.by_purpose.items()}
        return d


def reset() -> None:
    global _tally
    with _lock:
        _tally = Tally()


_mean: dict = {}  # (log path, purpose) -> (mtime, mean)


def mean_cost(purpose: str = "page", last: int = 200) -> float | None:
    """Mean charged cost of one call for this purpose over the last calls in the log; None before any.
    What the reader quotes before an extra-cost action (explore mode translates every page twice)."""
    log = LOG
    if log is None:
        return None
    try:
        mtime = log.stat().st_mtime
    except OSError:
        return None
    key = (str(log), purpose)
    if key in _mean and _mean[key][0] == mtime:
        return _mean[key][1]
    costs = []
    try:
        with log.open(encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("purpose") == purpose and row.get("cost"):
                    costs.append(float(row["cost"]))
    except OSError:
        return None
    costs = costs[-last:]
    mean = sum(costs) / len(costs) if costs else None
    _mean[key] = (mtime, mean)
    return mean


def openrouter_extras(base: str) -> dict:
    """Body fields that make OpenRouter report the charged cost; other servers may reject unknown fields."""
    return {"usage": {"include": True}} if "openrouter.ai" in base else {}
