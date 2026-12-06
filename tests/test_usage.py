"""Usage accounting: what every model call cost, and the mean page cost the reader quotes before extra calls."""
import json
from types import SimpleNamespace

from src.mt import usage


def reply(prompt, completion, cost=None, cached=0, content='[{"bubble_id": "a", "translation_vi": "xin chào"}]'):
    u = {"prompt_tokens": prompt, "completion_tokens": completion, "prompt_tokens_details": {"cached_tokens": cached}}
    if cost is not None:
        u["cost"] = cost
    return {"choices": [{"message": {"content": content}}], "usage": u}


def test_record_counts_tokens_and_cost_per_purpose():
    usage.record("page", "m", reply(3000, 400, cost=0.0002, cached=1000), "p1")
    usage.record("page", "m", reply(4000, 500, cost=0.0003), "p2")
    usage.record("repair", "m", reply(2000, 50, cost=0.0001), "p2")
    s = usage.snapshot()
    assert (s["requests"], s["prompt_tokens"], s["cached_tokens"], s["completion_tokens"]) == (3, 9000, 1000, 950)
    assert abs(s["cost_usd"] - 0.0006) < 1e-12 and s["max_prompt_tokens"] == 4000
    assert s["by_purpose"]["page"][:3] == [2, 7000, 900] and s["by_purpose"]["repair"][0] == 1
    rows = [json.loads(line) for line in usage.LOG.read_text(encoding="utf-8").splitlines()]
    assert [r["purpose"] for r in rows] == ["page", "page", "repair"] and rows[0]["page"] == "p1"


def test_a_reply_without_usage_is_one_request_at_no_known_cost():
    usage.record("vision", "m", {"choices": []})
    s = usage.snapshot()
    assert (s["requests"], s["prompt_tokens"], s["cost_usd"]) == (1, 0, 0.0)


def test_a_prompt_over_the_price_step_is_reported(capsys):
    usage.record("page", "m", reply(usage.PRICE_STEP_TOKENS, 10))
    assert "price step" in capsys.readouterr().out


def test_mean_page_cost_reads_the_charged_page_calls_only():
    assert usage.mean_cost("page") is None  # nothing logged yet
    usage.record("page", "m", reply(100, 10, cost=0.0002))
    usage.record("page", "m", reply(100, 10, cost=0.0004))
    usage.record("page", "local", reply(100, 10))  # a local model costs nothing: not a price
    usage.record("vision", "m", reply(100, 10, cost=0.01))
    assert abs(usage.mean_cost("page") - 0.0003) < 1e-12


def test_only_openrouter_is_asked_for_the_charged_cost():
    assert usage.openrouter_extras("https://openrouter.ai/api/v1") == {"usage": {"include": True}}
    assert usage.openrouter_extras("http://127.0.0.1:1234/v1") == {}


def test_api_translator_counts_each_call_and_its_retry(monkeypatch):
    from src.mt import translate_api
    replies = iter([reply(3000, 5, cost=0.0001, content="[{oops"), reply(3000, 400, cost=0.0002)])
    sent = []

    def fake_post(url, json=None, **k):
        sent.append(json)
        body = next(replies)
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body, status_code=200)

    monkeypatch.setattr(translate_api.requests, "post", fake_post)
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: [])
    tr = translate_api.ApiTranslator(base="https://openrouter.ai/api/v1", key="k")
    out = tr.translate_page(SimpleNamespace(page_id="p1"), ["a"], [], None, None)
    assert out[0].vi_c1 == "xin chào"
    assert all(b["usage"] == {"include": True} for b in sent)
    s = usage.snapshot()
    assert s["requests"] == 2 and set(s["by_purpose"]) == {"page", "page-retry"}


def test_status_reports_the_calls_and_what_they_cost(session):
    from src.web.serialize import status_out
    usage.record("page", "m", reply(3000, 400, cost=0.0002))
    st = status_out(session)
    assert (st.model_calls, st.spent_usd, st.page_cost_usd) == (1, 0.0002, 0.0002)
    assert st.settings.compare is False
