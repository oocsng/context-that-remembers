"""HTTP API of the web frontend: thin routes over one Session."""
from __future__ import annotations

import re
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Literal

import requests
from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from src.web import redraw_client, regions, uploads
from src.web.serialize import (JobOut, MetricsOut, PageOut, SeriesOut, SeriesStateOut, SettingsIO, StatusOut,
                               metrics_out, page_out, series_state_out, status_out)
from src.web.series import ROOT, build_registry
from src.web.session import JobBusy, Session, Settings

STATIC = Path(__file__).parent / "static"
BUSY = "Đang có một tác vụ chạy. Bấm Dừng trước."
NO_IMAGE = "Không có ảnh trang này."
SIDECAR_FAILED = "OCR/vẽ lại gặp lỗi. Thử lại."
LOCAL_ORIGIN = re.compile(r"https?://(127\.0\.0\.1|localhost)(:\d+)?")


class TranslateIn(BaseModel):
    upto: str | None = None
    refresh: Literal["page", "all"] | None = None

    @model_validator(mode="after")
    def _page_needs_upto(self):
        if self.refresh == "page" and self.upto is None:  # Session would replay the whole series
            raise ValueError("refresh='page' cần upto")
        return self


class PatchesIn(BaseModel):
    ids: list[str]


class LockIn(BaseModel):
    speaker: str
    addressee: str
    self_term: str
    target_term: str
    scope: Literal["present", "flashback"]
    from_page: str | None = None  # the relationship changes at this page; None = the whole series


class BoxIn(BaseModel):
    x: float
    y: float
    w: float = Field(gt=0)
    h: float = Field(gt=0)


class FoundIn(BaseModel):
    """What /read found, with the Japanese as the reader confirmed it."""
    ja: str = Field(min_length=1, max_length=500)
    box: BoxIn
    members: list[BoxIn] = Field(max_length=50)
    bubble: BoxIn | None = None


class FoundOut(BaseModel):
    ja: str
    box: dict
    members: list[dict]
    bubble: dict | None


class UnlockIn(BaseModel):
    speaker: str
    addressee: str
    scope: Literal["present", "flashback"]
    from_page: str | None = None


class SpeakerIn(BaseModel):
    page_id: str
    bubble_id: str
    speaker: str | None = None    # a person's id, or a new name; None = nobody / unknown
    addressee: str | None = None


class SpeakerRemoveIn(BaseModel):
    page_id: str
    bubble_id: str


class DismissIn(BaseModel):
    speaker: str
    addressee: str
    scope: Literal["present", "flashback"]
    pair: list[str]


