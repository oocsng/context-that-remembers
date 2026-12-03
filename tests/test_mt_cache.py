"""CachingTranslator: a hit replays the stored answer, any change to the request is a miss, errors are not stored."""
import threading
import time

import pytest

from src.chapter import ChapterRunner
from src.data_model import TranslationResult
from src.mt.cache import CachingTranslator
from src.openmantra import export_chapters

ROOT_DATASET = __import__("pathlib").Path(__file__).resolve().parent.parent / "dataset"


class CountingStub:
    name = "stub"
    model = "stub-model"

    def __init__(self, fail=False):
        self.calls, self.fail = 0, fail

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        self.calls += 1
        if self.fail:
            raise RuntimeError("API down")
        return [TranslationResult(bubble_id=bid, vi_c1=f"vi {bid}", vi_c0="", chosen_pronouns="a - b",
                                  source="stub", address_pair=("chị", "em")) for bid in order]


class NumberedStub(CountingStub):
    """Like CountingStub, but each answer carries the call number, so a test can tell old from new."""

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        results = super().translate_page(page, order, assignments, drpg, pack, decisions=decisions)
        for r in results:
            r.vi_c1 = f"call {self.calls}"
        return results


@pytest.fixture
def chapter(tmp_path):
    return export_chapters(tmp_path / "chapters", books=("tojime_no_siora",))["tojime_no_siora"]


def run_page(chapter, translator, page="OM-tojime_no_siora-002", **kw):
    runner = ChapterRunner(chapter, ROOT_DATASET, translator=translator, **kw)
    return runner.process_page(page).translations


def test_second_identical_request_is_a_hit(chapter, tmp_path):
    inner = CountingStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    first = run_page(chapter, cached)
    second = run_page(chapter, cached)
    assert inner.calls == 1 and cached.calls == 1 and cached.hits == 1
    assert [t.vi_c1 for t in first] == [t.vi_c1 for t in second]


def test_changed_context_is_a_miss(chapter, tmp_path):
    inner = CountingStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)
    run_page(chapter, cached, address_mode="none")  # different decisions and context -> different request
    assert inner.calls == 2 and cached.hits == 0


def test_errors_are_not_cached(chapter, tmp_path):
    cache_dir = tmp_path / "cache"
    with pytest.raises(RuntimeError):
        run_page(chapter, CachingTranslator(CountingStub(fail=True), cache_dir))
    assert not list(cache_dir.glob("*.json"))
    ok = CountingStub()
    run_page(chapter, CachingTranslator(ok, cache_dir))
    assert ok.calls == 1


def _blocked_translator(tmp_path, gate):
    class Slow(CountingStub):
        def translate_page(self, *a, **k):
            gate.wait(5)  # the model "is still answering"
            return super().translate_page(*a, **k)

    return CachingTranslator(Slow(), tmp_path / "cache")


class Interrupt(BaseException):
    """Stands in for the exception a stop request raises from tick."""


def test_stop_mid_translation_writes_no_cache_file(chapter, tmp_path):
    import threading
    from src.mt.cache import run_cancellable

    gate = threading.Event()
    tr = _blocked_translator(tmp_path, gate)
    ticks = []

    def tick(_):
        ticks.append(1)
        if len(ticks) == 2:
            raise Interrupt  # the user clicked Stop

    with pytest.raises(Interrupt):
        run_cancellable(lambda: run_page(chapter, tr), tick, poll_s=0.01)
    gate.set()  # the abandoned request now "returns"
    for t in threading.enumerate():
        if t is not threading.current_thread() and t.daemon:
            t.join(2)
    assert list((tmp_path / "cache").glob("*.json")) == []


def test_stop_deletes_files_the_page_already_wrote(chapter, tmp_path):
    import threading
    from src.mt.cache import run_cancellable

    tr = CachingTranslator(CountingStub(), tmp_path / "cache")
    seen = []

    def work():
        run_page(chapter, tr)          # first call of the page: written
        seen.append(len(list((tmp_path / "cache").glob("*.json"))))
        threading.Event().wait(0.3)    # the second call is "still running" when Stop lands

    def tick(_):
        if seen:
            raise Interrupt

    with pytest.raises(Interrupt):
        run_cancellable(work, tick, poll_s=0.01)
    assert seen == [1] and list((tmp_path / "cache").glob("*.json")) == []


