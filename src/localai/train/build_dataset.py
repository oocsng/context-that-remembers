"""Sinh dữ liệu fine-tune LoRA cho model cục bộ — TÁI DỤNG PIPELINE THẬT.

Nguyên tắc vàng: dữ liệu train phải GiỐNG HỆT prompt mà MVP gửi lúc chạy
(system prompt + payload JSON + khối ngữ cảnh 4 tầng), chỉ khác chỗ nhãn
assistant là bản gold `vi_gold` do nhóm annotate. Nếu tự bịa format khác,
tri thức fine-tune sẽ không chuyển vào được pipeline thật.

Cách chạy (từ gốc repo):
  python3 -m src.localai.train.build_dataset                     # mặc định
  python3 -m src.localai.train.build_dataset --augment           # + mẫu xưng hô
  python3 -m src.localai.train.build_dataset --valid-pages 3

Kết quả: dataset/lora/train.jsonl, dataset/lora/valid.jsonl, dataset/lora/meta.json
(định dạng "messages" chuẩn mlx_lm.lora / transformers chat).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ...chapter import ChapterRunner
from ...data_model import (ContextPack, PageInput, SpeakerAssignment,
                           TranslationResult)
from ...mt.translate_api import SYSTEM_PROMPT, build_request_messages
from ...tiers.t3_drpg import DRPG

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ANN = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"
DEFAULT_IMG = ROOT / "dataset"
DEFAULT_OUT = ROOT / "dataset" / "lora"


class CaptureTranslator:
    """Translator "mồi": không gọi AI — trả về gold và ghi lại cặp
    (messages gửi đi, assistant_target đúng nhãn vàng)."""

    name = "capture"

    def __init__(self) -> None:
        self.samples: list[dict] = []

    def translate_page(self, page: PageInput, order: list[str],
                       assignments: list[SpeakerAssignment],
                       drpg: DRPG, pack: ContextPack, decisions=None) -> list[TranslationResult]:
        messages = build_request_messages(page, order, assignments, drpg, pack, decisions=decisions)
        target_items, results = [], []
        bubbles = {b.bubble_id: b for b in page.bubbles}
        assign = {a.bubble_id: a for a in assignments}
        for i, bid in enumerate(order):
            b = bubbles[bid]
            a = assign.get(bid)
            edge = (drpg.get_edge(a.speaker if a else None, a.addressee if a else None)
                    if decisions is None else None)
            pair = None
            if edge and (edge.self_pronoun or edge.target_pronoun):
                pair = " - ".join(t for t in (edge.self_pronoun,
                                              edge.target_pronoun) if t)
            decision = decisions.get(bid) if decisions is not None else None
            if decisions is not None:
                pair = decision.pair_text() if decision and decision.pair else None
            vi = (b.text_vi_gold or "").strip()
            target_items.append({
                "bubble_id": str(i + 1), "translation_vi": vi,  # the short id the prompt gives
                "chosen_pronouns": pair, "confidence_score": 1.0, "notes": ""})
            results.append(TranslationResult(
                bubble_id=bid, vi_c1=vi, vi_c0=vi, chosen_pronouns=pair,
                source="capture"))
        self.samples.append({
            "page_id": page.page_id,
            "messages": messages,
            "assistant": json.dumps(target_items, ensure_ascii=False),
        })
        return results


# ---------------------------------------------------------------------------
# Augment: nhét "tri thức ngôn ngữ" (bảng ánh xạ xưng hô trong đặc tả mục 4
# + JapaneseVietnameseLinguisticSpecifics) thành mẫu huấn luyện cô đọng.
# Mỗi mẫu là 1 dialogue có sẵn relation — model học KHÔNG dịch máy "tôi-bạn".
# ---------------------------------------------------------------------------
PRONOUN_TEMPLATES: list[dict] = [
    {"ja": "お前は誰だ？", "vi": "Mày là ai thế?", "pair": "mày - tao",
     "status": "kẻ lạ / đối đầu", "politeness": "thô tục"},
    {"ja": "俺は絶対に負けない！", "vi": "Tao tuyệt đối không thua đâu!",
     "pair": "mày - tao", "status": "bạn thân cùng tuổi (nam)", "politeness": "thô"},
    {"ja": "お前の分は俺が守る。", "vi": "Phần của cậu, tớ sẽ bảo vệ.",
     "pair": "cậu - tớ", "status": "đồng đội thân thiết", "politeness": "thân mật"},
    {"ja": "あんた、本気で言ってるの？", "vi": "Cậu nói thật đấy à?",
     "pair": "cậu - tớ", "status": "bạn bè (nữ)", "politeness": "suồng sã"},
    {"ja": "先生、お願いします！",
     "vi": "Thầy ơi, làm ơn thầy nhé!", "pair": "thầy - em",
     "status": "sư đồ / kính trọng", "politeness": "keigo"},
    {"ja": "ありがとう、先生。",
     "vi": "Em cảm ơn thầy.", "pair": "thầy - em",
     "status": "sư đồ / kính trọng", "politeness": "keigo"},
    {"ja": "貴様…よくもやったな。", "vi": "Ngươi… dám làm thế đấy hả.",
     "pair": "ngươi - ta", "status": "kẻ thù", "politeness": "khiêu khích"},
    {"ja": "手前の首をもらう！", "vi": "Đưa đầu mày đây!", "pair": "mày - tao",
     "status": "kẻ thù / chiến đấu", "politeness": "giận dữ"},
    {"ja": "兄貴、待ってくれ！", "vi": "Anh ơi, đợi em với!", "pair": "anh - em",
     "status": "anh em ruột", "politeness": "thân thiết"},
    {"ja": "お兄ちゃん、大好き！", "vi": "Em yêu anh nhất trên đời!",
     "pair": "anh - em", "status": "anh em (gần gũi)", "politeness": "đáng yêu"},
    {"ja": "部長、明日の会議は欠席いたします。",
     "vi": "Thưa trưởng phòng, ngày mai tôi sẽ vắng mặt ở cuộc họp ạ.",
     "pair": "trưởng phòng - tôi", "status": "cấp trên - cấp dưới",
     "politeness": "trang trọng"},
    {"ja": "お前と一緒にいて楽しいよ。", "vi": "Ở bên cậu, tớ thấy vui lắm.",
     "pair": "cậu - tớ", "status": "bạn thân", "politeness": "ấm áp"},
]


def _augment_samples(glossary: dict[str, str]) -> list[dict]:
    samples = []
    for i, t in enumerate(PRONOUN_TEMPLATES):
        payload = {
            "page_id": f"aug_pronoun_{i:02d}",
            "dialogues": [{
                "bubble_id": "b01", "text_ja": t["ja"], "speaker": "A",
                "listener": "B",
                "relation": {"pronoun_speaker": t["pair"].split(" - ")[0],
                             "pronoun_listener": t["pair"].split(" - ")[1],
                             "politeness": t["politeness"]},
            }],
            "context_pack_4_tier":
                f"[TIME] present\n\n[QUAN_HE_XUNG_HO]\nA -> B: {t['pair']} "
                f"({t['status']})",
        }
        samples.append({
            "page_id": payload["page_id"],
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",
                 "content": "Dịch các câu sau (JSON đầu vào):\n"
                            + json.dumps(payload, ensure_ascii=False)},
            ],
            "assistant": json.dumps([{
                "bubble_id": "b01", "translation_vi": t["vi"],
                "chosen_pronouns": t["pair"], "confidence_score": 1.0,
                "notes": ""}], ensure_ascii=False),
        })
    # Glossary: ép model dùng đúng thuật ngữ nhóm đã chốt.
    for i, (ja, vi) in enumerate(glossary.items()):
        payload = {
            "page_id": f"aug_gloss_{i:02d}",
            "dialogues": [{"bubble_id": "b01", "text_ja": ja,
                           "speaker": None, "listener": None, "relation": None}],
            "context_pack_4_tier": "[TIME] present",
        }
        samples.append({
            "page_id": payload["page_id"],
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",
                 "content": "Dịch các câu sau (JSON đầu vào):\n"
                            + json.dumps(payload, ensure_ascii=False)},
            ],
            "assistant": json.dumps([{
                "bubble_id": "b01", "translation_vi": vi,
                "chosen_pronouns": None, "confidence_score": 1.0,
                "notes": ""}], ensure_ascii=False),
        })
    return samples


def build(annotations: Path = DEFAULT_ANN, image_dir: Path = DEFAULT_IMG,
          out_dir: Path = DEFAULT_OUT, k: int = 12, valid_pages: int = 2,
          augment: bool = False) -> dict:
    cap = CaptureTranslator()
    runner = ChapterRunner(annotations, image_dir, k=k, translator=cap)
    for pid in runner.sequence:
        runner.process_page(pid)

    page_samples = cap.samples
    valid_ids = set(runner.sequence[-valid_pages:]) if valid_pages > 0 else set()
    train = [s for s in page_samples if s["page_id"] not in valid_ids]
    valid = [s for s in page_samples if s["page_id"] in valid_ids]
    if augment:
        train.extend(_augment_samples(runner.glossary))

    def to_jsonl(samples: list[dict]) -> list[dict]:
        return [{"messages": s["messages"]
                 + [{"role": "assistant", "content": s["assistant"]}]}
                for s in samples]

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "train.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in to_jsonl(train)) + "\n",
        encoding="utf-8")
    (out_dir / "valid.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in to_jsonl(valid)) + "\n",
        encoding="utf-8")
    meta = {
        "n_train": len(train), "n_valid": len(valid),
        "valid_pages": sorted(valid_ids),
        "augmented": augment,
        "system_prompt_chars": len(SYSTEM_PROMPT),
        "notes": "Prompt GIỐNG HỆT ApiTranslator (docs/context_translator_spec.md)",
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def main() -> None:
    ap = argparse.ArgumentParser(description="Sinh dữ liệu LoRA cho model cục bộ")
    ap.add_argument("--annotations", type=Path, default=DEFAULT_ANN)
    ap.add_argument("--image-dir", type=Path, default=DEFAULT_IMG)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--k", type=int, default=12)
    ap.add_argument("--valid-pages", type=int, default=2,
                    help="số trang cuối giữ lại làm tập valid")
    ap.add_argument("--augment", action="store_true",
                    help="thêm mẫu xưng hô + glossary từ đặc tả ngôn ngữ")
    args = ap.parse_args()
    meta = build(args.annotations, args.image_dir, args.out,
                 k=args.k, valid_pages=args.valid_pages, augment=args.augment)
    print(f"train={meta['n_train']}  valid={meta['n_valid']}  "
          f"(valid: {', '.join(meta['valid_pages']) or 'không'})  "
          f"augment={'bật' if meta['augmented'] else 'tắt'}")
    print(f"Đã ghi: {args.out}/train.jsonl, valid.jsonl, meta.json")


if __name__ == "__main__":
    main()
