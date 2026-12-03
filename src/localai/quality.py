"""Bộ cổng chất lượng (quality gate) cho đầu ra của model cục bộ.

Chạy TRƯỚC khi trả kết quả về MVP: nếu bản dịch local vi phạm một trong các
kiểm tra cứng thì router sẽ đẩy yêu cầu lên API ngoài (đúng tinh thần Bước 7
— Verification Guardrails — của docs/pipeline_architecture.md).

Các kiểm tra:
  1. json_ok      : content chứa JSON danh sách [{bubble_id, translation_vi, ...}]
  2. coverage     : đủ mọi bubble_id đã yêu cầu trong payload đầu vào
  3. vi_script    : bản dịch phải là tiếng Việt — không sót chữ Nhật
  4. len_ratio    : độ dài hợp lý so với câu gốc (tràn bong bóng / cụt câu)
  5. repetition   : không lặp từ vô hạn (chữ lỗi của model nhỏ)
  6. names        : tên JA trong câu gốc phải xuất hiện (ít nhất một từ của tên Việt) ở bản dịch
  7. confidence   : điểm tự chấm của model phải >= ngưỡng
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from ..mt.translate_api import _extract_json
from .config import LocalAIConfig

# Kana (hiragana + katakana + nửa rộng) và Kanji (CJK Unified).
_JA_RE = re.compile(r"[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f\u4e00-\u9fff]")
# Chữ cái tiếng Việt có dấu (Latin Extended Additional).
_VI_RE = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯà-ỹÀ-Ỹ]")


@dataclass
class GateVerdict:
    ok: bool
    reasons: list[str] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)   # JSON đã parse từ model


def ja_char_count(text: str) -> int:
    return len(_JA_RE.findall(text))


def _repeat_fail(text: str, max_repeat: int) -> bool:
    """Một từ lặp >= max_repeat lần LIÊN TIẾP (dấu hiệu vòng lặp sinh chữ)."""
    words = re.findall(r"\S+", text.lower())
    run = 1
    for prev, cur in zip(words, words[1:]):
        run = run + 1 if cur == prev else 1
        if run >= max_repeat:
            return True
    return False


def check_content(content: str, cfg: LocalAIConfig,
                  expected: list[dict] | None = None,
                  glossary: dict[str, str] | None = None) -> GateVerdict:
    """Kiểm tra chuỗi `content` mà model cục bộ trả về.

    `expected`: danh sách dialogues {bubble_id, text_ja} bóc từ payload đầu vào
    (nếu bóc được) — để kiểm tra coverage và tỷ lệ độ dài theo từng câu.
    """
    reasons: list[str] = []

    try:
        parsed = json.loads(_extract_json(content), strict=False)  # chấp nhận xuống dòng thật trong chuỗi
    except (ValueError, SyntaxError):
        return GateVerdict(False, ["JSON: model trả về không phải JSON hợp lệ"])
    if not isinstance(parsed, list) or not parsed:
        return GateVerdict(False, ["JSON: đầu ra rỗng hoặc không phải danh sách"])
    for item in parsed:
        if not isinstance(item, dict) or "bubble_id" not in item:
            return GateVerdict(False, ["JSON: thiếu trường bubble_id"])

    # Coverage — đủ bong bóng như yêu cầu.
    src_by_id = {d["bubble_id"]: d.get("text_ja", "") for d in (expected or [])}
    got_ids = [it["bubble_id"] for it in parsed]
    missing = [bid for bid in src_by_id if bid not in got_ids]
    if missing:
        reasons.append(f"THIẾU BONG BÓNG: {', '.join(missing)}")

    confs: list[float] = []
    for it in parsed:
        bid = it.get("bubble_id", "?")
        vi = (it.get("translation_vi") or "").strip()
        if not vi:
            reasons.append(f"{bid}: bản dịch rỗng")
            continue
        if ja_char_count(vi) > 0:
            reasons.append(f"{bid}: còn sót chữ Nhật trong bản dịch")
        # "..." or "?!" answering a line with no Japanese letters is right, not a failure
        if not (_VI_RE.search(vi) or re.search(r"[a-zA-Z]", vi)) and ja_char_count(src_by_id.get(bid, "x")):
            reasons.append(f"{bid}: không phải văn bản tiếng Việt")
        ratio = len(vi) / max(3, len(src_by_id.get(bid, "")))  # a 1-2 character line ("何") needs more than 6x its length
        if src_by_id.get(bid) and not (cfg.min_len_ratio <= ratio <= cfg.max_len_ratio):
            reasons.append(
                f"{bid}: tỷ lệ độ dài {ratio:.1f} ngoài [{cfg.min_len_ratio}, "
                f"{cfg.max_len_ratio}] (tràn bong bóng hoặc cụt câu)")
        if _repeat_fail(vi, cfg.max_repeat_count):
            reasons.append(f"{bid}: lặp từ bất thường (nghi sinh chữ lỗi)")
        if isinstance(it.get("confidence_score"), (int, float)):
            confs.append(float(it["confidence_score"]))
        # Tên: có trong câu gốc JA thì một từ của tên Việt phải có ở bản dịch ("Arifuji" đủ cho "Hiroya Arifuji":
        # câu chỉ nhắc họ hoặc tên riêng được gửi kèm tên đầy đủ).
        for ja_term, vi_term in (glossary or {}).items():
            words = [w for w in vi_term.lower().split() if len(w) > 2] or [vi_term.lower()]
            if ja_term in src_by_id.get(bid, "") and not any(w in vi.lower() for w in words):
                reasons.append(f"{bid}: GLOSSARY thiếu '{vi_term}'")  # names are the glossary the translator sends

    if confs and sum(confs) / len(confs) < cfg.min_confidence:
        reasons.append(f"TỰ CHẤM: confidence trung bình {sum(confs)/len(confs):.2f} "
                       f"< {cfg.min_confidence}")

    return GateVerdict(not reasons, reasons, parsed)


def parse_user_payload(messages: list[dict]) -> tuple[list[dict], dict[str, str]]:
    """Bóc dialogues + glossary từ messages đầu vào (best-effort).

    ApiTranslator gửi user content dạng 'Dịch các câu sau (JSON đầu vào):\\n{...}'.
    Gateway không biết schema của mọi client nên bóc hỏng thì trả về rỗng —
    khi đó các kiểm tra phụ thuộc payload (coverage/len_ratio) tự động bỏ qua.
    """
    for msg in messages:
        if msg.get("role") != "user":
            continue
        text = msg.get("content", "")
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            continue
        try:
            payload = json.loads(text[start:end + 1])
        except ValueError:
            continue
        dialogues = payload.get("dialogues")
        if isinstance(dialogues, list):
            glossary = payload.get("names") or payload.get("glossary")  # "names": what ApiTranslator sends
            return (dialogues, glossary if isinstance(glossary, dict) else {})
    return [], {}
