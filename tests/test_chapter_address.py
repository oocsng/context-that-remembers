"""Kiểm thử tích hợp xưng hô và cổng thời gian theo chương."""
import pytest
from src.chapter import ChapterRunner
from src.metrics import address_metrics, summarize_run

DEMO = "dataset/demo_flashback/annotations.json"


def run_demo(**kwargs):
    runner = ChapterRunner(DEMO, "dataset", **kwargs)
    for pid in runner.sequence:
        runner.process_page(pid)
    return runner


@pytest.mark.manga109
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
        calls.append(round(k["json"]["temperature"], 2))
        body = {"choices": [{"message": {"content": next(replies)}}]}
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body)

    monkeypatch.setattr(translate_api.requests, "post", fake_post)
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: [])
    tr = translate_api.ApiTranslator(base="http://x", key="k")
    out = tr.translate_page(None, ["a"], [], None, None)
    assert calls == [0.3, 0.6] and out[0].vi_c1 == "xin chào"  # a retry at the same temperature loops the same way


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
    assert [s.from_index for s in runner.drpg.lock_stages[("kenta", "haru", "present")]] == [0]
    for pid in runner.sequence:
        runner.process_page(pid)
        assert all(d.source == "locked" for d in _decisions(runner, pid))


def test_unlock_forgets_the_start_page():
    runner = ChapterRunner(DEMO, "dataset")
    runner.lock_pair("kenta", "haru", "thầy", "Haru", from_page=runner.sequence[3])
    runner.unlock_pair("kenta", "haru")
    assert ("kenta", "haru", "present") not in runner.drpg.lock_stages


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


def test_stray_kana_is_cut_and_the_long_vowel_mark_is_not_japanese_left_in():
    from src.mt.translate_api import drop_stray_kana, line_problem
    assert drop_stray_kana("Cái gì cơぁぁ!?") == "Cái gì cơ!?"
    assert drop_stray_kana("tiếng vo ve ヴ──ン và cuộn chỉ") == "tiếng vo ve và cuộn chỉ"
    assert drop_stray_kana("Khí của 璋 đang") == "Khí của 璋 đang"  # kanji cannot be cut: the guardrail flags it
    assert drop_stray_kana("ッ") == "ッ"  # nothing left to say: keep the line
    assert not line_problem("Này, Hiroyaーー", "ヒロヤーー", ())  # a drawn-out name is not Japanese left in


def test_line_problem_flags_terms_outside_the_pair_and_leftover_japanese():
    from src.mt.translate_api import line_problem
    assert line_problem("Cô biết gì đâu.", "知るもんかっ", ("tao", "mày"))   # "cô" is not in tao - mày
    assert not line_problem("Mày biết gì đâu.", "知るもんかっ", ("tao", "mày"))
    assert not line_problem("Anh ấy đi rồi, mày biết không?", "", ("tao", "mày"))  # third person does not count
    assert not line_problem("Đi thôi.", "行こう", ("tao", "mày"))                # no address word: fine
    assert line_problem("Hoa Kính丸!!", "華鏡丸!!", ())                          # Japanese left in, even without a pair
    assert line_problem("", "待って", ()) and not line_problem("", "...", ())
    assert line_problem("Không sao đâu, Lene-san", "レーネさん", ("em", "chị")).startswith("giữ hậu tố")
    assert not line_problem("Không sao đâu, Lene-san", "レーネさん", ())  # no pair (no ledger): nothing to ask for
    assert line_problem("Không phải bi kịch bằng cha đâu", "あなたの父親ほど悲劇ではない", ("em", "chị")).startswith("bỏ mất")
    assert not line_problem("Không phải bi kịch bằng cha chị đâu", "あなたの父親ほど悲劇ではない", ("em", "chị"))
    assert line_problem("Cũng có thể làm được chứ?", "私もなれる!?", ("em", "chị")).startswith("bỏ mất người nói")
    assert not line_problem("Em cũng làm được chứ?", "私もなれる!?", ("em", "chị"))
    assert not line_problem("Trò lừa đảo như thế", "そのような惑わしに", ("ta", "ngươi"))  # わし inside a word
    assert not line_problem("Tôi không muốn em gái ghét", "妹には引かれたくない", ("tôi", "anh"))  # "em gái" is a noun
    assert line_problem("Aikawa.", "相川さん", ("em", "anh")).startswith("bỏ mất người nghe")   # a bare call
    assert not line_problem("'Sinh nhật mẹ thì đi ăn' mà", "「私の誕生日だから食べに行こう」ってって", ("con", "bố"))  # quoted
    assert line_problem("Không đứng cạnh đâu", "「私は側になんていてやらない」", ("chị", "em"))  # all quote: the speaker's
    assert not line_problem("Anh Aikawa!", "相川さん!", ("em", "anh"))
    assert not line_problem("Không sao đâu, chị Lene", "レーネさん", ("em", "chị"))
    assert line_problem("The taste of what you wasted", "お前が無駄にしたものの味", ())   # English, not Vietnamese
    assert not line_problem("OK", "オーケー", ())


