"""Shared fixtures for the web frontend tests. A stub translator stands in for the model: no network."""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data_model import TranslationResult
from src.web.series import build_registry
from src.web.session import Session, Settings

# Manga109 forbids redistribution, so its files exist only on machines that put them there
MANGA109 = (REPO_ROOT / "dataset" / "Manga109" / "flashback_gold.json").exists()


def pytest_configure(config):
    config.addinivalue_line("markers", "manga109: needs the local Manga109 files")


def pytest_collection_modifyitems(items):
    if MANGA109:
        return
    for item in items:
        if item.get_closest_marker("manga109"):
            item.add_marker(pytest.mark.skip(reason="needs the local Manga109 files"))


class StubTranslator:
    """Writes the chosen address pair into the line, so a test sees what each run decided."""
    name = "stub"
    model = "stub"

    def __init__(self):
        self.calls = 0

    def translate_page(self, page, order, assignments, drpg, pack, decisions=None):
        self.calls += 1
        return [TranslationResult(bubble_id=bid, vi_c1=f"[{' - '.join(decisions[bid].pair or ('-',))}] {bid}",
                                  vi_c0="", chosen_pronouns=None, source="stub") for bid in order]


@pytest.fixture(autouse=True)
def redraw_cache(tmp_path, monkeypatch):
    from src.web import regions
    monkeypatch.setattr(regions, "REDRAW_CACHE", tmp_path / "redraw_cache")
    monkeypatch.setattr(regions, "_cache", {})
    return tmp_path / "redraw_cache"


@pytest.fixture(scope="session")
def registry(tmp_path_factory):
    return build_registry(tmp_path_factory.mktemp("series"))


@pytest.fixture(autouse=True)
def _usage_log(tmp_path_factory, monkeypatch):
    """Model calls made in tests are counted in a fresh tally and logged in a temp folder, never in results/."""
    from src.mt import usage
    monkeypatch.setattr(usage, "LOG", tmp_path_factory.mktemp("usage") / "usage_log.jsonl")
    usage.reset()


@pytest.fixture
def stub():
    return StubTranslator()


@pytest.fixture
def make_session(registry, tmp_path):
    """Session on a given translator; its cache lives in tmp_path. The cache and the comparison run (the
    no-ledger version, explore mode) are off unless asked."""
    def make(translator, cache=False, compare=False):
        s = Session(registry, build_translator=lambda mode: translator, cache_dir=tmp_path / "cache",
                    backup_dir=tmp_path / "backup")
        s.settings = Settings(cache=cache, compare=compare)
        return s
    return make


@pytest.fixture
def session(make_session, stub):
    return make_session(stub)


@pytest.fixture
def client(session):
    from fastapi.testclient import TestClient
    from src.web.api import create_app
    return TestClient(create_app(session))
