"""Bước dịch — chế độ live qua API tương thích OpenAI (DeepSeek/Qwen/Gemini proxy...).

Key đọc từ biến môi trường (.env), KHÔNG nhúng trong code:
  MVP_API_BASE  (vd: https://api.deepseek.com/v1)
  MVP_API_KEY
  MVP_API_MODEL (vd: deepseek-chat)

System prompt kế thừa đặc tả docs/context_translator_spec.md (mục 3), bổ sung
khối ngữ cảnh 4 tầng: mốc thời gian, tóm tắt, hồ sơ nhân vật, quan hệ xưng hô
(DRPG), thoại gần đây (FIFO) — đây là phần "tinh chỉnh prompt" được ghi trong
official docs/mvp_finetune_log.md.
"""
from __future__ import annotations

import json
import random
import re
import os
import time

import requests

from ..data_model import ContextPack, PageInput, SpeakerAssignment, TranslationResult
from ..tiers.address_cues import SUFFIXED_NAME, extract_cues
from ..tiers.t3_drpg import DRPG
from . import usage

SYSTEM_PROMPT = """Bạn là chuyên gia biên dịch manga Nhật sang tiếng Việt (Manga Localization Specialist).
Nhiệm vụ: dịch các câu thoại tiếng Nhật sang tiếng Việt tự nhiên, giữ cảm xúc và nhịp tranh,
đặc biệt CHUẨN XÁC đại từ xưng hô tiếng Việt.

QUY TẮC BẮT BUỘC:
1. KHÔNG dịch máy móc "Tôi - Bạn" nếu không phải người lạ xã giao. Dùng cặp xưng hô
   cho trong khối [QUAN_HE_XUNG_HO] (ví dụ cậu-tớ, anh-em, mày-tao, ta-loài người).
2. Tiếng Nhật thường ẩn chủ ngữ: dựa vào người nói / người nghe / ngữ cảnh cảnh
   trong khối ngữ cảnh để khôi phục chủ ngữ tiếng Việt mượt mà.
3. TUÂN THỦ 100% bảng thuật ngữ (tên nhân vật, chiêu thức, địa danh) nếu được cung cấp
   (trường "names": tên tiếng Nhật -> cách viết tiếng Việt; dùng đúng cách viết đó).
4. Giữ câu NGẮN để không tràn bong bóng thoại (tiếng Việt thường dài hơn Nhật 20-30%).
5. Nếu khối [TIME] là "flashback": dùng thì quá khứ / giọng kể chuyện hồi tưởng,
   KHÔNG đổi cách xưng hô hiện tại của nhân vật.
6. Nếu quan hệ chưa chốt (chưa đủ bằng chứng): KHÔNG tự bịa cặp xưng hô thân mật,
   dùng cách gọi trung tính và ghi chú ở "notes".

7. Dùng CHÍNH XÁC cặp xưng hô trong "address" của từng bóng, ưu tiên hơn "relation".
   Câu Nhật có 私/俺/僕 thì câu dịch phải có từ tự xưng của cặp; có お前/あなた/君 thì phải có từ gọi người nghe.
   Nếu "needs_review" là true, dùng "tôi - bạn" và ghi rõ cần review trong "notes".
8. KHÔNG giữ hậu tố gọi tên tiếng Nhật (-san, -kun, -chan, -sama, -senpai, -sensei, 〜屋さん):
   đổi thành từ gọi người nghe trong cặp "address" của bóng, kèm tên nếu có
   (相川さん, cặp "em - anh" -> "anh Aikawa"; 葬儀屋さん, cặp "tôi - anh" -> "anh").
9. Nếu câu thoại cho thấy quan hệ giữa người nói và người nghe VỪA ĐỔI (tỏ tình / thành người yêu, làm lành,
   phản bội, kết hôn, từ bạn thành thù...): điền "relation_change" = {"relation": quan hệ mới, "self": từ người nói
   sẽ tự xưng, "target": từ người nói sẽ gọi người nghe} theo quan hệ MỚI (vd người yêu: anh - em hoặc em - anh;
   thành thù: tao - mày), KHÁC cặp "address" hiện tại, "listener": null}. Câu này vẫn dịch bằng cặp "address" đã cho.
   Nếu "listener" của bóng là null: ghi vào "listener" tên người nghe, viết đúng như một "speaker" khác trong trang
   hoặc trong ngữ cảnh; không đoán được thì null.
   Nếu cặp hợp với quan hệ mới vẫn là cặp hiện tại, hoặc không đổi gì: "relation_change" là null.

ĐẦU RA BẮT BUỘC: JSON hợp lệ, dạng danh sách, viết trên MỘT dòng, không thụt lề:
[{"bubble_id": "...", "translation_vi": "...", "chosen_pronouns": "...", "confidence_score": 0.0, "notes": "...", "relation_change": null}]
"notes" là chuỗi rỗng "" trừ trường hợp ở quy tắc 6 và 7: viết thêm chữ làm câu trả lời chậm hơn."""

