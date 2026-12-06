"""Số liệu đánh giá MVP: Kendall τ, pronoun accuracy C0/C1, guardrail,
phát hiện flashback (P/R/F1), thỏa thuận speaker, độ trễ p50/p95."""
from __future__ import annotations

import statistics
from collections.abc import Iterable
from dataclasses import asdict, dataclass

from .data_model import PageResult, TranslationResult
from .guardrails import contains_token, uses_any_pronoun
from .tiers import t1_layout


def pronoun_accuracy(translations: list[TranslationResult],
                     pronoun_tokens: dict[str, list[str]]) -> tuple[float, int]:
    """Tỉ lệ dùng ĐÚNG cặp xưng hô chốt từ DRPG.

    Mẫu số: bóng thoại có cạnh DRPG (có token xưng hô) VÀ bản dịch có dùng
    đại từ ngôi 1/2 — câu tỉnh lược chủ ngữ hợp lệ không bị phạt.
    Chỉ đo bản dịch có ngữ cảnh (vi_c1). Baseline không ngữ cảnh là một lần chạy riêng
    (address_mode="none"), được chấm bằng scripts/score_address.py.
    """
    hit, total = 0, 0
    for t in translations:
        tokens = pronoun_tokens.get(t.bubble_id) or []
        if not tokens:
            continue
        text = t.vi_c1
        if any(contains_token(text, tok) for tok in tokens):
            hit += 1
            total += 1
        elif uses_any_pronoun(text):
            total += 1  # có dùng đại từ mà lệch cặp chốt -> tính sai
    return (hit / total if total else 0.0), total


def guardrail_rates(reports) -> dict[str, float]:
    n = len(reports)
    if n == 0:
        return {"pass_all": 0.0, "length": 0.0, "glossary": 0.0, "pronoun": 0.0}
    return {
        "pass_all": sum(r.ok for r in reports) / n,
        "length": sum(r.length_ok for r in reports) / n,
        "glossary": sum(r.glossary_ok for r in reports) / n,
        "pronoun": sum(r.pronoun_ok for r in reports) / n,
    }


@dataclass(frozen=True)
class BubbleLengthScore:
    provided: int
    checked: int
    fit: int
    overflow: int
    blank: int
    fit_rate: float | None


def score_bubble_lengths(lines: Iterable[tuple[str, bool]]) -> BubbleLengthScore:
    """Tính tỷ lệ vừa bóng trên các câu có bản dịch, gộp theo từng bóng."""
    fit = overflow = blank = 0
    for text, length_ok in lines:
        if not text.strip():
            blank += 1
        elif length_ok:
            fit += 1
        else:
            overflow += 1
    checked = fit + overflow
    return BubbleLengthScore(
        provided=checked + blank, checked=checked, fit=fit, overflow=overflow,
        blank=blank, fit_rate=fit / checked if checked else None,
    )


def _page_lengths(page: PageResult) -> Iterable[tuple[str, bool]]:
    texts = {t.bubble_id: t.vi_c1 for t in page.translations}
    for report in page.guardrails:
        yield texts[report.bubble_id], report.length_ok


def bubble_length_metrics(pages: Iterable[PageResult]) -> BubbleLengthScore:
    """Dùng lại kết quả kiểm độ dài đã tính ở bước guardrails."""
    return score_bubble_lengths(line for page in pages for line in _page_lengths(page))


def flashback_prf(runner, runner_results: dict[str, PageResult]) -> dict[str, float]:
    tp = fp = fn = 0
    for r in runner_results.values():
        truth = runner.page_by_id[r.page_id].is_flashback_truth
        if truth is None:  # page not labelled yet
            continue
        pred = r.flashback_active
        if truth and pred:
            tp += 1
        elif (not truth) and pred:
            fp += 1
        elif truth and (not pred):
            fn += 1
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, int(p * len(s)))
    return s[idx]


