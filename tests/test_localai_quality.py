"""Test bộ cổng chất lượng của Local AI (không cần model thật)."""
import json

from src.localai.config import LocalAIConfig
from src.localai.quality import (check_content, ja_char_count,
                                 parse_user_payload)

CFG = LocalAIConfig()


def user_msg(dialogues, glossary=None):
    payload = {"page_id": "p1", "dialogues": dialogues}
    if glossary:
        payload["glossary"] = glossary
    return [{"role": "system", "content": "sys"},
            {"role": "user",
             "content": "Dịch các câu sau (JSON đầu vào):\n"
                        + json.dumps(payload, ensure_ascii=False)}]


def assistant(items):
    return json.dumps(items, ensure_ascii=False)


DIALOGUES = [{"bubble_id": "b01", "text_ja": "お前は誰だ"},
             {"bubble_id": "b02", "text_ja": "ありがとう。"}]


def test_gold_passes_gate():
    content = assistant([
        {"bubble_id": "b01", "translation_vi": "Mày là ai thế?",
         "chosen_pronouns": "mày - tao", "confidence_score": 0.9, "notes": ""},
        {"bubble_id": "b02", "translation_vi": "Cảm ơn cậu nhé.",
         "chosen_pronouns": None, "confidence_score": 0.9, "notes": ""},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert v.ok, v.reasons


def test_leftover_japanese_fails():
    content = assistant([
        {"bubble_id": "b01", "translation_vi": "Mày là お前 đấy à?",
         "confidence_score": 0.9},
        {"bubble_id": "b02", "translation_vi": "Cảm ơn nhé.", "confidence_score": 0.9},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert not v.ok and any("sót chữ Nhật" in r for r in v.reasons)


def test_punctuation_for_a_punctuation_line_passes():
    dialogues = [{"bubble_id": "b01", "text_ja": "......"}, {"bubble_id": "b02", "text_ja": "!?"}]
    content = assistant([{"bubble_id": "b01", "translation_vi": "......", "confidence_score": 0.9},
                         {"bubble_id": "b02", "translation_vi": "!?", "confidence_score": 0.9}])
    assert check_content(content, CFG, dialogues).ok
    content = assistant([{"bubble_id": "b01", "translation_vi": "Mày là ai?", "confidence_score": 0.9},
                         {"bubble_id": "b02", "translation_vi": "...", "confidence_score": 0.9}])
    assert not check_content(content, CFG, DIALOGUES).ok  # "..." for ありがとう。 still fails


def test_missing_bubble_fails():
    content = assistant([
        {"bubble_id": "b01", "translation_vi": "Mày là ai thế?", "confidence_score": 0.9},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert not v.ok and any("THIẾU BONG BÓNG" in r for r in v.reasons)


def test_not_json_fails():
    v = check_content("Xin lỗi, tôi không hiểu yêu cầu.", CFG, DIALOGUES)
    assert not v.ok and v.reasons[0].startswith("JSON")


def test_low_confidence_fails():
    content = assistant([
        {"bubble_id": "b01", "translation_vi": "Mày là ai thế?", "confidence_score": 0.1},
        {"bubble_id": "b02", "translation_vi": "Cảm ơn nhé.", "confidence_score": 0.1},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert not v.ok and any("TỰ CHẤM" in r for r in v.reasons)


def test_repetition_loop_fails():
    content = assistant([
        {"bubble_id": "b01", "translation_vi": "rất rất rất rất hay",
         "confidence_score": 0.9},
        {"bubble_id": "b02", "translation_vi": "Cảm ơn nhé.", "confidence_score": 0.9},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert not v.ok and any("lặp từ" in r for r in v.reasons)


def test_extreme_length_ratio_fails():
    content = assistant([
        {"bubble_id": "b01",
         "translation_vi": "Đây là một câu dịch dài vô lý lặp ý tràn cả bong bóng thoại ra ngoài khung tranh.",
         "confidence_score": 0.9},
        {"bubble_id": "b02", "translation_vi": "Cảm ơn nhé.", "confidence_score": 0.9},
    ])
    v = check_content(content, CFG, DIALOGUES)
    assert not v.ok and any("tỷ lệ độ dài" in r for r in v.reasons)


def test_glossary_enforcement():
    dialogues = [{"bubble_id": "b01", "text_ja": "黒子テツヤが来た"}]
    content = assistant([{"bubble_id": "b01",
                          "translation_vi": "Cậu ấy đến rồi đây!",
                          "confidence_score": 0.9}])
    v = check_content(content, CFG, dialogues,
                      glossary={"黒子テツヤ": "Kuroko Tetsuya"})
    assert not v.ok and any("GLOSSARY" in r for r in v.reasons)


def test_parse_user_payload_roundtrip():
    msgs = user_msg(DIALOGUES, glossary={"桜": "Sakura"})
    dialogues, glossary = parse_user_payload(msgs)
    assert dialogues == DIALOGUES and glossary == {"桜": "Sakura"}


def test_parse_user_payload_unparseable_is_empty():
    assert parse_user_payload([{"role": "user", "content": "chào"}]) == ([], {})


def test_ja_char_count():
    assert ja_char_count("Nhật ký うちの猫") == 4  # う, ち, の, 猫
    assert ja_char_count("Kuroko Tetsuya") == 0


def test_one_character_line_may_be_longer_than_six_times_its_source():
    dialogues = [{"bubble_id": "b01", "text_ja": "何"}]
    content = assistant([{"bubble_id": "b01", "translation_vi": "Cái gì?", "confidence_score": 0.9}])
    assert check_content(content, CFG, dialogues).ok


def test_names_in_the_payload_are_the_glossary_and_one_word_of_the_name_is_enough():
    from src.localai.quality import parse_user_payload
    msg = [{"role": "user", "content": 'x {"dialogues": [{"bubble_id": "1", "text_ja": "在藤"}], "names": {"在藤": "Hiroya Arifuji"}}'}]
    dialogues, names = parse_user_payload(msg)
    assert names == {"在藤": "Hiroya Arifuji"}
    ok = check_content(assistant([{"bubble_id": "1", "translation_vi": "Arifuji đến rồi."}]), CFG, dialogues, glossary=names)
    bad = check_content(assistant([{"bubble_id": "1", "translation_vi": "Anh ấy đến rồi."}]), CFG, dialogues, glossary=names)
    assert ok.ok and not bad.ok
