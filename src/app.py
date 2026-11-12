"""Streamlit UI — demo MVP "Smart Manga Reading Assistant" (Plan C).

Chạy:  streamlit run src/app.py
Hai chế độ:
  - Offline-deterministic (mặc định): chạy không cần mạng — an toàn khi bảo vệ.
  - Live API: cần .env cấu hình MVP_API_BASE/KEY/MODEL; lỗi mạng sẽ fallback offline.
"""
from __future__ import annotations

import io
from pathlib import Path
import sys

# Đảm bảo import được src khi chạy từ bất kỳ thư mục nào
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from src.benchmark_chapters import export_series
from src.chapter import ChapterRunner
from src.metrics import summarize_run
from src.page_image import open_page_image

IMG_DIR = ROOT / "dataset"
CHAPTERS = {
    "Manga109 — Uchi no Nyan's Diary": ROOT / "dataset" / "Manga109" / "annotations_mvp.json",
    "Demo dựng tay — Kenta (flashback/xưng hô)": ROOT / "dataset" / "demo_flashback" / "annotations.json",
}

st.set_page_config(page_title="MVP — Manga Ja→Vi 4 tầng", page_icon="📚",
                   layout="wide")


@st.cache_resource(show_spinner=False)
def benchmark_chapters() -> dict:
    return export_series(ROOT / "dataset" / "Manga109" / "flashback_gold.json", ROOT / "results" / "benchmark_series")


CHAPTERS.update({f"Benchmark — {book}": path for book, path in benchmark_chapters().items()})

# ----------------------------- Trạng thái phiên -----------------------------
if "runner" not in st.session_state:
    st.session_state.runner = None
if "history" not in st.session_state:
    st.session_state.history: list[str] = []
if "locks" not in st.session_state:
    st.session_state.locks: dict[tuple[str, str, str], tuple[str, str]] = {}
if "current_chapter" not in st.session_state:
    st.session_state.current_chapter = list(CHAPTERS.keys())[0]


def make_runner(mode: str, k: int, grace: int, timeline_gate: bool, theta: float, ann_path: Path) -> ChapterRunner:
    if mode == "live":
        try:
            from src.mt.translate_api import ApiTranslator
            translator = ApiTranslator()
        except Exception as e:  # noqa: BLE001
            st.warning(f"Không dựng được API translator ({e}) — fallback offline.")
            translator = None
    else:
        translator = None
    if translator is None:
        from src.mt.translate_mock import MockTranslator
        translator = MockTranslator()
    r = ChapterRunner(
        annotations_path=ann_path,
        image_dir=IMG_DIR,
        k=k,
        exit_grace=grace,
        timeline_gate=timeline_gate,
        theta=theta,
        translator=translator,
    )
    r._ann_path = str(ann_path)
    return r


# ----------------------------- Thanh bên -------------------------------------
with st.sidebar:
    st.title("📚 MVP 4 tầng")
    st.caption("Generation of Miracles — CSC10014 · demo mô phỏng Plan C")

    chapter_choice = st.selectbox(
        "Chọn chương",
        list(CHAPTERS.keys()),
        index=list(CHAPTERS.keys()).index(st.session_state.current_chapter)
        if st.session_state.current_chapter in CHAPTERS else 0,
        key="chapter_select",
    )
    ann_path = CHAPTERS[chapter_choice]

    # Đổi chương: xóa history, page_idx, locks trước khi rebuild
    if st.session_state.current_chapter != chapter_choice:
        st.session_state.current_chapter = chapter_choice
        st.session_state.history = []
        if "page_idx" in st.session_state:
            del st.session_state.page_idx
        if "sel_page" in st.session_state:
            del st.session_state.sel_page
        st.session_state.locks = {}
        st.session_state.runner = None

    mode = st.radio("Chế độ dịch", ["Offline-deterministic", "Live API (cần .env)"],
                    help="Offline dùng bản dịch gold chuẩn bị sẵn; Live gọi API tương thích OpenAI.")
    ledger_on = st.checkbox("Quản lý ngữ cảnh (ledger)", value=True, key="cb_ledger",
                            help="Tắt = giả lập dịch từng câu không biết ai nói với ai, thời điểm nào "
                                 "(baseline C0 giả lập, không phải mô hình thật). Bật/tắt không làm mất tiến trình đọc.")
    timeline_gate = st.checkbox("Timeline gate (cô lập hồi tưởng)", value=True, key="cb_timeline_gate")
    theta = st.slider("θ — ngưỡng tin cậy xưng hô", 0.5, 0.9, 0.7, step=0.05, key="slider_theta")
    k = st.slider("k — kích thước FIFO Tier 4 (đơn vị nội dung)", 4, 40, 12,
                  help="Chưa chốt giá trị tối ưu — tham số để quét thực nghiệm (proposal 4.4).")
    grace = st.slider("Số trang làm mượt trước khi thoát flashback", 1, 4, 2)

    if st.button("↺ Reset phiên đọc", width="stretch"):
        st.session_state.runner = None
        st.session_state.history = []
        st.session_state.locks = {}
        if "page_idx" in st.session_state:
            del st.session_state.page_idx
        if "sel_page" in st.session_state:
            del st.session_state.sel_page
        st.rerun()

    st.divider()


