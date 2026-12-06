from src.mt.translate_api import SYSTEM_PROMPT, parse_relation_change


def test_relation_change_kept():
    assert parse_relation_change({"relation": "người yêu", "self": "anh", "target": "em"}) == \
        {"relation": "người yêu", "self": "anh", "target": "em"}


def test_relation_change_rejects_bad_values():
    for bad in (None, "", "yes", {"self": "anh"}, {"relation": "x", "self": "", "target": "em"}, [1]):
        assert parse_relation_change(bad) is None


def test_prompt_asks_for_relation_change():
    assert '"relation_change"' in SYSTEM_PROMPT