def test_repair_asks_again_only_for_broken_lines_and_keeps_a_fix_only_if_it_passes(monkeypatch):
    import json as js
    from types import SimpleNamespace as NS
    from src.mt.translate_api import ApiTranslator
    page = NS(page_id="p", bubbles=[NS(bubble_id="a", text_ja="知るもんかっ"), NS(bubble_id="b", text_ja="行こう"),
                                    NS(bubble_id="c", text_ja="馬鹿か")])
    pair = NS(pair=("tao", "mày"), needs_review=False, source="ledger")
    decisions = {"a": pair, "b": pair, "c": pair}
    replies = iter(['[{"bubble_id": "1", "translation_vi": "Cô biết gì đâu."}, {"bubble_id": "2", "translation_vi": "Đi thôi."},'
                    ' {"bubble_id": "3", "translation_vi": "Cô ngu à."}]',
                    '[{"bubble_id": "1", "translation_vi": "Mày biết gì đâu."}, {"bubble_id": "3", "translation_vi": "Ngu à."}]',
                    '[{"bubble_id": "3", "translation_vi": "Mày ngu à."}]'])
    sent = []

    class Resp:
        def __init__(self):
            self.content = next(replies)

        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": self.content}}]}

    monkeypatch.setattr("src.mt.translate_api.requests.post", lambda url, json=None, **kw: sent.append(json) or Resp())
    monkeypatch.setattr("src.mt.translate_api.build_request_messages", lambda *a, **k: [
        {"role": "system", "content": "s"},
        {"role": "user", "content": "Dịch các câu sau (JSON đầu vào):\n" + js.dumps({"page_id": "p", "dialogues": [
            {"bubble_id": str(i + 1), "text_ja": b.text_ja} for i, b in enumerate(page.bubbles)]}, ensure_ascii=False)}])
    out = ApiTranslator(base="http://x", key="k", model="m").translate_page(page, ["a", "b", "c"], [], None, None,
                                                                            decisions=decisions)
    asked = js.loads(sent[1]["messages"][1]["content"].split("\n", 1)[1])["dialogues"]
    assert [d["bubble_id"] for d in asked] == ["1", "3"] and asked[0]["previous_translation"] == "Cô biết gì đâu."
    # "Ngu à." drops the pronoun, so the old line stays for a second ask, which only carries what is still broken
    assert [d["bubble_id"] for d in js.loads(sent[2]["messages"][1]["content"].split("\n", 1)[1])["dialogues"]] == ["3"]
    assert sent[2]["temperature"] == 0.6 and len(sent) == 3
    lines = {t.bubble_id: t.vi_c1 for t in out}
    assert lines == {"a": "Mày biết gì đâu.", "b": "Đi thôi.", "c": "Mày ngu à."}


def test_output_cap_is_left_off_when_openrouter_reasoning_counts_against_it(monkeypatch):
    from types import SimpleNamespace
    from src.mt import translate_api
    sent = []

    def fake_post(*a, **k):
        sent.append(dict(k["json"]))
        body = {"choices": [{"message": {"content": '[{"bubble_id": "a", "translation_vi": "x"}]'}}]}
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body)

    monkeypatch.setattr(translate_api.requests, "post", fake_post)
    msgs = [{"role": "user", "content": '{"dialogues": [{"bubble_id": "1"}, {"bubble_id": "2"}]}'}]
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: msgs)
    for base, reasoning in (("http://127.0.0.1:8001/v1", "off"), ("https://openrouter.ai/api/v1", "off"),
                            ("https://openrouter.ai/api/v1", "on")):
        monkeypatch.setenv("MVP_API_REASONING", reasoning)
        translate_api.ApiTranslator(base=base, key="k").translate_page(None, ["a"], [], None, None)
    assert [s.get("max_tokens") for s in sent] == [700, 700, None]


def test_names_on_the_page_go_to_the_model_with_their_vietnamese_spelling():
    import json
    from types import SimpleNamespace
    from src.mt.translate_api import build_request_messages
    from src.tiers.t3_drpg import DRPG
    g = DRPG()
    g.add_seed({"id": "Kakyomaru", "name_ja": "華鏡丸", "name_vi": "Kakyomaru"})
    g.add_seed({"id": "Kureha", "name_ja": "呉葉", "name_vi": "Kureha"})
    page = SimpleNamespace(page_id="p1", bubbles=[SimpleNamespace(bubble_id="b1", text_ja="華鏡丸!!")])
    msgs = build_request_messages(page, [], [], g, SimpleNamespace(render_prompt_block=lambda: ""))
    payload = json.loads(msgs[1]["content"].split("\n", 1)[1])
    assert payload["names"] == {"華鏡丸": "Kakyomaru"}   # only names on this page
    g.add_seed({"id": "Hiroya", "name_ja": "在藤宏也", "name_vi": "Arifuji Hiroya"})
    g.add_seed({"id": "Suzume", "name_ja": "桜野すずめ", "name_vi": "Suzume"})
    g.add_seed({"id": "Tsubame", "name_ja": "桜野ツバメ", "name_vi": "Tsubame"})
    page.bubbles = [SimpleNamespace(bubble_id="b1", text_ja="宏也! 桜野さん、すずめは?")]
    payload = json.loads(build_request_messages(page, [], [], g, SimpleNamespace(render_prompt_block=lambda: ""))[1]
                         ["content"].split("\n", 1)[1])
    assert payload["names"] == {"宏也": "Arifuji Hiroya", "すずめ": "Suzume"}  # 桜野 is both sisters: left out