def test_run_cancellable_returns_value_and_reraises_errors():
    from src.mt.cache import run_cancellable

    assert run_cancellable(lambda: 7, lambda _: None, poll_s=0.01) == 7
    with pytest.raises(ValueError):
        run_cancellable(lambda: (_ for _ in ()).throw(ValueError("x")), lambda _: None, poll_s=0.01)


def test_refreshed_page_misses_and_overwrites(chapter, tmp_path):
    inner = NumberedStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)  # call 1, stored
    cached.refresh = {"OM-tojime_no_siora-002"}
    run_page(chapter, cached)  # call 2, overwrites
    assert inner.calls == 2 and cached.hits == 0
    cached.refresh = set()
    again = run_page(chapter, cached)  # hit on the NEW answer
    assert inner.calls == 2 and cached.hits == 1
    assert all(t.vi_c1 == "call 2" for t in again)
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1  # overwritten, not duplicated


def test_refresh_of_another_page_does_not_bypass_the_cache(chapter, tmp_path):
    inner = CountingStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)
    cached.refresh = {"OM-tojime_no_siora-003"}
    run_page(chapter, cached)
    assert inner.calls == 1 and cached.hits == 1


def test_refreshed_page_samples_with_a_different_temperature(chapter, tmp_path, monkeypatch):
    """Same prompt at the same temperature gives the same text (or a proxy replays it); a re-translate must not."""
    from src.mt.translate_api import ApiTranslator
    bodies = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "[]"}}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        bodies.append(json)
        return Resp()

    monkeypatch.setattr("src.mt.translate_api.requests.post", fake_post)
    cached = CachingTranslator(ApiTranslator(base="http://x", key="k", model="m"), tmp_path / "cache")
    run_page(chapter, cached)
    cached.refresh = {"OM-tojime_no_siora-002"}
    run_page(chapter, cached)
    bodies[:] = [b for b in bodies if '"problem"' not in b["messages"][1]["content"]]  # "[]" leaves lines out: repair asks
    assert len(bodies) == 2
    assert bodies[0]["temperature"] == 0.3
    assert 0.5 <= bodies[1]["temperature"] <= 0.9


def test_refresh_moves_the_old_answer_to_the_backup_folder(chapter, tmp_path):
    cached = CachingTranslator(NumberedStub(), tmp_path / "cache", backup_dir=tmp_path / "backup")
    run_page(chapter, cached)  # "call 1" stored
    live = next((tmp_path / "cache").glob("*.json"))
    old_text = live.read_text(encoding="utf-8")
    cached.refresh = {"OM-tojime_no_siora-002"}
    run_page(chapter, cached)
    backups = list((tmp_path / "backup").rglob("*.json"))
    assert len(backups) == 1 and backups[0].name == live.name
    assert backups[0].read_text(encoding="utf-8") == old_text and "call 1" in old_text
    assert "call 2" in live.read_text(encoding="utf-8")  # the live file now holds the fresh answer


def test_a_page_that_is_not_refreshed_is_never_backed_up(chapter, tmp_path):
    cached = CachingTranslator(CountingStub(), tmp_path / "cache", backup_dir=tmp_path / "backup")
    run_page(chapter, cached)
    run_page(chapter, cached)  # plain hit
    assert not (tmp_path / "backup").exists()


PAGE2, PAGE3 = "OM-tojime_no_siora-002", "OM-tojime_no_siora-003"


def test_cache_files_are_named_after_their_page(chapter, tmp_path):
    cached = CachingTranslator(CountingStub(), tmp_path / "cache")
    run_page(chapter, cached)
    names = [p.name for p in (tmp_path / "cache").glob("*.json")]
    assert names and all(n.startswith(PAGE2 + "__") for n in names)


def test_a_legacy_file_without_a_page_id_still_hits(chapter, tmp_path):
    inner = CountingStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    run_page(chapter, cached)
    live = next((tmp_path / "cache").glob("*.json"))
    live.rename(live.with_name(live.name.split("__", 1)[1]))  # what an old cache file looks like
    run_page(chapter, cached)
    assert inner.calls == 1 and cached.hits == 1


