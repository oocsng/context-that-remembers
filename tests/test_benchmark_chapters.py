"""Mỗi bộ truyện trong flashback_gold.json phải thành một chương chạy hết được."""
import json
from pathlib import Path

from src.benchmark_chapters import export_series
from src.chapter import ChapterRunner

ROOT = Path(__file__).resolve().parent.parent
GT = ROOT / "dataset" / "Manga109" / "flashback_gold.json"


def test_every_series_loads_and_runs_all_pages(tmp_path):
    gt = json.loads(GT.read_text(encoding="utf-8"))
    paths = export_series(GT, tmp_path)
    assert set(paths) == {p["book_title"] for p in gt}
    total = 0
    for path in paths.values():
        runner = ChapterRunner(path, ROOT / "dataset")
        for pid in runner.sequence:
            runner.process_page(pid)
        total += len(runner.results)
        assert all((ROOT / "dataset" / p.image_file).exists() for p in runner.pages)
    assert total == len(gt)


def test_narration_labels_reach_tier3_so_flashbacks_are_detected(tmp_path):
    from src.metrics import flashback_prf
    from src.mt.translate_mock import MockTranslator

    path = export_series(GT, tmp_path)["UchiNoNyan'sDiary"]
    runner = ChapterRunner(annotations_path=path, image_dir=ROOT / "dataset", translator=MockTranslator())
    for pid in runner.sequence:
        runner.process_page(pid)
    assert any(b.bubble_type == "narration" for p in runner.pages for b in p.bubbles)
    assert flashback_prf(runner, runner.results)["tp"] > 0  # was 0 while is_narration was dropped
