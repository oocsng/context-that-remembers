"""LocalFirstRouter — trái tim của Local AI Gateway.

Luồng xử lý một yêu cầu dịch:
  1. Gọi backend cục bộ (Ollama/LM Studio/mlx_lm.server trên chính máy này).
  2. Chạy bộ cổng chất lượng (quality.check_content) trên đầu ra.
  3. Đạt  -> trả về ngay, KHÔNG tốn phí API ngoài.
     Hỏng -> đẩy lên API ngoài (MVP_API_*) — chỉ những câu model nhỏ làm hỏng
     mới phải trả tiền, đó là cách tối ưu chi phí theo yêu cầu đề bài.

Mọi quyết định được ghi vào JSONL (mặc định results/localai_gateway_log.jsonl)
để benchmark so sánh local vs external về sau.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .backends import BackendError, OpenAICompatBackend
from .config import LocalAIConfig
from .quality import check_content, parse_user_payload
from ..mt.translate_api import RESPONSE_FORMAT


@dataclass
class RouteDecision:
    route: str                       # "local" | "external" | "error"
    content: str = ""
    reasons: list[str] = field(default_factory=list)   # lý do rớt cổng
    local_ms: float = 0.0
    external_ms: float = 0.0
    model: str = ""

    @property
    def ok(self) -> bool:
        return self.route in ("local", "external")


@dataclass
class RouterStats:
    total: int = 0
    served_local: int = 0
    escalated: int = 0
    failed: int = 0
    chars_out_local: int = 0
    chars_out_external: int = 0
    saved_cost_usd: float = 0.0    # phí ĐÃ tránh được nhờ xử lý ở local
    spent_cost_usd: float = 0.0    # phí đã trả cho API ngoài (fallback)

    def as_dict(self) -> dict:
        d = asdict(self)
        if self.total:
            d["local_share"] = round(self.served_local / self.total, 3)
        return d


class LocalFirstRouter:
    def __init__(self, local: OpenAICompatBackend,
                 external: OpenAICompatBackend | None,
                 cfg: LocalAIConfig) -> None:
        self.local = local
        self.external = external
        self.cfg = cfg
        self.stats = RouterStats()
        self._lock = threading.Lock()  # the gateway serves requests from several threads

    # ------------------------------------------------------------------ core
    def handle(self, messages: list[dict], temperature: float = 0.3,
               max_tokens: int | None = None) -> RouteDecision:
        expected, glossary = parse_user_payload(messages)

        t0 = time.perf_counter()
        try:
            content = self.local.chat(
                messages, temperature,
                response_format=RESPONSE_FORMAT if expected else None, max_tokens=max_tokens)
        except BackendError as e:
            dec = RouteDecision("external" if self.external else "error",
                                reasons=[f"local {e.reason}"])
            dec.local_ms = (time.perf_counter() - t0) * 1000
            return (self._escalate(messages, temperature, dec, expected, glossary, max_tokens)
                    if self.external else self._fail(dec))
        dec = RouteDecision("local", content=content,
                            model=self.local.model,
                            local_ms=(time.perf_counter() - t0) * 1000)

        verdict = check_content(content, self.cfg, expected, glossary)
        if verdict.ok:
            self._record(dec, expected)
            return dec

        dec.reasons = verdict.reasons
        if self.external:
            return self._escalate(messages, temperature, dec, expected, glossary, max_tokens)
        # Không có API ngoài: vẫn trả bản local kèm cảnh báo trong log.
        self._record(dec, expected)
        return dec

    def _escalate(self, messages: list[dict], temperature: float,
                  dec: RouteDecision, expected: list[dict],
                  glossary: dict[str, str], max_tokens: int | None = None) -> RouteDecision:
        t0 = time.perf_counter()
        try:
            content = self.external.chat(messages, temperature, max_tokens=max_tokens)
        except BackendError as e:
            dec.reasons.append(f"external {e.reason}")
            if dec.content:  # local answered but failed a quality check: a weak answer beats a failed page
                dec.route = "local"
                self._record(dec, expected)
                return dec
            return self._fail(dec)
        dec.route = "external"
        dec.external_ms = (time.perf_counter() - t0) * 1000
        dec.content = content
        dec.model = self.external.model
        self._record(dec, expected)
        return dec

    def _fail(self, dec: RouteDecision) -> RouteDecision:
        dec.route = "error"
        with self._lock:
            self.stats.failed += 1
            self.stats.total += 1
        return dec

    # ----------------------------------------------------------------- logs
    def _record(self, dec: RouteDecision, expected: list[dict]) -> None:
        with self._lock:
            self._record_locked(dec, expected)

    def _record_locked(self, dec: RouteDecision, expected: list[dict]) -> None:
        self.stats.total += 1
        n_out = len(dec.content)
        if dec.route == "local":
            self.stats.served_local += 1
            self.stats.chars_out_local += n_out
            # Giả sử toàn bộ request này lẽ ra phải gọi API ngoài -> đã tránh được.
            self.stats.saved_cost_usd += n_out / 1000 * self.cfg.cost_per_1k_out
        else:
            self.stats.escalated += 1
            self.stats.chars_out_external += n_out
            self.stats.spent_cost_usd += n_out / 1000 * self.cfg.cost_per_1k_out
        self._append_log(dec, expected)

    def _append_log(self, dec: RouteDecision, expected: list[dict]) -> None:
        path: Path = self.cfg.log_file
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "route": dec.route,
                    "model": dec.model,
                    "reasons": dec.reasons,
                    "n_bubbles": len(expected),
                    "local_ms": round(dec.local_ms, 1),
                    "external_ms": round(dec.external_ms, 1),
                    "chars_out": len(dec.content),
                }, ensure_ascii=False) + "\n")
        except OSError:
            pass  # log là best-effort, không được làm hỏng luồng dịch
