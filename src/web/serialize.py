"""JSON views of the session for the API. Read-only: they only touch published runners, which no thread mutates."""
from __future__ import annotations

import functools
import json
from dataclasses import asdict
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from scripts.score_address import score as score_address
from src.data_model import is_narration
from src.metrics import BubbleLengthScore, bubble_length_metrics, summarize_run
from src.mt import usage
from src.openmantra import GOLD as OPENMANTRA_GOLD, NAMES as OPENMANTRA_NAMES
from src.page_image import open_page_image
from src.tiers.t1_layout import compute_reading_order
from src.web import regions, uploads
from src.web.series import IMG_DIR

Scene = Literal["present", "flashback", "return"]
Source = Literal["locked", "ledger", "inferred", "neutral"]

# Ported from the former Streamlit app: the four steps of Algorithm 2B.
SOURCE_KINDS = ("locked", "ledger", "inferred", "neutral")


def source_kind(source: str | None) -> str | None:
    """Source in a decision/DRPG edge -> one of the four steps of Algorithm 2B (seed, observed = ledger)."""
    if not source or source == "none":
        return None
    if source in SOURCE_KINDS:
        return source
    if "lock" in source:
        return "locked"
    if "infer" in source:
        return "inferred"
    return "ledger"


# Ported from the former Streamlit app: label and getter of each address metric, in display order.
ADDRESS_METRICS = (
    ("Địa chỉ đúng — tất cả", lambda sc: sc["address_accuracy"]["all"]),
    ("Địa chỉ đúng — cần ngữ cảnh", lambda sc: sc["address_accuracy"]["needs_context"]),
    ("Địa chỉ đúng — không cần ngữ cảnh", lambda sc: sc["address_accuracy"]["no_context"]),
    ("Tự xưng đúng — tất cả", lambda sc: sc["self_accuracy"]["all"]),
    ("Nhất quán theo cặp người nói→người nghe", lambda sc: sc["consistency"]),
    ("Giữ đúng tên riêng", lambda sc: sc["names_kept"]))


class SeriesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    group: str
    pages: int
    translatable: bool
    flashback_labels: bool
    address_gold: bool
    speakers: list[str]
    warning: str | None


class SettingsIO(BaseModel):
    model: Literal["live", "local"]
    cache: bool
    theta: float = Field(ge=0.5, le=0.9)
    k: int = Field(ge=4, le=40)
    grace: int = Field(ge=1, le=4)
    timeline_gate: bool
    compare: bool = False  # also translate without the ledger (explore mode): two model calls a page instead of one


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    series_id: str
    kind: str
    state: str
    done: int
    total: int
    page_id: str | None
    elapsed_s: float
    error: str | None


class StatusOut(BaseModel):
    settings: SettingsIO
    model_error: str | None
    cache_calls: int | None
    cache_hits: int | None
    model_calls: int = 0  # model requests since the app started (cached answers are not requests)
    spent_usd: float = 0.0  # what they were charged, when the provider reports it (OpenRouter does)
    page_cost_usd: float | None = None  # mean charged cost of one page call; None before any was measured


class StripItem(BaseModel):
    page_id: str
    translated: bool
    scene: Scene | None
    truth: bool | None


class LockOut(BaseModel):
    speaker: str
    addressee: str
    speaker_name: str
    addressee_name: str
    self_term: str
    target_term: str
    scope: str
    from_page: str | None = None    # this stage starts here; None = the whole series
    from_number: int | None = None  # its 1-based page number


class ProposalOut(BaseModel):
    """Cues on several pages say the relationship may have changed. Nothing is applied until the reader locks it."""
    speaker: str
    addressee: str
    speaker_name: str
    addressee_name: str
    scope: str
    pair: list[str]                 # what the cues suggest
    current: list[str] | None       # what the ledger uses now
    from_page: str
    from_number: int
    evidence: list[str]             # page/bubble of each cue
    relation: str | None = None     # the translator's word for the new relationship; None: from the cues


class SeriesStateOut(BaseModel):
    id: str
    strip: list[StripItem]
    translated: int
    locks: list[LockOut]
    proposals: list[ProposalOut] = []
    people: list[PersonOut] = []  # who the reader can pick when confirming a speaker


class BubbleOut(BaseModel):
    id: str
    n: int  # Tier 1 reading position, 1-based
    x: int
    y: int
    w: int
    h: int
    ja: str


class SkippedOut(BaseModel):
    """Words on an uploaded page that are not translated; their art stays as drawn."""
    id: str
    x: int
    y: int
    w: int
    h: int
    ja: str
    role: str  # what the vision model took it for: sfx, decorative, none


