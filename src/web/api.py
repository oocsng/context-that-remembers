"""HTTP API of the web frontend: thin routes over one Session."""
from __future__ import annotations

import io
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, model_validator

from src.page_image import open_page_image
from src.web.serialize import (JobOut, MetricsOut, PageOut, SeriesOut, SeriesStateOut, SettingsIO, StatusOut,
                               metrics_out, page_out, series_state_out, status_out)
from src.web.series import IMG_DIR, ROOT, build_registry
from src.web.session import JobBusy, Session, Settings

STATIC = Path(__file__).parent / "static"
BUSY = "Đang có một lượt dịch chạy. Bấm Dừng trước."


class TranslateIn(BaseModel):
    upto: str | None = None
    refresh: Literal["page", "all"] | None = None

    @model_validator(mode="after")
    def _page_needs_upto(self):
        if self.refresh == "page" and self.upto is None:  # Session would replay the whole series
            raise ValueError("refresh='page' cần upto")
        return self


class LockIn(BaseModel):
    speaker: str
    addressee: str
    self_term: str
    target_term: str
    scope: Literal["present", "flashback"]


class UnlockIn(BaseModel):
    speaker: str
    addressee: str
    scope: Literal["present", "flashback"]


def create_app(session: Session | None = None) -> FastAPI:
    session = session or Session(build_registry(ROOT / "results/web_chapters"))
    app = FastAPI(title="Manga address demo")

    @app.exception_handler(JobBusy)
    def _busy(_request, _exc):
        return JSONResponse({"detail": BUSY}, status_code=409)

    def known(sid: str) -> str:
        if sid not in session.registry:
            raise HTTPException(404, "Không có bộ truyện này.")
        return sid

    def job() -> JobOut | None:
        return JobOut.model_validate(session.job) if session.job else None

    @app.get("/api/series")
    def list_series() -> list[SeriesOut]:
        return [SeriesOut.model_validate(s) for s in session.registry.values()]

    @app.get("/api/status")
    def status() -> StatusOut:
        return status_out(session)

    @app.put("/api/settings")
    def put_settings(body: SettingsIO, series: str | None = None) -> JobOut | None:
        session.set_settings(Settings(**body.model_dump()), known(series) if series else None)
        return job()

    @app.get("/api/series/{sid}")
    def series_state(sid: str) -> SeriesStateOut:
        return series_state_out(session, known(sid))

    def page_or_404(sid: str, pid: str):
        try:
            return next(p for p in session.pages(known(sid)) if p.page_id == pid)
        except StopIteration:
            raise HTTPException(404, "Không có trang này.") from None

    @app.get("/api/series/{sid}/pages/{pid}")
    def page(sid: str, pid: str) -> PageOut:
        page_or_404(sid, pid)
        return page_out(session, sid, pid)

    @app.get("/api/series/{sid}/pages/{pid}/image", response_class=Response)
    def page_image(sid: str, pid: str):
        try:
            im = open_page_image(IMG_DIR, page_or_404(sid, pid))
        except FileNotFoundError:
            raise HTTPException(404, "Không có ảnh trang này.") from None
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=88)
        return Response(buf.getvalue(), media_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})

    @app.get("/api/series/{sid}/metrics")
    def metrics(sid: str) -> MetricsOut:
        return metrics_out(session, known(sid))

    @app.post("/api/series/{sid}/translate")
    def translate(sid: str, body: TranslateIn) -> JobOut:
        if body.upto is not None:
            page_or_404(sid, body.upto)
        session.start_translate(known(sid), body.upto, body.refresh)
        return job()

    @app.post("/api/series/{sid}/reset", status_code=204)
    def reset(sid: str) -> None:
        session.reset(known(sid))

    @app.post("/api/series/{sid}/locks")
    def add_lock(sid: str, body: LockIn) -> JobOut | None:
        session.add_lock(known(sid), body.speaker, body.addressee, body.self_term, body.target_term, body.scope)
        return job()

    @app.post("/api/series/{sid}/locks/remove")
    def remove_lock(sid: str, body: UnlockIn) -> JobOut | None:
        session.remove_lock(known(sid), body.speaker, body.addressee, body.scope)
        return job()

    @app.get("/api/job")
    def current_job() -> JobOut | None:
        return job()

    @app.post("/api/job/stop", status_code=204)
    def stop() -> None:
        session.stop()

    if (STATIC / "index.html").exists():
        app.mount("/", StaticFiles(directory=STATIC, html=True))
    else:
        @app.get("/", response_class=PlainTextResponse)
        def no_ui() -> str:
            return "Chưa build giao diện: chạy npm run build trong web/."

    return app
