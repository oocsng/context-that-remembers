"""Kịch bản đánh giá xưng hô và hồi tưởng trên hai bộ dữ liệu (demo và nyan).

Chạy ChapterRunner qua 3 cấu hình:
  1. c0_simulated: baseline giả lập không có ngữ cảnh (address_mode="none")
  2. single_ledger: sổ xưng hô đơn, không có cổng thời gian (timeline_gate=False)
  3. gated_ledger: sổ xưng hô đóng băng và cô lập qua cổng thời gian (mặc định)

Xuất bảng Markdown và lưu kết quả vào results/address_flashback_eval.json.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

# Đảm bảo import được module từ thư mục gốc của repository
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.chapter import ChapterRunner
from src.metrics import summarize_run

CHAPTERS = {
    "demo": REPO_ROOT / "dataset" / "demo_flashback" / "annotations.json",
    "nyan": REPO_ROOT / "dataset" / "Manga109" / "annotations_mvp.json",
}

SETTINGS = {
    "c0_simulated": {"timeline_gate": True, "address_mode": "none"},
    "single_ledger": {"timeline_gate": False, "address_mode": "ledger"},
    "gated_ledger": {"timeline_gate": True, "address_mode": "ledger"},
}


def fmt_pct(val: float | None) -> str:
    if val is None:
        return "N/A"
    return f"{val * 100:.2f}%"


def fmt_val(val: float | int | None) -> str:
    if val is None:
        return "N/A"
    if isinstance(val, float):
        return f"{val:.4f}"
    return str(val)


def main() -> None:
    results: dict[str, dict[str, dict]] = {}
    table_rows: list[list[str]] = []

    for ch_name, ann_path in CHAPTERS.items():
        results[ch_name] = {}
        for set_name, conf in SETTINGS.items():
            runner = ChapterRunner(
                annotations_path=ann_path,
                image_dir=REPO_ROOT / "dataset",
                **conf,
            )
            for pid in runner.sequence:
                runner.process_page(pid)

            summary = summarize_run(runner, {})
            addr = summary["address"]
            fb_f1 = summary["flashback_detection"]["f1"]

            entry = {
                "accuracy": addr["accuracy"],
                "accuracy_confident": addr["accuracy_confident"],
                "needs_review_rate": addr["needs_review_rate"],
                "consistency": addr["consistency"],
                "leakage": addr["leakage"],
                "names_kept": addr["names_kept"],
                "flashback_f1": fb_f1,
                "address": addr,
                "summary": summary,
            }
            results[ch_name][set_name] = entry

            table_rows.append([
                ch_name,
                set_name,
                fmt_pct(addr["accuracy"]),
                fmt_pct(addr["accuracy_confident"]),
                fmt_pct(addr["needs_review_rate"]),
                fmt_pct(addr["consistency"]),
                str(addr["leakage"]),
                fmt_pct(addr["names_kept"]),
                fmt_val(fb_f1),
            ])

    # In bảng Markdown
    headers = [
        "Chapter",
        "Setting",
        "Accuracy",
        "Acc (Confident)",
        "Needs Review",
        "Consistency",
        "Leakage",
        "Names Kept",
        "Flashback F1",
    ]
    header_line = "| " + " | ".join(headers) + " |"
    sep_line = "| " + " | ".join(["---"] * len(headers)) + " |"
    lines = [
        "\n### Kết quả đánh giá xưng hô & hồi tưởng (chương dựng tay — kiểm thử chức năng, không phải kết quả benchmark)",
        header_line,
        sep_line,
    ]
    for row in table_rows:
        lines.append("| " + " | ".join(row) + " |")

    lines.append("\n* Ghi chú: c0_simulated = mô phỏng baseline không ngữ cảnh (cặp trung tính cố định), không phải kết quả chạy MT thật.")

    table_md = "\n".join(lines)
    print(table_md)

    # Lưu kết quả JSON
    out_dir = REPO_ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "address_flashback_eval.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã lưu kết quả đánh giá vào: {out_json}")


if __name__ == "__main__":
    main()
