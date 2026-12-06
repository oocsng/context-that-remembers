"""Count the "did this relationship change?" questions the app would ask, on the labelled OpenMantra series.

No model call: the stub translator runs the pipeline (speakers from the labels, the ledger, the cue rules).
A question is supported when the labelled terms of that pair, from its first page on, match the suggested pair
more often than the ledger's pair. OpenMantra's 5 series have no relationship that changes on purpose, so every
question here is a false alarm unless the labels say otherwise.

  python -m scripts.probe_relationship_proposals
"""
from __future__ import annotations

import json
from pathlib import Path

from src.chapter import ChapterRunner
from src.openmantra import ROOT

CHAPTERS = ROOT / "results" / "web_chapters" / "openmantra"


GOLD = {b["bubble_id"]: b["gold"] for p in json.loads((ROOT / "dataset/openmantra/address_gold.json")
                                                      .read_text(encoding="utf-8"))
        for b in p["bubbles"] if b.get("human_verified")}


def _gold_lines(runner, spk, adr, from_page):
    """The checked labels of this pair's lines from the question's first page on: (self terms, address terms)."""
    seq = runner.sequence
    out = []
    for pid in seq[seq.index(from_page):]:
        for b in runner.page_by_id[pid].bubbles:
            g = GOLD.get(b.bubble_id)
            if g and (g["speaker"], g["listener"]) == (spk, adr) and (g["self_terms"] or g["address_terms"]):
                out.append((g["self_terms"], g["address_terms"]))
    return out


def _matches(pair, gold):
    """The pair's listener term is one the labels accept (or, with no address term, its self term)."""
    self_terms, address_terms = gold
    return pair[1] in address_terms if address_terms else pair[0] in self_terms


def main() -> None:
    total_q = supported = lines_seen = 0
    for path in sorted(CHAPTERS.glob("*/annotations.json")) or sorted(CHAPTERS.glob("*.json")):
        runner = ChapterRunner(path, ROOT / "dataset")
        for pid in runner.sequence:
            runner.process_page(pid)
        lines_seen += sum(len(r.decisions) for r in runner.results.values())
        ledger = runner.drpg.present_ledger()
        qs = runner.proposals()
        print(f"{path.parent.name if path.name == 'annotations.json' else path.stem}: "
              f"{len(runner.sequence)} pages, {len(qs)} question(s)")
        for q in qs:
            edge = ledger.get((q["speaker"], q["addressee"]))
            current = (edge.self_pronoun, edge.target_pronoun) if edge else None
            gold = _gold_lines(runner, q["speaker"], q["addressee"], q["from_page"])
            for_new = sum(_matches(q["pair"], g) for g in gold)
            for_old = sum(_matches(current, g) for g in gold) if current else 0
            ok = for_new > for_old
            supported += ok
            total_q += 1
            print(f"  {q['speaker']} -> {q['addressee']} [{q['scope']}]: ledger {current} -> asks {tuple(q['pair'])}"
                  f" from {q['from_page']} ({len(q['evidence'])} pages); labels after: new {for_new}, "
                  f"ledger {for_old} of {len(gold)} -> {'supported' if ok else 'false alarm'}")
    print(json.dumps({"questions": total_q, "supported_by_labels": supported, "lines": lines_seen}))


if __name__ == "__main__":
    main()
