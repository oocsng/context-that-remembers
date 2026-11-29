"""One reading session for the web frontend: the unchanged pipeline plus a background translate job.

The API only reads *published* runners, which no thread mutates. The job works on private copies and
publishes a copy after every finished page, so a stop or an error keeps every finished page.
"""
from __future__ import annotations

import copy
import functools
import os
import shutil
import threading
import time
import uuid
from dataclasses import dataclass

from src.chapter import ChapterRunner, load_annotations
from src.cli import build_translator as default_build_translator
from src.localai.config import load_dotenv
from src.mt.cache import CachingTranslator, run_cancellable
from src.mt.translate_mock import MockTranslator
from src.web import redraw_client, uploads
from src.web.series import IMG_DIR, ROOT, Series

CACHE_DIR = ROOT / "results" / "cache"
CACHE_BACKUP_DIR = ROOT / "results" / "cache_backup"  # old answers replaced by a re-translate
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    model: str = "live"
    cache: bool = True
    theta: float = 0.7
    k: int = 12
    grace: int = 2
    timeline_gate: bool = True


@dataclass
class Job:
    series_id: str
    kind: str  # "translate" | "replay" | "upload"
    state: str = "running"  # "running" | "done" | "stopped" | "error"
    done: int = 0
    total: int = 0
    page_id: str | None = None
    elapsed_s: float = 0.0
    error: str | None = None


class JobBusy(Exception):
    pass


class Stopped(Exception):
    pass


class _Series:
    def __init__(self) -> None:
        self.published: tuple[ChapterRunner, ChapterRunner] | None = None
        self.locks: dict[tuple[str, str, str], tuple[str, str]] = {}


def _mutating(fn):
    """Serialise state changes and refuse them while a job runs."""
    @functools.wraps(fn)
    def inner(self, *args, **kwargs):
        with self._mut:
            if self.job and self.job.state == "running":
                raise JobBusy("đang có lượt dịch chạy")
            return fn(self, *args, **kwargs)
    return inner


