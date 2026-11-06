"""Streamlit UI — demo MVP "Smart Manga Reading Assistant" (Plan C).

Chạy:  streamlit run src/app.py
Hai chế độ:
  - Offline-deterministic (mặc định): chạy không cần mạng — an toàn khi bảo vệ.
  - Live API: cần .env cấu hình MVP_API_BASE/KEY/MODEL; lỗi mạng sẽ fallback offline.
"""
from __future__ import annotations

import io
from pathlib import Path

import streamlit as st

from src.chapter import ChapterRunner
from src.metrics import summarize_run

ROOT = Path(__file__).resolve().parent.parent
ANN = ROOT / "dataset" / "annotations_mvp.json"
IMG_DIR = ROOT / "dataset"

st.set_page_config(page_title="MVP — Manga Ja→Vi 4 tầng", page_icon="📚",
                   layout="wide")

# ----------------------------- Trạng thái phiên -----------------------------
if "runner" not in st.session_state:
    st.session_state.runner = None
if "history" not in st.session_state:
    st.session_state.history: list[str] = []


def make_runner(mode: str, k: int) -> ChapterRunner:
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
    return ChapterRunner(ANN, IMG_DIR, k=k, translator=translator)


# ----------------------------- Thanh bên -------------------------------------
with st.sidebar:
    st.title("📚 MVP 4 tầng")
    st.caption("Generation of Miracles — CSC10014 · demo mô phỏng Plan C")
    mode = st.radio("Chế độ dịch", ["Offline-deterministic", "Live API (cần .env)"],
                    help="Offline dùng bản dịch gold chuẩn bị sẵn; Live gọi API tương thích OpenAI.")
    k = st.slider("k — kích thước FIFO Tier 4 (đơn vị nội dung)", 4, 40, 12,
                  help="Chưa chốt giá trị tối ưu — tham số để quét thực nghiệm (proposal 4.4).")
    grace = st.slider("Số trang làm mượt trước khi thoát flashback", 1, 4, 2)
    if st.button("↺ Reset phiên đọc", width="stretch"):
        st.session_state.runner = None
        st.session_state.history = []
        st.rerun()
    st.divider()
    st.markdown(
        "**Minh bạch:** Tier 1–2 dùng annotation thay mô hình CV; trọng tâm AI "
        "nằm ở Tier 3–4 + prompt dịch. Chi tiết: `docs/mvp_finetune_log.md`.")

runner = st.session_state.runner
need_new = runner is None or runner.k != k or runner.exit_grace != grace
if need_new:
    runner = make_runner("live" if mode.startswith("Live") else "offline", k)
    # Chạy lại các trang đã đọc trong phiên để giữ trạng thái nhất quán.
    for pid in st.session_state.history:
        runner.process_page(pid)
    st.session_state.runner = runner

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
    if st.button("⏮ Trang trước", disabled=cur_idx == 0, width="stretch"):
        st.session_state.page_idx = seq[cur_idx - 1]
        st.rerun()
with c_next:
    if st.button("Trang sau ⏭", disabled=cur_idx >= len(seq) - 1,
                 width="stretch"):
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
    if result.flashback_active:
        st.info("🕰 **Đang trong đoạn hồi tưởng** — ngữ cảnh DRPG đã đóng băng "
                "(không ghi đè quan hệ hiện tại); bản dịch giữ giọng kể quá khứ.")
    left, right = st.columns([1.05, 1])
    with left:
        try:
            from PIL import Image, ImageDraw, ImageFont
            img = Image.open(IMG_DIR / page.image_file).convert("RGB")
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
        assign = {a.bubble_id: a for a in result.speakers}
        guard = {g.bubble_id: g for g in result.guardrails}
        trans = {t.bubble_id: t for t in result.translations}
        for i, bid in enumerate(result.order, 1):
            b = next(x for x in page.bubbles if x.bubble_id == bid)
            a = assign.get(bid)
            t = trans.get(bid)
            g = guard.get(bid)
            spk = (a.speaker or "?") if a else "?"
            spk_vi = runner.drpg.nodes[spk].name_vi if spk in runner.drpg.nodes else spk
            icon = "✅" if g and g.ok else "⚠️"
            pron = f" · xưng hô: *{t.chosen_pronouns}*" if t and t.chosen_pronouns else ""
            st.markdown(f"**{i}. [{spk_vi}]{pron}** {icon}")
            st.markdown(f"🇯🇵 {b.text_ja}")
            st.markdown(f"🇻🇳 {t.vi_c1 if t else '…'}")
            if g and g.warnings:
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
