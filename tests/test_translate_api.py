from src.mt.translate_api import RESPONSE_FORMAT, SYSTEM_PROMPT, parse_relation_change


def test_relation_change_kept():
    assert parse_relation_change({"relation": "người yêu", "self": "anh", "target": "em"}) == \
        {"relation": "người yêu", "self": "anh", "target": "em"}


def test_relation_change_pair_is_lowercase_like_the_ledger():
    assert parse_relation_change({"relation": "", "self": "Anh", "target": " EM "})["self"] == "anh"
    assert parse_relation_change({"relation": "", "self": "Anh", "target": " EM "})["target"] == "em"


def test_relation_change_rejects_bad_values():
    for bad in (None, "", "yes", {"self": "anh"}, {"relation": "x", "self": "", "target": "em"}, [1]):
        assert parse_relation_change(bad) is None


def test_prompt_asks_for_relation_change():
    assert '"relation_change"' in SYSTEM_PROMPT


def test_local_schema_allows_a_relation_change_or_null():
    item = RESPONSE_FORMAT["json_schema"]["schema"]["items"]
    rc = item["properties"]["relation_change"]
    assert "relation_change" in item["required"] and "null" in rc["type"]
    assert set(rc["required"]) == {"relation", "self", "target"} and rc["additionalProperties"] is False
