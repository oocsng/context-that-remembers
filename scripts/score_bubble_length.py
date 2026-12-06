"""Score saved Vietnamese translations with the MVP's bubble-length guardrail."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.data_model import Bubble, TranslationResult  # noqa: E402
from src.guardrails import check_bubble  # noqa: E402
from src.metrics import score_bubble_lengths  # noqa: E402

DEFAULT_ANNOTATIONS = ROOT / "dataset" / "openmantra" / "address_gold.json"


def load_bubbles(path: Path) -> dict[tuple[str, str], Bubble]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    pages = data if isinstance(data, list) else data["pages"]
    return {
        (page["page_id"], row["bubble_id"]): Bubble(
            bubble_id=row["bubble_id"],
            **{key: row["bbox"][key] for key in ("x", "y", "w", "h")},
            text_ja=row.get("text_ja", row.get("ja", "")),
        )
        for page in pages
        for row in page["bubbles"]
    }


def load_translations(path: Path) -> dict[tuple[str | None, str], str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data.get("pages"), dict):
        lines = {
            (page_id, row["bubble_id"]): row["vi_c1"]
            for page_id, page in data["pages"].items()
            for row in page["translations"]
        }
    else:
        outputs = data.get("outputs", data)
        lines = {(None, bubble_id): text for bubble_id, text in outputs.items()}
    if not all(isinstance(line, str) for line in lines.values()):
        raise ValueError(f"{path}: expected a mapping from bubble IDs to Vietnamese text")
    return lines


def score(translations: dict[tuple[str | None, str], str],
          bubbles: dict[tuple[str, str], Bubble]) -> dict:
    pages_by_bubble: dict[str, list[str]] = {}
    for page_id, bubble_id in bubbles:
        pages_by_bubble.setdefault(bubble_id, []).append(page_id)

    checks = []
    overflow = []
    for (page_id, bubble_id), text in translations.items():
        if page_id is None:
            pages = pages_by_bubble.get(bubble_id, [])
            if not pages:
                raise ValueError(f"Bubble ID missing from annotations: {bubble_id}")
            if len(pages) > 1:
                raise ValueError(f"Bubble ID {bubble_id} is used on multiple pages. Use results with page IDs.")
            page_id = pages[0]
        bubble = bubbles.get((page_id, bubble_id))
        if bubble is None:
            raise ValueError(f"Bubble ID missing from annotations: {page_id}/{bubble_id}")
        result = TranslationResult(bubble_id, text, "", None, "saved-output")
        report = check_bubble(bubble, result, edge=None, glossary={})
        checks.append((text, report.length_ok))
        if text.strip() and not report.length_ok:
            overflow.append({"page_id": page_id, "bubble_id": bubble_id,
                             "chars": len(text), "warning": report.warnings[0]})

    counts = score_bubble_lengths(checks)
    return {
        **asdict(counts),
        "fit_rate_all_provided": counts.fit / counts.provided if counts.provided else None,
        "overflow_details": overflow,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="+", type=Path, help="Saved translation JSON files")
    parser.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS)
    parser.add_argument("--out", type=Path, help="Also save JSON with per-file totals and overflow IDs")
    args = parser.parse_args()

    try:
        bubbles = load_bubbles(args.annotations)
        summaries = [
            {"file": str(path), **score(load_translations(path), bubbles)}
            for path in args.results
        ]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))

    for item in summaries:
        rate = item["fit_rate"]
        percent = f"{rate:.2%}" if rate is not None else "N/A"
        print(
            f'{item["file"]}: {item["fit"]}/{item["checked"]} fit ({percent}); '
            f'{item["overflow"]} overflow; {item["blank"]} blank of {item["provided"]} supplied'
        )
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(summaries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