# Ép model cục bộ trả đúng mảng mà SYSTEM_PROMPT yêu cầu (chosen_pronouns có thể null).
_ITEM_FIELDS = {
    "bubble_id": {"type": "string"},
    "translation_vi": {"type": "string"},
    "chosen_pronouns": {"type": ["string", "null"]},
    "confidence_score": {"type": "number"},
    "notes": {"type": "string"},
    "relation_change": {  # rule 9
        "type": ["object", "null"],
        "properties": {"relation": {"type": "string"}, "self": {"type": "string"}, "target": {"type": "string"},
                       "listener": {"type": ["string", "null"]}},
        "required": ["relation", "self", "target", "listener"], "additionalProperties": False},
}
RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {"name": "translations", "strict": True, "schema": {
        "type": "array",
        "items": {"type": "object", "properties": _ITEM_FIELDS,
                  "required": list(_ITEM_FIELDS), "additionalProperties": False},
    }},
}


def build_dialogues(page: PageInput, order: list[str],
                    assignments: list[SpeakerAssignment],
                    drpg: DRPG, decisions=None) -> list[dict]:
    """Dựng danh sách dialogues (phần lõi của payload JSON gửi LLM)."""
    bubbles = {b.bubble_id: b for b in page.bubbles}
    assign = {a.bubble_id: a for a in assignments}
    dialogues = []
    for i, bid in enumerate(order):  # ids "1", "2"...: the model copies each id back, a long one costs tokens
        b = bubbles[bid]
        a = assign.get(bid)
        decision = decisions.get(bid) if decisions is not None else None
        edge = (None if decision and decision.source == "c0" else
                drpg.get_edge(a.speaker if a else None, a.addressee if a else None))
        dialogues.append({
            "bubble_id": str(i + 1),
            "text_ja": b.text_ja,
            "speaker": a.speaker if a else None,
            "listener": a.addressee if a else None,
            "relation": ({
                "pronoun_speaker": edge.self_pronoun,
                "pronoun_listener": edge.target_pronoun,
                "politeness": edge.politeness,
            } if edge else None),
        })
        if decision is not None:
            dialogues[-1]["address"] = {
                "self": decision.pair[0] if decision.pair else None,
                "target": decision.pair[1] if decision.pair else None,
                "source": decision.source, "needs_review": decision.needs_review,
            }
    return dialogues


