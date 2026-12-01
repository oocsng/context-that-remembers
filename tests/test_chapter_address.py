"""Kiểm thử tích hợp xưng hô và cổng thời gian theo chương."""
from src.chapter import ChapterRunner
from src.metrics import address_metrics, summarize_run

DEMO = "dataset/demo_flashback/annotations.json"


def run_demo(**kwargs):
    runner = ChapterRunner(DEMO, "dataset", **kwargs)
    for pid in runner.sequence:
        runner.process_page(pid)
    return runner


def test_nyan_flashback():
    runner = ChapterRunner("dataset/Manga109/annotations_mvp.json", "dataset")
    for pid in runner.sequence:
        runner.process_page(pid)
    assert summarize_run(runner, {})["flashback_detection"]["f1"] == 1.0
    assert all(runner.results[p].scene_label == "flashback"
               for p in ("MN109-06", "MN109-07", "MN109-08"))


def test_demo_gate_and_review():
    runner = run_demo()
    assert [r.scene_label for r in runner.results.values()] == [
        "present", "present", "flashback", "flashback", "return", "present", "present", "present"]
    metrics = address_metrics(runner)
    assert metrics["accuracy_confident"] == 1.0
    assert metrics["leakage"] == 0
    assert metrics["needs_review_rate"] == 1 / 18
    result = runner.results["D-07"]
    assert next(d for d in result.decisions if d.bubble_id == "b03").needs_review
    assert next(t for t in result.translations if t.bubble_id == "b03").display_line.startswith("[Needs Review]")
    assert any("CẦN REVIEW XƯNG HÔ" in w for g in result.guardrails for w in g.warnings)


def test_return_drops_temporary_ledger_and_fifo():
    runner = ChapterRunner(DEMO, "dataset", k=3)
    for pid in runner.sequence[:5]:
        runner.process_page(pid)
    assert runner.drpg.get_edge("kenta", "ryo") is None
    assert all(u.time_label != "flashback" for u in runner.tier4.buffer)
    assert "D-03" not in runner.tier4.summary and "D-04" not in runner.tier4.summary
    runner.process_page("D-06")
    edge = runner.drpg.get_edge("kenta", "ryo")
    assert (edge.self_pronoun, edge.target_pronoun) == ("tôi", "anh")


def test_single_ledger_leaks():
    assert address_metrics(run_demo(timeline_gate=False))["leakage"] >= 2


def test_c0_is_context_free():
    runner = run_demo(address_mode="none")
    m = address_metrics(runner)
    assert m["accuracy"] == 0.0
    assert m["leakage"] == 0
    for result in runner.results.values():
        pack = result.context_pack
        assert pack.relation_lines == pack.address_lines == pack.buffer_recent == pack.character_cards == []
        assert pack.summary == ""


def test_all_review_and_no_gold_metrics():
    runner = run_demo(theta=1.1)
    assert address_metrics(runner)["accuracy_confident"] is None
    for page in runner.pages:
        for bubble in page.bubbles:
            bubble.address_gold = None
    metrics = address_metrics(runner)
    assert metrics["gold_bubbles"] == 0
    assert metrics["accuracy"] is metrics["accuracy_confident"] is metrics["needs_review_rate"] is None


def test_reader_lock():
    runner = ChapterRunner(DEMO, "dataset")
    runner.lock_pair("kenta", "haru", "thầy", "Haru")
    for pid in runner.sequence:
        result = runner.process_page(pid)
        for decision in result.decisions:
            if (decision.speaker, decision.addressee) == ("kenta", "haru"):
                assert decision.source == "locked"
                assert decision.pair == ("thầy", "Haru")
    runner.unlock_pair("kenta", "haru")
    assert runner.drpg.get_lock("kenta", "haru", "present") is None


