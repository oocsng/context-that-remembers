"""Measure what translating a series costs: model requests, tokens and dollars, per purpose.

Runs the same two versions the reader runs (with the ledger; and without it, unless --ledger-only), page by
page, with no answer cache, through the model in .env. Spends real money: a 15-page series costs a few cents.

  .venv\\Scripts\\python.exe -m scripts.cost_probe --series up-991a90aa
  .venv\\Scripts\\python.exe -m scripts.cost_probe --series tojime_no_siora --pages 10 --ledger-only
"""
from __future__ import annotations

import argparse
import json
import time

from src.chapter import ChapterRunner
from src.cli import build_translator
from src.localai.config import load_dotenv
from src.mt import usage
from src.mt.cache import run_together
from src.openmantra import ROOT
from src.web import uploads
from src.web.series import IMG_DIR, build_registry


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", required=True)
    ap.add_argument("--pages", type=int, default=0, help="first N pages only (0 = all)")
    ap.add_argument("--ledger-only", action="store_true", help="skip the run without the ledger")
    ap.add_argument("--out", default="", help="write the tally as JSON here")
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    series = build_registry(ROOT / "results/web_chapters", uploads.UPLOAD_DIR)[args.series]
    translator = build_translator("live")
    modes = ("ledger",) if args.ledger_only else ("ledger", "none")
    runners = [ChapterRunner(series.path, IMG_DIR, translator=translator, address_mode=m) for m in modes]
    pages = runners[0].sequence[: args.pages or None]
    usage.reset()
    t0 = time.monotonic()
    for pid in pages:
        if len(runners) == 1:
            runners[0].process_page(pid)
        else:
            run_together(*(lambda r=r, pid=pid: r.process_page(pid) for r in runners))
    tally = usage.snapshot()
    tally.update(series=args.series, pages=len(pages), modes=list(modes), model=translator.model,
                 seconds=round(time.monotonic() - t0, 1))
    print(json.dumps(tally, indent=1))
    if args.out:
        (ROOT / args.out).write_text(json.dumps(tally, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
