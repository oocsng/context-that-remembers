"""Score a system's Vietnamese output against dataset/openmantra/address_gold.json. No reference translation needed.

Input: a JSON file {bubble_id: vietnamese_line} with the system's output for OpenMantra boxes.
Metrics (over gold rows that have a speaker; human-verified only unless --include-drafts):
  address_accuracy  line contains one of the accepted address_terms (rows with a listener)
  address_in_line   the same, only on rows whose Japanese addresses the listener (a second-person word, a
                    vocative such as kinship or a title, or a name with さん/くん/...); the other rows often talk only about the speaker
                    ("my father..."), where a natural translation has no address term at all
  self_accuracy     line contains one of the accepted self_terms (rows that list any)
  consistency       share of speaker->listener pairs (2+ lines that use an accepted term) that always use the same address
                    word: a line that drops the pronoun says nothing, and "chị Lene" and "chị" are the same word
  names_kept        line keeps an accepted spelling of every name in the Japanese (dataset/openmantra/address_names.json);
                    a name inside a longer matched name (ツバメ in 桜野ツバメ) is not counted again;
                    when the name is the listener, an accepted address term counts too ("Mel" -> "em" is a right translation)
Each accuracy is also split by needs_context, the subset where the ledger is supposed to help.

Usage: python scripts/score_address.py output.json [--include-drafts] [--json report.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.tiers.address_cues import SUFFIXED_NAME, extract_cues  # noqa: E402

GOLD = ROOT / "dataset" / "openmantra" / "address_gold.json"
NAMES = ROOT / "dataset" / "openmantra" / "address_names.json"


def find_term(line: str, terms: list[str]) -> str | None:
    """First accepted term that appears as a whole word (longest first, so 'anh chủ tiệm' beats 'anh').
    "anh ấy" / "cô ấy" is a third person, not the term."""
    for t in sorted(terms, key=len, reverse=True):
        if re.search(rf"(?<!\w){re.escape(t)}(?!\w)(?! ấy(?!\w))", line, re.IGNORECASE):
            return t
    return None


def _rate(hits: list[bool]) -> dict:
    return {"n": len(hits), "accuracy": round(sum(hits) / len(hits), 4) if hits else None}


def score(output: dict[str, str], gold_pages: list[dict], names: dict, include_drafts: bool = False) -> dict:
    rows = [(p["book_title"], b) for p in gold_pages for b in p["bubbles"]
            if b["candidate"] and b["gold"]["speaker"] and b["bubble_id"] in output
            and (b["human_verified"] or (include_drafts and b.get("drafted_by")))]
    addr = {"all": [], "needs_context": [], "no_context": []}
    in_line = {"all": [], "needs_context": [], "no_context": []}
    selfh = {"all": [], "needs_context": [], "no_context": []}
    used = defaultdict(list)  # (series, speaker, listener) -> address term found per line
    for book, b in rows:
        g, line = b["gold"], output[b["bubble_id"]]
        part = "needs_context" if g["needs_context"] else "no_context"
        if g["listener"] and g["address_terms"]:
            term = find_term(line, g["address_terms"])
            cues = extract_cues(b["text_ja"] or "")
            for k in ("all", part):
                addr[k].append(term is not None)
                if cues.second_person or cues.vocatives or SUFFIXED_NAME.search(b["text_ja"] or ""):
                    in_line[k].append(term is not None)
            used[(book, g["speaker"], g["listener"])].append(term)
        if g["self_terms"]:
            hit = find_term(line, g["self_terms"]) is not None
            for k in ("all", part):
                selfh[k].append(hit)
    # the address word alone ("chị Lene" -> "chị"); lines without a term are not evidence either way
    pairs = [words for words in ([t.split()[0].lower() for t in terms if t] for terms in used.values()) if len(words) >= 2]
    consistent = [len(set(words)) == 1 for words in pairs]
    kept = []
    for book, b in rows:
        g, line = b["gold"], output[b["bubble_id"]]
        present = [ja for ja in names.get(book, {}) if ja in b["text_ja"]]
        for ja in present:
            vi = names[book][ja]
            if not any(ja != other and ja in other for other in present):
                hit = find_term(line, vi) is not None
                # Tên chính là người nghe: dịch đúng là gọi người đó bằng từ xưng hô ("Mel" -> "em"), không phải làm mất tên.
                if not hit and g["listener"] and g["listener"].lower() in {v.lower() for v in vi}:
                    hit = bool(g["address_terms"]) and find_term(line, g["address_terms"]) is not None
                kept.append(hit)
    return {
        "rows_scored": len(rows),
        "address_accuracy": {k: _rate(v) for k, v in addr.items()},
        "address_in_line": {k: _rate(v) for k, v in in_line.items()},
        "self_accuracy": {k: _rate(v) for k, v in selfh.items()},
        "consistency": {"pairs": len(pairs), **_rate(consistent)},
        "names_kept": _rate(kept),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("output", type=Path, help="JSON {bubble_id: vietnamese_line}")
    ap.add_argument("--include-drafts", action="store_true",
                    help="also score AI-drafted rows not yet verified (label the result as such)")
    ap.add_argument("--json", type=Path, help="also write the report here")
    args = ap.parse_args()
    names = {k: v for k, v in json.loads(NAMES.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    report = score(json.loads(args.output.read_text(encoding="utf-8")),
                   json.loads(GOLD.read_text(encoding="utf-8")), names, args.include_drafts)
    report["includes_unverified_drafts"] = args.include_drafts
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
