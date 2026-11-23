"""Streamlit UI — demo MVP "Smart Manga Reading Assistant" (Plan C).

Chạy:  streamlit run src/app.py
Mọi bản dịch đều do mô hình thật tạo ra (không có chế độ offline/giả lập):
  - Remote API: cần .env với MVP_API_BASE / MVP_API_KEY / MVP_API_MODEL.
  - Local model: qua Local AI Gateway (python3 -m src.localai), xem official docs/local_ai_guide.md.
Mỗi trang được dịch hai lần: có ledger (đầy đủ ngữ cảnh) và không có ledger (baseline thật,
address_mode="none"). Câu trả lời của mô hình được lưu cache trên đĩa (results/cache).
Người nói/người nghe lấy từ nhãn đã kiểm tra (oracle) và chữ/hộp thoại từ annotation (không chạy OCR).
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys

# Đảm bảo import được src khi chạy từ bất kỳ thư mục nào
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import altair as alt
import pandas as pd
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
from src import pair_history

IMG_DIR = ROOT / "dataset"
CACHE_DIR = ROOT / "results" / "cache"
CACHE_BACKUP_DIR = ROOT / "results" / "cache_backup"  # câu trả lời cũ bị thay khi dịch lại
load_dotenv(ROOT / ".env")

st.set_page_config(page_title="MVP — Manga Ja→Vi 4 tầng", layout="wide")


# ----------------------------- Hiển thị (chỉ trình bày, không đổi logic) -----------------------------
# Nguồn của cặp xưng hô, đúng thứ tự Thuật toán 2B. Màu là thang kim loại trong .streamlit/config.toml:
# càng sáng càng chắc. Cột cuối là mã màu vẽ trên ảnh trang và đồ thị sổ xưng hô.
SOURCE_STYLE = {
    "locked": ("green", "1 · người đọc khóa", "#E9E4D8"),
    "ledger": ("blue", "2 · theo sổ", "#D2BC92"),
    "inferred": ("violet", "3 · suy luận", "#A88E68"),
    "neutral": ("red", "4 · trung tính, cần xem lại", "#E07A5F"),
}
SCENE_STYLE = {"present": ("gray", "Hiện tại"), "flashback": ("orange", "Hồi tưởng"),
               "return": ("green", "Trở về hiện tại")}
BRASS = "#C9A46A"


def source_kind(source: str | None) -> str | None:
    """Nguồn trong quyết định/DRPG -> một trong bốn bậc của Thuật toán 2B (seed, quan sát = theo sổ)."""
    if not source or source == "none":
        return None
    if source in SOURCE_STYLE:
        return source
    if "lock" in source:
        return "locked"
    if "infer" in source:
        return "inferred"
    return "ledger"


def source_badge(source: str | None) -> str:
    kind = source_kind(source)
    if not kind:
        return ""
    color, label, _ = SOURCE_STYLE[kind]
    return f":{color}-badge[{label}]"


def source_legend() -> str:
    return " ".join(f":{c}-badge[{label}]" for c, label, _ in SOURCE_STYLE.values())


@st.cache_resource(show_spinner=False)
def label_font(size: int):
    """Phông có dấu tiếng Việt để vẽ nhãn lên ảnh trang; máy không có thì dùng phông mặc định của Pillow."""
    from PIL import ImageFont
    for path in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Unicode.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def scene_timeline(seq: list, results: dict, page_by_id: dict, current: str | None, with_truth: bool):
    """Dải trang của chương: cảnh hệ thống gán cho từng trang, kèm nhãn người gán ở chương benchmark."""
    rows = []
    for i, pid in enumerate(seq, 1):
        r = results.get(pid)
        here = pid == current
        rows.append({"page": i, "page_id": pid, "row": "Hệ thống", "here": here,
                     "scene": SCENE_STYLE.get(r.scene_label, ("", r.scene_label))[1] if r else "Chưa xử lý"})
        if with_truth:
            rows.append({"page": i, "page_id": pid, "row": "Nhãn người gán", "here": here,
                         "scene": "Hồi tưởng" if page_by_id[pid].is_flashback_truth else "Hiện tại"})
    domain = ["Hiện tại", "Hồi tưởng", "Trở về hiện tại", "Chưa xử lý"]
    return alt.Chart(alt.Data(values=rows)).mark_rect(cornerRadius=2).encode(
        x=alt.X("page:O", title=None, axis=alt.Axis(labelAngle=0, ticks=False, domain=False,
                                                     labelExpr="datum.value % 5 == 0 || datum.value == 1 ? datum.label : ''")),
        y=alt.Y("row:N", title=None, sort=["Hệ thống", "Nhãn người gán"], axis=alt.Axis(ticks=False, domain=False)),
        color=alt.Color("scene:N", title=None, scale=alt.Scale(domain=domain, range=["#4A4A52", BRASS, "#E9E4D8", "#1C1C20"]),
                        legend=alt.Legend(orient="top", direction="horizontal")),
        stroke=alt.condition("datum.here", alt.value("#ECE9E2"), alt.value("#0B0B0C")),
        strokeWidth=alt.condition("datum.here", alt.value(2.5), alt.value(1.5)),
        tooltip=[alt.Tooltip("page_id:N", title="trang"), alt.Tooltip("row:N", title="dòng"),
                 alt.Tooltip("scene:N", title="cảnh")]).properties(height=alt.Step(26))


def ledger_dot(edges: list[dict], nodes: dict) -> str:
    """Sổ xưng hô dưới dạng đồ thị có hướng: mỗi mũi tên A → B mang cặp (A tự xưng – A gọi B)."""
    def name(n):
        return nodes[n].name_vi if n in nodes else str(n)

    def q(s):
        return '"' + str(s).replace('"', "'") + '"'
    out = ["digraph G {", 'bgcolor="transparent"; rankdir=LR; nodesep=0.4; ranksep=1.1;',
           'node [shape=box, style="rounded,filled", fillcolor="#17171A", color="#3A3A40", fontcolor="#ECE9E2", '
           'fontname="Helvetica", fontsize=13, margin="0.2,0.1"];',
           'edge [fontname="Helvetica", fontsize=11, arrowsize=0.7, penwidth=1.5];']
    for e in edges:
        color = SOURCE_STYLE[source_kind(e.get("source")) or "ledger"][2]
        style = "dashed" if e.get("time_scope") == "flashback" else "solid"
        label = f"{e.get('self') or '?'} – {e.get('target') or '?'}"
        out.append(f"{q(name(e['speaker']))} -> {q(name(e['addressee']))} "
                   f"[label={q(label)}, color={q(color)}, fontcolor={q(color)}, style={style}];")
    out.append("}")
    return "\n".join(out)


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
for key, default in (("runner", None), ("base_runner", None), ("history", []), ("locks", {}), ("locks_from", {}),
                     ("override_pending", None), ("override_view", None),
                     ("translator", None), ("run_all", False),
                     ("current_chapter", list(CHAPTERS.keys())[0])):
    if key not in st.session_state:
        st.session_state[key] = default


def get_translator(mode: str, use_cache: bool):
    """Mô hình thật (Remote API hoặc Local) — thiếu cấu hình thì báo lỗi rõ ràng, không giả lập."""
    env_sig = (
        (os.environ.get("MVP_API_BASE", ""), os.environ.get("MVP_API_KEY", ""),
         os.environ.get("MVP_API_MODEL", ""))
        if mode == "live" else
        (os.environ.get("LOCALAI_GATEWAY_URL", ""), os.environ.get("LOCALAI_GATEWAY_HOST", ""),
         os.environ.get("LOCALAI_GATEWAY_PORT", ""), os.environ.get("LOCALAI_MODEL", ""))
    )
    cfg = (mode, use_cache, env_sig)
    if st.session_state.get("translator_cfg") != cfg:
        translator = build_translator(mode)
        st.session_state.translator = CachingTranslator(translator, CACHE_DIR, CACHE_BACKUP_DIR) if use_cache else translator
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
        st.session_state.locks_from = {}
        st.session_state.override_pending = st.session_state.override_view = None
        st.session_state.runner = None
        st.session_state.base_runner = None

    st.divider()
    mode = st.radio("Mô hình dịch", ["Remote API (cần .env)", "Local model (Local AI gateway)"],
                    help="Cả hai đều là mô hình thật. Remote: MVP_API_* trong .env. "
                         "Local: python3 -m src.localai (official docs/local_ai_guide.md).")
    use_cache = st.checkbox("Cache câu trả lời của mô hình", value=True, key="cb_cache",
                            help="Lưu mỗi câu trả lời vào results/cache; chạy lại cùng ngữ cảnh thì không gọi lại mô hình.")
    st.divider()
    ledger_on = st.checkbox("Xem kết quả CÓ ledger", value=True, key="cb_ledger",
                            help="Cả hai lần chạy đều là mô hình thật. Bỏ chọn = xem lần chạy không có ledger "
                                 "(không biết ai nói với ai, thời điểm nào). Không làm mất tiến trình đọc.")
    timeline_gate = st.checkbox("Timeline gate (cô lập hồi tưởng)", value=True, key="cb_timeline_gate")
    st.caption("Tham số thuật toán")
    theta = st.slider("θ — ngưỡng tin cậy xưng hô", 0.5, 0.9, 0.7, step=0.05, key="slider_theta")
    k = st.slider("k — kích thước FIFO Tier 4 (đơn vị nội dung)", 4, 40, 12,
                  help="Chưa chốt giá trị tối ưu — tham số để quét thực nghiệm (proposal 4.4).")
    grace = st.slider("Số trang làm mượt trước khi thoát flashback", 1, 4, 2)

    st.divider()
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
        st.session_state.locks_from = {}
        st.session_state.override_pending = st.session_state.override_view = None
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
        start = st.session_state.locks_from.get((spk, adr, sc))  # khóa "từ trang này": các trang trước giữ nguyên
        runner.lock_pair(spk, adr, s_p, t_p, time_scope=sc, from_page=start if start in runner.sequence else None)
    st.session_state.runner, st.session_state.base_runner = runner, base_runner

# Dựng runner trước để biểu mẫu khóa có thực thể ngay lần tải đầu.
with st.sidebar:
    if detect_only:
        st.caption("Chương benchmark: chỉ chạy phát hiện hồi tưởng, không gọi mô hình dịch.")
    else:
        st.caption(f"Chạy cả bộ ≈ {2 * len(runner.sequence)} lần gọi mô hình "
                   "(có ledger + không ledger; câu trả lời đã cache thì không gọi lại).")
        with st.popover("Dịch lại cả bộ"):
            st.caption(f"Bỏ cache và dịch lại cả {len(runner.sequence)} trang "
                       f"≈ {2 * len(runner.sequence)} lần gọi mô hình.")
            if st.button("Xác nhận dịch lại cả bộ", key="btn_retranslate_all"):
                st.session_state.refresh_pages = set(runner.sequence)
                st.session_state.history = []
                st.session_state.run_all = True
                st.session_state.runner = st.session_state.base_runner = None
                st.rerun()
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
                for (s, a, sc), (sp, tp) in list(st.session_state.locks.items()):
                    start = st.session_state.locks_from.get((s, a, sc))
                    where = f", từ {start}" if start else ""
                    st.caption(f"- {s} → {a}: {sp} - {tp} ({sc}{where})")
                    if st.button("Bỏ khóa", key=f"btn_unlock_{s}_{a}_{sc}", width="stretch"):
                        st.session_state.locks.pop((s, a, sc), None)
                        st.session_state.locks_from.pop((s, a, sc), None)
                        st.session_state.runner = None  # dựng lại runner: cặp này về xưng hô hệ thống suy ra
                        st.rerun()
        else:
            st.caption("(Chưa có thực thể trong DRPG)")

    st.divider()
    st.markdown(
        "**Minh bạch:** chữ, hộp thoại và người nói/người nghe lấy từ annotation đã kiểm tra "
        "(không chạy OCR hay mô hình nhận diện); bản dịch do mô hình thật tạo ra. "
        "Chi tiết: `official docs/mvp_finetune_log.md`.")

st.title("Context that Remembers")
st.markdown("Quản lý ngữ cảnh khi dịch manga Nhật → Việt: **xưng hô có hướng** (A → B khác B → A) và "
            "**hồi tưởng** không làm lệch xưng hô của hiện tại.")
st.caption("Smart Manga Reading Assistant — MVP · Pipeline: :gray-badge[Tier 1 · thứ tự đọc] → "
           ":gray-badge[Tier 2 · người nói] → :orange-badge[Tier 3 · sổ xưng hô + hồi tưởng] → "
           ":gray-badge[Tier 4 · FIFO + tóm tắt] → :gray-badge[dịch] → :gray-badge[guardrails]")

# ----------------------------- Chọn trang -------------------------------------
seq = runner.sequence
if st.session_state.get("page_idx") not in seq:
    st.session_state.page_idx = seq[0]
cur_idx = seq.index(st.session_state.page_idx)
if st.session_state.get("sel_page") != st.session_state.page_idx:
    st.session_state.sel_page = st.session_state.page_idx  # đổi chương: bỏ nhãn trang cũ còn kẹt ở selectbox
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
history_max = max((seq.index(p) for p in st.session_state.history if p in seq), default=-1)
c_translate, c_retranslate, _ = st.columns([1.2, 1.2, 3])
with c_translate:
    translate_clicked = st.button("Dịch trang này", type="primary", key="btn_translate",
                                  disabled=page_id in runner.results)
with c_retranslate:
    # Bỏ câu trả lời đã cache của trang này, dịch lại từ đầu; các trang sau bị bỏ (ngữ cảnh đã đổi), bấm tới đâu dịch tới đó.
    if not detect_only and st.button("Dịch lại trang này", key="btn_retranslate",
                                     disabled=not (translate_clicked or st.session_state.run_all
                                                   or seq.index(page_id) <= history_max)):
        st.session_state.refresh_pages = {page_id}
        st.session_state.history = [p for p in st.session_state.history if seq.index(p) <= seq.index(page_id)]
        st.session_state.runner = st.session_state.base_runner = None
        st.rerun()

# Chỉ gọi mô hình khi người đọc bấm Dịch (hoặc Chạy cả bộ), hoặc để phát lại phần đã dịch trước đó
# (runner dựng lại sau khi đổi cấu hình). Chưa dịch thì xem trước trang gốc.
if not (translate_clicked or st.session_state.run_all or seq.index(page_id) <= history_max):
    left, right = st.columns([1.05, 1])
    with left:
        try:
            st.image(open_page_image(IMG_DIR, page), caption=f"{page.page_id} — trang gốc",
                     width="stretch")
        except FileNotFoundError:
            st.warning(f"Không thấy ảnh {page.image_file}")
    with right:
        st.markdown(f"**{page.source_title}** · {len(page.bubbles)} bóng thoại · :gray-badge[chưa dịch]")
        st.caption("Bấm **Dịch trang này** để dịch (các trang trước đó cũng được dịch theo thứ tự để giữ ngữ cảnh).")
        with st.container(height=720, border=False):
            for i, b in enumerate(page.bubbles, 1):
                with st.container(border=True):
                    st.markdown(f":gray[{i}.] {b.text_ja}")
    st.stop()

# Xử lý tuần tự tới trang được chọn (đảm bảo ngữ cảnh tích lũy đúng thứ tự); mỗi trang chạy
# cả lần có ledger lẫn lần không ledger, cùng một mô hình thật.
upto = len(seq) - 1 if st.session_state.run_all else max(seq.index(page_id), history_max)
todo = [pid for pid in seq[:upto + 1] if pid not in runner.results]
progress = st.progress(0.0, text="Đang dịch...") if len(todo) > 1 else None
working = st.empty()
refresh = st.session_state.pop("refresh_pages", set())  # lấy luôn cả khi không cache, để cờ không tồn đọng
if hasattr(translator, "refresh"):
    translator.refresh = refresh
    if isinstance(translator, CachingTranslator):
        translator.evict(refresh)  # cả các phiên bản cũ của trang (mọi ngữ cảnh) sang thư mục sao lưu, một thư mục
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
    st.session_state.override_pending = None
    st.error(f"Lỗi khi dịch trang {pid}: {e}")
    st.stop()
except BaseException:  # bấm Dừng dịch / đổi cài đặt giữa chừng: trang dở dang bị huỷ cùng file cache của nó
    st.session_state.runner = st.session_state.base_runner = None
    st.session_state.run_all = False
    st.session_state.override_pending = None
    raise
finally:
    if hasattr(translator, "refresh"):
        translator.refresh = set()
working.empty()
st.session_state.run_all = False
if progress:
    progress.empty()
if todo:
    st.rerun()  # vẽ lại với trạng thái mới: các nút phía trên được vẽ trước khi dịch nên còn trạng thái cũ

result = runner.results[page_id]
base_result = base_runner.results[page_id]
prefetched = runner.prefetch(page_id)

# ----------------------------- Đổi xưng hô trang này (khóa từ trang này, dịch lại đúng trang) -------------
# Cặp xưng hô gợi ý: (người nói tự xưng, người nói gọi người nghe).
PAIR_PRESETS = [("chị", "em"), ("em", "chị"), ("anh", "em"), ("em", "anh"), ("tớ", "cậu"), ("tao", "mày"),
                ("tôi", "bạn"), ("tôi", "anh"), ("tôi", "cô")]


def node_name(n: str) -> str:
    return runner.drpg.nodes[n].name_vi if n in runner.drpg.nodes else str(n)


def decision_for(res, spk: str, adr: str):
    return next((d for d in res.decisions if (d.speaker, d.addressee) == (spk, adr) and d.pair), None)


def apply_override(spk: str, adr: str, scope: str, self_p: str, target_p: str) -> None:
    """Khóa cặp mới từ trang này trở đi rồi dịch lại: các trang trước phát lại từ cache, chỉ trang này gọi model."""
    d0 = decision_for(result, spk, adr)
    st.session_state.override_pending = {
        "chapter": chapter_choice, "page_id": page_id, "speaker": spk, "listener": adr, "scope": scope,
        "before": {"pair": d0.pair_text() if d0 else "", "source": d0.source if d0 else "",
                   "lines": {t.bubble_id: t.vi_c1 for t in result.translations}},
        "new_pair": [self_p, target_p]}
    st.session_state.locks[(spk, adr, scope)] = (self_p, target_p)
    st.session_state.locks_from[(spk, adr, scope)] = page_id
    st.session_state.history = [p for p in st.session_state.history if seq.index(p) <= seq.index(page_id)]
    st.session_state.runner = st.session_state.base_runner = None
    st.rerun()


# Trang vừa được dịch lại với cặp mới: ghi vào lịch sử và giữ để so sánh Trước/Sau.
pending = st.session_state.override_pending
if pending and pending["page_id"] == page_id:
    d1 = decision_for(result, pending["speaker"], pending["listener"])
    st.session_state.override_view = pair_history.add({
        **{k: pending[k] for k in ("chapter", "page_id", "speaker", "listener", "scope", "before")},
        "after": {"pair": d1.pair_text() if d1 else " - ".join(pending["new_pair"]), "source": d1.source if d1 else "",
                  "self": pending["new_pair"][0], "target": pending["new_pair"][1],
                  "lines": {t.bubble_id: t.vi_c1 for t in result.translations}}})
    st.session_state.override_pending = None


def override_panel() -> None:
    """Chọn cặp A -> B và cặp xưng hô mới, dịch lại đúng trang này, xem Trước/Sau và lịch sử của trang."""
    scope = "flashback" if result.scene_label == "flashback" else "present"
    pairs = {}
    for d in result.decisions:
        if d.speaker and d.addressee and d.speaker != "narrator" and d.pair and (d.speaker, d.addressee) not in pairs:
            pairs[(d.speaker, d.addressee)] = d
    if not pairs:
        st.caption("Trang này chưa có cặp người nói → người nghe nào để đổi.")
    else:
        st.caption("Mỗi cặp ghi là: người nói tự xưng – người nói gọi người nghe. Chỉ trang này và các trang sau "
                   "đổi theo; các trang trước giữ nguyên. Bản cũ vẫn nằm trong lịch sử để dùng lại.")
        spk, adr = st.selectbox(
            "Cặp A → B", list(pairs), key="ov_pair",
            format_func=lambda k: f"{node_name(k[0])} → {node_name(k[1])}  (đang dùng: {pairs[k].pair_text()})")
        options = [f"{a} – {b}" for a, b in PAIR_PRESETS] + ["Tự nhập"]
        choice = st.pills("Cặp xưng hô mới", options, key="ov_preset")
        new = None
        if choice == "Tự nhập":
            c1, c2 = st.columns(2)
            self_p = c1.text_input("Tự xưng", value="tôi", key="ov_self")
            target_p = c2.text_input("Gọi người nghe", value="bạn", key="ov_target")
            new = (self_p.strip(), target_p.strip()) if self_p.strip() and target_p.strip() else None
        elif choice:
            new = PAIR_PRESETS[options.index(choice)]
        same = new is not None and " - ".join(new) == pairs[(spk, adr)].pair_text()
        if st.button("Dịch lại trang này với cặp mới", type="primary", key="btn_pair_override",
                     disabled=new is None or same, width="stretch"):
            apply_override(spk, adr, scope, new[0], new[1])
        if (spk, adr, scope) in st.session_state.locks:
            start = st.session_state.locks_from.get((spk, adr, scope))
            where = f"từ trang {seq.index(start) + 1}" if start in seq else "cả chương"
            st.caption(f"Đang khóa {' - '.join(st.session_state.locks[(spk, adr, scope)])} ({where}).")
            if st.button("Bỏ khóa, về như hệ thống suy ra", key="btn_pair_revert", width="stretch"):
                st.session_state.locks.pop((spk, adr, scope), None)
                st.session_state.locks_from.pop((spk, adr, scope), None)
                st.session_state.override_view = None
                st.session_state.history = [p for p in st.session_state.history if seq.index(p) <= seq.index(page_id)]
                st.session_state.runner = st.session_state.base_runner = None
                st.rerun()

    view = st.session_state.override_view
    if view and view.get("page_id") == page_id:
        changed = pair_history.changed_lines(view)
        st.markdown(f"**Trước → Sau** · {node_name(view['speaker'])} → {node_name(view['listener'])}: "
                    f"`{view['before']['pair']}` → `{view['after']['pair']}` · "
                    f"{len(changed)}/{len(view['after']['lines'])} câu đổi")
        text_ja = {b.bubble_id: b.text_ja for b in page.bubbles}
        if changed:
            st.dataframe([{"bóng": bid, "Nhật": text_ja.get(bid, "")[:40], "Trước": before, "Sau": after}
                          for bid, before, after in changed], width="stretch", hide_index=True)
        else:
            st.caption("Không câu nào đổi: model giữ nguyên bản dịch với cặp mới.")

    past = pair_history.for_page(chapter_choice, page_id)
    if past:
        st.markdown(f"**Lịch sử trang này** ({len(past)})")
        for i, e in enumerate(past[:6]):
            n = len(pair_history.changed_lines(e))
            c1, c2 = st.columns([3, 1])
            c1.caption(f"{e['at'][5:16]} · {node_name(e['speaker'])} → {node_name(e['listener'])}: "
                       f"{e['before']['pair']} → {e['after']['pair']} · {n} câu đổi")
            if c2.button("Dùng lại", key=f"btn_pair_reuse_{i}", width="stretch",
                         help="Áp dụng lại cặp này từ trang này; bản dịch đã có thì lấy từ cache, không gọi model."):
                apply_override(e["speaker"], e["listener"], e["scope"], e["after"]["self"], e["after"]["target"])

# Mỗi tầng làm gì trên trang này: một hàng thẻ ngay trên các tab.
scene_color, scene_name = SCENE_STYLE.get(result.scene_label, ("gray", result.scene_label))
fb_now = result.flashback_score
kinds = [source_kind(d.source) for d in result.decisions]
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Tier 1 · thứ tự đọc", f"τ {result.tau:+.2f}", border=True,
          help="Kendall τ so với thứ tự người gán (1 = khớp hoàn toàn).")
m2.metric("Tier 2 · người nói", f"{sum(1 for a in result.speakers if a.speaker)}/{len(result.speakers)}",
          border=True, help="Số bóng đã biết người nói / tổng số bóng (người nói lấy từ nhãn đã kiểm tra).")
m3.metric("Tier 3 · cảnh", scene_name, f"điểm {fb_now.score} / ngưỡng 3" if fb_now else None,
          delta_color="off", delta_arrow="off", border=True)
m4.metric("Tier 4 · FIFO", f"{len(runner.tier4.buffer)}/{runner.k}", border=True,
          help="Đơn vị nội dung giữ nguyên văn; phần bị đẩy ra được nén vào tóm tắt.")
if detect_only:
    m5.metric("Nhãn người gán", "Hồi tưởng" if page.is_flashback_truth else "Hiện tại", border=True,
              help="Nhãn is_flashback nhóm đã kiểm tra; chỉ dùng để chấm, pipeline không đọc.")
elif ledger_on:
    m5.metric("Xưng hô trang này", f"{kinds.count('locked') + kinds.count('ledger')} theo sổ",
              f"{kinds.count('neutral')} cần xem lại", delta_color="off", delta_arrow="off", border=True,
              help=f"Theo sổ = khóa + tra sổ; suy luận: {kinds.count('inferred')}; "
                   "cần xem lại = cặp trung tính kèm [Needs Review].")
else:
    m5.metric("Xưng hô trang này", "không sổ", border=True)

tabs = st.tabs(["Đọc truyện", "Bốn tầng ngữ cảnh", "C0 vs C1", "Số liệu"])

# ----------------------------- Tab đọc truyện ---------------------------------
with tabs[0]:
    if not ledger_on:
        st.warning("Đang xem lần chạy **KHÔNG có ledger** — cùng mô hình thật, nhưng mỗi câu được dịch khi "
                   "không biết ai nói với ai, hiện tại hay hồi tưởng, và không có ngữ cảnh các trang trước.")
    elif result.scene_label == "flashback":
        st.caption(f"Cảnh: :{scene_color}-badge[{scene_name}] Ngữ cảnh DRPG đã đóng băng: trang này dùng sổ tạm "
                   "của hồi tưởng, không ghi đè quan hệ hiện tại.")
    elif result.scene_label == "return":
        st.caption(f"Cảnh: :{scene_color}-badge[{scene_name}] Thoát hồi tưởng, khôi phục sổ hiện tại và xả bộ "
                   "đệm hồi tưởng.")
    else:
        st.caption(f"Cảnh: :{scene_color}-badge[{scene_name}]")

    if ledger_on and result.flashback_score:
        fb_s = result.flashback_score
        sigs = ", ".join(f"{name} ({val:+d})" for name, val in fb_s.signals) or "không có tín hiệu"
        st.caption(f"Flashback score ({fb_s.kind}): **{fb_s.score}** (kích hoạt: {fb_s.fired}) · Tín hiệu: `{sigs}`")
    # Dải trang chỉ hiện khi chương có hồi tưởng để xem (chương benchmark, hoặc đã có trang không phải hiện tại).
    if ledger_on and (detect_only or any(r_.scene_label != "present" for r_ in runner.results.values())):
        st.altair_chart(scene_timeline(seq, runner.results, runner.page_by_id, page_id, detect_only), width="stretch")

    left, right = st.columns([1.05, 1])
    with left:
        try:
            from PIL import ImageDraw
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
            # Cỡ chữ theo bề rộng ảnh để nhãn còn đọc được khi ảnh thu nhỏ trên màn hình.
            unit = max(16, img.width // 40)
            num_font, tag_font = label_font(unit), label_font(unit - 2)
            decision_by_bid = {d.bubble_id: d for d in result.decisions}
            for b in page.bubbles:
                color = speaker_colors.get(
                    next((a.speaker for a in result.speakers
                          if a.bubble_id == b.bubble_id), None), "#555555")
                draw.rectangle([b.x, b.y, b.x + b.w, b.y + b.h], outline=color, width=3)
                # Thứ tự đọc: chấm tròn màu người nói ở góc phải trên của hộp.
                tag = str(order_index.get(b.bubble_id, "?"))
                rad = unit * 0.7
                cx, cy = b.x + b.w - rad, b.y + rad
                draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=color)
                draw.text((cx, cy), tag, fill="#FFFFFF", font=num_font, anchor="mm")
                # Cặp xưng hô của bóng (lần chạy có ledger): nhãn tối, màu theo nguồn của cặp.
                d = decision_by_bid.get(b.bubble_id)
                if ledger_on and not detect_only and d and d.pair:
                    ink = SOURCE_STYLE[source_kind(d.source) or "ledger"][2]
                    text = d.pair_text()
                    pad, bar = unit * 0.35, unit * 0.22
                    w_, h_ = draw.textlength(text, font=tag_font) + bar + 2 * pad, unit + pad
                    x0 = min(max(b.x, 0), img.width - w_)
                    y0 = b.y - h_ - 4 if b.y - h_ - 4 >= 0 else min(b.y + b.h + 4, img.height - h_)
                    draw.rounded_rectangle([x0, y0, x0 + w_, y0 + h_], radius=unit * 0.25, fill="#0B0B0C")
                    draw.rectangle([x0, y0, x0 + bar, y0 + h_], fill=ink)
                    draw.text((x0 + bar + pad, y0 + h_ / 2), text, fill=ink, font=tag_font, anchor="lm")
            if ledger_on and result.scene_label == "flashback":
                draw.rectangle([0, 0, img.width - 1, img.height - 1], outline=BRASS, width=max(6, img.width // 90))
            st.image(img, caption=f"{page.page_id} — số thứ tự = thứ tự đọc Tier 1 "
                                  f"(màu = người nói)", width="stretch")
            if ledger_on and not detect_only:
                st.caption("Nhãn trên tranh = cặp xưng hô của bóng (tự xưng – gọi người nghe), màu theo nguồn: "
                           + source_legend())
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
        if ledger_on and not detect_only:
            with st.expander("Đổi xưng hô trang này và so sánh",
                             expanded=(st.session_state.override_view or {}).get("page_id") == page_id):
                override_panel()
        lines_box = st.container(height=700, border=False)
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
            card = lines_box.container(border=True)
            if ledger_on:
                kind = source_kind(d.source) if d else None
                pair_badge = f":{SOURCE_STYLE[kind][0]}-badge[{pair_text}]" if kind and d.pair else f"`{pair_text}`"
                label = f" :gray[{SOURCE_STYLE[kind][1]}]" if kind else ""
                card.markdown(f"**{i}.** {spk_vi} → {adr_vi} · {pair_badge}{label}")
            else:
                card.markdown(f"**{i}.**")
            card.caption(b.text_ja)
            if not ledger_on:
                bt = base_trans.get(bid)
                display_line = bt.vi_c1 if bt else "…"
            else:
                display_line = t.display_line if t and hasattr(t, "display_line") else (t.vi_c1 if t else "…")
            if not detect_only:
                card.markdown(display_line)
            # Cùng câu ở lần chạy không ledger, chỉ hiện khi khác, để thấy ngay ledger đổi được gì.
            bt = base_trans.get(bid)
            if ledger_on and not detect_only and t and bt and bt.vi_c1 != t.vi_c1:
                card.caption(f"Không ledger: {bt.vi_c1}")
            if ledger_on and not detect_only and g and (g.warnings or not g.ok):
                card.caption("Guardrail: " + (" · ".join(g.warnings) or "không đạt"))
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
    if lv["active"]:
        st.graphviz_chart(ledger_dot(lv["active"], runner.drpg.nodes), width="stretch")
        st.caption("Mỗi mũi tên A → B là một chiều xưng hô (A tự xưng – A gọi B); chiều ngược lại là một mũi tên "
                   "riêng, không tự suy ra. Nét đứt = cạnh của hồi tưởng. " + source_legend())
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
    n_tok = sum(1 for r_ in result.translations
                if result.pronoun_tokens.get(r_.bubble_id))
    if rows:
        n_diff = sum(1 for r_ in rows if r_["khác biệt"])
        c_a, c_b = st.columns(2)
        c_a.metric("Câu khác nhau giữa C0 và C1", f"{n_diff}/{len(rows)}", border=True)
        c_b.metric("Bóng có cặp xưng hô chốt từ DRPG", f"{n_tok}/{len(result.translations)}", border=True)
        # Tô dòng mà ledger làm đổi bản dịch.
        table = pd.DataFrame(rows).style.apply(
            lambda r_: ["background-color: rgba(201, 164, 106, 0.16)" if r_["khác biệt"] else "" for _ in r_], axis=1)
        st.dataframe(table, width="stretch", hide_index=True,
                     column_config={"Nhật": st.column_config.TextColumn(width="medium"),
                                    "C1 (có ledger)": st.column_config.TextColumn(width="large"),
                                    "C0 (không ledger)": st.column_config.TextColumn(width="large")})
    else:
        st.dataframe(rows, width="stretch", hide_index=True)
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
        metrics = (
            ("Địa chỉ đúng — tất cả", lambda sc: sc["address_accuracy"]["all"]),
            ("Địa chỉ đúng — cần ngữ cảnh", lambda sc: sc["address_accuracy"]["needs_context"]),
            ("Địa chỉ đúng — không cần ngữ cảnh", lambda sc: sc["address_accuracy"]["no_context"]),
            ("Tự xưng đúng — tất cả", lambda sc: sc["self_accuracy"]["all"]),
            ("Nhất quán theo cặp người nói→người nghe", lambda sc: sc["consistency"]),
            ("Giữ đúng tên riêng", lambda sc: sc["names_kept"]))

        # Ba con số chính: lần có ledger, kèm chênh lệch so với lần không ledger.
        for col, (metric, get) in zip(st.columns(3), (metrics[1], metrics[0], metrics[5])):
            on, off = get(scores["Có ledger"]), get(scores["Không ledger"])
            if on.get("n"):
                diff = f"{(on['accuracy'] - off['accuracy']) * 100:+.1f} điểm so với không ledger" if off.get("n") else None
                col.metric(metric, f"{on['accuracy'] * 100:.1f}%", diff, border=True, help=f"n = {on['n']} dòng")
            else:
                col.metric(metric, "—", border=True)

        bars = [{"metric": metric, "run": label, "pct": round(get(sc)["accuracy"] * 100, 1)}
                for metric, get in metrics for label, sc in scores.items() if get(sc).get("n")]
        if bars:
            enc = dict(y=alt.Y("metric:N", title=None, sort=[m for m, _ in metrics], axis=alt.Axis(labelLimit=320)),
                       yOffset=alt.YOffset("run:N", sort=["Có ledger", "Không ledger"]),
                       x=alt.X("pct:Q", title="% đúng", scale=alt.Scale(domain=[0, 100])))
            bar = alt.Chart(alt.Data(values=bars)).mark_bar(cornerRadiusEnd=3).encode(
                color=alt.Color("run:N", title=None, scale=alt.Scale(domain=["Có ledger", "Không ledger"],
                                                                      range=[BRASS, "#55524D"]),
                                legend=alt.Legend(orient="top")),
                tooltip=["metric:N", "run:N", "pct:Q"], **enc)
            text = alt.Chart(alt.Data(values=bars)).mark_text(align="left", dx=4, fontSize=11, color="#ECE9E2").encode(
                text=alt.Text("pct:Q", format=".1f"), **enc)
            st.altair_chart(bar + text, width="stretch", height=56 * len(metrics) + 70)
        rows = []
        for metric, get in metrics:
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
        c1.metric("Flashback F1", f"{fb['f1'] * 100:.0f}%", f"P {fb['precision'] * 100:.0f}% · R {fb['recall'] * 100:.0f}%",
                  delta_color="off", delta_arrow="off", border=True)
        c2.metric("TP / FP / FN", f"{fb['tp']} / {fb['fp']} / {fb['fn']}", border=True)
        kt = summary["kendall_tau"]
        c3.metric("Kendall τ (Tier 1, trung bình)", f"{kt['mean_ours']:+.3f}",
                  f"baseline naive {kt['mean_naive_baseline']:+.3f}", delta_color="off", delta_arrow="off", border=True)
        st.markdown("**Từng trang: hệ thống chấm và nhãn người gán**")
        st.altair_chart(scene_timeline(seq, runner.results, runner.page_by_id, page_id, True), width="stretch")
        lat = summary["latency_ms"]["total_ms"]
        st.caption(f"Latency/trang p50/p95: {lat['p50']:.0f}/{lat['p95']:.0f} ms (gồm cả thời gian gọi mô hình "
                   "ở lần đầu; lần lấy từ cache gần như bằng 0).")
        st.caption("Bộ Manga109 chưa có người nói và bảng nhân vật, nên phần này đo hồi tưởng, không đo xưng hô. "
                   "Việc bóng nào là dẫn chuyện lấy từ nhãn người gán (oracle), chưa tự phát hiện.")
        with st.expander("Dữ liệu thô", expanded=False):
            st.json(summary)