class LineOut(BaseModel):
    bubble_id: str
    n: int
    ja: str
    speaker: str | None
    speaker_name: str | None
    addressee: str | None
    addressee_name: str | None
    narration: bool
    pair: list[str] | None
    source: Source | None
    needs_review: bool
    vi: str
    vi_base: str
    missing: bool
    tokens: list[str]
    warnings: list[str]
    speaker_unsure: bool = False      # the app does not know who says it or to whom: the reader is asked
    speaker_confirmed: bool = False   # the reader said who speaks to whom here


class PersonOut(BaseModel):
    id: str
    name: str


class EdgeOut(BaseModel):
    speaker_name: str
    addressee_name: str
    self_term: str | None
    target_term: str | None
    source: str
    flashback: bool


class StageOut(BaseModel):
    speaker_name: str
    addressee_name: str
    scope: str
    from_number: int  # 1-based page number the stage starts on
    pair: list[str]
    source: str       # "table" or "reader"
    relation: str | None
    started: bool     # in effect on the page shown (later stages are never used before their page)


class TiersOut(BaseModel):
    tau: float
    order: list[int]  # order[i] = index in the page's bubbles of reading position i
    speakers: list[dict]
    active: list[EdgeOut]
    frozen: list[EdgeOut]
    gutter: dict | None
    score: dict | None
    stack_depth: int
    relation_lines: list[str]
    entities: list[dict]
    stages: list[StageOut] = []  # the relationship timeline: table rows and reader locks with a start page
    events: list[str]
    k: int
    fill: int
    summary: str
    prompt: str


class PageOut(BaseModel):
    page_id: str
    index: int  # 0-based
    total: int
    image_file: str
    width: int
    height: int
    scene: Scene | None
    truth: bool | None
    bubbles: list[BubbleOut]
    lines: list[LineOut] | None
    tiers: TiersOut | None
    prefetched: str | None
    compared: bool = False  # the page was also translated without the ledger: lines[].vi_base is that version
    editable: bool = False  # an uploaded page: the reader can add text the detector missed, or ask for a skipped one
    skipped: list[SkippedOut] = []
    untranslated: int = 0  # lines added after the page was translated: they wait for the page to be translated again


class BubbleLengthComparison(BaseModel):
    c0: BubbleLengthScore | None  # None until pages are translated without the ledger too
    c1: BubbleLengthScore


class MetricsOut(BaseModel):
    pages_done: int
    pages_total: int
    pages_compared: int = 0  # translated both ways; the address metrics compare these pages only
    address: dict | None
    flashback: dict | None
    bubble_length: BubbleLengthComparison | None


def _name(runner, node_id):
    """Vietnamese name from the ledger, else the raw id (Manga109 has no character table)."""
    nodes = runner.drpg.nodes if runner else {}
    return nodes[node_id].name_vi if node_id in nodes else node_id


_sizes: dict[tuple[str, str], tuple[int, int]] = {}


def _size(sid, page) -> tuple[int, int]:
    key = (sid, page.page_id)
    if key not in _sizes:
        try:
            _sizes[key] = open_page_image(IMG_DIR, page).size
        except FileNotFoundError:
            _sizes[key] = (max((b.x + b.w for b in page.bubbles), default=0),
                           max((b.y + b.h for b in page.bubbles), default=0))
    return _sizes[key]


def _edge(runner, e) -> EdgeOut:
    return EdgeOut(speaker_name=_name(runner, e["speaker"]), addressee_name=_name(runner, e["addressee"]),
                   self_term=e["self"], target_term=e["target"], source=source_kind(e["source"]) or "ledger",
                   flashback=e["time_scope"] == "flashback")


