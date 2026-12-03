"""Vision speaker step: the reply is untrusted, one bad page does not stop the others. No network."""
import json

import pytest
import requests

from src.mt.speakers import Proposal, VisionClient, parse_reply, propose_pages
from src.web import redraw_client

PAGE = (b"png", [{"id": "r1", "ja": "待ってよ"}])
REPLY = json.dumps({"regions": [{"id": "r1", "role": "dialogue", "speaker": "Hina", "to": "Sota"}], "people": []})


class FakeClient:
    """Answers each ask with the next reply; an exception in the list is raised."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.messages = []

    def ask(self, messages):
        self.messages.append(messages)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


@pytest.fixture
def marks(monkeypatch):
    calls = []

    def call(route, payload, timeout=300):
        calls.append((route, payload))
        return {"dataUrl": "data:image/png;base64,AA"}

    monkeypatch.setattr(redraw_client, "call", call)
    return calls


def test_parse_reply_reads_fenced_json():
    props, people = parse_reply(f"Here:\n```json\n{REPLY}\n```", ["r1"])
    assert props["r1"] == Proposal("Hina", "Sota", "dialogue")
    assert people == []


def test_parse_reply_drops_unknown_ids_and_maps_unknown():
    text = json.dumps({"regions": [{"id": "r1", "speaker": "unknown", "to": ""}, {"id": "r9", "speaker": "A"}]})
    props, _ = parse_reply(text, ["r1", "r2"])
    assert props == {"r1": Proposal(None, None, "dialogue")}


def test_parse_reply_garbage_is_empty():
    assert parse_reply("no json", ["r1"]) == ({}, [])


@pytest.mark.parametrize("text", [None, "", "{", "[1]", '{"regions": 5}', '{"regions": null, "people": 3}',
                                  '{"a":' * 100000])
def test_parse_reply_never_raises(text):
    assert parse_reply(text, ["r1"]) == ({}, [])


def test_parse_reply_stops_retrying_braces(monkeypatch):
    # unfinished nesting that a big stack parses to the end: one full pass per brace takes minutes
    tries = []

    def fail(self, s, idx=0):
        tries.append(idx)
        raise ValueError

    monkeypatch.setattr(json.JSONDecoder, "raw_decode", fail)
    assert parse_reply('{"a":' * 1000, ["r1"]) == ({}, [])
    assert len(tries) <= 100


def test_parse_reply_ignores_wrong_types():
    text = json.dumps({"regions": [1, {}, {"id": ["x"]}, {"id": "r1", "speaker": 5, "to": {}, "role": ["x"]}],
                       "people": ["x", {}, {"label": 4}, {"label": "Hina", "looks": 7}]})
    assert parse_reply(text, ["r1"]) == ({"r1": Proposal(None, None, "dialogue")},
                                         [{"label": "Hina", "looks": ""}])


def test_propose_pages_passes_people_forward(marks):
    first = json.dumps({"regions": [{"id": "r1"}], "people": [{"label": "(girl, short hair)", "looks": "bob cut"}]})
    client = FakeClient(first, REPLY)
    list(propose_pages([PAGE, PAGE], client))
    text, image = client.messages[1][1]["content"]
    assert "r1: 待ってよ" in text["text"]
    assert "(girl, short hair): bob cut" in text["text"]
    assert image == {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}}
    assert marks[0] == ("/mark", {"image": redraw_client.b64(b"png"), "regions": PAGE[1]})


def test_propose_pages_survives_one_failed_page(marks):
    errors = []
    result = list(propose_pages([PAGE, PAGE], FakeClient(RuntimeError("boom"), REPLY), errors))
    assert result == [{}, {"r1": Proposal("Hina", "Sota", "dialogue")}]
    assert errors == ["trang 1: boom"]


def test_propose_pages_reports_a_reply_with_no_proposal(marks):
    errors = []
    assert list(propose_pages([PAGE], FakeClient("sorry"), errors)) == [{}]
    assert len(errors) == 1


def test_propose_pages_skips_a_page_without_regions(marks):
    client, errors = FakeClient(), []
    assert list(propose_pages([(b"png", [])], client, errors)) == [{}]
    assert marks == [] and client.messages == [] and errors == []


def test_vision_client_requires_env(monkeypatch):
    for name in ("BASE", "KEY"):
        monkeypatch.setenv(f"MVP_VISION_API_{name}", "x")
    monkeypatch.delenv("MVP_VISION_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="MVP_VISION_"):
        VisionClient()


@pytest.fixture
def vision_env(monkeypatch):
    monkeypatch.setenv("MVP_VISION_API_BASE", "http://vision.test/v1/")
    monkeypatch.setenv("MVP_VISION_API_KEY", "sk-secret\n")
    monkeypatch.setenv("MVP_VISION_MODEL", "some/model")


def test_vision_client_request(monkeypatch, vision_env):
    seen = {}

    class Response:
        ok = True

        def json(self):
            return {"choices": [{"message": {"content": "hi"}}]}

    def post(url, **kwargs):
        seen.update(kwargs, url=url)
        return Response()

    monkeypatch.setattr("requests.post", post)
    assert VisionClient().ask([]) == "hi"
    assert seen["url"] == "http://vision.test/v1/chat/completions"
    assert seen["json"] == {"model": "some/model", "messages": []}  # reasoning is OpenRouter-only
    assert seen["headers"] == {"Authorization": "Bearer sk-secret"}
    assert seen["timeout"] == 120


def test_vision_client_error_hides_the_key(monkeypatch, vision_env):
    def post(url, **kwargs):
        raise requests.exceptions.InvalidHeader(f"bad header {kwargs['headers']}")

    monkeypatch.setattr("requests.post", post)
    with pytest.raises(RuntimeError) as e:
        VisionClient().ask([])
    assert "sk-secret" not in str(e.value) and e.value.__suppress_context__


def test_vision_client_non_latin1_key_does_not_leak(monkeypatch, vision_env):
    monkeypatch.setenv("MVP_VISION_API_KEY", "sk-secret\N{RIGHT SINGLE QUOTATION MARK}tail")

    def post(url, **kwargs):
        kwargs["headers"]["Authorization"].encode("latin-1")  # what http.client does with a header

    monkeypatch.setattr("requests.post", post)
    with pytest.raises(Exception) as e:
        VisionClient().ask([])
    assert type(e.value) is RuntimeError
    shown = str(e.value) + repr(e.value)
    assert "sk-" not in shown and "secret" not in shown and "tail" not in shown


def test_vision_client_turns_reasoning_off_only_on_openrouter(monkeypatch, vision_env):
    seen = {}

    class Response:
        ok = True

        def json(self):
            return {"choices": [{"message": {"content": "hi"}}]}

    monkeypatch.setattr("requests.post", lambda url, **kwargs: seen.update(kwargs, url=url) or Response())
    monkeypatch.setenv("MVP_VISION_API_BASE", "https://openrouter.ai/api/v1/chat/completions")
    VisionClient().ask([])
    assert seen["url"] == "https://openrouter.ai/api/v1/chat/completions"  # endpoint suffix normalized, not doubled
    assert seen["json"]["reasoning"] == {"enabled": False}