def build_request_messages(page: PageInput, order: list[str],
                           assignments: list[SpeakerAssignment],
                           drpg: DRPG, pack: ContextPack, decisions=None) -> list[dict]:
    """Chuỗi messages (system + user) chuẩn của Bước 6 — dùng chung cho
    ApiTranslator, Local AI Gateway và bộ sinh dữ liệu fine-tune (phải GIỐNG
    HỆT nhau thì tri thức fine-tune mới chuyển vào được pipeline thật)."""
    user_payload = {
        "page_id": page.page_id,
        "dialogues": build_dialogues(page, order, assignments, drpg, decisions=decisions),
        "context_pack_4_tier": pack.render_prompt_block(),
    }
    text = "".join(b.text_ja for b in page.bubbles)
    names = {n.name_ja: n.name_vi for n in drpg.nodes.values() if n.name_ja and n.name_ja in text}
    # 在藤 or 宏也 alone for 在藤宏也: a family or given name is the front or back of the full one;
    # a part two people share (桜野 for both sisters) says nothing and is left out
    parts: dict[str, set[str]] = {}
    for n in drpg.nodes.values():
        full = n.name_ja or ""
        for i in range(2, len(full) - 1):
            for part in (full[:i], full[-i:]):
                parts.setdefault(part, set()).add(n.name_vi)
    found = [p for p, vi in parts.items() if len(vi) == 1 and p in text and not any(p in full for full in names)]
    names |= {p: next(iter(parts[p])) for p in found if not any(p != q and p in q for q in found)}  # longest only
    if names:  # rule 3: a small model otherwise leaves a rare kanji name half untranslated (華鏡丸 -> "Hoa Kính丸")
        user_payload["names"] = names
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",
         "content": "Dịch các câu sau (JSON đầu vào):\n"
                    + json.dumps(user_payload, ensure_ascii=False)},
    ]


JSON_RETRIES = 2  # số lần hỏi lại khi câu trả lời không phải JSON hợp lệ
REPAIR_TEMPERATURES = (0.3, 0.6)  # one repair ask per entry, for the lines still broken


def parse_relation_change(value) -> dict | None:
    """Rule 9's answer: {relation, self, target} with both terms filled, else None (a model may write anything)."""
    if not isinstance(value, dict):
        return None
    pair = [str(value.get(k) or "").strip() for k in ("self", "target")]
    if not all(pair):
        return None
    listener = str(value.get("listener") or "").strip() or None  # rule 9: who is addressed, when the labels say nobody
    return {"relation": str(value.get("relation") or "").strip(), "self": pair[0], "target": pair[1], "listener": listener}


def normalize_api_base(url: str) -> str:
    """Strip trailing slash or endpoint suffix so /chat/completions appends cleanly."""
    base = url.strip().rstrip("/")
    for suffix in ("/chat/completions", "/responses"):
        if base.endswith(suffix):
            return base[: -len(suffix)]
    return base


