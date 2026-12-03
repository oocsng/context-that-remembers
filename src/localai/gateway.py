"""Local AI Gateway — server FastAPI tương thích OpenAI cho MVP.

MVP (ApiTranslator) KHÔNG cần sửa code: chỉ đổi biến môi trường
  MVP_API_BASE=http://127.0.0.1:8001/v1
  MVP_API_KEY=local
  MVP_API_MODEL=qwen2.5:3b-instruct
là mọi call "/chat/completions" đi qua gateway: local-first, cổng chất lượng,
fallback API ngoài khi cần.

Endpoint:
  POST /v1/chat/completions   — giao thức OpenAI; response kèm khối "localai"
                                (route/reasons/latency) và header X-LocalAI-Route.
  GET  /v1/models             — liệt kê model local + ngoài (client dò nhanh).
  GET  /healthz               — trạng thái local/external.
  GET  /stats                 — số liệu định tuyến + chi phí.
"""
from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .backends import BackendError, OpenAICompatBackend
from .config import LocalAIConfig
from .router import LocalFirstRouter


class ChatRequest(BaseModel):
    model: str
    messages: list[dict[str, Any]]
    temperature: float = 0.3
    max_tokens: int | None = None
    stream: bool = False


def create_app(cfg: LocalAIConfig | None = None,
               local: OpenAICompatBackend | None = None,
               external: OpenAICompatBackend | None = None,
               router: LocalFirstRouter | None = None) -> FastAPI:
    """factory: cho phép inject backend giả khi test; mặc định dựng từ config."""
    cfg = cfg or LocalAIConfig.from_env()
    local = local or OpenAICompatBackend(
        "local", cfg.local_base, cfg.local_key, cfg.local_model,
        cfg.local_timeout_s)
    external = external or (
        OpenAICompatBackend("external", cfg.external_base, cfg.external_key,
                            cfg.external_model, cfg.external_timeout_s)
        if cfg.external_enabled else None)
    rt = router or LocalFirstRouter(local, external, cfg)

    app = FastAPI(title="Local AI Gateway — Manga Ja→Vi", version="1.0")
    app.state.cfg, app.state.router = cfg, rt

    @app.post("/v1/chat/completions")
    def chat(req: ChatRequest) -> JSONResponse:
        if req.stream:
            raise HTTPException(400, "Gateway chưa hỗ trợ stream=true")
        # Mẹo A/B: model có tiền tố "force-external:" thì thẳng tới API ngoài.
        if req.model.startswith("force-external:"):
            if external is None:
                raise HTTPException(503, "Chưa cấu hình API ngoài (MVP_API_*)")
            t0 = time.perf_counter()
            try:
                content = external.chat(req.messages, req.temperature, max_tokens=req.max_tokens)
            except BackendError as e:
                raise HTTPException(502, f"API ngoài lỗi: {e.reason}") from e
            return _openai_response(content, external.model, {
                "route": "external-forced",
                "external_ms": round((time.perf_counter() - t0) * 1000, 1)})

        dec = rt.handle(req.messages, req.temperature, req.max_tokens)
        if not dec.ok:
            raise HTTPException(
                503, f"Local lỗi và không có (hoặc lỗi) API ngoài: {'; '.join(dec.reasons)}")
        return _openai_response(dec.content, dec.model, {
            "route": dec.route,
            "reasons": dec.reasons,
            "local_ms": round(dec.local_ms, 1),
            "external_ms": round(dec.external_ms, 1)})

    def _openai_response(content: str, model: str, localai: dict) -> JSONResponse:
        body = {
            "id": f"localai-{time.time_ns()}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": content}}],
            "localai": localai,
        }
        return JSONResponse(body, headers={"X-LocalAI-Route": localai["route"]})

    @app.get("/v1/models")
    def models() -> dict:
        data = [{"id": local.model, "owned_by": "local"}]
        if external is not None:
            data.append({"id": external.model, "owned_by": "external"})
            data.append({"id": f"force-external:{external.model}",
                         "owned_by": "external"})
        return {"object": "list", "data": data}

    @app.get("/healthz")
    def healthz() -> dict:
        return {"status": "ok",
                "local": {"base": local.base, "model": local.model},
                "external": ({"base": external.base, "model": external.model}
                             if external else None)}

    @app.get("/stats")
    def stats() -> dict:
        return rt.stats.as_dict()

    return app
