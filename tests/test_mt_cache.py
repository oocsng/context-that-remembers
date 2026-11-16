"""CachingTranslator: a hit replays the stored answer, any change to the request is a miss, errors are not stored."""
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
    """Stands in for Streamlit's rerun/stop exception."""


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
