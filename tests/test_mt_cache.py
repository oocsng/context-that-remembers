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
