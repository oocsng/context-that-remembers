"""Kiểm thử đơn vị cho module trích xuất tín hiệu vai xưng hô (address_cues)."""
import pytest
from src.tiers.address_cues import (
    DELIM,
    NAME_SUFFIXES,
    TITLES,
    KINSHIP,
    SELF_TERMS,
    SECOND_PERSON,
    RoleCues,
    extract_cues,
    address_terms,
)


def test_kinship_vocative_boundary():
    cues = extract_cues("お姉ちゃん、手をつないで。")
    assert cues.kinship == ["お姉ちゃん"]
    assert "姉ちゃん" not in cues.kinship
    assert "お姉ちゃん" in cues.vocatives


def test_kinship_not_vocative():
    cues = extract_cues("お姉ちゃんが来た")
    assert cues.kinship == []
    assert cues.vocatives == []


def test_names_with_suffix_and_keigo():
    cues = extract_cues("涼さん、お久しぶりです。", ["涼", "健太"])
    assert cues.names == ["涼さん"]
    assert cues.vocatives == ["涼さん"]
    assert cues.keigo is True


def test_name_with_title_suffix():
    cues = extract_cues("佐藤先生、すみません！", ["佐藤"])
    assert "佐藤先生" in cues.names
    assert "先生" in cues.titles
    assert cues.keigo is True
    assert "佐藤先生" in cues.vocatives


def test_bare_title_not_vocative():
    cues = extract_cues("先生の子供の頃ですか？")
    assert cues.titles == []
    assert cues.vocatives == []


def test_bare_name_vocative_and_casual():
    cues = extract_cues("おはよう、春。今日も元気だな。", ["春"])
    assert cues.names == ["春"]
    assert cues.vocatives == ["春"]
    assert cues.casual is True
    assert cues.keigo is False


def test_rough_speech_and_role_voice():
    cues = extract_cues("俺の縄張りだぞ！")
    assert cues.rough is True
    assert "rough-male" in cues.role_voice
    assert cues.self_terms == ["俺"]


def test_second_person_kimi_exception():
    cues = extract_cues("健太君、行こう", ["健太"])
    assert cues.second_person == []
    assert cues.names == ["健太君"]
    assert cues.vocatives == ["健太君"]


def test_second_person_normal():
    cues = extract_cues("お前は先に行け")
    assert cues.second_person == ["お前"]
    assert cues.rough is True
    assert "rough-male" in cues.role_voice


def test_benefactive():
    cues = extract_cues("手伝ってくれてありがとう")
    assert cues.benefactive == ["てくれ"]


def test_address_terms_vocative_only():
    cues = extract_cues("先生、どうしたんですか？")
    assert cues.titles == ["先生"]
    assert cues.vocatives == ["先生"]
    assert address_terms(cues) == ["先生"]


def test_role_voice_female_and_elderly():
    cues_female = extract_cues("そうだわよ")
    assert "female" in cues_female.role_voice

    cues_elderly = extract_cues("わしは知らんわい")
    assert "elderly" in cues_elderly.role_voice
    assert cues_elderly.self_terms == ["わし"]


def test_address_terms_combined_order_and_dedup():
    cues = extract_cues("先生、お前、先生！")
    assert cues.vocatives == ["先生"]
    assert cues.second_person == ["お前"]
    assert address_terms(cues) == ["先生", "お前"]


def test_empty_text():
    cues = extract_cues("")
    assert cues.self_terms == []
    assert cues.second_person == []
    assert cues.vocatives == []
    assert cues.kinship == []
    assert cues.titles == []
    assert cues.names == []
    assert cues.keigo is False
    assert cues.rough is False
    assert cues.casual is False
    assert cues.role_voice == []
    assert cues.benefactive == []
    assert address_terms(cues) == []
