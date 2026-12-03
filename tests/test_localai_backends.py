from types import SimpleNamespace

from src.localai.backends import OpenAICompatBackend


def _capture(monkeypatch):
    sent = {}

    def fake_post(url, **kw):
        sent.update(kw)
        return SimpleNamespace(status_code=200,
                               json=lambda: {"choices": [{"message": {"content": "[]"}}]})

    monkeypatch.setattr("src.localai.backends.requests.post", fake_post)
    return sent


def test_response_format_is_forwarded(monkeypatch):
    sent = _capture(monkeypatch)
    OpenAICompatBackend("local", "http://x/v1", "k", "m").chat(
        [{"role": "user", "content": "hi"}], response_format={"type": "json_object"})
    assert sent["json"]["response_format"] == {"type": "json_object"}


def test_no_response_format_key_by_default(monkeypatch):
    sent = _capture(monkeypatch)
    OpenAICompatBackend("ext", "http://x/v1", "k", "m").chat([{"role": "user", "content": "hi"}])
    assert "response_format" not in sent["json"]


def test_openrouter_gets_reasoning_off_and_others_do_not(monkeypatch):
    sent = _capture(monkeypatch)
    monkeypatch.delenv("MVP_API_REASONING", raising=False)
    OpenAICompatBackend("ext", "https://openrouter.ai/api/v1", "k", "m").chat([{"role": "user", "content": "hi"}])
    assert sent["json"]["reasoning"] == {"enabled": False}
    OpenAICompatBackend("local", "http://127.0.0.1:1234/v1", "k", "m").chat([{"role": "user", "content": "hi"}])
    assert "reasoning" not in sent["json"]


def test_null_content_is_a_backend_error(monkeypatch):
    import pytest
    from src.localai.backends import BackendError
    monkeypatch.setattr("src.localai.backends.requests.post", lambda url, **kw: SimpleNamespace(
        status_code=200, json=lambda: {"choices": [{"message": {"content": None}}]}))
    with pytest.raises(BackendError):
        OpenAICompatBackend("local", "http://x/v1", "k", "m").chat([{"role": "user", "content": "hi"}])