def test_api_payload_and_pipeline_metadata(monkeypatch):
    import json
    from src.mt.translate_api import ApiTranslator

    payloads = []

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": json.dumps([
                {"bubble_id": "b03", "translation_vi": "Xin chào",
                 "needs_review": False, "address_pair": ["sai", "sai"]}
            ])}}]}

    def post(*args, **kwargs):
        text = kwargs["json"]["messages"][1]["content"]
        payloads.append(json.loads(text[text.index("{"):]))
        return Response()

    monkeypatch.setattr("src.mt.translate_api.requests.post", post)
    runner = ChapterRunner(DEMO, "dataset", translator=ApiTranslator(base="https://example.invalid", key="test"))
    result = runner.process_page("D-07")
    address = payloads[0]["dialogues"][2]["address"]
    assert address == {"self": "tôi", "target": "bạn", "source": "neutral", "needs_review": True}
    assert "[SCENE] present" in payloads[0]["context_pack_4_tier"]
    assert "[XUNG_HO_TUNG_BONG]" in payloads[0]["context_pack_4_tier"]
    assert len(result.translations) == 3
    translation = next(t for t in result.translations if t.bubble_id == "b03")
    assert translation.needs_review and translation.address_pair == ("tôi", "bạn")
    assert (translation.speaker, translation.addressee) == ("clerk", "kenta")


def test_capture_uses_locked_decisions():
    import json
    from src.localai.train.build_dataset import CaptureTranslator

    capture = CaptureTranslator()
    runner = ChapterRunner(DEMO, "dataset", translator=capture)
    runner.lock_pair("kenta", "haru", "thầy", "Haru")
    runner.process_page("D-01")
    sample = capture.samples[0]
    text = sample["messages"][1]["content"]
    payload = json.loads(text[text.index("{"):])
    assert payload["dialogues"][1]["address"]["source"] == "locked"
    assert json.loads(sample["assistant"])[1]["chosen_pronouns"] == "thầy - Haru"


def test_c0_does_not_read_pairs(monkeypatch):
    from src.mt.translate_api import build_dialogues
    from src.localai.train.build_dataset import CaptureTranslator

    runner = ChapterRunner(DEMO, "dataset", address_mode="none")

    def forbidden(*args, **kwargs):
        raise AssertionError("C0 không được đọc cặp từ ledger")

    monkeypatch.setattr(runner.drpg, "get_edge", forbidden)
    result = runner.process_page("D-01")
    decisions = {d.bubble_id: d for d in result.decisions}
    dialogues = build_dialogues(runner.pages[0], result.order, result.speakers,
                                runner.drpg, decisions=decisions)
    assert all(d["relation"] is None for d in dialogues)
    CaptureTranslator().translate_page(runner.pages[0], result.order, result.speakers,
                                       runner.drpg, result.context_pack, decisions=decisions)


def test_typo_in_model_bubble_id_is_mapped_back_by_position():
    from src.chapter import _repair_bubble_ids
    from src.data_model import TranslationResult

    def tr(bid):
        return TranslationResult(bubble_id=bid, vi_c1=bid, vi_c0="", chosen_pronouns=None, source="api")

    order = ["tojime_no_siora-001-01", "tojime_no_siora-001-02"]
    out = _repair_bubble_ids([tr("tojime_no_siora-001-01"), tr("tojime_no_sora-001-02")], order)
    assert [t.bubble_id for t in out] == order
    assert out[1].vi_c1 == "tojime_no_sora-001-02"            # the translation itself is kept
    out = _repair_bubble_ids([tr("garbage")], ["a", "b"])        # nothing placeable is lost silently
    assert [t.bubble_id for t in out] == ["a", "b"] and out[1].notes.startswith("THIẾU")


def test_malformed_model_json_is_asked_again(monkeypatch):
    from types import SimpleNamespace
    from src.mt import translate_api

    replies = iter(['[{"bubble_id" "a", "translation_vi": "x"}]',          # missing ':' like the live error
                    '[{"bubble_id": "a", "translation_vi": "xin chào"}]'])
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        body = {"choices": [{"message": {"content": next(replies)}}]}
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body)

    monkeypatch.setattr(translate_api.requests, "post", fake_post)
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: [])
    tr = translate_api.ApiTranslator(base="http://x", key="k")
    out = tr.translate_page(None, ["a"], [], None, None)
    assert len(calls) == 2 and out[0].vi_c1 == "xin chào"