def test_evict_moves_every_version_of_the_page_into_one_backup_folder(chapter, tmp_path):
    cached = CachingTranslator(CountingStub(), tmp_path / "cache", backup_dir=tmp_path / "backup")
    run_page(chapter, cached)
    run_page(chapter, cached, address_mode="none")  # a second context for the same page
    run_page(chapter, cached, page=PAGE3)
    assert len(list((tmp_path / "cache").glob(PAGE2 + "__*.json"))) == 2
    cached.evict({PAGE2})
    folders = list((tmp_path / "backup").iterdir())
    assert len(folders) == 1 and len(list(folders[0].glob("*.json"))) == 2
    left = [p.name for p in (tmp_path / "cache").glob("*.json")]
    assert len(left) == 1 and left[0].startswith(PAGE3 + "__")


def test_a_legacy_file_of_a_refreshed_page_joins_the_same_backup_folder(chapter, tmp_path, monkeypatch):
    cached = CachingTranslator(CountingStub(), tmp_path / "cache", backup_dir=tmp_path / "backup")
    run_page(chapter, cached)
    run_page(chapter, cached, address_mode="none")
    live = next(p for p in (tmp_path / "cache").glob("*.json"))
    live.rename(live.with_name(live.name.split("__", 1)[1]))  # one of the two becomes a legacy file
    ticks = iter(range(100))
    monkeypatch.setattr("src.mt.cache.time.strftime", lambda fmt: f"T{next(ticks)}")  # every call is a new "second"
    cached.refresh = {PAGE2}
    cached.evict({PAGE2})  # moves the file that has a page id and opens the folder
    run_page(chapter, cached)  # the legacy file is found by its hash and moved too
    run_page(chapter, cached, address_mode="none")
    assert len(list((tmp_path / "backup").iterdir())) == 1


def test_a_refreshed_page_gets_a_new_temperature_even_without_a_cache(chapter, monkeypatch):
    from src.mt.translate_api import ApiTranslator
    bodies = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "[]"}}]}

    monkeypatch.setattr("src.mt.translate_api.requests.post",
                        lambda url, headers=None, json=None, timeout=None: bodies.append(json) or Resp())
    api = ApiTranslator(base="http://x", key="k", model="m")
    run_page(chapter, api)
    api.refresh = {PAGE2}
    run_page(chapter, api)
    bodies[:] = [b for b in bodies if '"problem"' not in b["messages"][1]["content"]]
    assert bodies[0]["temperature"] == 0.3 and 0.5 <= bodies[1]["temperature"] <= 0.9


def test_identical_requests_at_once_are_paid_for_once(chapter, tmp_path):
    class SlowStub(CountingStub):
        def translate_page(self, *args, **kwargs):
            time.sleep(0.3)
            return super().translate_page(*args, **kwargs)

    inner = SlowStub()
    cached = CachingTranslator(inner, tmp_path / "cache")
    both = [threading.Thread(target=run_page, args=(chapter, cached)) for _ in range(2)]
    for t in both:
        t.start()
    for t in both:
        t.join()
    assert (inner.calls, cached.calls, cached.hits) == (1, 1, 1)


def test_a_page_with_a_missing_line_is_not_cached(chapter, tmp_path):
    class Dropper(CountingStub):
        def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
            out = super().translate_page(page, order, assignments, drpg, pack, decisions=decisions)
            out[0].notes = "THIẾU: model không trả về"
            return out

    cache_dir = tmp_path / "cache"
    inner = Dropper()
    cached = CachingTranslator(inner, cache_dir)
    run_page(chapter, cached)
    run_page(chapter, cached)
    assert inner.calls == 2 and not list(cache_dir.iterdir())


def test_a_damaged_cache_file_is_a_miss_and_is_replaced(chapter, tmp_path):
    cache_dir = tmp_path / "cache"
    inner = CountingStub()
    cached = CachingTranslator(inner, cache_dir)
    run_page(chapter, cached)
    (file,) = cache_dir.glob("*.json")
    file.write_text('[{"bubble_id": "a", "vi_', encoding="utf-8")  # torn write
    out = run_page(chapter, cached)
    assert inner.calls == 2 and cached.hits == 0 and out
    run_page(chapter, cached)
    assert inner.calls == 2 and cached.hits == 1  # the rewritten file is whole
    assert [f.suffix for f in cache_dir.iterdir()] == [".json"]  # no temp file left behind
