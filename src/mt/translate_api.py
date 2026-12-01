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
from ..tiers.t3_drpg import DRPG

SYSTEM_PROMPT = """Bạn là chuyên gia biên dịch manga Nhật sang tiếng Việt (Manga Localization Specialist).
Nhiệm vụ: dịch các câu thoại tiếng Nhật sang tiếng Việt tự nhiên, giữ cảm xúc và nhịp tranh,
đặc biệt CHUẨN XÁC đại từ xưng hô tiếng Việt.

QUY TẮC BẮT BUỘC:
1. KHÔNG dịch máy móc "Tôi - Bạn" nếu không phải người lạ xã giao. Dùng cặp xưng hô
   cho trong khối [QUAN_HE_XUNG_HO] (ví dụ cậu-tớ, anh-em, mày-tao, ta-loài người).
2. Tiếng Nhật thường ẩn chủ ngữ: dựa vào người nói / người nghe / ngữ cảnh cảnh
   trong khối ngữ cảnh để khôi phục chủ ngữ tiếng Việt mượt mà.
3. TUÂN THỦ 100% bảng thuật ngữ (tên nhân vật, chiêu thức, địa danh) nếu được cung cấp.
4. Giữ câu NGẮN để không tràn bong bóng thoại (tiếng Việt thường dài hơn Nhật 20-30%).
5. Nếu khối [TIME] là "flashback": dùng thì quá khứ / giọng kể chuyện hồi tưởng,
   KHÔNG đổi cách xưng hô hiện tại của nhân vật.
6. Nếu quan hệ chưa chốt (chưa đủ bằng chứng): KHÔNG tự bịa cặp xưng hô thân mật,
   dùng cách gọi trung tính và ghi chú ở "notes".

7. Dùng CHÍNH XÁC cặp xưng hô trong "address" của từng bóng, ưu tiên hơn "relation".
   Nếu "needs_review" là true, dùng "tôi - bạn" và ghi rõ cần review trong "notes".
8. KHÔNG giữ hậu tố gọi tên tiếng Nhật (-san, -kun, -chan, -sama, -senpai, -sensei, 〜屋さん):
   đổi thành từ gọi người nghe trong cặp "address" của bóng, kèm tên nếu có
   (相川さん, cặp "em - anh" -> "anh Aikawa"; 葬儀屋さん, cặp "tôi - anh" -> "anh").

ĐẦU RA BẮT BUỘC: JSON hợp lệ, dạng danh sách:
[
  {"bubble_id": "...", "translation_vi": "...", "chosen_pronouns": "...",
   "confidence_score": 0.0, "notes": "..."}
]
"notes" là chuỗi rỗng "" trừ trường hợp ở quy tắc 6 và 7: viết thêm chữ làm câu trả lời chậm hơn."""

# Ép model cục bộ trả đúng mảng mà SYSTEM_PROMPT yêu cầu (chosen_pronouns có thể null).
_ITEM_FIELDS = {
    "bubble_id": {"type": "string"},
    "translation_vi": {"type": "string"},
    "chosen_pronouns": {"type": ["string", "null"]},
    "confidence_score": {"type": "number"},
    "notes": {"type": "string"},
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
    for bid in order:
        b = bubbles[bid]
        a = assign.get(bid)
        decision = decisions.get(bid) if decisions is not None else None
        edge = (None if decision and decision.source == "c0" else
                drpg.get_edge(a.speaker if a else None, a.addressee if a else None))
        dialogues.append({
            "bubble_id": bid,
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
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",
         "content": "Dịch các câu sau (JSON đầu vào):\n"
                    + json.dumps(user_payload, ensure_ascii=False)},
    ]


JSON_RETRIES = 2  # số lần hỏi lại khi câu trả lời không phải JSON hợp lệ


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
        body = {
            "model": self.model,
            "temperature": temperature,
            "messages": build_request_messages(
                page, order, assignments, drpg, pack, decisions=decisions),
        }
        # OpenRouter-only field (other endpoints may reject it); reasoning on is about 3x slower per page
        if "openrouter.ai" in self.base and os.environ.get("MVP_API_REASONING", "off") != "on":
            body["reasoning"] = {"enabled": False}
        for attempt in range(1 + JSON_RETRIES):
            resp = _post(f"{self.base}/chat/completions",
                         headers={"Authorization": f"Bearer {self.key}"},
                         json=body, timeout=self.timeout_s)
            content = resp.json()["choices"][0]["message"]["content"]
            try:
                parsed = json.loads(_extract_json(content), strict=False)  # chấp nhận xuống dòng thật trong chuỗi
                break
            except ValueError:  # model viết JSON hỏng (thiếu dấu, quote chưa escape...): hỏi lại
                if attempt == JSON_RETRIES:
                    raise

        results = []
        for item in parsed:
            bid = item["bubble_id"]
            results.append(TranslationResult(
                bubble_id=bid,
                vi_c1=item.get("translation_vi", "").strip(),
                vi_c0="",  # C0 thật là lần chạy riêng với address_mode="none", không lấy từ gold
                chosen_pronouns=item.get("chosen_pronouns"),
                source=self.source, notes=item.get("notes", "")))
        # Bong bóng nào model bỏ sót thì đánh dấu lỗi.
        missing = [bid for bid in order if bid not in {r.bubble_id for r in results}]
        for bid in missing:
            results.append(TranslationResult(
                bubble_id=bid, vi_c1="", vi_c0="",
                chosen_pronouns=None, source=self.source,
                notes="THIẾU: model không trả về"))
        return results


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