class ApiTranslator:
    name = "api-live"

    def __init__(self, timeout_s: float = 60.0, base: str | None = None,
                 key: str | None = None, model: str | None = None,
                 source: str = "api") -> None:
        self.base = normalize_api_base(base if base is not None
                                       else os.environ.get("MVP_API_BASE", ""))
        self.key = key if key is not None else os.environ.get("MVP_API_KEY", "")
        self.model = (model if model is not None
                      else os.environ.get("MVP_API_MODEL", "deepseek-chat"))
        self.timeout_s = timeout_s
        self.source = source
        self.refresh: set[str] = set()  # page ids being translated again
        if not (self.base and self.key):
            raise RuntimeError(
                "Chưa cấu hình MVP_API_BASE / MVP_API_KEY trong .env — "
                "điền các biến đó theo .env.example, hoặc chọn \"Local model\" ở thanh bên")

    def translate_page(self, page: PageInput, order: list[str],
                       assignments: list[SpeakerAssignment],
                       drpg: DRPG, pack: ContextPack, decisions=None) -> list[TranslationResult]:
        if not order:  # trang không có thoại: không gọi mô hình
            return []
        # Cùng prompt + cùng temperature thì mô hình (hoặc proxy cache) trả lại y hệt: trang dịch lại phải đổi tham số.
        temperature = round(random.uniform(0.5, 0.9), 2) if self.refresh and page.page_id in self.refresh else 0.3
        messages = build_request_messages(page, order, assignments, drpg, pack, decisions=decisions)
        parsed = self._ask(messages, temperature, page_id=getattr(page, "page_id", None))
        ids = {str(i + 1): bid for i, bid in enumerate(order)}
        parsed = self._repair(parsed, ids, messages, page, decisions)

        results = []
        for item in parsed:
            bid = ids.get(str(item["bubble_id"]), item["bubble_id"])
            results.append(TranslationResult(
                bubble_id=bid,
                vi_c1=drop_stray_kana(str(item.get("translation_vi") or "").strip()),
                vi_c0="",  # C0 thật là lần chạy riêng với address_mode="none", không lấy từ gold
                chosen_pronouns=item.get("chosen_pronouns"),
                source=self.source, notes=item.get("notes") or "",
                relation_change=parse_relation_change(item.get("relation_change"))))
        # Bong bóng nào model bỏ sót thì đánh dấu lỗi.
        missing = [bid for bid in order if bid not in {r.bubble_id for r in results}]
        for bid in missing:
            results.append(TranslationResult(
                bubble_id=bid, vi_c1="", vi_c0="",
                chosen_pronouns=None, source=self.source,
                notes="THIẾU: model không trả về"))
        return results


    def _ask(self, messages: list[dict], temperature: float, purpose: str = "page", page_id: str | None = None) -> list:
        body = {"model": self.model, "temperature": temperature, "messages": messages,
                **usage.openrouter_extras(self.base)}
        # OpenRouter-only field (other endpoints may reject it); reasoning on is about 3x slower per page
        if "openrouter.ai" in self.base and os.environ.get("MVP_API_REASONING", "off") != "on":
            body["reasoning"] = {"enabled": False}
        if not ("openrouter.ai" in self.base and "reasoning" not in body):  # reasoning tokens would count too
            n = sum(m["content"].count('"bubble_id"') for m in messages if m["role"] == "user")
            # a small model can loop inside one JSON string for minutes; a page needs about 65 tokens a bubble
            body["max_tokens"] = 300 + 200 * n
        for attempt in range(1 + JSON_RETRIES):
            # the same prompt at the same temperature loops the same way again: shake it on a retry
            body["temperature"] = temperature if attempt == 0 else min(1.0, temperature + 0.3 * attempt)
            resp = _post(f"{self.base}/chat/completions",
                         headers={"Authorization": f"Bearer {self.key}"},
                         json=body, timeout=self.timeout_s)
            data = resp.json()
            usage.record(purpose if attempt == 0 else f"{purpose}-retry", self.model, data, page_id)
            content = data["choices"][0]["message"]["content"]
            try:
                if not isinstance(content, str):  # null content (a refusal, a tool call): ask again like any broken answer
                    raise ValueError(f"API trả về content không phải chuỗi: {content!r}"[:200])
                parsed = json.loads(_extract_json(content), strict=False)  # chấp nhận xuống dòng thật trong chuỗi
                if not (isinstance(parsed, list) and all(isinstance(it, dict) and "bubble_id" in it for it in parsed)):
                    raise ValueError("API trả về JSON không phải danh sách bong bóng")
                return parsed
            except ValueError:  # model viết JSON hỏng (thiếu dấu, quote chưa escape...): hỏi lại
                if attempt == JSON_RETRIES:
                    raise
        raise AssertionError("unreachable")

    def _repair(self, parsed: list, ids: dict[str, str], messages: list[dict], page: PageInput, decisions) -> list:
        """Ask again for the lines that break the page's own rules (a term outside the bubble's address pair,
        Japanese or Chinese left in, a line left out); a new line replaces the old one only if it passes."""
        if not decisions:  # only ChapterRunner pages carry the rules to check against
            return parsed
        got = {}
        for it in parsed:  # a model that echoes the original id still answers the short id's line, not a second one
            if isinstance(it, dict):
                key = str(it.get("bubble_id"))
                got[key if key in ids else {bid: sid for sid, bid in ids.items()}.get(key, key)] = it
        text_ja = {b.bubble_id: b.text_ja for b in page.bubbles}
        payload = json.loads(messages[1]["content"].split("\n", 1)[1])
        for temperature in REPAIR_TEMPERATURES:  # a small model often gets it on the second try
            problems = {sid: line_problem((got.get(sid) or {}).get("translation_vi") or "",
                                          text_ja.get(bid, ""), _pair(decisions, bid))
                        for sid, bid in ids.items()}
            problems = {sid: p for sid, p in problems.items() if p}
            if not problems:
                break
            ask_payload = dict(payload, dialogues=[
                dict(d, previous_translation=(got.get(d["bubble_id"]) or {}).get("translation_vi", ""),
                     problem=problems[d["bubble_id"]])
                for d in payload["dialogues"] if d["bubble_id"] in problems])
            ask = [messages[0], {"role": "user", "content": "Dịch lại các câu sau, sửa đúng lỗi ghi ở \"problem\" "
                                 "(JSON đầu vào):\n" + json.dumps(ask_payload, ensure_ascii=False)}]
            try:
                fixed = self._ask(ask, temperature, purpose="repair", page_id=getattr(page, "page_id", None))
            except (ValueError, requests.RequestException):
                break  # the answer so far stands: a failed repair must not fail the page
            for it in fixed if isinstance(fixed, list) else []:
                sid = str(it.get("bubble_id")) if isinstance(it, dict) else ""
                if sid not in problems:
                    continue
                vi = (it.get("translation_vi") or "").strip()
                pair = _pair(decisions, ids[sid])
                had, has = (_terms(x, pair) for x in ((got.get(sid) or {}).get("translation_vi") or "", vi))
                # a wrong term must give way to a term of the pair (dropping the pronoun loses who is spoken to),
                # and no fix may lose a term of the pair the old line already had
                if not problems[sid].startswith(("dùng", "giữ hậu tố")) or has:
                    if vi and had <= has and not line_problem(vi, text_ja.get(ids[sid], ""), pair):
                        got[sid] = dict(got.get(sid) or {}, **it)
        return list(got.values())


