"""Streamlit UI — demo MVP "Smart Manga Reading Assistant" (Plan C).

Chạy:  streamlit run src/app.py
Mọi bản dịch đều do mô hình thật tạo ra (không có chế độ offline/giả lập):
  - Remote API: cần .env với MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL.
  - Local model: qua Local AI Gateway (python3 -m src.localai), xem docs/local_ai_guide.md.
Mỗi trang được dịch hai lần: có ledger (đầy đủ ngữ cảnh) và không có ledger (baseline thật,
address_mode="none"). Câu trả lời của mô hình được lưu cache trên đĩa (results/cache).
Người nói/người nghe lấy từ nhãn đã kiểm tra (oracle) và chữ/hộp thoại từ annotation (không chạy OCR).
"""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys

# Đảm bảo import được src khi chạy từ bất kỳ thư mục nào
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from scripts.score_address import score as score_address
from src.benchmark_chapters import export_series
from src.chapter import ChapterRunner
from src.cli import build_translator
from src.localai.config import load_dotenv
from src.metrics import summarize_run
from src.mt.cache import CachingTranslator, run_cancellable
from src.mt.translate_mock import MockTranslator
from src.openmantra import GOLD as OPENMANTRA_GOLD, NAMES as OPENMANTRA_NAMES, export_chapters
from src.page_image import open_page_image

IMG_DIR = ROOT / "dataset"
CACHE_DIR = ROOT / "results" / "cache"
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="MVP — Manga Ja→Vi 4 tầng", layout="wide")


# validate: xoá results/ khi app đang chạy thì dựng lại file thay vì giữ đường dẫn cũ
@st.cache_resource(show_spinner=False, validate=lambda chapters: all(p.exists() for p in chapters.values()))
def all_chapters() -> dict:
    """2 bộ OpenMantra (đo xưng hô) + 5 bộ Manga109 (đo hồi tưởng), dựng từ nhãn đã kiểm tra."""
    chapters = {f"OpenMantra — {book}": path
                for book, path in export_chapters(ROOT / "results" / "openmantra_chapters").items()}
    chapters.update({f"Benchmark — {book}": path for book, path in
                     export_series(ROOT / "dataset" / "Manga109" / "flashback_gold.json",
                                   ROOT / "results" / "benchmark_series").items()})
    return chapters


@st.cache_data(show_spinner=False)
def openmantra_gold() -> tuple[list, dict]:
    return (json.loads(OPENMANTRA_GOLD.read_text(encoding="utf-8")),
            json.loads(OPENMANTRA_NAMES.read_text(encoding="utf-8")))


CHAPTERS = all_chapters()

# ----------------------------- Trạng thái phiên -----------------------------
for key, default in (("runner", None), ("base_runner", None), ("history", []), ("locks", {}),
                     ("translator", None), ("run_all", False),
                     ("current_chapter", list(CHAPTERS.keys())[0])):
    if key not in st.session_state:
        st.session_state[key] = default


def get_translator(mode: str, use_cache: bool):
    """Mô hình thật (Remote API hoặc Local) — thiếu cấu hình thì báo lỗi rõ ràng, không giả lập."""
    cfg = (mode, use_cache)
    if st.session_state.get("translator_cfg") != cfg:
        translator = build_translator(mode)
        st.session_state.translator = CachingTranslator(translator, CACHE_DIR) if use_cache else translator
        st.session_state.translator_cfg = cfg
    return st.session_state.translator


def make_runner(translator, address_mode: str, k: int, grace: int, timeline_gate: bool, theta: float,
                ann_path: Path) -> ChapterRunner:
    r = ChapterRunner(
        annotations_path=ann_path,
        image_dir=IMG_DIR,
        k=k,
        exit_grace=grace,
        timeline_gate=timeline_gate,
        theta=theta,
        translator=translator,
        address_mode=address_mode,
    )
    r._cfg = (str(ann_path), address_mode, k, grace, timeline_gate, theta, id(translator))
    return r


