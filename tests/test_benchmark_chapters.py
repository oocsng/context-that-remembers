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


def test_manga109_dialog_speakers_reach_the_chapter(tmp_path):
    gt = json.loads(GT.read_text(encoding="utf-8"))
    want = {b["bubble_id"]: b["pronoun_ground_truth"]["speaker"] for p in gt for b in p["bubbles"]
            if (b.get("pronoun_ground_truth") or {}).get("speaker")}
    got, n = {}, 0
    for path in export_series(GT, tmp_path).values():
        for p in json.loads(path.read_text(encoding="utf-8"))["pages"]:
            for b in p["bubbles"]:
                if b["speaker"]:
                    got[b["bubble_id"]] = b["speaker"]
                    n += 1
                    assert b["speaker_confidence"] == 0.9
    assert got == want and n == 3049  # 3049 bubbles, 2980 unique ids (69 ids repeat in the gold)


def test_speakers_do_not_change_flashback_detection(tmp_path):
    from src.metrics import flashback_prf
    from src.mt.translate_mock import MockTranslator
    for book, path in export_series(GT, tmp_path).items():
        data = json.loads(path.read_text(encoding="utf-8"))
        for p in data["pages"]:
            for b in p["bubbles"]:
                b["speaker"], b["addressee"], b["speaker_confidence"] = None, None, 0.0
        bare = tmp_path / f"{book}_bare.json"
        bare.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        scores = []
        for ann in (path, bare):
            r = ChapterRunner(ann, ROOT / "dataset", translator=MockTranslator())
            for pid in r.sequence:
                r.process_page(pid)
            scores.append({k: flashback_prf(r, r.results)[k] for k in ("tp", "fp", "fn")})
        assert scores[0] == scores[1], book