# kana and kanji (also Chinese the model slips into); not ー or ・, which Vietnamese lines keep for a drawn-out "Hiroyaーー"
JA_CHARS = re.compile("[ぁ-ゖァ-ヺ㐀-鿿]")
_KANA_RUN = re.compile("[ぁ-ゖァ-ヺ][ぁ-ゖァ-ヺーｰ─]*")  # a sound word such as ヴ──ン left in its own script


def drop_stray_kana(vi: str) -> str:
    """Kana that two repair asks could not get out of a line. Kanji cannot be cut without breaking the sentence:
    a line with kanji stays as it is and the guardrail flags it."""
    if re.search("[㐀-鿿]", vi):
        return vi
    cleaned = re.sub(r" {2,}", " ", _KANA_RUN.sub("", vi)).strip()
    return cleaned if re.search(f"[{_LETTER}]", cleaned) else vi
# Words that address someone; "anh ấy", "cô ta" talk about a third person and do not count.
ADDRESS_WORDS = ("tôi", "bạn", "tớ", "cậu", "mày", "tao", "ta", "mình", "ông", "bà", "anh", "chị", "em", "cô",
                 "chú", "bác", "ngài", "cháu", "ngươi", "thầy", "các người", "chúng tôi", "chúng em")
_LETTER = "a-zA-Zà-ỹÀ-Ỹ"
_VI_MARK = re.compile("[ăâđêôơưĂÂĐÊÔƠƯà-ỹÀ-Ỹ]")  # a letter with a Vietnamese mark (no IGNORECASE: "s" folds to "ſ")
_HONORIFIC = re.compile(r"[A-Za-z]+-(?:san|kun|chan|sama|senpai|sensei|dono)\b", re.IGNORECASE)  # rule 8


def _terms(vi: str, pair: tuple[str, ...]) -> set[str]:
    return {t for t in pair if re.search(rf"(?<![{_LETTER}]){re.escape(t.lower())}(?![{_LETTER}])", vi.lower())}


def _pair(decisions, bid: str) -> tuple[str, ...]:
    d = decisions.get(bid) if decisions else None
    if d is None or d.needs_review or not d.pair or d.source == "c0":  # c0: the run without the ledger
        return ()
    return tuple(t for t in d.pair if t)