# ----------------------------- Thanh bên -------------------------------------
with st.sidebar:
    st.title("MVP 4 tầng")
    st.caption("Generation of Miracles — CSC10014 · demo Plan C")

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
        st.session_state.base_runner = None

    mode = st.radio("Mô hình dịch", ["Remote API (cần .env)", "Local model (Local AI gateway)"],
                    help="Cả hai đều là mô hình thật. Remote: MVP_API_* trong .env. "
                         "Local: python3 -m src.localai (docs/local_ai_guide.md).")
    use_cache = st.checkbox("Cache câu trả lời của mô hình", value=True, key="cb_cache",
                            help="Lưu mỗi câu trả lời vào results/cache; chạy lại cùng ngữ cảnh thì không gọi lại mô hình.")
    ledger_on = st.checkbox("Xem kết quả CÓ ledger", value=True, key="cb_ledger",
                            help="Cả hai lần chạy đều là mô hình thật. Bỏ chọn = xem lần chạy không có ledger "
                                 "(không biết ai nói với ai, thời điểm nào). Không làm mất tiến trình đọc.")
    timeline_gate = st.checkbox("Timeline gate (cô lập hồi tưởng)", value=True, key="cb_timeline_gate")
    theta = st.slider("θ — ngưỡng tin cậy xưng hô", 0.5, 0.9, 0.7, step=0.05, key="slider_theta")
    k = st.slider("k — kích thước FIFO Tier 4 (đơn vị nội dung)", 4, 40, 12,
                  help="Chưa chốt giá trị tối ưu — tham số để quét thực nghiệm (proposal 4.4).")
    grace = st.slider("Số trang làm mượt trước khi thoát flashback", 1, 4, 2)

    if st.button("Chạy cả bộ (điền cache)", width="stretch", key="btn_run_all"):
        st.session_state.run_all = True
        st.rerun()

    # Bấm là tự ngắt lượt chạy đang dở; chỉ cần xoá cờ để lượt sau không dịch tiếp.
    if st.button("Dừng dịch", width="stretch", key="btn_stop"):
        st.session_state.run_all = False

    if st.button("Reset phiên đọc", width="stretch"):
        st.session_state.runner = None
        st.session_state.base_runner = None
        st.session_state.history = []
        st.session_state.locks = {}
        if "page_idx" in st.session_state:
            del st.session_state.page_idx
        if "sel_page" in st.session_state:
            del st.session_state.sel_page
        st.rerun()

    st.divider()


runner, base_runner = st.session_state.runner, st.session_state.base_runner
mode_key = "live" if mode.startswith("Remote") else "local"
# Chương benchmark chỉ chấm phát hiện hồi tưởng (Tier 1-3, chạy trước bước dịch): không cần gọi mô hình.
detect_only = chapter_choice.startswith("Benchmark")
if detect_only:
    translator = st.session_state.setdefault("detect_translator", MockTranslator())
else:
    try:
        translator = get_translator(mode_key, use_cache)
    except RuntimeError as e:  # thiếu cấu hình mô hình: báo rõ, không giả lập
        st.error(f"Không dùng được mô hình đã chọn: {e}")
        st.stop()
cfg = (str(ann_path), "ledger", k, grace, timeline_gate, theta, id(translator))
if runner is None or base_runner is None or runner._cfg != cfg:
    runner = make_runner(translator, "ledger", k, grace, timeline_gate, theta, ann_path)
    base_runner = make_runner(translator, "none", k, grace, timeline_gate, theta, ann_path)
    # Re-apply reader locks (chỉ có nghĩa với lần chạy có ledger)
    for (spk, adr, sc), (s_p, t_p) in st.session_state.locks.items():
        runner.lock_pair(spk, adr, s_p, t_p, time_scope=sc)
    st.session_state.runner, st.session_state.base_runner = runner, base_runner

# Dựng runner trước để biểu mẫu khóa có thực thể ngay lần tải đầu.
with st.sidebar:
    if detect_only:
        st.caption("Chương benchmark: chỉ chạy phát hiện hồi tưởng, không gọi mô hình dịch.")
    else:
        st.caption(f"Chạy cả bộ ≈ {2 * len(runner.sequence)} lần gọi mô hình "
                   "(có ledger + không ledger; câu trả lời đã cache thì không gọi lại).")
    # Expander: Khóa xưng hô (reader lock)
    with st.expander("Khoá xưng hô (reader lock)"):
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
        "**Minh bạch:** chữ, hộp thoại và người nói/người nghe lấy từ annotation đã kiểm tra "
        "(không chạy OCR hay mô hình nhận diện); bản dịch do mô hình thật tạo ra. "
        "Chi tiết: `docs/mvp_finetune_log.md`.")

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
    if st.button("Trang trước", disabled=cur_idx == 0, width="stretch", key="btn_prev"):
        st.session_state.page_idx = st.session_state.sel_page = seq[cur_idx - 1]  # the keyed selectbox keeps its own state
        st.rerun()