runner = st.session_state.runner
need_new = (
    runner is None
    or getattr(runner, "_ann_path", None) != str(ann_path)
    or runner.k != k
    or runner.exit_grace != grace
    or runner.timeline_gate != timeline_gate
    or runner.theta != theta
)
if need_new:
    runner = make_runner("live" if mode.startswith("Live") else "offline",
                         k, grace, timeline_gate, theta, ann_path)
    # Re-apply reader locks
    for (spk, adr, sc), (s_p, t_p) in st.session_state.locks.items():
        runner.lock_pair(spk, adr, s_p, t_p, time_scope=sc)
    # Replay history, skipping page ids not in runner.page_by_id
    for pid in st.session_state.history:
        if pid in runner.page_by_id:
            runner.process_page(pid)
    st.session_state.runner = runner

# Dựng runner trước để biểu mẫu khóa có thực thể ngay lần tải đầu.
with st.sidebar:
    # Expander: Khóa xưng hô (reader lock)
    with st.expander("🔒 Khoá xưng hô (reader lock)"):
        active_runner = st.session_state.runner
        node_ids = list(active_runner.drpg.nodes.keys()) if active_runner else []
        if node_ids:
            spk = st.selectbox("Người nói", node_ids, key="lock_spk")
            adr = st.selectbox("Người nghe", node_ids, key="lock_adr")
            self_p = st.text_input("Tự xưng (self)", value="tôi", key="lock_self")
            target_p = st.text_input("Gọi người nghe (target)", value="bạn", key="lock_target")
            scope = st.radio("Phạm vi", ["present", "flashback"], horizontal=True, key="lock_scope")
            if st.button("Áp dụng khóa", width="stretch", key="btn_apply_lock"):
                st.session_state.locks[(spk, adr, scope)] = (self_p, target_p)
                # Dựng lại runner để áp dụng khóa trước khi phát lại lịch sử.
                st.session_state.runner = None
                st.rerun()
            if st.session_state.locks:
                st.caption("Các khóa đang áp dụng:")
                for (s, a, sc), (sp, tp) in st.session_state.locks.items():
                    st.caption(f"- {s} → {a}: {sp} - {tp} ({sc})")
        else:
            st.caption("(Chưa có thực thể trong DRPG)")

    st.divider()
    st.markdown(
        "**Minh bạch:** Tier 1–2 dùng annotation thay mô hình CV; trọng tâm AI "
        "nằm ở Tier 3–4 + prompt dịch. Chi tiết: `docs/mvp_finetune_log.md`.")

st.title("Smart Manga Reading Assistant — MVP")
st.caption("Pipeline: Tier 1 thứ tự đọc → Tier 2 người nói → Tier 3 DRPG + hồi tưởng "
           "→ Tier 4 FIFO/tóm tắt → dịch → guardrails")

# ----------------------------- Chọn trang -------------------------------------
seq = runner.sequence
if st.session_state.get("page_idx") not in seq:
    st.session_state.page_idx = seq[0]
cur_idx = seq.index(st.session_state.page_idx)
c_prev, c_sel, c_next = st.columns([1, 3, 1])
with c_prev:
    if st.button("⏮ Trang trước", disabled=cur_idx == 0, width="stretch", key="btn_prev"):
        st.session_state.page_idx = seq[cur_idx - 1]
        st.rerun()
with c_next:
    if st.button("Trang sau ⏭", disabled=cur_idx >= len(seq) - 1, width="stretch", key="btn_next"):
        st.session_state.page_idx = seq[cur_idx + 1]
        st.rerun()
with c_sel:
    st.selectbox("Trang", seq, index=cur_idx,
                 format_func=lambda p: f"{p} — {runner.page_by_id[p].source_title[:38]}",
                 on_change=lambda: setattr(
                     st.session_state, "page_idx",
                     st.session_state.get("sel_page", seq[0])),
                 key="sel_page")