def create_app(session: Session | None = None) -> FastAPI:
    session = session or Session(build_registry(ROOT / "results/web_chapters", uploads.UPLOAD_DIR))
    app = FastAPI(title="Manga address demo")

    @app.exception_handler(JobBusy)
    def _busy(_request, _exc):
        return JSONResponse({"detail": BUSY}, status_code=409)

    def known(sid: str) -> str:
        if sid not in session.registry:
            raise HTTPException(404, "Không có bộ truyện này.")
        return sid

    def local_only(request: Request, message: str) -> None:
        origin = request.headers.get("origin")
        if origin is not None and not LOCAL_ORIGIN.fullmatch(origin):
            raise HTTPException(403, message)

    def job() -> JobOut | None:
        return JobOut.model_validate(session.job) if session.job else None

    @app.get("/api/series")
    def list_series() -> list[SeriesOut]:
        return [SeriesOut.model_validate(s) for s in session.registry.values()]

    @app.post("/api/uploads")
    def upload(request: Request, files: list[UploadFile] = File([]), title: str = Form("")) -> JobOut:
        # multipart needs no CORS preflight: without this any website could spend the vision key
        local_only(request, "Chỉ tải lên được từ giao diện chạy trên máy này.")
        try:
            uploads.check_count(len(files))
            checked = uploads.validate([(f.filename or "", f.file.read(uploads.MAX_BYTES + 1)) for f in files])
        except ValueError as e:
            raise HTTPException(400, str(e)) from None
        return JobOut.model_validate(session.start_upload(title, checked))

    @app.get("/api/upload")
    def current_upload() -> JobOut | None:
        return JobOut.model_validate(session.upload) if session.upload else None

    @app.post("/api/upload/stop", status_code=204)
    def stop_upload(request: Request) -> None:
        local_only(request, "Chỉ dừng được từ giao diện chạy trên máy này.")
        session.stop_upload()

    @app.get("/api/status")
    def status() -> StatusOut:
        return status_out(session)

    @app.put("/api/settings")
    def put_settings(body: SettingsIO, series: str | None = None) -> JobOut | None:
        started = session.set_settings(Settings(**body.model_dump()), known(series) if series else None)
        return JobOut.model_validate(started) if started else None

    @app.get("/api/series/{sid}")
    def series_state(sid: str) -> SeriesStateOut:
        return series_state_out(session, known(sid))

    @app.delete("/api/series/{sid}", status_code=204)
    def delete_upload(request: Request, sid: str) -> None:
        local_only(request, "Chỉ xoá được từ giao diện chạy trên máy này.")
        if session.registry[known(sid)].group != "Tải lên":
            raise HTTPException(403, "Chỉ xoá được bộ đã tải lên.")
        try:
            session.remove_upload(sid)
        except OSError as e:
            print(f"Delete upload {sid}: {e!r}")
            raise HTTPException(500, "Không xoá được bộ này. Thử lại.") from None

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
            data = regions.page_jpeg(page_or_404(sid, pid))
        except FileNotFoundError:
            raise HTTPException(404, NO_IMAGE) from None
        return Response(data, media_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})

    @contextmanager
    def redrawing():
        try:
            yield
        except FileNotFoundError:
            raise HTTPException(404, NO_IMAGE) from None
        except redraw_client.RedrawUnavailable:
            raise HTTPException(503, redraw_client.INSTALL_MSG) from None
        except (RuntimeError, requests.Timeout) as e:
            print(f"Redraw sidecar: {e!r}")
            raise HTTPException(502, SIDECAR_FAILED) from None

    @app.get("/api/series/{sid}/pages/{pid}/regions")
    def page_regions(sid: str, pid: str) -> list[dict]:
        found = page_or_404(sid, pid)
        with redrawing():
            return regions.page_regions(session.registry[sid], found, redraw_client.call)

    @app.post("/api/series/{sid}/pages/{pid}/patches")
    def page_patches(sid: str, pid: str, body: PatchesIn) -> dict:
        found = page_or_404(sid, pid)
        with redrawing():
            return regions.page_patches(session.registry[sid], found, body.ids, redraw_client.call)

    @contextmanager
    def editing():
        try:
            yield
        except PermissionError as e:
            raise HTTPException(403, str(e)) from None
        except KeyError:
            raise HTTPException(404, "Không có vùng chữ này.") from None
        except ValueError as e:
            raise HTTPException(400, str(e)) from None

    @app.post("/api/series/{sid}/pages/{pid}/read")
    def read_box(sid: str, pid: str, body: BoxIn) -> FoundOut:
        """The Japanese in a box the reader drew around text the page pass missed. Local OCR, nothing is stored."""
        found = page_or_404(sid, pid)
        if session.registry[sid].group != "Tải lên":
            raise HTTPException(403, "Chỉ thêm chữ được ở bộ đã tải lên.")
        with redrawing():
            return FoundOut(**uploads.read_box(regions.page_jpeg(found), body.model_dump()))

    @app.post("/api/series/{sid}/pages/{pid}/regions")
    def add_region(sid: str, pid: str, body: FoundIn) -> PageOut:
        page_or_404(sid, pid)
        with editing():
            session.edit_upload(sid, lambda path: uploads.add_region(path, pid, body.model_dump()))
        return page_out(session, sid, pid)

    @app.post("/api/series/{sid}/pages/{pid}/regions/{rid}/include")
    def include_region(sid: str, pid: str, rid: str) -> PageOut:
        page_or_404(sid, pid)
        with editing():
            session.edit_upload(sid, lambda path: uploads.include_region(path, pid, rid))
        return page_out(session, sid, pid)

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
    def reset(request: Request, sid: str) -> None:
        local_only(request, "Chỉ đặt lại được từ giao diện chạy trên máy này.")
        session.reset(known(sid))

    @app.post("/api/series/{sid}/locks")
    def add_lock(sid: str, body: LockIn) -> JobOut | None:
        try:
            started = session.add_lock(known(sid), body.speaker, body.addressee, body.self_term, body.target_term,
                                       body.scope, body.from_page)
        except ValueError as e:
            raise HTTPException(404, str(e)) from e
        return JobOut.model_validate(started) if started else None

    @app.post("/api/series/{sid}/locks/remove")
    def remove_lock(sid: str, body: UnlockIn) -> JobOut | None:
        started = session.remove_lock(known(sid), body.speaker, body.addressee, body.scope, body.from_page)
        return JobOut.model_validate(started) if started else None

    @app.post("/api/series/{sid}/speakers")
    def confirm_speaker(sid: str, body: SpeakerIn) -> JobOut | None:
        clean = lambda v: v.strip() if v and v.strip() else None  # noqa: E731
        try:
            started = session.confirm_speaker(known(sid), body.page_id, body.bubble_id,
                                              clean(body.speaker), clean(body.addressee))
        except ValueError as e:
            raise HTTPException(404, str(e)) from e
        return JobOut.model_validate(started) if started else None

    @app.post("/api/series/{sid}/speakers/remove")
    def remove_speaker(sid: str, body: SpeakerRemoveIn) -> JobOut | None:
        started = session.remove_speaker(known(sid), body.page_id, body.bubble_id)
        return JobOut.model_validate(started) if started else None

    @app.post("/api/series/{sid}/proposals/dismiss", status_code=204)
    def dismiss_proposal(sid: str, body: DismissIn) -> None:
        session.dismiss_proposal(known(sid), body.speaker, body.addressee, body.scope, body.pair)

    @app.post("/api/cache/clear", status_code=204)
    def clear_cache(request: Request) -> None:
        local_only(request, "Chỉ xoá được từ giao diện chạy trên máy này.")
        try:
            session.clear_cache()
        except OSError as e:
            print(f"Clear cache: {e!r}")
            raise HTTPException(500, "Không xoá hết được bộ nhớ đệm. Thử lại.") from None

    @app.get("/api/job")
    def current_job() -> JobOut | None:
        return job()

    @app.post("/api/job/stop", status_code=204)
    def stop(request: Request) -> None:
        local_only(request, "Chỉ dừng được từ giao diện chạy trên máy này.")
        session.stop()

    if (STATIC / "index.html").exists():
        app.mount("/", StaticFiles(directory=STATIC, html=True))
    else:
        @app.get("/", response_class=PlainTextResponse)
        def no_ui() -> str:
            return "Chưa build giao diện: chạy npm run build trong web/."

    return app
