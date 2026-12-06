"""Test LocalFirstRouter với backend giả — local-first + fallback đúng lúc."""
import json

import pytest

from src.localai.backends import BackendError
from src.localai.config import LocalAIConfig
from src.localai.router import LocalFirstRouter
from src.mt.translate_api import RESPONSE_FORMAT

GOOD = json.dumps([
    {"bubble_id": "b01", "translation_vi": "Mày là ai thế?",
     "chosen_pronouns": "mày - tao", "confidence_score": 0.9, "notes": ""},
], ensure_ascii=False)
BAD = "Tôi không hiểu."          # không phải JSON -> rớt cổng


class FakeBackend:
    def __init__(self, content=GOOD, error=None, model="fake-model"):
        self.content, self.error, self.model = content, error, model
        self.calls = 0
        self.response_format = None

    def chat(self, messages, temperature=0.3, model=None, response_format=None, max_tokens=None):
        self.calls += 1
        self.response_format = response_format
        if self.error:
            raise BackendError(*self.error)
        return self.content


MSGS = [{"role": "system", "content": "s"},
        {"role": "user", "content": 'Dịch các câu sau (JSON đầu vào):\n'
                                    '{"page_id":"p1","dialogues":['
                                    '{"bubble_id":"b01","text_ja":"お前は誰だ"}]}'}]


def make_cfg(tmp_path, **kw):
    return LocalAIConfig(log_file=tmp_path / "log.jsonl", **kw)


def test_local_good_skips_external(tmp_path):
    local, ext = FakeBackend(GOOD), FakeBackend(GOOD)
    rt = LocalFirstRouter(local, ext, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert dec.route == "local" and ext.calls == 0
    assert rt.stats.served_local == 1


def test_local_bad_escalates(tmp_path):
    local, ext = FakeBackend(BAD), FakeBackend(GOOD)
    rt = LocalFirstRouter(local, ext, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert dec.route == "external" and ext.calls == 1
    assert any("JSON" in r for r in dec.reasons)
    assert rt.stats.escalated == 1


def test_local_unreachable_escalates(tmp_path):
    local = FakeBackend(error=("unreachable", "connection refused"))
    ext = FakeBackend(GOOD)
    rt = LocalFirstRouter(local, ext, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert dec.route == "external"
    assert any("unreachable" in r for r in dec.reasons)


def test_no_external_returns_local_despite_warnings(tmp_path):
    """Chưa có API ngoài: gateway vẫn trả bản local (kèm lý do rớt cổng)."""
    local = FakeBackend(BAD)
    rt = LocalFirstRouter(local, None, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert dec.route == "local" and dec.reasons


def test_both_fail_is_error(tmp_path):
    local = FakeBackend(error=("unreachable", ""))
    ext = FakeBackend(error=("http_429", "rate limit"))
    rt = LocalFirstRouter(local, ext, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert not dec.ok
    assert rt.stats.failed == 1


def test_failed_fallback_keeps_the_local_answer(tmp_path):
    local, ext = FakeBackend(BAD), FakeBackend(error=("http_403", "key limit"))
    rt = LocalFirstRouter(local, ext, make_cfg(tmp_path))
    dec = rt.handle(MSGS)
    assert dec.route == "local" and dec.content == BAD
    assert any("http_403" in r for r in dec.reasons)


def test_log_jsonl_written(tmp_path):
    cfg = make_cfg(tmp_path)
    rt = LocalFirstRouter(FakeBackend(GOOD), None, cfg)
    rt.handle(MSGS)
    lines = cfg.log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert rec["route"] == "local" and rec["n_bubbles"] == 1


def test_cost_tracking(tmp_path):
    cfg = make_cfg(tmp_path, cost_per_1k_out=1.0)  # 1 USD / 1K ký tự cho dễ tính
    rt = LocalFirstRouter(FakeBackend(GOOD), None, cfg)
    rt.handle(MSGS)
    saved = rt.stats.saved_cost_usd
    assert saved == pytest.approx(len(GOOD) / 1000)


def test_local_gets_schema(tmp_path):
    local = FakeBackend(GOOD)
    LocalFirstRouter(local, None, make_cfg(tmp_path)).handle(MSGS)
    assert local.response_format == RESPONSE_FORMAT


def test_external_never_gets_schema(tmp_path):
    local, ext = FakeBackend(BAD), FakeBackend(GOOD)
    LocalFirstRouter(local, ext, make_cfg(tmp_path)).handle(MSGS)
    assert ext.calls == 1 and ext.response_format is None


def test_non_translation_request_gets_no_schema(tmp_path):
    local = FakeBackend("xin chào")
    LocalFirstRouter(local, None, make_cfg(tmp_path)).handle([{"role": "user", "content": "hello"}])
    assert local.response_format is None


def test_schema_allows_null_pronouns():
    item = RESPONSE_FORMAT["json_schema"]["schema"]["items"]
    assert RESPONSE_FORMAT["json_schema"]["schema"]["type"] == "array"
    assert "null" in item["properties"]["chosen_pronouns"]["type"]
    assert set(item["required"]) == {"bubble_id", "translation_vi", "chosen_pronouns", "confidence_score", "notes",
                                     "relation_change"}