def page_out(session, sid, pid) -> PageOut:
    series = session.registry[sid]
    by_id = {p.page_id: p for p in session.pages(sid)}
    page = by_id[pid]  # KeyError for an unknown page
    pub = session.runners(sid)
    runner, base = pub if pub else (None, None)
    res = runner.results.get(pid) if runner else None
    order = res.order if res else compute_reading_order(page)
    added = [b.bubble_id for b in page.bubbles if b.bubble_id not in order]  # by the reader, after translating
    n = {bid: i + 1 for i, bid in enumerate([*order, *added])}
    width, height = _size(sid, page)
    index = list(by_id).index(pid)
    out = dict(page_id=pid, index=index, total=len(by_id), image_file=page.image_file, width=width, height=height,
               scene=res.scene_label if res else None,
               truth=page.is_flashback_truth if series.flashback_labels else None,
               bubbles=[BubbleOut(id=b.bubble_id, n=n[b.bubble_id], x=b.x, y=b.y, w=b.w, h=b.h, ja=b.text_ja)
                        for b in page.bubbles],
               lines=None, tiers=None, prefetched=None, untranslated=len(added) if res else 0)
    if series.group == "Tải lên":
        out["editable"] = True
        saved = regions.page_regions(series, page)
        out["skipped"] = [SkippedOut(id=r["id"], **{k: round((r.get("bubble") or r["box"])[k]) for k in "xywh"},
                                     ja=r["ja"], role=r.get("vision_role", r["role"]))
                          for r in uploads.skipped_regions({"regions": saved, "bubbles": [
                              {"bubble_id": b.bubble_id} for b in page.bubbles]})]
    if not res:
        return PageOut(**out)

    bubble = {b.bubble_id: b for b in page.bubbles}
    decisions = {d.bubble_id: d for d in res.decisions}
    assign = {a.bubble_id: a for a in res.speakers}
    guard = {g.bubble_id: g for g in res.guardrails}
    trans = {t.bubble_id: t for t in res.translations}
    compared = bool(base and pid in base.results)  # without the comparison run there is no second version
    base_trans = {t.bubble_id: t for t in base.results[pid].translations} if compared else {}
    lines = []
    for bid in order:
        b, a, d, t, g, bt = bubble[bid], assign.get(bid), decisions.get(bid), trans.get(bid), guard.get(bid), base_trans.get(bid)
        lines.append(LineOut(
            bubble_id=bid, n=n[bid], ja=b.text_ja,
            speaker=a and a.speaker, speaker_name=_name(runner, a and a.speaker),
            addressee=a and a.addressee, addressee_name=_name(runner, a and a.addressee),
            narration=is_narration(b), pair=list(d.pair) if d and d.pair else None,
            source=source_kind(d.source) if d else None, needs_review=bool(t and t.needs_review),
            vi=t.vi_c1 if t else "", vi_base=bt.vi_c1 if bt else "", missing=bool(t and t.source == "missing"),
            tokens=res.pronoun_tokens.get(bid, []), warnings=g.warnings if g else [],
            speaker_unsure=speaker_unsure(a, is_narration(b), runner.theta),
            speaker_confirmed=bool(a and a.source == "reader")))

    view = runner.drpg.ledger_view()
    pack = res.context_pack
    out["lines"] = lines
    out["compared"] = compared
    nxt = runner.sequence[index + 1] if index + 1 < len(runner.sequence) else None
    out["prefetched"] = nxt if nxt in runner.prefetch_cache else None  # pure read: never calls prefetch()
    out["tiers"] = TiersOut(
        tau=res.tau, order=[list(bubble).index(bid) for bid in order],
        speakers=[dict(bubble_id=a.bubble_id, speaker=a.speaker, speaker_name=_name(runner, a.speaker),
                       addressee=a.addressee, addressee_name=_name(runner, a.addressee), source=a.source,
                       confidence=a.confidence, yakuwarigo=a.yakuwarigo_hints) for a in res.speakers],
        active=[_edge(runner, e) for e in view["active"]],
        frozen=[_edge(runner, e) for e in view["frozen_present"]],
        gutter=asdict(res.gutter) if res.gutter else None,
        score=asdict(res.flashback_score) if res.flashback_score else None,
        stack_depth=len(runner.drpg.context_stack), relation_lines=pack.relation_lines if pack else [],
        entities=[dict(id=i, name=n_.name_vi, provisional=n_.provisional) for i, n_ in runner.drpg.nodes.items()],
        stages=[StageOut(speaker_name=_name(runner, s["speaker"]), addressee_name=_name(runner, s["addressee"]),
                         scope=s["scope"], from_number=s["from_index"] + 1, pair=s["pair"], source=s["source"],
                         relation=s["relation"], started=s["from_index"] <= index)
                for s in view["stages"]],
        events=res.events, k=runner.k, fill=len(runner.tier4.buffer), summary=runner.tier4.summary,
        prompt=pack.render_prompt_block() if pack else "")
    return PageOut(**out)


def series_state_out(session, sid) -> SeriesStateOut:
    series, pub = session.registry[sid], session.runners(sid)
    runner = pub[0] if pub else None
    # from the snapshot already in hand: a job may publish a page between two reads of the session
    done = {p.page_id for p in session.pages(sid) if runner and p.page_id in runner.results}
    strip = [StripItem(page_id=p.page_id, translated=p.page_id in done,
                       scene=runner.results[p.page_id].scene_label if p.page_id in done else None,
                       truth=p.is_flashback_truth if series.flashback_labels else None)
             for p in session.pages(sid)]
    number = {p.page_id: i + 1 for i, p in enumerate(session.pages(sid))}
    locks = [LockOut(speaker=s, addressee=a, speaker_name=_name(runner, s), addressee_name=_name(runner, a),
                     self_term=self_p, target_term=target_p, scope=scope,
                     from_page=start or None, from_number=number.get(start) if start else None)
             for (s, a, scope, start), (self_p, target_p) in sorted(session.locks(sid).items())]
    people = [PersonOut(id=i, name=n.name_vi) for i, n in (runner.drpg.nodes.items() if runner else [])
              if i != "narrator"]
    return SeriesStateOut(id=sid, strip=strip, translated=len(done), locks=locks,
                          proposals=_proposals(session, sid, runner, number), people=people)


