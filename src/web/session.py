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
from dataclasses import dataclass, field, replace
from functools import partial

from src.chapter import ChapterRunner, load_annotations
from src.cli import build_translator as default_build_translator
from src.localai.config import load_dotenv
from src.mt.cache import CachingTranslator, run_cancellable, run_together
from src.mt.translate_mock import MockTranslator
from src.tiers import gutter
from src.web import redraw_client, regions, uploads
from src.web.series import IMG_DIR, ROOT, Series

CACHE_DIR = ROOT / "results" / "cache"
CACHE_BACKUP_DIR = ROOT / "results" / "cache_backup"  # old answers replaced by a re-translate
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    model: str = field(default_factory=lambda: "local" if os.environ.get("MVP_TRANSLATOR") == "local" else "live")
    cache: bool = True
    theta: float = 0.7
    k: int = 12
    grace: int = 2
    timeline_gate: bool = True
    # also translate every page without the ledger (Compare, Metrics: the explore mode). Off, a page is one
    # model call instead of two; a reader never sees the run without the ledger.
    compare: bool = False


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
        # (with the ledger, without it); the second is None while the comparison run is off
        self.published: tuple[ChapterRunner, ChapterRunner | None] | None = None
        # (speaker, addressee, scope, from_page) -> pair; from_page "" = the whole series. Two locks of one pair
        # from different pages are two stages of the relationship (friends, then lovers from page N).
        self.locks: dict[tuple[str, str, str, str], tuple[str, str]] = {}
        self.dismissed: set[tuple[str, str, str, tuple[str, str]]] = set()  # relationship questions answered "no"
        # (page_id, bubble_id) -> (speaker, addressee) the reader confirmed: beats the labels and the vision model
        self.speakers: dict[tuple[str, str], tuple[str | None, str | None]] = {}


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
        self.upload: Job | None = None  # a second track: pages already uploaded can be translated meanwhile
        self._upload_thread: threading.Thread | None = None
        self._upload_stop = threading.Event()
        self._last = "job"  # which of the two wait() reports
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
        follow = upto is None  # "all" also takes the pages an upload adds while the job runs
        if refresh:  # re-translate: later pages are dropped (their context changed), the rest replays from cache
            self._state[sid].published = None
            return self._launch(sid, "replay", pages, {upto} if refresh == "page" else set(pages), follow)
        return self._launch(sid, "translate", pages, follow=follow)

    def stop(self) -> None:
        if self.job and self.job.state == "running":
            self._stop.set()

    def stop_upload(self) -> None:
        if self.upload and self.upload.state == "running":
            self._upload_stop.set()

    def wait(self, timeout: float = 30) -> Job:
        """Wait for both tracks; returns the one started last."""
        for thread in (self._upload_thread, self._thread):
            if thread:
                thread.join(timeout)
        return self.upload if self._last == "upload" else self.job

    @_mutating
    def set_settings(self, new: Settings, sid) -> Job | None:
        remembered = self.translated(sid) if sid else []  # an unknown series raises before anything changes
        old, self.settings = self.settings, new
        if replace(old, compare=new.compare) == new:
            # only the comparison run changed: the ledger run stays as it is. On, the run without the ledger
            # catches up on this series' translated pages (cached pages cost nothing); off, nothing to redo
            pub = self._state[sid].published if sid else None
            if new.compare and pub and pub[1] is None and remembered:
                return self._launch(sid, "compare", self._sequence_to(sid, remembered[-1]))
            return None
        return self._rebuild(sid, remembered, drop_all=True)

    @_mutating
    def add_lock(self, sid, speaker, addressee, self_p, target_p, scope, from_page=None) -> Job | None:
        """from_page: the relationship changes there; the pages before it keep their pair, so they replay from
        the cache at no cost."""
        if from_page and from_page not in {p.page_id for p in self.pages(sid)}:
            raise ValueError(f"unknown page: {from_page}")
        self._state[sid].locks[(speaker, addressee, scope, from_page or "")] = (self_p, target_p)
        return self._rebuild(sid, self.translated(sid))

    @_mutating
    def remove_lock(self, sid, speaker, addressee, scope, from_page=None) -> Job | None:
        self._state[sid].locks.pop((speaker, addressee, scope, from_page or ""), None)
        return self._rebuild(sid, self.translated(sid))

    @_mutating
    def dismiss_proposal(self, sid, speaker, addressee, scope, pair) -> None:
        """The reader says the relationship did not change: the question goes away, nothing is translated."""
        self._state[sid].dismissed.add((speaker, addressee, scope, tuple(pair)))

    def dismissed(self, sid):
        return set(self._state[sid].dismissed)

    @_mutating
    def confirm_speaker(self, sid, page_id, bubble_id, speaker, addressee) -> Job | None:
        """Who says this line, to whom. The pages before it replay from the cache; this page and the later ones
        ask the model again (their context changed)."""
        page = next((p for p in self.pages(sid) if p.page_id == page_id), None)
        if page is None or bubble_id not in {b.bubble_id for b in page.bubbles}:
            raise ValueError(f"unknown line: {page_id}/{bubble_id}")
        self._state[sid].speakers[(page_id, bubble_id)] = (speaker or None, addressee or None)
        return self._rebuild(sid, self.translated(sid))

    @_mutating
    def remove_speaker(self, sid, page_id, bubble_id) -> Job | None:
        self._state[sid].speakers.pop((page_id, bubble_id), None)
        return self._rebuild(sid, self.translated(sid))

    def speakers(self, sid):
        return dict(self._state[sid].speakers)

    @_mutating
    def reset(self, sid) -> None:
        self._state[sid] = _Series()

    @_mutating
    def clear_cache(self) -> None:
        """Every series back to untranslated, with no stored model or sidecar answer left. Locks stay."""
        for st in self._state.values():
            st.published = None
        self._translator, self._translator_cfg = None, None  # its hit counters described the old cache
        if self._cache_dir.exists():
            shutil.rmtree(self._cache_dir)
        regions.forget()
        gutter._ratios.clear()

    @_mutating
    def remove_upload(self, sid) -> None:
        series = self.registry[sid]
        if self._uploading(sid):
            raise JobBusy("đang tải lên bộ này")
        if series.path.parent.resolve() != (uploads.UPLOAD_DIR / sid).resolve():  # never delete anything else
            raise ValueError(f"not an upload: {sid}")
        trash = series.path.parent.with_name(sid + ".deleted")
        series.path.parent.rename(trash)  # all or nothing: Windows refuses while a page file is held open
        # new dicts, as in publish_series
        self.registry = {k: v for k, v in self.registry.items() if k != sid}
        self._state = {k: v for k, v in self._state.items() if k != sid}
        self._pages.pop(sid, None)
        try:
            shutil.rmtree(trash)
            regions.forget(sid)
        except OSError as e:
            print(f"Delete upload {sid}: files left in {trash}: {e!r}")

    @_mutating
    def start_upload(self, title, files, ocr=None, propose=None) -> Job:
        if self.upload and self.upload.state == "running":
            raise JobBusy("đang tải lên bộ khác")
        job = Job(f"up-{uuid.uuid4().hex[:8]}", "upload", total=len(files))  # done: pages ready to read
        self.upload, self._last = job, "upload"
        self._upload_stop.clear()
        self._upload_thread = threading.Thread(
            target=self._run_upload, daemon=True,
            args=(job, title, files, ocr or uploads.sidecar_ocr, propose or uploads.vision_propose))
        self._upload_thread.start()
        return job

    def publish_series(self, series: Series) -> None:
        """Add an uploading series, or give it the pages that arrived. Its translations and locks stay."""
        pages = load_annotations(series.path)[1]
        with self._mut:
            self._publish(series, pages)

    def _publish(self, series: Series, pages) -> None:
        # pages first: a request never finds the series without them, and never loads a half-written list
        self._pages[series.id] = pages
        # new dicts, not inserts: request threads iterate them while this runs
        if series.id not in self._state:
            self._state = {**self._state, series.id: _Series()}
        self.registry = {**self.registry, series.id: series}

    @_mutating
    def edit_upload(self, sid, edit):
        """edit(series.json path) changes an uploaded page's lines (uploads.include_region, add_region); the pages
        reload. A translated page keeps its lines: the new one waits for the reader to translate the page again."""
        series = self.registry[sid]
        if series.group != "Tải lên":
            raise PermissionError("Chỉ thêm chữ được ở bộ đã tải lên.")
        if self._uploading(sid):
            raise JobBusy("đang tải lên bộ này")
        result = edit(series.path)
        self._publish(uploads.load_series(series.path), load_annotations(series.path)[1])
        return result

    def _uploading(self, sid) -> bool:
        return bool(self.upload and self.upload.state == "running" and self.upload.series_id == sid)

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

    def _launch(self, sid, kind, pages, refresh=frozenset(), follow=False) -> Job:
        return self._start(Job(sid, kind), self._run, pages, set(refresh), follow)

    def _start(self, job, target, *args) -> Job:
        self.job, self._last = job, "job"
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
            if self._upload_stop.is_set():
                raise Stopped()

        try:
            uploads.run_upload(job.series_id, title, files, ocr, propose, self.publish_series, job, check_stop)
            state, error = "done", None
        except Stopped:
            state, error = "stopped", None
        except redraw_client.RedrawUnavailable:
            error = redraw_client.INSTALL_MSG
        except Exception as e:  # noqa: BLE001 - sidecar, timeout or disk error: run_upload kept the ready pages
            error = f"Lỗi khi tải lên: {e}"
        finally:
            job.elapsed_s = time.monotonic() - t0
            job.error, job.state = error, state

    def _get_translator(self):
        """The real model (remote or local); a missing config is an error, never a fallback."""
        s = self.settings
        load_dotenv(ROOT / ".env")  # README: an edited .env takes effect on the next run, no restart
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

    def _runners(self, translator, series, published, locks, speakers=None) -> list:
        """The runners a job works on: copies of the published ones, or new ones. The run without the ledger is
        there only while the comparison run is on. Speakers the reader confirmed go into both versions, so the
        two still differ only by the ledger."""
        def confirmed(runner):
            for (pid, bid), (spk, adr) in (speakers or {}).items():
                if pid in runner.page_by_id:
                    runner.confirm_speaker(pid, bid, spk, adr)
            return runner
        memo = lambda r: {id(r.translator): r.translator, id(r.data): r.data,  # noqa: E731 - share, never copy
                          **{id(v): v for v in r.results.values()}}
        if published:
            ledger = copy.deepcopy(published[0], memo(published[0]))
            base = copy.deepcopy(published[1], memo(published[1])) if published[1] else None
        else:
            ledger = confirmed(self._make_runner(translator, "ledger", series.path))
            for (spk, adr, sc, start), (s_p, t_p) in locks.items():  # reader locks only mean something with the ledger
                ledger.lock_pair(spk, adr, s_p, t_p, time_scope=sc, from_page=start or None)
            base = None
        if not self.settings.compare:
            base = None
        elif base is None:
            base = confirmed(self._make_runner(ledger.translator, "none", series.path))  # catches up from page 1
        return [ledger, base]

    def _make_runner(self, translator, address_mode, ann_path) -> ChapterRunner:
        s = self.settings
        return ChapterRunner(annotations_path=ann_path, image_dir=IMG_DIR, k=s.k, exit_grace=s.grace,
                             timeline_gate=s.timeline_gate, theta=s.theta, translator=translator,
                             address_mode=address_mode)

    def _run(self, job: Job, todo_all: list[str], refresh: set[str], follow: bool) -> None:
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
            # finished pages never change again: shared, a publish copies one page's state, not the whole history
            memo = lambda r: {id(r.translator): r.translator, id(r.data): r.data,  # noqa: E731 - share, never copy
                              **{id(v): v for v in r.results.values()}}
            work = self._runners(translator, series, published, st.locks, st.speakers)
            live = [r for r in work if r is not None]
            if hasattr(translator, "refresh"):
                translator.refresh = refresh
                if isinstance(translator, CachingTranslator) and series.group != "Tải lên":  # uploads all use p001...: evict would wipe another upload's cache
                    translator.evict(refresh)  # every cached version of these pages goes to one backup folder
            while True:
                growing = follow and self._uploading(job.series_id)  # read before the page list
                wanted = [p.page_id for p in self.pages(job.series_id)] if follow else todo_all
                todo = [p for p in wanted if any(p not in r.results for r in live)]
                coming = self.upload.total - len(wanted) if growing else 0
                job.total = job.done + len(todo) + coming
                tick(0)
                if not todo:
                    if not growing:
                        break
                    job.page_id = None
                    time.sleep(0.2)
                    continue
                pid = todo[0]
                for runner in live:
                    runner.add_pages(self.pages(job.series_id))
                job.page_id = pid
                due = [r for r in live if pid not in r.results]  # catching up: only the run without the ledger
                # the two versions share no runner state, and the model calls are what takes the time
                run_cancellable(lambda pid=pid, due=due: (run_together(*(partial(r.process_page, pid) for r in due))
                                                          if len(due) > 1 else due[0].process_page(pid)), tick)
                if len(todo) == 1:
                    work[0].prefetch(pid)
                st.published = tuple(copy.deepcopy(r, memo(r)) if r is not None else None for r in work)
                job.done += 1
        except Stopped:
            state = "stopped"
        except Exception as e:  # noqa: BLE001 - model or network error: finished pages stay published
            state, error = "error", f"Lỗi khi dịch trang {pid}: {e}"
        finally:
            if hasattr(translator, "refresh"):
                translator.refresh = set()
            job.elapsed_s = time.monotonic() - t0
            job.error, job.state = error, state  # last, so a new job never overlaps the cleanup above