with c_next:
    if st.button("Trang sau", disabled=cur_idx >= len(seq) - 1, width="stretch", key="btn_next"):
        st.session_state.page_idx = st.session_state.sel_page = seq[cur_idx + 1]  # the keyed selectbox keeps its own state
        st.rerun()
with c_sel:
    st.selectbox("Trang", seq, index=cur_idx,
                 format_func=lambda p: f"{p} — {runner.page_by_id[p].source_title[:38]}",
                 on_change=lambda: setattr(
                     st.session_state, "page_idx",
                     st.session_state.get("sel_page", seq[0])),
                 key="sel_page")
page_id = st.session_state.page_idx
page = runner.page_by_id[page_id]
translate_clicked = st.button("Dịch trang này", type="primary", key="btn_translate",
                              disabled=page_id in runner.results)

# Chỉ gọi mô hình khi người đọc bấm Dịch (hoặc Chạy cả bộ), hoặc để phát lại phần đã dịch trước đó
# (runner dựng lại sau khi đổi cấu hình). Chưa dịch thì xem trước trang gốc.
history_max = max((seq.index(p) for p in st.session_state.history if p in seq), default=-1)
if not (translate_clicked or st.session_state.run_all or seq.index(page_id) <= history_max):
    left, right = st.columns([1.05, 1])
    with left:
        try:
            st.image(open_page_image(IMG_DIR, page), caption=f"{page.page_id} — trang gốc",
                     width="stretch")
        except FileNotFoundError:
            st.warning(f"Không thấy ảnh {page.image_file}")
    with right:
        st.markdown(f"**{page.source_title}**")
        for b in page.bubbles:
            st.markdown(b.text_ja)
        st.caption("Bấm **Dịch trang này** để dịch (các trang trước đó cũng được dịch theo thứ tự để giữ ngữ cảnh).")
    st.stop()

# Xử lý tuần tự tới trang được chọn (đảm bảo ngữ cảnh tích lũy đúng thứ tự); mỗi trang chạy
# cả lần có ledger lẫn lần không ledger, cùng một mô hình thật.
upto = len(seq) - 1 if st.session_state.run_all else max(seq.index(page_id), history_max)
todo = [pid for pid in seq[:upto + 1] if pid not in runner.results]
progress = st.progress(0.0, text="Đang dịch...") if len(todo) > 1 else None
working = st.empty()
try:
    for i, pid in enumerate(todo):
        # Mỗi trang chạy trong luồng riêng; tick là lời gọi UI giúp Streamlit ngắt được khi bấm Dừng dịch.
        run_cancellable(lambda: (runner.process_page(pid), base_runner.process_page(pid)),
                        lambda s, pid=pid: working.caption(f"Đang dịch {pid}… {s:.0f}s (bấm Dừng dịch để huỷ)"))
        if pid not in st.session_state.history:
            st.session_state.history.append(pid)
        if progress:
            progress.progress((i + 1) / len(todo), text=f"Đã dịch {i + 1}/{len(todo)} trang ({pid})")
except Exception as e:  # noqa: BLE001 — lỗi mô hình/mạng: bỏ runner dở dang, lần sau phát lại từ cache
    st.session_state.runner = st.session_state.base_runner = None
    st.session_state.run_all = False
    st.error(f"Lỗi khi dịch trang {pid}: {e}")
    st.stop()
except BaseException:  # bấm Dừng dịch / đổi cài đặt giữa chừng: trang dở dang bị huỷ cùng file cache của nó
    st.session_state.runner = st.session_state.base_runner = None
    st.session_state.run_all = False
    raise
working.empty()
st.session_state.run_all = False
if progress:
    progress.empty()

result = runner.results[page_id]
base_result = base_runner.results[page_id]
prefetched = runner.prefetch(page_id)

