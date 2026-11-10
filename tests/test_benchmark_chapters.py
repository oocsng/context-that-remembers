"""Mỗi bộ truyện trong ground_truth_benchmark.json phải thành một chương chạy hết được."""
import json
from pathlib import Path

from src.benchmark_chapters import export_series
from src.chapter import ChapterRunner

ROOT = Path(__file__).resolve().parent.parent
GT = ROOT / "dataset" / "ground_truth_benchmark.json"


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
