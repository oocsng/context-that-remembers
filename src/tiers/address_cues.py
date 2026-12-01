"""Trích xuất tín hiệu vai giao tiếp và đại từ xưng hô (Role-cue extractor).

Mô-đun độc lập trích xuất các từ xưng hô (tự xưng, gọi người nghe, hô ngữ),
kính ngữ, ngữ điệu thô/thân mật, giọng nhân vật và cấu trúc nhờ vả (benefactive)
từ lời thoại tiếng Nhật.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

DELIM = "、，。！!？?…・ 　「」『』"   # ranh giới từ cho hô ngữ
NAME_SUFFIXES = ("さん", "くん", "君", "ちゃん", "様", "さま", "先輩", "先生")
# Tên kèm hậu tố đứng cuối cụm ("レーネさん、"): hô ngữ gọi người nghe dù tên chưa có trong sổ nhân vật.
SUFFIXED_NAME = re.compile(r"\w+(?:" + "|".join(map(re.escape, NAME_SUFFIXES)) + r")(?=[、，。！!？?…\s]|$)")
TITLES = ("先生", "先輩", "部長", "社長", "課長", "校長")
KINSHIP = {  # hô ngữ thân tộc -> (tự xưng Vi, gọi người nghe Vi)
    "お姉ちゃん": ("em", "chị"), "お姉さん": ("em", "chị"), "姉ちゃん": ("em", "chị"), "姉さん": ("em", "chị"),
    "お兄ちゃん": ("em", "anh"), "お兄さん": ("em", "anh"), "兄ちゃん": ("em", "anh"), "兄さん": ("em", "anh"), "兄貴": ("em", "anh"),
    "お母さん": ("con", "mẹ"), "母さん": ("con", "mẹ"), "ママ": ("con", "mẹ"),
    "お父さん": ("con", "bố"), "父さん": ("con", "bố"), "父ちゃん": ("con", "bố"), "パパ": ("con", "bố"),
    "おばあちゃん": ("cháu", "bà"), "おじいちゃん": ("cháu", "ông"),
}
SELF_TERMS = ("俺", "オレ", "おれ", "僕", "ぼく", "私", "わたし", "あたし", "アタシ", "わし", "拙者")
SECOND_PERSON = ("お前", "おまえ", "あなた", "あんた", "君", "きみ", "貴様", "てめえ", "テメエ")
KEIGO_RE = r"(です|でした|でしょう|ます|ました|ません|ませ|ましょう|ございます|ください|下さい|いらっしゃ|おっしゃ|申し|存じ|いたし|致し)"
ROUGH_END_RE = r"(ぜ|ぞ)(?=[、。！!？?…]|$)"
CASUAL_END_RE = r"(よ|ね|な|だ|ぞ|ぜ)(?=[、。！!？?…]|$)"
FEMALE_RE = r"(かしら|わよ|わね|のよ|わ(?=[。！!♪]|$))"
ELDERLY_RE = r"(わし|じゃろ|わい|じゃ(?=[。！!？?]|$))"
BENEFACTIVE_RE = r"(てくれ|でくれ|てくださ|でくださ|てもら|でもら|ていただ|でいただ)"

_DELIM_RE = "[" + re.escape(DELIM) + "]"
_SUFFIXES_RE = "|".join(re.escape(s) for s in NAME_SUFFIXES)


@dataclass
class RoleCues:
    self_terms: list[str]
    second_person: list[str]
    vocatives: list[str]          # mọi hô ngữ gọi người nghe (kinship + titles + names), theo thứ tự xuất hiện, không trùng
    kinship: list[str]
    titles: list[str]
    names: list[str]              # hô ngữ tên kèm hậu tố nguyên văn, vd "涼さん", "健太くん", "健太", "佐藤先生"
    keigo: bool
    rough: bool
    casual: bool
    role_voice: list[str]         # tập con của ["rough-male", "female", "elderly"]
    benefactive: list[str]


def _overlaps(span: tuple[int, int], claimed: list[tuple[int, int]]) -> bool:
    """Kiểm tra một khoảng ký tự có bị chồng lấn với các khoảng đã nhận diện không."""
    s, e = span
    return any(max(s, cs) < min(e, ce) for cs, ce in claimed)


def _find_vocative_spans(text: str, term: str) -> list[tuple[int, int]]:
    """Tìm tất cả các vị trí hô ngữ thỏa mãn quy tắc ranh giới từ."""
    pattern = rf"(?:(?<=^)|(?<={_DELIM_RE})){re.escape(term)}(?={_DELIM_RE}|$)"
    return [m.span() for m in re.finditer(pattern, text)]


def extract_cues(text_ja: str, known_names: list[str] | None = None) -> RoleCues:
    """Trích xuất toàn bộ tín hiệu vai giao tiếp từ câu thoại tiếng Nhật."""
    claimed_spans: list[tuple[int, int]] = []
    kinship_items: list[tuple[int, str]] = []
    vocative_items: list[tuple[int, str]] = []
    name_items: list[tuple[int, str]] = []
    title_items: list[tuple[int, str]] = []

    # 1. Kinship: duyệt từ dài nhất trước với quy tắc ranh giới
    for k in sorted(KINSHIP.keys(), key=len, reverse=True):
        for start, end in _find_vocative_spans(text_ja, k):
            if not _overlaps((start, end), claimed_spans):
                claimed_spans.append((start, end))
                kinship_items.append((start, k))
                vocative_items.append((start, k))

    # 2. Names: duyệt từng tên đã biết dài nhất trước theo biểu thức chính quy
    for n in sorted(known_names or [], key=len, reverse=True):
        pattern = rf"(?:(?<=^)|(?<={_DELIM_RE}))({re.escape(n)}(?:{_SUFFIXES_RE})?)(?={_DELIM_RE}|$)"
        for m in re.finditer(pattern, text_ja):
            start, end = m.span(1)
            full_match = m.group(1)
            if not _overlaps((start, end), claimed_spans):
                claimed_spans.append((start, end))
                name_items.append((start, full_match))
                vocative_items.append((start, full_match))
                suffix = full_match[len(n):]
                if suffix in ("先生", "先輩"):
                    title_items.append((start + len(n), suffix))

    # 3. Titles (bare): danh xưng độc lập kèm quy tắc ranh giới
    for t in sorted(TITLES, key=len, reverse=True):
        for start, end in _find_vocative_spans(text_ja, t):
            if not _overlaps((start, end), claimed_spans):
                claimed_spans.append((start, end))
                title_items.append((start, t))
                vocative_items.append((start, t))

    # Sắp xếp theo thứ tự xuất hiện và loại bỏ trùng lặp giữ thứ tự
    def _dedup_by_pos(items: list[tuple[int, str]]) -> list[str]:
        items.sort(key=lambda x: x[0])
        seen: set[str] = set()
        res: list[str] = []
        for _, val in items:
            if val not in seen:
                seen.add(val)
                res.append(val)
        return res

    kinship = _dedup_by_pos(kinship_items)
    names = _dedup_by_pos(name_items)
    titles = _dedup_by_pos(title_items)
    vocatives = _dedup_by_pos(vocative_items)

    # 4. second_person: xuất hiện bất kỳ (substring), ngoại trừ "君" đứng ngay sau một tên đã biết
    names_set = set(known_names or [])
    second_person_items: list[tuple[int, str]] = []
    for sp_term in SECOND_PERSON:
        start_pos = 0
        while True:
            idx = text_ja.find(sp_term, start_pos)
            if idx == -1:
                break
            if sp_term == "君":
                is_after_name = any(
                    idx >= len(kn) and text_ja[idx - len(kn):idx] == kn
                    for kn in names_set
                )
                if not is_after_name:
                    second_person_items.append((idx, sp_term))
            else:
                second_person_items.append((idx, sp_term))
            start_pos = idx + 1
    second_person = _dedup_by_pos(second_person_items)

    # 5. self_terms: xuất hiện bất kỳ (substring), khử trùng lặp theo thứ tự xuất hiện đầu tiên
    self_items: list[tuple[int, str]] = []
    for st_term in SELF_TERMS:
        start_pos = 0
        while True:
            idx = text_ja.find(st_term, start_pos)
            if idx == -1:
                break
            self_items.append((idx, st_term))
            start_pos = idx + 1
    self_terms = _dedup_by_pos(self_items)

    # 6. Tín hiệu ngữ khí và phong cách thoại
    keigo = bool(re.search(KEIGO_RE, text_ja))

    rough_self = {"俺", "オレ", "おれ"}
    rough_second = {"お前", "おまえ", "てめえ", "テメエ", "貴様"}
    rough = (
        any(t in rough_self for t in self_terms)
        or any(t in rough_second for t in second_person)
        or bool(re.search(ROUGH_END_RE, text_ja))
    )

    casual = bool(re.search(CASUAL_END_RE, text_ja))

    role_voice: list[str] = []
    if rough:
        role_voice.append("rough-male")
    if bool(re.search(FEMALE_RE, text_ja)):
        role_voice.append("female")
    if bool(re.search(ELDERLY_RE, text_ja)):
        role_voice.append("elderly")

    benefactive = [m.group(0) for m in re.finditer(BENEFACTIVE_RE, text_ja)]

    return RoleCues(
        self_terms=self_terms,
        second_person=second_person,
        vocatives=vocatives,
        kinship=kinship,
        titles=titles,
        names=names,
        keigo=keigo,
        rough=rough,
        casual=casual,
        role_voice=role_voice,
        benefactive=benefactive,
    )


def address_terms(cues: RoleCues) -> list[str]:
    """Trả về vocatives + second_person, không trùng, giữ thứ tự."""
    res: list[str] = []
    seen: set[str] = set()
    for term in cues.vocatives + cues.second_person:
        if term not in seen:
            seen.add(term)
            res.append(term)
    return res