def test_raw_newline_inside_model_string_is_accepted(monkeypatch):
    from types import SimpleNamespace
    from src.mt import translate_api

    content = '[{"bubble_id": "a", "translation_vi": "dòng một\ndòng hai"}]'   # raw newline: "Invalid control character"
    body = {"choices": [{"message": {"content": content}}]}
    monkeypatch.setattr(translate_api.requests, "post",
                        lambda *a, **k: SimpleNamespace(raise_for_status=lambda: None, json=lambda: body))
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: [])
    out = translate_api.ApiTranslator(base="http://x", key="k").translate_page(None, ["a"], [], None, None)
    assert out[0].vi_c1 == "dòng một\ndòng hai"


def test_api_base_strips_endpoint_suffix():
    from src.mt.translate_api import ApiTranslator
    from src.localai.backends import OpenAICompatBackend

    for raw in ("https://openrouter.ai/api/v1/responses",
                "https://openrouter.ai/api/v1/chat/completions/",
                "https://openrouter.ai/api/v1/"):
        assert ApiTranslator(base=raw, key="k").base == "https://openrouter.ai/api/v1"
        assert OpenAICompatBackend("x", raw, "k", "m").base == "https://openrouter.ai/api/v1"


def test_load_dotenv_reloads_own_changes_without_overriding_external_env(tmp_path, monkeypatch):
    import os
    from src.localai import config

    env_file = tmp_path / ".env"
    monkeypatch.delenv("MVP_API_BASE", raising=False)
    monkeypatch.setenv("MVP_API_MODEL", "external-model")
    monkeypatch.setattr(config, "_DOTENV_VALUES", {})

    env_file.write_text("MVP_API_BASE=https://openrouter.ai/api/v1/responses\nMVP_API_MODEL=file-model\n",
                        encoding="utf-8")
    config.load_dotenv(env_file)
    assert os.environ["MVP_API_BASE"] == "https://openrouter.ai/api/v1/responses"
    assert os.environ["MVP_API_MODEL"] == "external-model"  # external env var preserved

    env_file.write_text("MVP_API_BASE=https://openrouter.ai/api/v1\nMVP_API_MODEL=file-model\n",
                        encoding="utf-8")
    config.load_dotenv(env_file)
    assert os.environ["MVP_API_BASE"] == "https://openrouter.ai/api/v1"
    assert os.environ["MVP_API_MODEL"] == "external-model"


def test_extract_json_skips_stray_brackets_before_the_list():
    import json
    from src.mt.translate_api import _extract_json

    good = '[{"bubble_id": "a", "translation_vi": "x [y]"}]'
    for text in (f"[]\n{good}", f"[ghi chú] đây là kết quả:\n```json\n{good}\n```\n[hết]", good):
        assert json.loads(_extract_json(text), strict=False)[0]["bubble_id"] == "a"


def test_recent_dialogue_block_carries_earlier_pages_with_text_and_never_the_current_page():
    runner = ChapterRunner(DEMO, "dataset")  # offline mock translator fills text_vi after each page
    seq = runner.sequence
    first = runner.process_page(seq[0])
    assert first.context_pack.buffer_recent == []  # nothing before the first page
    second = runner.process_page(seq[1])
    recent = second.context_pack.buffer_recent
    assert recent, "page 2 must see lines of page 1"
    assert all(line.split(":", 1)[1].strip() for line in recent)  # every line has its Vietnamese text
    page2_ids = {u.unit_id for u in runner.tier4.buffer if u.page_id == seq[1]}
    assert page2_ids and len(recent) <= 6
    translated_p1 = {t.vi_c1 for t in first.translations if t.vi_c1}
    assert {line.split(":", 1)[1].strip() for line in recent} <= translated_p1  # only page-1 text, none from page 2