def speaker_unsure(a, narration: bool, theta: float) -> bool:
    """Ask the reader who speaks: nobody named, a guess below θ, or a guessed speaker with no listener. A labelled
    line with no listener (a monologue in the annotation) is not a question, and neither is the narrator (a title or
    caption labelled "narrator" on a speech bubble)."""
    if narration or a is None or a.source == "reader" or a.speaker == "narrator":
        return False
    if a.speaker is None or a.confidence < theta:
        return True
    return a.addressee is None and a.source in ("vision", "heuristic", "none")


def _proposals(session, sid, runner, number) -> list[ProposalOut]:
    """Open questions: not answered "no", and not already answered by a lock of that pair from that page on."""
    if runner is None:
        return []
    locked = {(s, a, scope, start) for (s, a, scope, start) in session.locks(sid)}
    dismissed = session.dismissed(sid)
    ledger = runner.drpg.present_ledger()
    out = []
    for q in runner.proposals():
        key = (q["speaker"], q["addressee"], q["scope"])
        if (*key, tuple(q["pair"])) in dismissed or (*key, q["from_page"]) in locked:
            continue
        edge = ledger.get((q["speaker"], q["addressee"]))
        current = [edge.self_pronoun, edge.target_pronoun] if edge and edge.self_pronoun and edge.target_pronoun \
            else None
        out.append(ProposalOut(speaker=q["speaker"], addressee=q["addressee"],
                               speaker_name=_name(runner, q["speaker"]), addressee_name=_name(runner, q["addressee"]),
                               scope=q["scope"], pair=q["pair"], current=current, from_page=q["from_page"],
                               from_number=number.get(q["from_page"], 0), evidence=q["evidence"],
                               relation=q.get("relation")))
    return out


@functools.cache
def _gold():
    return json.loads(OPENMANTRA_GOLD.read_text(encoding="utf-8")), json.loads(OPENMANTRA_NAMES.read_text(encoding="utf-8"))


def metrics_out(session, sid) -> MetricsOut:
    series, pub = session.registry[sid], session.runners(sid)
    done = [p for p in session.pages(sid) if pub and p.page_id in pub[0].results]  # same snapshot as `pub`
    base = pub[1] if pub else None
    both = [p.page_id for p in done if base and p.page_id in base.results]
    address = flashback = None
    bubble_length = None
    if pub and done:  # both columns on the same pages; the run without the ledger only where it ran
        fit_pages = both or [p.page_id for p in done]
        bubble_length = BubbleLengthComparison(
            c0=bubble_length_metrics(base.results[pid] for pid in both) if both else None,
            c1=bubble_length_metrics(pub[0].results[pid] for pid in fit_pages),
        )
    if series.address_gold and done:
        # both versions on the same pages; without the comparison run, the ledger run alone
        pages = both or [p.page_id for p in done]
        scores = []
        for rn in (pub[0], base) if both else (pub[0],):  # ledger run, then the no-ledger run
            out = {t.bubble_id: t.vi_c1 for pid in pages for t in rn.results[pid].translations}
            scores.append(score_address(out, *_gold()))
        rate = lambda r: {"accuracy": r["accuracy"], "n": r["n"]} if r and r.get("n") else None  # noqa: E731
        without = scores[1] if both else None
        address = {"rows_scored": scores[0]["rows_scored"],
                   "metrics": [{"label": label, "with": rate(get(scores[0])),
                                "without": rate(get(without)) if without else None}
                               for label, get in ADDRESS_METRICS]}
    if series.flashback_labels and done:
        s = summarize_run(pub[0], {})
        fb, kt, lat = s["flashback_detection"], s["kendall_tau"], s["latency_ms"]["total_ms"]
        flashback = {**fb, "tau_mean": kt["mean_ours"], "tau_naive": kt["mean_naive_baseline"],
                     "p50_ms": lat["p50"], "p95_ms": lat["p95"]}
    return MetricsOut(pages_done=len(done), pages_total=series.pages, pages_compared=len(both),
                      address=address, flashback=flashback, bubble_length=bubble_length)


def status_out(session) -> StatusOut:
    calls, hits = session.cache_counts() or (None, None)
    spent = usage.snapshot()
    return StatusOut(settings=SettingsIO(**asdict(session.settings)), model_error=session.model_error(),
                     cache_calls=calls, cache_hits=hits, model_calls=spent["requests"],
                     spent_usd=round(spent["cost_usd"], 6), page_cost_usd=usage.mean_cost("page"))
