"""Where a pause goes in a Vietnamese line.

A Japanese line that opens on a pause (・・・いいわ！) reads in Vietnamese with the pause after its first
phrase (Được thôi...!), not before it (...Được thôi!). The model keeps the source's order, so the line is
fixed after it comes back, cached or not: the dots stay, only their place changes.
"""
from __future__ import annotations

import re

_LEAD = re.compile(r"[ \t]*(\.{2,}|…+|‥+|・{2,})[ \t]*")
_DOTS = ".…‥・"
_STOPS = "!?！？;:"
_COMMAS = ",、"
_LONG = "—–ー~〜"  # a drawn-out sound: the pause cannot go after it


def pause_after_phrase(vi: str) -> str:
    """"...Được thôi!" -> "Được thôi...!". Left as it is: dots alone, dots before "!?", dots on their own
    line, a lowercase word (the sentence goes on from the balloon before), and a first phrase that already
    ends in dots or a drawn-out sound."""
    lead = _LEAD.match(vi)
    if not lead:
        return vi
    rest = vi[lead.end():]
    if not rest or not rest[0].isupper():
        return vi
    dots = lead.group(1)
    if dots[0] == "・":  # Japanese middle dots copied into the line
        dots = "." * len(dots)
    for i, ch in enumerate(rest):
        nxt = rest[i + 1] if i + 1 < len(rest) else ""
        if ch in _LONG:
            return vi
        if ch in _DOTS:
            if ch == "." and i and rest[i - 1].isdigit() and nxt.isdigit():
                continue  # 1.5
            if ch == "." and (not nxt or nxt not in _DOTS):  # "" is in every string
                return rest[:i].rstrip() + dots + rest[i + 1:]  # "Rõ." -> "Rõ..."
            return vi  # the phrase already ends on a pause: two pauses must not merge into one
        if ch in _COMMAS:
            return rest[:i].rstrip() + dots + rest[i + 1:]  # "Ừ thì, chắc là" -> "Ừ thì... chắc là"
        if ch in _STOPS or (ch == "\n" and nxt.isupper()):  # a capital on the next line starts a new sentence
            return rest[:i].rstrip() + dots + rest[i:]  # "Được thôi!" -> "Được thôi...!"
    body = rest.rstrip()
    return body + dots + rest[len(body):]