def test_without_ledger_the_recent_block_stays_empty():
    runner = ChapterRunner(DEMO, "dataset", address_mode="none")
    for pid in runner.sequence[:3]:
        assert runner.process_page(pid).context_pack.buffer_recent == []


def test_recent_block_survives_a_page_bigger_than_the_fifo():
    # k=1 is smaller than the pages' bubble count: the page's own units used to push every earlier line out first.
    runner = ChapterRunner(DEMO, "dataset", k=1)
    seq = runner.sequence
    runner.process_page(seq[0])
    second = runner.process_page(seq[1])
    assert len(runner.page_by_id[seq[1]].bubbles) > 1
    assert second.context_pack.buffer_recent, "earlier lines must still reach the prompt"
    assert all(line.split(":", 1)[1].strip() for line in second.context_pack.buffer_recent)


def test_api_translator_does_not_call_the_model_for_a_page_without_bubbles(monkeypatch):
    import requests
    from src.mt.translate_api import ApiTranslator

    def boom(*a, **k):
        raise AssertionError("the model must not be called for an empty page")
    monkeypatch.setattr(requests, "post", boom)
    api = ApiTranslator(base="http://example.invalid/v1", key="k", model="m")
    assert api.translate_page(None, [], [], None, None) == []


def _decisions(runner, pid, pair=("kenta", "haru")):
    return [d for d in runner.results[pid].decisions if (d.speaker, d.addressee) == pair]


def test_lock_from_page_leaves_earlier_pages_untouched():
    free = run_demo()  # no lock: the reference run
    runner = ChapterRunner(DEMO, "dataset")
    seq = runner.sequence
    pages_with_pair = [p for p in seq if _decisions(free, p)]
    assert len(pages_with_pair) >= 2, "the demo chapter must use the pair on several pages for this test"
    start = pages_with_pair[1]
    runner.lock_pair("kenta", "haru", "thầy", "Haru", from_page=start)
    for pid in seq:
        runner.process_page(pid)
    for pid in seq:
        for before, after in zip(_decisions(free, pid), _decisions(runner, pid)):
            if seq.index(pid) < seq.index(start):
                assert (after.source, after.pair) == (before.source, before.pair)  # same as the free run
            else:
                assert after.source == "locked" and after.pair == ("thầy", "Haru")


def test_lock_without_from_page_still_covers_the_whole_chapter():
    runner = ChapterRunner(DEMO, "dataset")
    runner.lock_pair("kenta", "haru", "thầy", "Haru")  # existing call: from_page is not given
    assert runner.drpg.lock_from[("kenta", "haru", "present")] == 0
    for pid in runner.sequence:
        runner.process_page(pid)
        assert all(d.source == "locked" for d in _decisions(runner, pid))


def test_unlock_forgets_the_start_page():
    runner = ChapterRunner(DEMO, "dataset")
    runner.lock_pair("kenta", "haru", "thầy", "Haru", from_page=runner.sequence[3])
    runner.unlock_pair("kenta", "haru")
    assert ("kenta", "haru", "present") not in runner.drpg.lock_from


def test_post_retries_dropped_connection_and_5xx_but_not_4xx(monkeypatch):
    import requests
    from src.mt import translate_api

    def resp(code):
        r = requests.Response()
        r.status_code = code
        return r

    monkeypatch.setattr(translate_api.time, "sleep", lambda s: None)
    replies = [requests.ConnectionError("reset"), resp(503), resp(200)]

    def post(url, **kw):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(translate_api.requests, "post", post)
    assert translate_api._post("u").status_code == 200

    calls = []
    monkeypatch.setattr(translate_api.requests, "post", lambda url, **kw: calls.append(1) or resp(400))
    try:
        translate_api._post("u")
        raise AssertionError("400 must raise")
    except requests.HTTPError:
        assert len(calls) == 1