class Session:
    def __init__(self, registry, build_translator=default_build_translator, cache_dir=CACHE_DIR,
                 backup_dir=CACHE_BACKUP_DIR) -> None:
        self.registry = dict(registry)  # uploads are added to it
        self.settings = Settings()
        self.job: Job | None = None
        self._build = build_translator
        self._cache_dir, self._backup_dir = cache_dir, backup_dir
        self._state = {sid: _Series() for sid in registry}
        self._pages: dict = {}
        self._mock = MockTranslator()  # shared by series that never call the model
        self._translator, self._translator_cfg = None, None
        self._model_error: str | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._mut = threading.Lock()

    # ----- reads (published data only) --------------------------------------
    def pages(self, sid):
        if sid not in self._pages:
            self._pages[sid] = load_annotations(self.registry[sid].path)[1]
        return self._pages[sid]

    def runners(self, sid):
        return self._state[sid].published

    def locks(self, sid):
        return dict(self._state[sid].locks)

    def translated(self, sid) -> list[str]:
        pub = self._state[sid].published
        return [p.page_id for p in self.pages(sid) if pub and p.page_id in pub[0].results]

    def model_error(self) -> str | None:
        return self._model_error

    def cache_counts(self):
        t = self._translator
        return (t.calls, t.hits) if isinstance(t, CachingTranslator) else None

    # ----- changes ------------------------------------------------------------
    @_mutating
    def start_translate(self, sid, upto, refresh=None) -> Job:
        pages = self._sequence_to(sid, upto)
        if refresh:  # re-translate: later pages are dropped (their context changed), the rest replays from cache
            self._state[sid].published = None
            return self._launch(sid, "replay", pages, {upto} if refresh == "page" else set(pages))
        return self._launch(sid, "translate", pages)

    def stop(self) -> None:
        if self.job and self.job.state == "running":
            self._stop.set()

    def wait(self, timeout: float = 30) -> Job:
        if self._thread:
            self._thread.join(timeout)
        return self.job

    @_mutating
    def set_settings(self, new: Settings, sid) -> Job | None:
        remembered = self.translated(sid) if sid else []  # an unknown series raises before anything changes
        self.settings = new
        return self._rebuild(sid, remembered, drop_all=True)

    @_mutating
    def add_lock(self, sid, speaker, addressee, self_p, target_p, scope) -> Job | None:
        self._state[sid].locks[(speaker, addressee, scope)] = (self_p, target_p)
        return self._rebuild(sid, self.translated(sid))

    @_mutating
    def remove_lock(self, sid, speaker, addressee, scope) -> Job | None:
        self._state[sid].locks.pop((speaker, addressee, scope), None)
        return self._rebuild(sid, self.translated(sid))

    @_mutating
    def reset(self, sid) -> None:
        self._state[sid] = _Series()

    @_mutating
    def remove_upload(self, sid) -> None:
        series = self.registry[sid]
        if series.path.parent.resolve() != (uploads.UPLOAD_DIR / sid).resolve():  # never delete anything else
            raise ValueError(f"not an upload: {sid}")
        trash = series.path.parent.with_name(sid + ".deleted")
        series.path.parent.rename(trash)  # all or nothing: Windows refuses while a page file is held open
        # new dicts, as in add_series
        self.registry = {k: v for k, v in self.registry.items() if k != sid}
        self._state = {k: v for k, v in self._state.items() if k != sid}
        self._pages.pop(sid, None)
        try:
            shutil.rmtree(trash)
        except OSError as e:
            print(f"Delete upload {sid}: files left in {trash}: {e!r}")

    @_mutating
    def start_upload(self, title, files, ocr=None, propose=None) -> Job:
        sid = f"up-{uuid.uuid4().hex[:8]}"
        job = Job(sid, "upload", total=2 * len(files))  # each page is read (OCR), then its speakers are asked
        return self._start(job, self._run_upload, title, files, ocr or uploads.sidecar_ocr,
                           propose or uploads.vision_propose)

    def add_series(self, series: Series) -> None:
        # new dicts, not inserts: request threads iterate them while the upload job calls this
        self._state = {**self._state, series.id: _Series()}
        self.registry = {**self.registry, series.id: series}

    # ----- internals ----------------------------------------------------------
    def _rebuild(self, sid, remembered, drop_all=False) -> Job | None:
        """Drop the runners and replay what was translated (cached answers cost no model call)."""
        # shortcut: other series go back to untranslated after a settings change; keep a per-series replay list if that annoys in the demo
        for other in (self._state if drop_all else [sid]):
            self._state[other].published = None
        if not remembered:
            return None
        return self._launch(sid, "replay", self._sequence_to(sid, remembered[-1]))

    def _sequence_to(self, sid, last) -> list[str]:
        """Page ids up to and including last (all of them when last is None)."""
        seq = [p.page_id for p in self.pages(sid)]
        return seq[: seq.index(last) + 1] if last else seq

    def _launch(self, sid, kind, pages, refresh=frozenset()) -> Job:
        return self._start(Job(sid, kind), self._run, pages, set(refresh))

    def _start(self, job, target, *args) -> Job:
        self.job = job
        self._stop.clear()
        self._thread = threading.Thread(target=target, args=(job, *args), daemon=True)
        self._thread.start()
        return job

    def _check_stop(self) -> None:
        if self._stop.is_set():
            raise Stopped()

    def _run_upload(self, job: Job, title, files, ocr, propose) -> None:
        t0, state, error = time.monotonic(), "error", "Lỗi khi tải lên"

        def check_stop():
            job.elapsed_s = time.monotonic() - t0
            self._check_stop()

        try:
            self.add_series(uploads.run_upload(job.series_id, title, files, ocr, propose, job, check_stop))
            state, error = "done", None
        except Stopped:
            state, error = "stopped", None
        except redraw_client.RedrawUnavailable:
            error = redraw_client.INSTALL_MSG
        except Exception as e:  # noqa: BLE001 - sidecar, timeout or disk error: run_upload removed the folder
            error = f"Lỗi khi tải lên: {e}"
        finally:
            job.elapsed_s = time.monotonic() - t0
            job.error, job.state = error, state

    def _get_translator(self):
        """The real model (remote or local); a missing config is an error, never a fallback."""
        s = self.settings
        env_sig = (
            (os.environ.get("MVP_API_BASE", ""), os.environ.get("MVP_API_KEY", ""), os.environ.get("MVP_API_MODEL", ""))
            if s.model == "live" else
            (os.environ.get("LOCALAI_GATEWAY_URL", ""), os.environ.get("LOCALAI_GATEWAY_HOST", ""),
             os.environ.get("LOCALAI_GATEWAY_PORT", ""), os.environ.get("LOCALAI_MODEL", "")))
        cfg = (s.model, s.cache, env_sig)
        if self._translator_cfg != cfg:
            translator = self._build(s.model)
            self._translator = (CachingTranslator(translator, self._cache_dir, self._backup_dir)
                                if s.cache else translator)
            self._translator_cfg = cfg
        return self._translator

    def _make_runner(self, translator, address_mode, ann_path) -> ChapterRunner:
        s = self.settings
        return ChapterRunner(annotations_path=ann_path, image_dir=IMG_DIR, k=s.k, exit_grace=s.grace,
                             timeline_gate=s.timeline_gate, theta=s.theta, translator=translator,
                             address_mode=address_mode)

    def _run(self, job: Job, todo_all: list[str], refresh: set[str]) -> None:
        series, st = self.registry[job.series_id], self._state[job.series_id]
        t0, pid, translator, state, error = time.monotonic(), None, None, "done", None
        published = st.published

        def tick(_s):
            job.elapsed_s = time.monotonic() - t0
            self._check_stop()

        try:
            if published:
                translator = published[0].translator
            elif not series.translatable:
                translator = self._mock
            else:
                try:
                    translator = self._get_translator()
                    self._model_error = None
                except RuntimeError as e:  # missing model config
                    self._model_error = error = f"Không dùng được mô hình đã chọn: {e}"
                    state = "error"
                    return
            memo = lambda r: {id(r.translator): r.translator, id(r.data): r.data}  # noqa: E731 - share, never copy
            if published:
                work = [copy.deepcopy(r, memo(r)) for r in published]
            else:
                work = [self._make_runner(translator, mode, series.path) for mode in ("ledger", "none")]
                for (spk, adr, sc), (s_p, t_p) in st.locks.items():  # reader locks only mean something with the ledger
                    work[0].lock_pair(spk, adr, s_p, t_p, time_scope=sc)
            todo = [p for p in todo_all if p not in work[0].results]
            job.total = len(todo)
            if hasattr(translator, "refresh"):
                translator.refresh = refresh
                if isinstance(translator, CachingTranslator):
                    translator.evict(refresh)  # every cached version of these pages goes to one backup folder
            for i, pid in enumerate(todo):
                tick(0)
                job.page_id = pid
                run_cancellable(lambda pid=pid: [r.process_page(pid) for r in work], tick)
                if pid == todo[-1]:
                    work[0].prefetch(pid)
                st.published = tuple(copy.deepcopy(r, memo(r)) for r in work)
                job.done = i + 1
        except Stopped:
            state = "stopped"
        except Exception as e:  # noqa: BLE001 - model or network error: finished pages stay published
            state, error = "error", f"Lỗi khi dịch trang {pid}: {e}"
        finally:
            if hasattr(translator, "refresh"):
                translator.refresh = set()
            job.elapsed_s = time.monotonic() - t0
            job.error, job.state = error, state  # last, so a new job never overlaps the cleanup above