def line_problem(vi: str, ja: str, pair: tuple[str, ...]) -> str:
    """What a translated line gets wrong by the page's own rules, in Vietnamese for the model, or ""."""
    if not vi.strip():
        return "câu bị bỏ sót, phải dịch" if JA_CHARS.search(ja or "") else ""
    if JA_CHARS.search(vi):
        return "còn sót chữ Nhật/Trung, phải dịch hết sang tiếng Việt"
    if JA_CHARS.search(ja or "") and not _VI_MARK.search(vi) and len(re.findall(r"[a-zA-Z]+", vi)) >= 3 \
            and not re.search(r"\b(?:em|anh|tao|toi)\b", vi.lower()):  # "Em tin anh!" without marks is Vietnamese
        return "câu bị dịch sang tiếng Anh, phải dịch sang tiếng Việt"
    if not pair:  # without a pair (the run without the ledger, a narrator) there is no term to ask for
        return ""
    kept = _HONORIFIC.search(vi)
    if kept:
        return f'giữ hậu tố tiếng Nhật "{kept[0]}": gọi người nghe là "{pair[-1]}" kèm tên'
    allowed = {w for t in pair for w in [t.lower(), *t.lower().split()]}
    wrong = [w for w in ADDRESS_WORDS if w not in allowed and re.search(
        rf"(?<!một )(?<!tự )(?<!chúng )(?<![{_LETTER}]){re.escape(w)}(?![{_LETTER}])"
        rf"(?! (?:ấy|ta|kia|gái|trai|họ|ruột|sĩ|giáo|đơn|bé|cụ|chủ)(?![{_LETTER}]))", vi.lower())]
    if wrong:
        return (f'dùng "{", ".join(wrong)}" sai cặp xưng hô: thay bằng "{pair[0]}" khi người nói tự xưng'
                + (f', "{pair[1]}" khi gọi người nghe' if len(pair) > 1 else "") + ", đừng bỏ đại từ")
    outside = re.sub(r"「[^」]*」|『[^』]*』", "", ja or "")
    # 「私の誕生日…」って: a quoted "I" is someone else's; a line that is all quote is the speaker's own
    cues = extract_cues(outside if outside.strip(" .…!?！？っ") else ja or "")
    if len(pair) > 1 and cues.second_person and not _terms(vi, pair[-1:]):  # the Japanese says "you": so must the line
        return f'bỏ mất người nghe: "{cues.second_person[0]}" phải dịch là "{pair[-1]}"'
    call = re.sub(r"[\s.…・、。!！?？ー〜~「」]+", "", ja or "")
    if len(pair) > 1 and call and SUFFIXED_NAME.fullmatch(call) and not _terms(vi, pair[-1:]):  # 相川さん alone: a call
        return f'bỏ mất người nghe: "{call}" là tiếng gọi người nghe, phải có "{pair[-1]}" kèm tên'
    me = [t for t in cues.self_terms if t != "わし" or not re.search("[ぁ-ゖ一-鿿]わし", ja)]  # 惑わし is not "I"
    if me and not _terms(vi, pair[:1]):  # the Japanese says "I": so must the line
        return f'bỏ mất người nói: "{me[0]}" phải dịch là "{pair[0]}"'
    return ""


def _post(url: str, tries: int = 3, **kwargs) -> requests.Response:
    """POST, asking again after a dropped connection, a timeout, 429 or 5xx; other errors raise at once."""
    for attempt in range(tries):
        try:
            resp = requests.post(url, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            if (code != 429 and code < 500) or attempt == tries - 1:
                raise
        except (requests.ConnectionError, requests.Timeout):
            if attempt == tries - 1:
                raise
        time.sleep(2 * (attempt + 1))
    raise AssertionError("unreachable")


def _extract_json(text: str) -> str:
    """Bóc danh sách bong bóng trong câu trả lời: chịu ```json ... ``` và chữ thừa như "[]" hay "[ghi chú]" trước đó."""
    dec = json.JSONDecoder(strict=False)
    for m in re.finditer(r"\[", text):
        try:
            val, end = dec.raw_decode(text, m.start())
        except ValueError:
            continue
        if isinstance(val, list) and val and all(isinstance(v, dict) and "bubble_id" in v for v in val):
            return text[m.start():end]
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError(f"API trả về không chứa JSON: {text[:200]}")
    return text[start:end + 1]
