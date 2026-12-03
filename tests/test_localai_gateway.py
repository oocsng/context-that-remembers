"""Test endpoint FastAPI của gateway — dùng backend giả, không cần model."""
import json

import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from src.localai.backends import BackendError  # noqa: E402
from src.localai.config import LocalAIConfig  # noqa: E402
from src.localai.gateway import create_app  # noqa: E402

GOOD = json.dumps([
    {"bubble_id": "b01", "translation_vi": "Mày là ai thế?",
     "chosen_pronouns": "mày - tao", "confidence_score": 0.9, "notes": ""},
], ensure_ascii=False)
BAD = "Tôi không hiểu."


class FakeBackend:
    def __init__(self, content=GOOD, error=None, model="fake-model",
                 base="http://fake/v1"):
        self.content, self.error, self.model, self.base = content, error, model, base
        self.calls = 0
        self.response_format = None

    def chat(self, messages, temperature=0.3, model=None, response_format=None, max_tokens=None):
        self.calls += 1
        self.response_format = response_format
        if self.error:
            raise BackendError(*self.error)
        return self.content


def make_client(tmp_path, local=None, ext=None):
    cfg = LocalAIConfig(log_file=tmp_path / "log.jsonl")
    local = local or FakeBackend(GOOD)
    ext = ext if ext is not None else FakeBackend(GOOD)
    app = create_app(cfg, local=local, external=ext)
    return TestClient(app), local, ext


def payload(model="qwen2.5:3b-instruct"):
    return {"model": model, "temperature": 0.3, "messages": [
        {"role": "system", "content": "s"},
        {"role": "user", "content":
            'Dịch các câu sau (JSON đầu vào):\n{"page_id":"p1","dialogues":'
            '[{"bubble_id":"b01","text_ja":"お前は誰だ"}]}'}]}


def test_chat_local_route(tmp_path):
    client, local, ext = make_client(tmp_path)
    r = client.post("/v1/chat/completions", json=payload())
    assert r.status_code == 200
    body = r.json()
    # Dạng OpenAI chuẩn — ApiTranslator chỉ đọc choices[0].message.content.
    content = body["choices"][0]["message"]["content"]
    assert json.loads(content)[0]["bubble_id"] == "b01"
    assert body["localai"]["route"] == "local"
    assert r.headers["X-LocalAI-Route"] == "local"
    assert ext.calls == 0


def test_chat_escalation_tagged(tmp_path):
    from tests.test_localai_router import BAD
    client, local, ext = make_client(tmp_path, local=FakeBackend(BAD))
    r = client.post("/v1/chat/completions", json=payload())
    assert r.status_code == 200
    assert r.json()["localai"]["route"] == "external"
    assert ext.calls == 1


def test_force_external_prefix(tmp_path):
    client, _, ext = make_client(tmp_path)
    r = client.post("/v1/chat/completions",
                    json=payload(model="force-external:deepseek-chat"))
    assert r.status_code == 200
    assert r.json()["localai"]["route"] == "external-forced"


def test_stream_rejected(tmp_path):
    client, *_ = make_client(tmp_path)
    p = payload()
    p["stream"] = True
    assert client.post("/v1/chat/completions", json=p).status_code == 400


def test_models_healthz_stats(tmp_path):
    client, *_ = make_client(tmp_path)
    ids = [m["id"] for m in client.get("/v1/models").json()["data"]]
    assert "fake-model" in ids                      # model của backend cục bộ
    assert any(i.startswith("force-external:") for i in ids)
    assert client.get("/healthz").json()["status"] == "ok"
    client.post("/v1/chat/completions", json=payload())
    stats = client.get("/stats").json()
    assert stats["total"] == 1 and stats["served_local"] == 1


def test_force_external_backend_error_is_502(tmp_path):
    client, _, ext = make_client(tmp_path, ext=FakeBackend(error=("unreachable", "down")))
    r = client.post("/v1/chat/completions", json=payload(model="force-external:deepseek-chat"))
    assert r.status_code == 502