def summarize_run(runner, pages_truth: dict[str, str]) -> dict:
    """Tổng hợp toàn bộ kết quả sau khi chạy hết chapter."""
    results = runner.results
    taus = [r.tau for r in results.values()]
    naive_taus = []
    for pid, r in results.items():
        page = runner.page_by_id[pid]
        truth = [b.bubble_id for b in sorted(page.bubbles,
                                             key=lambda b: b.reading_order_truth or 0)]
        naive = t1_layout.naive_order(page.bubbles)
        naive_taus.append(t1_layout.kendall_tau(truth, naive))

    pron_c1_hits, pron_total = 0, 0
    gr_all, length_all, gloss_all, pron_all = [], [], [], []
    timings: dict[str, list[float]] = {}
    for pid, r in results.items():
        c1, n1 = pronoun_accuracy(r.translations, r.pronoun_tokens)
        pron_c1_hits += c1 * n1
        pron_total += n1
        rates = guardrail_rates(r.guardrails)
        gr_all.append(rates["pass_all"]); length_all.append(rates["length"])
        gloss_all.append(rates["glossary"]); pron_all.append(rates["pronoun"])
        for k, v in r.timings_ms.items():
            timings.setdefault(k, []).append(v)

    total_units = runner._unit_counter
    return {
        "pages": len(results),
        "address": address_metrics(runner),
        "scene_labels": {pid: r.scene_label for pid, r in results.items()},
        "kendall_tau": {
            "mean_ours": round(statistics.mean(taus), 4) if taus else None,
            "per_page": {r.page_id: r.tau for r in results.values()},
            "mean_naive_baseline": round(statistics.mean(naive_taus), 4) if naive_taus else None,
        },
        "pronoun": {
            "c1_with_context": round(pron_c1_hits / pron_total, 4) if pron_total else None,
            "bubbles_with_drpg_edge": pron_total,
        },
        "guardrails": {
            "pass_all": round(statistics.mean(gr_all), 4) if gr_all else None,
            "length": round(statistics.mean(length_all), 4) if length_all else None,
            "glossary": round(statistics.mean(gloss_all), 4) if gloss_all else None,
            "pronoun": round(statistics.mean(pron_all), 4) if pron_all else None,
        },
        "bubble_length": asdict(bubble_length_metrics(results.values())),
        "flashback_detection": flashback_prf(runner, results),
        "yakuwarigo_hint_coverage": round(
            statistics.mean([
                sum(1 for a in r.speakers if a.yakuwarigo_hints) / len(r.speakers)
                for r in results.values() if r.speakers
            ]) if any(r.speakers for r in results.values()) else 0.0, 4),
        "content_units_total": total_units,
        "fifo_k": runner.k,
        "summary_file_chars": len(runner.tier4.summary),
        "latency_ms": {
            k: {"p50": round(percentile(v, 0.5), 2), "p95": round(percentile(v, 0.95), 2)}
            for k, v in timings.items()
        },
    }


def address_metrics(runner) -> dict:
    """Đánh giá quyết định xưng hô, không dùng câu gold để suy luận."""
    gold_count = correct = review_count = leakage = names_total = names_hit = 0
    groups = {}
    earlier_flashback = {}
    entity_names = {e.get("name_ja") for e in runner.data["entities"]}
    for pid, result in runner.results.items():
        decisions = {d.bubble_id: d for d in result.decisions}
        translations = {t.bubble_id: t for t in result.translations}
        flashback_pairs = {}
        for bubble in runner.page_by_id[pid].bubbles:
            decision = decisions.get(bubble.bubble_id)
            if decision is not None:
                key = (decision.speaker, decision.addressee)
                if decision.pair:
                    if not decision.needs_review:
                        scope = "flashback" if result.scene_label == "flashback" else "present"
                        groups.setdefault((*key, scope), set()).add(decision.pair)
                    if result.scene_label == "flashback" and decision.source not in ("c0", "neutral"):
                        flashback_pairs.setdefault(key, set()).add(decision.pair)
            if bubble.address_gold is not None:
                gold_count += 1
                review_count += bool(decision and decision.needs_review)
                correct += bool(decision and not decision.needs_review
                                and decision.pair == bubble.address_gold)
                if (decision and decision.source not in ("c0", "neutral")
                        and result.scene_label != "flashback"
                        and decision.pair != bubble.address_gold
                        and decision.pair in earlier_flashback.get(key, set())):
                    leakage += 1
            names = [vi for ja, vi in runner.glossary.items()
                     if ja in entity_names and ja in bubble.text_ja]
            if names:
                names_total += 1
                translation = translations.get(bubble.bubble_id)
                names_hit += bool(translation and all(
                    name.casefold() in translation.vi_c1.casefold() for name in names))
        for key, pairs in flashback_pairs.items():
            earlier_flashback.setdefault(key, set()).update(pairs)
    confident = gold_count - review_count
    return {
        "gold_bubbles": gold_count,
        "accuracy": correct / gold_count if gold_count else None,
        "accuracy_confident": correct / confident if confident else None,
        "needs_review_rate": review_count / gold_count if gold_count else None,
        "consistency": sum(len(pairs) == 1 for pairs in groups.values()) / len(groups) if groups else 1.0,
        "leakage": leakage,
        "names_kept": names_hit / names_total if names_total else None,
    }