def _api_translate(monkeypatch, bodies, decisions=None, order=("a",), ids=None):
    """ApiTranslator.translate_page with the model's content replaced by each of `bodies` in turn."""
    from types import SimpleNamespace
    from src.mt import translate_api
    sent = []
    answers = iter(bodies)

    def fake_post(*a, **k):
        sent.append(1)
        body = {"choices": [{"message": {"content": next(answers)}}]}
        return SimpleNamespace(raise_for_status=lambda: None, json=lambda: body)

    monkeypatch.setattr(translate_api.requests, "post", fake_post)
    monkeypatch.setattr(translate_api, "build_request_messages", lambda *a, **k: [
        {"role": "system", "content": "s"},
        {"role": "user", "content": 'x\n{"dialogues": [' + ", ".join(
            '{"bubble_id": "%d"}' % (i + 1) for i in range(len(order))) + "]}"}])
    page = SimpleNamespace(page_id="p", bubbles=[SimpleNamespace(bubble_id=b, text_ja="私") for b in order])
    out = translate_api.ApiTranslator(base="http://x", key="k", model="m").translate_page(
        page, list(order), [], None, None, decisions=decisions)
    return out, sent


def test_null_content_is_asked_again(monkeypatch):
    out, sent = _api_translate(monkeypatch, [None, '[{"bubble_id": "1", "translation_vi": "Ừ."}]'])
    assert len(sent) == 2 and [t.vi_c1 for t in out] == ["Ừ."]


def test_non_bubble_json_is_asked_again(monkeypatch):
    out, sent = _api_translate(monkeypatch, ['["x"]', '[{"bubble_id": "1", "translation_vi": "Ừ."}]'])
    assert len(sent) == 2 and [t.vi_c1 for t in out] == ["Ừ."]


def test_null_translation_or_notes_becomes_an_empty_string(monkeypatch):
    out, _ = _api_translate(monkeypatch, ['[{"bubble_id": "1", "translation_vi": null, "notes": null}]'])
    assert (out[0].vi_c1, out[0].notes) == ("", "")


def test_original_id_in_the_first_answer_is_not_answered_twice(monkeypatch):
    from types import SimpleNamespace
    decisions = {"a": SimpleNamespace(pair=("tôi", "cậu"), needs_review=False, source="ledger")}
    out, _ = _api_translate(monkeypatch, ['[{"bubble_id": "a", "translation_vi": "Hả?"}]',
                                          '[{"bubble_id": "1", "translation_vi": "Tôi tin cậu."}]'], decisions)
    assert [(t.bubble_id, t.vi_c1) for t in out] == [("a", "Tôi tin cậu.")]


def test_a_bubble_answered_twice_keeps_the_first_line():
    from src.chapter import _repair_bubble_ids
    from src.data_model import TranslationResult
    out = _repair_bubble_ids([TranslationResult("a", "một", "", None, "api"),
                              TranslationResult("a", "hai", "", None, "api")], ["a"])
    assert [(t.bubble_id, t.vi_c1) for t in out] == [("a", "một")]


def test_compound_words_are_not_wrong_pronouns():
    from src.mt.translate_api import line_problem
    assert line_problem("Bác sĩ đến rồi.", "先生が来た", ("tôi", "cậu")) == ""
    assert line_problem("Một mình tôi làm.", "私ひとり", ("tôi", "cậu")) == ""
    assert line_problem("Mình làm một mình.", "私ひとり", ("tôi", "cậu")).startswith("dùng")


def test_line_problem_accepts_compounds_and_unmarked_vietnamese():
    from src.mt.translate_api import line_problem
    for vi, ja in [("Tự mình làm đi.", "自分でやれ"), ("Cô đơn quá.", "寂しい"), ("Cô giáo đến rồi.", "先生が来た"),
                   ("Chúng ta đi thôi.", "行こう"), ("Cậu bé đó chạy.", "その子は走る"), ("Bà cụ đến.", "お婆さんが来た"),
                   ("Ông chủ về rồi.", "主人が帰った")]:
        assert line_problem(vi, ja, ("tôi", "anh")) == "", vi
    assert line_problem("Em tin anh!", "私はあなたを信じる", ("em", "anh")) == ""
    assert line_problem("I trust you so much.", "あなたを信じる", ("em", "anh"))  # real English is still caught


def test_units_pushed_out_by_their_own_page_are_summarized_with_their_translation():
    runner = ChapterRunner(DEMO, "dataset", k=1)  # every page has more bubbles than the buffer holds
    for pid in runner.sequence:
        runner.process_page(pid)
    assert runner.tier4.summary and "“”" not in runner.tier4.summary
