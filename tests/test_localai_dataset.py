"""Test bộ sinh dữ liệu LoRA: prompt phải GIỐNG HỆT ApiTranslator gửi."""
import json
from pathlib import Path

import pytest

from src.localai.train.build_dataset import build
from src.mt.translate_api import SYSTEM_PROMPT

pytestmark = pytest.mark.manga109

ROOT = Path(__file__).resolve().parent.parent
ANN = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("lora")
    meta = build(annotations=ANN, image_dir=ROOT / "dataset",
                 out_dir=out, valid_pages=2, augment=True)
    return out, meta


def _read(p: Path) -> list[dict]:
    return [json.loads(line) for line in
            p.read_text(encoding="utf-8").strip().splitlines()]


def test_counts_and_split(built):
    out, meta = built
    train = _read(out / "train.jsonl")
    valid = _read(out / "valid.jsonl")
    assert meta["n_train"] == len(train) >= 8      # 10 trang - 2 valid + augment
    assert meta["n_valid"] == len(valid) == 2
    assert meta["augmented"] is True
    assert len(meta["valid_pages"]) == 2


def test_format_matches_api_contract(built):
    """Mỗi mẫu: system prompt + user payload giống hệt ApiTranslator,
    assistant là JSON list đúng schema — điều kiện để LoRA chuyển vào MVP."""
    out, _ = built
    for sample in _read(out / "train.jsonl")[:5]:
        roles = [m["role"] for m in sample["messages"]]
        assert roles == ["system", "user", "assistant"]
        assert sample["messages"][0]["content"] == SYSTEM_PROMPT
        user = sample["messages"][1]["content"]
        assert user.startswith("Dịch các câu sau (JSON đầu vào):")
        payload = json.loads(user[user.find("{"):])
        assert isinstance(payload["dialogues"], list)
        target = json.loads(sample["messages"][2]["content"])
        assert isinstance(target, list)
        for item in target:
            assert set(item) >= {"bubble_id", "translation_vi",
                                 "chosen_pronouns", "confidence_score"}


def test_target_is_gold(built):
    out, _ = built
    ann = json.loads(ANN.read_text(encoding="utf-8"))
    seen_gold = False
    for sample in _read(out / "train.jsonl"):
        user = sample["messages"][1]["content"]
        payload = json.loads(user[user.find("{"):])
        if payload["page_id"].startswith("aug_"):
            continue
        real = {d["bubble_id"]: d["text_ja"] for d in payload["dialogues"]}  # the prompt numbers the bubbles
        by_text = {}  # the same Japanese line can appear twice on a page
        for p in ann["pages"]:
            for b in p["bubbles"]:
                by_text.setdefault((p["page_id"], b["ja"]), set()).add(b["vi_gold"])
        for item in json.loads(sample["messages"][2]["content"]):
            assert item["translation_vi"] in by_text[(payload["page_id"], real[item["bubble_id"]])]
            seen_gold = True
    assert seen_gold


def test_augmentation_pronoun_pairs(built):
    out, _ = built
    pairs = set()
    for sample in _read(out / "train.jsonl"):
        user = sample["messages"][1]["content"]
        payload = json.loads(user[user.find("{"):])
        if payload["page_id"].startswith("aug_pronoun_"):
            for it in json.loads(sample["messages"][2]["content"]):
                pairs.add(it["chosen_pronouns"])
    assert {"tao - mày", "tớ - cậu", "em - thầy", "em - anh"} <= pairs