tabs = st.tabs(["Đọc truyện", "Bốn tầng ngữ cảnh", "C0 vs C1", "Số liệu"])

# ----------------------------- Tab đọc truyện ---------------------------------
with tabs[0]:
    badge_map = {
        "present": "present",
        "flashback": "flashback",
        "return": "return to present",
    }
    badge_text = badge_map.get(result.scene_label, result.scene_label)
    if not ledger_on:
        st.warning("Đang xem lần chạy **KHÔNG có ledger** — cùng mô hình thật, nhưng mỗi câu được dịch khi "
                   "không biết ai nói với ai, hiện tại hay hồi tưởng, và không có ngữ cảnh các trang trước.")
    elif result.scene_label == "flashback":
        st.caption(f"Cảnh hiện tại: **{badge_text}** — Ngữ cảnh DRPG đã đóng băng (không ghi đè quan hệ hiện tại).")
    elif result.scene_label == "return":
        st.caption(f"Cảnh hiện tại: **{badge_text}** — Thoát hồi tưởng, khôi phục sổ hiện tại và xả bộ đệm hồi tưởng.")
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
            font = ImageFont.load_default(size=22)
            for b in page.bubbles:
                color = speaker_colors.get(
                    next((a.speaker for a in result.speakers
                          if a.bubble_id == b.bubble_id), None), "#555555")
                draw.rectangle([b.x, b.y, b.x + b.w, b.y + b.h], outline=color, width=3)
                tag = str(order_index.get(b.bubble_id, "?"))
                xr = b.x + b.w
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
        base_trans = {t.bubble_id: t for t in base_result.translations}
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
            pair_text = d.pair_text() if d and d.pair else "—"
            src_text = f", nguồn: {d.source}" if d and d.source else ""
            if ledger_on:
                st.markdown(f"**{i}. {spk_vi} → {adr_vi} · Cặp: `{pair_text}`{src_text}**")
            else:
                st.markdown(f"**{i}.**")
            st.caption(b.text_ja)
            if not ledger_on:
                bt = base_trans.get(bid)
                display_line = bt.vi_c1 if bt else "…"
            else:
                display_line = t.display_line if t and hasattr(t, "display_line") else (t.vi_c1 if t else "…")
            if not detect_only:
                st.markdown(display_line)
            if ledger_on and not detect_only and g and (g.warnings or not g.ok):
                st.caption("Guardrail: " + (" · ".join(g.warnings) or "không đạt"))
        if prefetched:
            st.caption(f"Prefetch: đã nạp trước Tier 1–2 cho trang **{prefetched}** "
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
    st.markdown("**Tệp tóm tắt dài hạn** (nén từ các đơn vị bị đẩy ra FIFO; tóm tắt trích xuất theo quy tắc, "
                "không dùng LLM):")
    st.caption(runner.tier4.summary or "(chưa có — chưa từng đầy FIFO)")
    st.markdown("**Gói ngữ cảnh đưa vào prompt dịch** (trang này):")
    st.code(pack.render_prompt_block() if pack else "", language="markdown")

# ----------------------------- Tab C0/C1 ---------------------------------------
with tabs[2]:
    st.caption("Cả hai cột đều là bản dịch thật của cùng một mô hình. C1 = có ledger + ngữ cảnh 4 tầng; "
            "C0 = lần chạy riêng không có ledger, không biết người nói/người nghe/thời điểm.")
    rows = []
    c0_by_bid = {t.bubble_id: t for t in base_result.translations}
    for bid in result.order:
        b = next(x for x in page.bubbles if x.bubble_id == bid)
        t = next((x for x in result.translations if x.bubble_id == bid), None)
        if not t:
            continue
        c0 = c0_by_bid.get(bid)
        c0_line = c0.vi_c1 if c0 else ""
        toks = result.pronoun_tokens.get(bid)
        diff = "lệch" if c0_line != t.vi_c1 else ""
        rows.append({"bóng": bid, "Nhật": b.text_ja[:40], "C1 (có ledger)": t.vi_c1,
                     "C0 (không ledger)": c0_line, "cặp chốt": " / ".join(toks) if toks else "—",
                     "khác biệt": diff})
    st.dataframe(rows, width="stretch", hide_index=True)
    n_tok = sum(1 for r_ in result.translations
                if result.pronoun_tokens.get(r_.bubble_id))
    st.caption(f"{n_tok}/{len(result.translations)} bóng có cặp xưng hô chốt từ DRPG "
               "trên trang này; các bóng còn lại là dẫn chuyện/độc thoại không có người nghe.")

# ----------------------------- Tab số liệu -------------------------------------
with tabs[3]:
    st.subheader("Số liệu lũy kế toàn phiên")
    st.caption(("Chương benchmark: không dịch, chỉ phát hiện hồi tưởng" if detect_only else f"Mô hình: {mode}")
               + f" · các trang đã xử lý: {len(runner.results)}/{len(runner.sequence)}. "
               "Số liệu chỉ có giá trị cho cấu hình vừa chạy.")
    if isinstance(translator, CachingTranslator):
        st.caption(f"Cache: {translator.calls} lần gọi mô hình mới · {translator.hits} lần lấy từ cache (phiên này).")

    if chapter_choice.startswith("OpenMantra"):
        st.markdown("#### Xưng hô: có ledger vs không ledger (nhãn đã kiểm tra, người nói = oracle)")
        gold_pages, names = openmantra_gold()
        scores = {}
        for label, rn in (("Có ledger", runner), ("Không ledger", base_runner)):
            out = {t.bubble_id: t.vi_c1 for r in rn.results.values() for t in r.translations}
            scores[label] = score_address(out, gold_pages, names)

        def pct(rate: dict) -> str:
            return f"{rate['accuracy'] * 100:.1f}% (n={rate['n']})" if rate.get("n") else "—"
        rows = []
        for metric, get in (
                ("Địa chỉ đúng — tất cả", lambda sc: sc["address_accuracy"]["all"]),
                ("Địa chỉ đúng — cần ngữ cảnh", lambda sc: sc["address_accuracy"]["needs_context"]),
                ("Địa chỉ đúng — không cần ngữ cảnh", lambda sc: sc["address_accuracy"]["no_context"]),
                ("Tự xưng đúng — tất cả", lambda sc: sc["self_accuracy"]["all"]),
                ("Nhất quán theo cặp người nói→người nghe", lambda sc: sc["consistency"]),
                ("Giữ đúng tên riêng", lambda sc: sc["names_kept"])):
            rows.append({"chỉ số": metric, **{label: pct(get(sc)) for label, sc in scores.items()}})
        st.dataframe(rows, width="stretch", hide_index=True)
        st.caption(f"Chấm trên {scores['Có ledger']['rows_scored']} dòng đã kiểm tra thuộc các trang đã dịch. "
                   "Bảng nhân vật trong dataset/openmantra/characters.json do AI soạn từ cốt truyện, chưa "
                   "độc lập với người gán nhãn (xem README).")
        with st.expander("Dữ liệu thô", expanded=False):
            st.json(scores)
    else:
        summary = summarize_run(runner, {})
        fb = summary["flashback_detection"]
        st.markdown("#### Phát hiện hồi tưởng (nhãn is_flashback đã kiểm tra)")
        c1, c2, c3 = st.columns(3)
        c1.metric("Flashback F1", f"{fb['f1'] * 100:.0f}%", f"P {fb['precision'] * 100:.0f}% · R {fb['recall'] * 100:.0f}%")
        c2.metric("TP / FP / FN", f"{fb['tp']} / {fb['fp']} / {fb['fn']}")
        kt = summary["kendall_tau"]
        c3.metric("Kendall τ (Tier 1, trung bình)", f"{kt['mean_ours']:+.3f}",
                  f"baseline naive {kt['mean_naive_baseline']:+.3f}")
        lat = summary["latency_ms"]["total_ms"]
        st.caption(f"Latency/trang p50/p95: {lat['p50']:.0f}/{lat['p95']:.0f} ms (gồm cả thời gian gọi mô hình "
                   "ở lần đầu; lần lấy từ cache gần như bằng 0).")
        st.caption("Bộ Manga109 chưa có người nói và bảng nhân vật, nên phần này đo hồi tưởng, không đo xưng hô. "
                   "Việc bóng nào là dẫn chuyện lấy từ nhãn người gán (oracle), chưa tự phát hiện.")
        with st.expander("Dữ liệu thô", expanded=False):
            st.json(summary)