page_id = st.session_state.page_idx

# Xử lý tuần tự tới trang được chọn (đảm bảo ngữ cảnh tích lũy đúng thứ tự).
target_idx = seq.index(page_id)
for pid in seq[:target_idx + 1]:
    if pid not in runner.results:
        runner.process_page(pid)
        if pid not in st.session_state.history:
            st.session_state.history.append(pid)

result = runner.results[page_id]
page = runner.page_by_id[page_id]
prefetched = runner.prefetch(page_id)

tabs = st.tabs(["📖 Đọc truyện", "🗂 Bốn tầng ngữ cảnh", "⚖️ C0 vs C1", "📊 Số liệu"])

# ----------------------------- Tab đọc truyện ---------------------------------
with tabs[0]:
    badge_map = {
        "present": "present",
        "flashback": "🕰 flashback",
        "return": "↩ return to present",
    }
    badge_text = badge_map.get(result.scene_label, result.scene_label)
    if not ledger_on:
        st.warning("Ledger **TẮT** — mô phỏng dịch từng câu: không biết ai nói với ai, không biết hiện tại hay "
                   "hồi tưởng. (C0 giả lập, không phải mô hình dịch thật.)")
    elif result.scene_label == "flashback":
        st.info(f"Cảnh hiện tại: **{badge_text}** — Ngữ cảnh DRPG đã đóng băng (không ghi đè quan hệ hiện tại).")
    elif result.scene_label == "return":
        st.success(f"Cảnh hiện tại: **{badge_text}** — Thoát hồi tưởng, khôi phục sổ hiện tại và xả bộ đệm hồi tưởng.")
    else:
        st.caption(f"Cảnh hiện tại: `{badge_text}`")

    if ledger_on and result.flashback_score:
        fb_s = result.flashback_score
        sigs = ", ".join(f"{name} ({val:+d})" for name, val in fb_s.signals) or "không có tín hiệu"
        st.caption(f"Flashback score ({fb_s.kind}): **{fb_s.score}** (kích hoạt: {fb_s.fired}) · Tín hiệu: `{sigs}`")

    left, right = st.columns([1.05, 1])
    with left:
        try:
            from PIL import Image, ImageDraw, ImageFont
            img = open_page_image(IMG_DIR, page).convert("RGB")
            draw = ImageDraw.Draw(img)
            speaker_colors = {}
            palette = ["#e63946", "#1d7a3e", "#1d5aa6", "#b8860b", "#7d3c98",
                       "#0e7c7b", "#a04000"]
            speakers_seen = []
            for a in result.speakers:
                if a.speaker and a.speaker not in speakers_seen:
                    speakers_seen.append(a.speaker)
            for i, spk in enumerate(speakers_seen):
                speaker_colors[spk] = palette[i % len(palette)]
            order_index = {bid: i + 1 for i, bid in enumerate(result.order)}
            for b in page.bubbles:
                color = speaker_colors.get(
                    next((a.speaker for a in result.speakers
                          if a.bubble_id == b.bubble_id), None), "#555555")
                draw.rectangle([b.x, b.y, b.x + b.w, b.y + b.h], outline=color, width=3)
                tag = str(order_index.get(b.bubble_id, "?"))
                xr = b.x + b.w
                try:
                    font = ImageFont.truetype(
                        "/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
                except OSError:
                    font = ImageFont.load_default()
                draw.text((xr - 20, b.y + 2), tag, fill=color, font=font)
            st.image(img, caption=f"{page.page_id} — số thứ tự = thứ tự đọc Tier 1 "
                                  f"(màu = người nói)", width="stretch")
        except FileNotFoundError:
            st.warning(f"Không thấy ảnh {page.image_file}")

    with right:
        st.markdown(f"**{page.source_title}** · thứ tự đọc Tier 1 (Kendall τ = "
                    f"{result.tau:+.3f} so với nhãn người gán)")
        decisions = {d.bubble_id: d for d in result.decisions}
        assign = {a.bubble_id: a for a in result.speakers}
        guard = {g.bubble_id: g for g in result.guardrails}
        trans = {t.bubble_id: t for t in result.translations}
        for i, bid in enumerate(result.order, 1):
            b = next(x for x in page.bubbles if x.bubble_id == bid)
            a = assign.get(bid)
            t = trans.get(bid)
            g = guard.get(bid)
            d = decisions.get(bid)
            spk = (a.speaker or "?") if a else "?"
            adr = (a.addressee or "?") if a else "?"
            spk_vi = runner.drpg.nodes[spk].name_vi if spk in runner.drpg.nodes else spk
            adr_vi = runner.drpg.nodes[adr].name_vi if adr in runner.drpg.nodes else adr
            icon = "✅" if g and g.ok else "⚠️"
            pair_text = d.pair_text() if d and d.pair else "—"
            src_text = f", nguồn: {d.source}" if d and d.source else ""
            if ledger_on:
                st.markdown(f"**{i}. {spk_vi} → {adr_vi} · Cặp: `{pair_text}`{src_text}** {icon}")
            else:
                st.markdown(f"**{i}.**")
            st.markdown(f"🇯🇵 {b.text_ja}")
            if not ledger_on:
                display_line = t.vi_c0 if t else "…"
            else:
                display_line = t.display_line if t and hasattr(t, "display_line") else (t.vi_c1 if t else "…")
            st.markdown(f"🇻🇳 {display_line}")
            if ledger_on and g and g.warnings:
                st.caption(" · ".join(g.warnings))
        if prefetched:
            st.success(f"⚡ Prefetch: đã nạp trước Tier 1–2 cho trang **{prefetched}** "
                       "(Bước 9 — độ trễ lật trang ≈ 0 với phần tiền xử lý).")

# ----------------------------- Tab 4 tầng --------------------------------------
with tabs[1]:
    st.subheader("Tier 1 — Thứ tự đọc (Kendall τ)")
    st.write(f"Thứ tự Tier 1: `{' → '.join(result.order)}`  ·  "
             f"τ = **{result.tau:+.3f}** so với nhãn người gán (đánh giá ngoại tuyến).")

    st.subheader("Tier 2 — Người nói / người nghe (lai ghép)")
    rows = []
    for a in result.speakers:
        spk_vi = (runner.drpg.nodes[a.speaker].name_vi
                  if a.speaker and a.speaker in runner.drpg.nodes else a.speaker)
        adr_vi = (runner.drpg.nodes[a.addressee].name_vi
                  if a.addressee and a.addressee in runner.drpg.nodes else a.addressee)
        rows.append({"bóng": a.bubble_id, "người nói": spk_vi or "—",
                     "người nghe": adr_vi or "—",
                     "nguồn": a.source, "độ tin cậy": a.confidence,
                     "yakuwarigo": ", ".join(a.yakuwarigo_hints) or "—"})
    st.dataframe(rows, width="stretch", hide_index=True)

    st.subheader("Tier 3 — DRPG & bộ lọc hồi tưởng")
    lv = runner.drpg.ledger_view()
    st.markdown("**Sổ xưng hô hoạt động (Active ledger):**")
    if lv["active"]:
        st.dataframe(lv["active"], width="stretch", hide_index=True)
    else:
        st.caption("(Sổ xưng hô hoạt động trống)")

    st.markdown("**Sổ xưng hô đóng băng thời hiện tại (Frozen present):**")
    if lv["frozen_present"]:
        st.dataframe(lv["frozen_present"], width="stretch", hide_index=True)
    else:
        st.caption("(Không có sổ đóng băng — hiện không trong hồi tưởng)")

    if result.gutter:
        g = result.gutter
        st.write(f"Bộ dò gutter — A (viền tối): **{g.ring_dark_ratio}** · "
                 f"C (XY-cut): **{g.gutter_dark_ratio}** · cờ đen: "
                 f"**{'BẬT' if g.black_gutter_flag else 'tắt'}** · "
                 f"cue thời gian lời thoại: **{g.time_cues or 'không'}**")
        st.write(f"→ Cờ flashback: **{'BẬT' if g.flashback_flag else 'tắt'}** · "
                 f"Trạng thái ngăn xếp ngữ cảnh: "
                 f"**{'FLASHBACK (depth=' + str(len(runner.drpg.context_stack)) + ')' if result.flashback_active else 'present'}**")
    st.markdown("**Cạnh DRPG hiện hành** (trích đồ thị con trang này):")
    pack = result.context_pack
    if pack:
        st.text("\n".join(pack.relation_lines) or "(trống)")
    st.caption("Sổ thực thể đầy đủ (sau trang này): "
               + "; ".join(f"{n.name_vi}{'*' if n.provisional else ''}"
                           for n in runner.drpg.nodes.values())
               + "  (* = provisional — nhân vật lạ, chưa đủ bằng chứng)")
    if result.events:
        st.markdown("**Sự kiện tầng dưới của trang này:**")
        for ev in result.events:
            st.markdown(f"- {ev}")

    st.subheader("Tier 4 — FIFO, tóm tắt, gói ngữ cảnh")
    st.write(f"k = **{runner.k}** · trong bộ đệm: **{len(runner.tier4.buffer)}** đơn vị")
    st.markdown("**Tệp tóm tắt dài hạn** (nén từ các đơn vị bị đẩy ra FIFO):")
    st.info(runner.tier4.summary or "(chưa có — chưa từng đầy FIFO)")
    st.markdown("**Gói ngữ cảnh đưa vào prompt dịch** (trang này):")
    st.code(pack.render_prompt_block() if pack else "", language="markdown")

# ----------------------------- Tab C0/C1 ---------------------------------------
with tabs[2]:
    st.warning("⚠️ C0 dưới đây là **giả lập** (trung hòa đại từ trong bản gold thành "
               "tôi/bạn) chỉ để minh họa vai trò của DRPG + guardrail. Số C0/C1 của "
               "mô hình thật nằm trong thí điểm Qwen2.5-1.5B (Bảng 6, proposal) và "
               "chế độ Live API.")
    rows = []
    for bid in result.order:
        b = next(x for x in page.bubbles if x.bubble_id == bid)
        t = next((x for x in result.translations if x.bubble_id == bid), None)
        if not t:
            continue
        toks = result.pronoun_tokens.get(bid)
        diff = "🟥 lệch" if t.vi_c0 != t.vi_c1 else ""
        rows.append({"bóng": bid, "Nhật": b.text_ja[:40], "C1 (có ngữ cảnh)": t.vi_c1,
                     "C0 (giả lập)": t.vi_c0, "cặp chốt": " / ".join(toks) if toks else "—",
                     "khác biệt": diff})
    st.dataframe(rows, width="stretch", hide_index=True)
    n_tok = sum(1 for r_ in result.translations
                if result.pronoun_tokens.get(r_.bubble_id))
    st.caption(f"{n_tok}/{len(result.translations)} bóng có cặp xưng hô chốt từ DRPG "
               "trên trang này; các bóng còn lại là dẫn chuyện/độc thoại không có người nghe.")

# ----------------------------- Tab số liệu -------------------------------------
with tabs[3]:
    st.subheader("Số liệu lũy kế toàn phiên")
    summary = summarize_run(runner, {})

    st.markdown("#### Quản lý xưng hô (Address Terms & Timeline Gate)")
    addr = summary.get("address", {})
    a1, a2, a3, a4 = st.columns(4)
    acc_str = f"{addr['accuracy'] * 100:.1f}%" if addr.get("accuracy") is not None else "N/A"
    acc_conf_str = f"{addr['accuracy_confident'] * 100:.1f}%" if addr.get("accuracy_confident") is not None else "N/A"
    a1.metric("Độ chính xác (toàn bộ / tự tin)", f"{acc_str} / {acc_conf_str}",
              f"gold: {addr.get('gold_bubbles', 0)} bóng")
    rev_str = f"{addr['needs_review_rate'] * 100:.1f}%" if addr.get("needs_review_rate") is not None else "N/A"
    a2.metric("Cần rà soát (Needs Review)", rev_str)
    leak_str = str(addr.get("leakage", 0))
    a3.metric("Rò rỉ thời gian (Leakage)", leak_str)
    cons_str = f"{addr['consistency'] * 100:.1f}%" if addr.get("consistency") is not None else "N/A"
    a4.metric("Tính nhất quán (Consistency)", cons_str)

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    kt = summary["kendall_tau"]
    c1.metric("Kendall τ (Tier 1, trung bình)", f"{kt['mean_ours']:+.3f}",
              f"baseline naive {kt['mean_naive_baseline']:+.3f}")
    pr = summary["pronoun"]
    c2.metric("Pronoun C1 / C0 (giả lập)",
              f"{(pr['c1_with_context'] or 0) * 100:.0f}% / {(pr['c0_no_context_simulated'] or 0) * 100:.0f}%",
              f"trên {pr['bubbles_with_drpg_edge']} bóng có cạnh DRPG")
    fb = summary["flashback_detection"]
    c3.metric("Flashback F1", f"{fb['f1'] * 100:.0f}%",
              f"P {fb['precision'] * 100:.0f}% · R {fb['recall'] * 100:.0f}%")
    lat = summary["latency_ms"]["total_ms"]
    c4.metric("Latency/trang (mô phỏng, p50/p95)",
              f"{lat['p50']:.0f}/{lat['p95']:.0f} ms")
    st.caption("Latency là thời gian tính thật của các tầng Python (không gồm API "
               "dịch trong chế độ offline; gutter decode JPEG có tính trong p95).")
    st.json(summary)
