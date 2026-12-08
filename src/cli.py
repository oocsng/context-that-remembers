"""CLI chạy MVP offline toàn chapter và xuất báo cáo JSON.

Cách dùng (từ gốc repo):
  python3 -m src.cli                 # chạy mặc định k=12
  python3 -m src.cli --k 8           # quét tham số FIFO
  python3 -m src.cli --mode live     # cần .env có MVP_API_BASE/KEY/MODEL
  python3 -m src.cli --mode local    # qua Local AI Gateway (python3 -m src.localai)
"""
from __future__ import annotations

from dataclasses import asdict

import argparse
import json
import os
from pathlib import Path

from .chapter import ChapterRunner
from .metrics import summarize_run
from .tiers.address_mapper import THETA_DEFAULT

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ANN = ROOT / "dataset" / "Manga109" / "annotations_mvp.json"
if not DEFAULT_ANN.exists():  # local only: Manga109 forbids redistribution
    DEFAULT_ANN = ROOT / "dataset" / "demo_flashback" / "annotations.json"
DEFAULT_IMG = ROOT / "dataset"
DEFAULT_OUT = ROOT / "results"


def build_translator(mode: str):
    if mode == "live":
        from .mt.translate_api import ApiTranslator
        return ApiTranslator()
    if mode == "local":
        # Đi qua Local AI Gateway (python3 -m src.localai): local-first,
        # tự fallback API ngoài khi model cục bộ rớt cổng chất lượng.
        from .localai.config import LocalAIConfig, load_dotenv
        from .mt.translate_api import ApiTranslator
        load_dotenv(ROOT / ".env")
        cfg = LocalAIConfig.from_env()
        base = os.environ.get("LOCALAI_GATEWAY_URL",
                              f"http://{cfg.gateway_host}:{cfg.gateway_port}/v1")
        return ApiTranslator(base=base, key="local", model=cfg.local_model,
                             source="local", timeout_s=600.0)
    from .mt.translate_mock import MockTranslator
    return MockTranslator()


def run(mode: str = "offline", k: int = 12, exit_grace: int = 2,
        annotations: Path = DEFAULT_ANN, image_dir: Path = DEFAULT_IMG,
        out_path: Path | None = None, verbose: bool = True,
        timeline_gate: bool = True, address_mode: str = "ledger", theta: float = THETA_DEFAULT) -> dict:
    runner = ChapterRunner(annotations, image_dir, k=k, exit_grace=exit_grace,
                           translator=build_translator(mode), timeline_gate=timeline_gate,
                           address_mode=address_mode, theta=theta)
    for pid in runner.sequence:
        result = runner.process_page(pid)
        if verbose:
            gr = sum(r.ok for r in result.guardrails)
            fb = "FB" if result.flashback_active else "  "
            print(f"[{result.page_id:9s}] {fb} {result.scene_label} τ={result.tau:+.3f} "
                  f"guardrail {gr}/{len(result.guardrails)} "
                  f"{result.timings_ms['total_ms']:.1f}ms")
            for ev in result.events:
                print(f"    · {ev}")

    summary = summarize_run(runner, {})
    report = {
        "mode": mode,
        "k": k,
        "exit_grace": exit_grace,
        "timeline_gate": timeline_gate, "address_mode": address_mode, "theta": theta,
        "address_mode_note": ("C0 giả lập không ngữ cảnh, không phải kết quả MT thật"
                              if address_mode == "none" else "ledger"),
        "summary": summary,
        "drpg_edges_final": runner.drpg.snapshot_edges_view(),
        "tier4_summary_file": runner.tier4.summary,
        "pages": {
            r.page_id: {
                "order": r.order,
                "tau": r.tau,
                "flashback_active": r.flashback_active,
                "scene_label": r.scene_label,
                "flashback_score": asdict(r.flashback_score) if r.flashback_score else None,
                "decisions": [asdict(d) for d in r.decisions],
                "gutter": {
                    "ring_dark_ratio": r.gutter.ring_dark_ratio,
                    "gutter_dark_ratio": r.gutter.gutter_dark_ratio,
                    "black_gutter_flag": r.gutter.black_gutter_flag,
                    "time_cues": r.gutter.time_cues,
                } if r.gutter else None,
                "translations": [
                    {"bubble_id": t.bubble_id, "vi_c1": t.vi_c1, "vi_c0": t.vi_c0,
                     "pronouns": t.chosen_pronouns, "notes": t.notes,
                     "display_line": t.display_line, "needs_review": t.needs_review,
                     "address_pair": t.address_pair, "scene_label": t.scene_label,
                     "speaker": t.speaker, "addressee": t.addressee,
                     "address_source": t.address_source}
                    for t in r.translations],
                "guardrails": [
                    {"bubble_id": g.bubble_id, "ok": g.ok, "warnings": g.warnings}
                    for g in r.guardrails],
                "timings_ms": r.timings_ms,
            } for r in runner.results.values()
        },
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        if verbose:
            print(f"\nĐã ghi báo cáo: {out_path}")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="MVP pipeline 4 tầng — chạy offline")
    ap.add_argument("--mode", choices=["offline", "live", "local"], default="offline")
    ap.add_argument("--k", type=int, default=12, help="kích thước FIFO (đơn vị nội dung)")
    ap.add_argument("--exit-grace", type=int, default=2,
                    help="số trang làm mượt trước khi thoát flashback")
    ap.add_argument("--annotations", type=Path, default=DEFAULT_ANN)
    ap.add_argument("--no-timeline-gate", action="store_true")
    ap.add_argument("--address-mode", choices=["ledger", "none"], default="ledger")
    ap.add_argument("--theta", type=float, default=THETA_DEFAULT)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    out_path = args.out or DEFAULT_OUT / f"mvp_{args.mode}_run.json"
    report = run(mode=args.mode, k=args.k, exit_grace=args.exit_grace,
                 out_path=out_path, annotations=args.annotations,
                 timeline_gate=not args.no_timeline_gate,
                 address_mode=args.address_mode, theta=args.theta)
    s = report["summary"]
    print("\n===== TỔNG HỢP =====")
    print(f"Kendall τ (ours) {s['kendall_tau']['mean_ours']} | "
          f"baseline naive {s['kendall_tau']['mean_naive_baseline']}")
    print(f"Pronoun C1 {s['pronoun']['c1_with_context']} "
          f"(trên {s['pronoun']['bubbles_with_drpg_edge']} bóng có cạnh DRPG)")
    print(f"Guardrail pass {s['guardrails']['pass_all']} | "
          f"flashback F1 {s['flashback_detection']['f1']}")
    length = s["bubble_length"]
    fit_rate = length["fit_rate"]
    fit_pct = f"{fit_rate:.2%}" if fit_rate is not None else "chưa có dữ liệu"
    print(f"Vừa bóng: {length['fit']}/{length['checked']} ({fit_pct}) | "
          f"tràn {length['overflow']} | trống {length['blank']}")
    print(f"Xưng hô: {s['address']}")
    if args.address_mode == "none":
        print(report["address_mode_note"])
    lat = s["latency_ms"]["total_ms"]
    print(f"Latency/trang p50 {lat['p50']}ms | p95 {lat['p95']}ms")


if __name__ == "__main__":
    main()
