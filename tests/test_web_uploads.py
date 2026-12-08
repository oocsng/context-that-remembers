"""Uploaded pages become a series. Fake OCR and fake speaker proposals: no sidecar, no model, no network."""
import io
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import requests
from PIL import Image

from src.mt.speakers import Proposal
from src.mt.translate_api import ApiTranslator
from src.web import uploads
from src.web.redraw_client import INSTALL_MSG, RedrawUnavailable
from src.web.series import build_registry
from src.web.session import JobBusy, Session
from tests.conftest import MANGA109, StubTranslator
from tests.test_web_api import wait_job


def image(fmt="PNG", size=(300, 400)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, fmt)
    return buf.getvalue()


def region(rid, ja, x=10.4, kind="bubble"):
    return {"id": rid, "kind": kind, "box": {"x": x, "y": 20.6, "w": 50, "h": 80}, "members": [],
            "score": 0.9, "order": int(rid[1:]), "ja": ja}


def ocr_of(*pages):
    """Fake sidecar: the n-th call answers with the n-th list of regions."""
    todo = list(pages)
    return lambda data: {"width": 300, "height": 400, "regions": todo.pop(0)}


TWO_PAGES = ([region("r1", "おはよう", 200), region("r2", "ドン", kind="free"), region("r3", "")],
             [region("r1", "その後")])


def propose(pages, errors):
    roles = {"ドン": "sfx", "その後": "narration"}
    return [{r["id"]: Proposal("Aki", "Ren", roles.get(r["ja"], "dialogue")) if r["ja"] != "その後"
             else Proposal(None, None, "narration") for r in regions} for _, regions in pages]


@pytest.fixture
def updir(tmp_path, monkeypatch):
    path = tmp_path / "uploads"
    monkeypatch.setattr(uploads, "UPLOAD_DIR", path)
    monkeypatch.setattr(uploads, "sidecar_ocr", ocr_of(*TWO_PAGES))
    monkeypatch.setattr(uploads, "vision_propose", propose)
    return path


def post(client, files, title="", **kw):
    return client.post("/api/uploads", files=[("files", f) for f in files], data={"title": title}, **kw)


def wait_upload(client, timeout=30):
    end = time.monotonic() + timeout
    while client.get("/api/upload").json()["state"] == "running":
        assert time.monotonic() < end, "upload did not finish"
        time.sleep(0.02)


def upload(client, files=None, title="Truyện thử"):
    resp = post(client, files or [("b.png", image()), ("a.jpg", image("JPEG"))], title)
    assert resp.status_code == 200, resp.text
    wait_upload(client)
    return resp.json()["series_id"], client.get("/api/upload").json()


def saved(updir, sid):
    return json.loads((updir / sid / "series.json").read_text(encoding="utf-8"))


def files_in(updir):
    return sorted(p.relative_to(updir).as_posix() for p in updir.rglob("*")) if updir.exists() else []


def test_upload_creates_translatable_series(client, session, registry, updir):
    sid, job = upload(client)
    assert (job["kind"], job["state"], job["done"], job["total"], job["error"]) == ("upload", "done", 2, 2, None)
    entry = {s["id"]: s for s in client.get("/api/series").json()}[sid]
    assert (entry["group"], entry["pages"], entry["translatable"], entry["title"]) == ("Tải lên", 2, True, "Truyện thử")
    assert (entry["flashback_labels"], entry["address_gold"], entry["warning"]) == (False, False, None)
    assert entry["speakers"] == ["Aki"]
    assert sid not in registry  # the session works on its own copy

    data = saved(updir, sid)
    assert data["chapter_id"] == sid and data["sequence"] == ["p001", "p002"]
    first, second = data["pages"]
    assert first["image_file"].endswith(f"{sid}/p001.jpg")  # a.jpg sorts before b.png
    assert second["image_file"].endswith(f"{sid}/p002.png")
    assert first["image_size"] == {"w": 300, "h": 400, "width": 300, "height": 400}
    b = first["bubbles"][0]
    assert b["bbox"] == {"x": 200, "y": 21, "w": 50, "h": 80}
    assert (b["speaker"], b["addressee"], b["speaker_confidence"], b["speaker_source"], b["bubble_type"]) == (
        "Aki", "Ren", 0.75, "vision", "speech")
    n = second["bubbles"][0]
    assert (n["speaker"], n["speaker_confidence"], n["speaker_source"], n["bubble_type"]) == (None, 0.0, "upload", "narration")

    assert client.get(f"/api/series/{sid}/pages/p001/image").status_code == 200
    client.post(f"/api/series/{sid}/translate", json={})
    wait_job(client)
    assert client.get("/api/job").json()["state"] == "done"
    page = client.get(f"/api/series/{sid}/pages/p001").json()
    assert [s["source"] for s in page["tiers"]["speakers"]] == ["vision"]
    [narration] = client.get(f"/api/series/{sid}/pages/p002").json()["lines"]
    assert (narration["speaker"], narration["narration"]) == ("narrator", True)


def test_upload_drops_sfx_from_bubbles_but_keeps_region(client, updir):
    sid, _ = upload(client)
    page = saved(updir, sid)["pages"][0]
    assert [(r["id"], r["role"]) for r in page["regions"]] == [("r1", "dialogue"), ("r2", "sfx"), ("r3", "dialogue")]
    assert [b["bubble_id"] for b in page["bubbles"]] == ["r1"]  # r2 is sfx, r3 has no text


def test_upload_page_with_no_text(client, updir, monkeypatch):
    monkeypatch.setattr(uploads, "sidecar_ocr", ocr_of(TWO_PAGES[0], []))
    sid, job = upload(client)
    assert job["state"] == "done" and saved(updir, sid)["pages"][1]["bubbles"] == []
    client.post(f"/api/series/{sid}/translate", json={})
    wait_job(client)
    assert client.get("/api/job").json()["state"] == "done"
    assert client.get(f"/api/series/{sid}/pages/p002").json()["lines"] == []


@pytest.mark.parametrize("cache", [False, True])
def test_textless_page_costs_no_model_call_with_the_real_translator(make_session, updir, monkeypatch, cache):
    def no_network(*a, **kw):
        raise AssertionError("model called")
    monkeypatch.setattr(requests, "post", no_network)
    session = make_session(ApiTranslator(base="http://model.invalid", key="k", model="m"), cache=cache)
    job = session.start_upload("", uploads.validate([("a.png", image())]), ocr=ocr_of([]), propose=propose)
    session.wait()
    session.start_translate(job.series_id, None)
    session.wait()
    assert (session.job.state, session.job.error) == ("done", None)
    assert session.translated(job.series_id) == ["p001"]
    assert session.cache_counts() in (None, (0, 0))


def test_upload_rejects_fake_png_and_big_file_and_traversal(client, updir, monkeypatch):
    monkeypatch.setattr(uploads, "sidecar_ocr", ocr_of([]))
    bad = [[("x.png", b"not an image")], [("big.png", b"0" * (25 * 1024 * 1024))], [("x.gif", image("GIF"))],
           [("cut.jpg", image("JPEG")[:200])], [("cut.png", image()[:40])], [("p.png", image())] * 41, []]
    for files in bad:
        resp = post(client, files) if files else client.post("/api/uploads", data={"title": "x"})
        assert resp.status_code == 400, (files[:1] and files[0][0], resp.text)
        assert isinstance(resp.json()["detail"], str)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)  # a decompression bomb
    assert post(client, [("bomb.png", image())]).status_code == 400
    assert files_in(updir) == []


def test_upload_never_uses_the_original_name(client, updir, monkeypatch):
    monkeypatch.setattr(uploads, "sidecar_ocr", ocr_of([]))
    sid, job = upload(client, [("../../evil.png", image())], title="  ")
    assert job["state"] == "done"
    assert files_in(updir) == [sid, f"{sid}/p001.png", f"{sid}/series.json"]
    assert saved(updir, sid)["pages"][0]["source_title"].startswith("Tải lên ")
    assert not list(updir.parent.rglob("evil*"))


def test_pages_follow_the_numbers_in_the_file_names():
    two, ten = image(size=(20, 30)), image(size=(30, 20))
    assert uploads.validate([("10.png", ten), ("2.png", two)]) == [("p001.png", two, "png"), ("p002.png", ten, "png")]
    # a superscript is a "digit" to str.isdigit but not to int(): it must not reject the upload
    assert len(uploads.validate([("1².png", two), ("1.png", ten)])) == 2


def test_image_file_is_relative_to_the_dataset_folder():
    assert uploads.image_file(uploads.UPLOAD_DIR / "up-1" / "p001.png") == "../results/uploads/up-1/p001.png"


@pytest.mark.parametrize("error, message", [(RedrawUnavailable("x"), INSTALL_MSG),
                                            (requests.exceptions.ReadTimeout("slow"), "Lỗi khi tải lên")])
def test_failed_upload_is_error_job_and_leaves_nothing(client, session, updir, monkeypatch, error, message):
    def ocr(data):
        raise error
    monkeypatch.setattr(uploads, "sidecar_ocr", ocr)
    before = set(session.registry)
    sid, job = upload(client)
    assert job["state"] == "error" and job["error"].startswith(message)
    assert set(session.registry) == before and files_in(updir) == []


@pytest.mark.parametrize("stop_in", ["ocr", "propose"])
def test_stopped_upload_leaves_nothing(session, updir, stop_in):
    entered, release, asked = threading.Event(), threading.Event(), []

    def block():
        entered.set()
        release.wait(10)

    def ocr(data):
        if stop_in == "ocr":
            block()
        return {"width": 300, "height": 400, "regions": [region("r1", "あ")]}

    def slow_propose(pages, errors):
        for page in pages:  # as propose_pages does: one model call per page taken
            asked.append(page)
            block()
        return [{} for _ in asked]

    before = set(session.registry)
    session.start_upload("t", uploads.validate([("a.png", image()), ("b.png", image())]),
                         ocr=ocr, propose=slow_propose)
    assert entered.wait(10)
    session.stop_upload()
    release.set()
    job = session.wait()
    assert job.state == "stopped"
    assert len(asked) == (1 if stop_in == "propose" else 0)  # no model call after the stop
    assert set(session.registry) == before and files_in(updir) == []


def test_upload_progress_counts_ready_pages(session, updir):
    seen = []

    def watching(pages, errors):
        for _page in pages:
            yield {}
            seen.append((session.upload.done, session.upload.total))

    session.start_upload("t", uploads.validate([("a.png", image()), ("b.png", image())]),
                         ocr=ocr_of([], []), propose=watching)
    job = session.wait()
    assert seen == [(1, 2), (2, 2)]
    assert (job.state, job.done, job.total) == ("done", 2, 2)


def test_speakers_are_asked_while_later_pages_are_still_read(session, updir):
    first_asked, reads, overlapped = threading.Event(), [], []

    def ocr(data):
        if reads:  # page 2: its reading must not hold back the question about page 1
            overlapped.append(first_asked.wait(5))
        reads.append(data)
        return {"width": 300, "height": 400, "regions": [region("r1", "あ")]}

    def asking(pages, errors):
        out = []
        for _page in pages:
            first_asked.set()
            out.append({})
        return out

    session.start_upload("t", uploads.validate([("a.png", image()), ("b.png", image())]),
                         ocr=ocr, propose=asking)
    assert session.wait().state == "done"
    assert overlapped == [True]


def test_closing_the_app_mid_upload_does_not_wait_for_it(tmp_path):
    # a real interpreter exit: a speaker thread that Python joins would keep the app (and the billing) going
    script = """
import pathlib, sys, threading, time
from src.web import uploads
uploads.UPLOAD_DIR = pathlib.Path(sys.argv[1])
class Job: done = 0; total = 80; page_id = None
def ocr(data):
    time.sleep(1)
    return {"width": 30, "height": 40, "regions": []}
files = [(f"p{i:03d}.png", b"x", "png") for i in range(40)]
threading.Thread(target=uploads.run_upload, daemon=True,
                 args=("up-x", "t", files, ocr, lambda pages, errors: list(pages), lambda series: None,
                       Job(), lambda: None)).start()
time.sleep(1.5)
"""
    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=root, timeout=25, check=True)


def test_failed_reading_asks_no_further_speakers(session, updir):
    asked_first, failed, asked, reads = threading.Event(), threading.Event(), [], []

    def ocr(data):
        reads.append(data)
        if len(reads) == 3:
            asked_first.wait(5)
            failed.set()
            raise RuntimeError("hỏng")
        return {"width": 300, "height": 400, "regions": [region("r1", "あ")]}

    def asking(pages, errors):
        for page in pages:
            asked.append(page)
            asked_first.set()
            failed.wait(5)
            time.sleep(1)  # let the upload note the failure before the next page is taken
        return [{} for _ in asked]

    session.start_upload("t", uploads.validate([(f"{n}.png", image()) for n in "abc"]), ocr=ocr, propose=asking)
    assert session.wait().state == "error"
    job = session.wait()
    assert len(asked) == 1  # page 2 was already read and waiting, but its call would be billed for nothing
    assert page_ids(session, job.series_id) == ["p001"]  # the page already paid for is kept


def test_upload_without_vision_still_registers(client, updir, monkeypatch):
    def broken(pages, errors):
        raise RuntimeError("Chưa cấu hình model đọc ảnh (MVP_VISION_*)")
    monkeypatch.setattr(uploads, "vision_propose", broken)
    sid, job = upload(client)
    assert (job["state"], job["error"]) == ("done", None)
    entry = {s["id"]: s for s in client.get("/api/series").json()}[sid]
    assert entry["warning"] == "Chưa đoán được người nói: Chưa cấu hình model đọc ảnh (MVP_VISION_*)"
    assert saved(updir, sid)["warning"] == entry["warning"]
    assert [b["speaker_source"] for b in saved(updir, sid)["pages"][0]["bubbles"]] == ["upload", "upload"]
    assert (client.get("/api/upload").json()["done"], client.get("/api/upload").json()["total"]) == (2, 2)
    client.post(f"/api/series/{sid}/translate", json={})
    wait_job(client)
    job = client.get("/api/job").json()
    assert (job["state"], job["error"], job["done"]) == ("done", None, 2)
    page = client.get(f"/api/series/{sid}/pages/p001").json()
    lines = page["lines"]
    assert lines and all(line["vi"] and not line["missing"] for line in lines)
    assert [(s["speaker"], s["source"]) for s in page["tiers"]["speakers"]] == [(None, "none")] * len(lines)
    [narration] = client.get(f"/api/series/{sid}/pages/p002").json()["lines"]
    assert (narration["speaker"], narration["narration"]) == (None, False)  # no vision: nothing says it is narration


def test_default_propose_without_config_becomes_the_warning(session, tmp_path, monkeypatch):
    monkeypatch.setattr(uploads, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(uploads, "load_dotenv", lambda *_: None)  # the real .env may define MVP_VISION_*
    for name in ("API_BASE", "API_KEY", "MODEL"):
        monkeypatch.delenv(f"MVP_VISION_{name}", raising=False)
    session.start_upload("t", uploads.validate([("a.png", image())]), ocr=ocr_of([region("r1", "あ")]))
    job = session.wait()
    assert (job.state, job.done, job.total) == ("done", 1, 1)
    assert session.registry[job.series_id].warning.startswith("Chưa đoán được người nói: Chưa cấu hình")


def test_failed_vision_page_is_reported_as_the_warning(session, updir):
    def partial(pages, errors):
        errors.extend(["trang 2: HTTP 500", "trang 3: khác"])
        return [{} for _ in pages]
    session.start_upload("t", uploads.validate([("a.png", image())]), ocr=ocr_of([]), propose=partial)
    job = session.wait()
    assert session.registry[job.series_id].warning == "Chưa đoán được người nói: trang 2: HTTP 500"


def test_uploads_reload_at_startup(client, session, updir, tmp_path):
    sid, _ = upload(client)
    (updir / "up-broken").mkdir()
    (updir / "up-broken" / "series.json").write_text('{"pages": [', encoding="utf-8")
    reg = build_registry(tmp_path / "chapters", updir)
    assert reg[sid] == session.registry[sid]
    assert list(reg)[-1] == sid and len(reg) == (11 if MANGA109 else 6)


def test_upload_refuses_a_foreign_origin(client, updir):
    for origin in ("https://evil.example", "null", "http://localhost.evil.example", "http://["):
        resp = post(client, [("a.png", image())], headers={"Origin": origin})
        assert resp.status_code == 403, origin
        assert isinstance(resp.json()["detail"], str)
    assert files_in(updir) == []
    for origin in ("http://localhost:5173", "http://127.0.0.1:8000"):
        assert post(client, [("a.png", image())], headers={"Origin": origin}).status_code == 200, origin
        wait_upload(client)


def test_upload_while_a_job_runs_is_409(client, updir, monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(uploads, "sidecar_ocr",
                        lambda data: release.wait(10) and {"width": 300, "height": 400, "regions": []})
    assert post(client, [("a.png", image())]).status_code == 200
    assert post(client, [("a.png", image())]).status_code == 409
    release.set()
    wait_upload(client)


def test_region_with_no_real_character_stays_art():
    page = {"file": "x.png", "width": 300, "height": 400, "proposals": {},
            "regions": [region("r1", "ーーーー☆"), region("r2", "!?"), region("r3", "あっ"), region("r4", "19")]}
    [saved_page] = uploads.build_series_json("up-x", "t", [page])["pages"]
    assert [b["bubble_id"] for b in saved_page["bubbles"]] == ["r3", "r4"]
    assert len(saved_page["regions"]) == 4


def test_delete_upload_removes_folder_and_series(client, updir):
    sid, _ = upload(client)
    assert client.delete(f"/api/series/{sid}").status_code == 204
    assert sid not in {s["id"] for s in client.get("/api/series").json()}
    assert not (updir / sid).exists()
    assert client.get(f"/api/series/{sid}").status_code == 404
    assert client.delete(f"/api/series/{sid}").status_code == 404


def test_delete_refuses_dataset_series_and_foreign_origin(client, updir):
    sid, _ = upload(client)
    assert client.delete("/api/series/balloon_dream").status_code == 403
    assert client.delete(f"/api/series/{sid}", headers={"Origin": "https://evil.example"}).status_code == 403
    assert (updir / sid / "series.json").exists()


def test_delete_while_a_translation_runs_is_409(client, stub, updir, monkeypatch):
    sid, _ = upload(client)
    release = threading.Event()
    monkeypatch.setattr(stub, "translate_page", lambda *a, **kw: release.wait(10) and [])
    assert client.post(f"/api/series/{sid}/translate", json={}).status_code == 200
    try:
        assert client.delete(f"/api/series/{sid}").status_code == 409
        assert (updir / sid / "series.json").exists()
    finally:
        release.set()
        wait_job(client)


def test_delete_that_fails_keeps_the_series(client, updir, monkeypatch):
    sid, _ = upload(client)

    def locked(self, *args, **kwargs):
        raise PermissionError("in use")
    monkeypatch.setattr(Path, "rename", locked)  # what Windows does while a page file is held open
    assert client.delete(f"/api/series/{sid}").status_code == 500
    assert sid in {s["id"] for s in client.get("/api/series").json()}


def test_delete_leftovers_are_reported_and_not_loaded_again(client, updir, monkeypatch, capsys):
    sid, _ = upload(client)
    monkeypatch.setattr(os, "unlink", lambda *a, **k: (_ for _ in ()).throw(PermissionError("in use")))
    assert client.delete(f"/api/series/{sid}").status_code == 204
    monkeypatch.undo()
    assert sid in capsys.readouterr().out
    assert uploads.load_uploads(updir) == {}


def gated_ocr(release, fail=False):
    """Page 1 is read at once; later pages wait for release."""
    reads = []

    def ocr(data):
        if reads:
            release.wait(10)
            if fail:
                raise RuntimeError("hỏng")
        reads.append(data)
        return {"width": 300, "height": 400, "regions": [region("r1", "あ")]}
    return ocr


def one_by_one(pages, errors):  # as propose_pages does
    for _page in pages:
        yield {}


def wait_until(condition):
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def uploading(session, release, ocr=None, propose=one_by_one):
    """Start a two page upload and return its series id once page 1 can be read."""
    job = session.start_upload("t", uploads.validate([("a.png", image()), ("b.png", image())]),
                               ocr=ocr or gated_ocr(release), propose=propose)
    wait_until(lambda: job.done == 1)
    return job.series_id


def page_ids(session, sid):
    return [p.page_id for p in session.pages(sid)]


def unconfigured(pages, errors):
    raise RuntimeError("chưa cấu hình")


@pytest.mark.parametrize("propose", [one_by_one, unconfigured])
def test_first_page_is_readable_while_later_pages_are_still_uploading(session, updir, propose):
    release = threading.Event()
    sid = uploading(session, release, propose=propose)
    assert page_ids(session, sid) == ["p001"]
    assert session.registry[sid].warning.startswith("Chưa tải xong: mới có 1/2 trang.")
    release.set()
    assert session.wait().state == "done"
    assert page_ids(session, sid) == ["p001", "p002"]
    assert session.registry[sid].pages == 2
    assert "Chưa tải xong" not in (session.registry[sid].warning or "")


@pytest.mark.parametrize("how, state", [("stop", "stopped"), ("error", "error")])
def test_stop_or_error_keeps_the_ready_pages(client, session, updir, how, state):
    release = threading.Event()
    sid = uploading(session, release, ocr=gated_ocr(release, fail=how == "error"))
    if how == "stop":
        assert client.post("/api/upload/stop").status_code == 204
    release.set()
    assert session.wait().state == state
    assert page_ids(session, sid) == ["p001"]
    assert session.registry[sid].warning == "Tải lên bị dừng: chỉ có 1/2 trang."
    assert saved(updir, sid)["sequence"] == ["p001"]


def test_translate_all_follows_the_upload(session, updir):
    release = threading.Event()
    sid = uploading(session, release)
    session.start_translate(sid, None)
    wait_until(lambda: session.translated(sid) == ["p001"])
    assert session.job.state == "running"  # waiting for page 2
    wait_until(lambda: (session.job.done, session.job.total) == (1, 2))  # progress counts the pages still coming
    assert session.upload.done == 1  # checked while page 2 is still on its way
    release.set()
    wait_until(lambda: session.job.state != "running")
    assert (session.job.state, session.job.error, session.job.done, session.job.total) == ("done", None, 2, 2)
    assert session.translated(sid) == ["p001", "p002"]


def test_translation_waiting_for_pages_can_be_stopped(session, updir):
    release = threading.Event()
    sid = uploading(session, release)
    session.start_translate(sid, None)
    wait_until(lambda: session.translated(sid) == ["p001"])
    session.stop()
    wait_until(lambda: session.job.state == "stopped")
    assert session.upload.state == "running"  # stopping the translation leaves the upload alone
    release.set()
    assert session.wait().state == "stopped"
    wait_until(lambda: session.upload.state == "done")


def test_what_is_refused_during_an_upload(session, updir):
    release = threading.Event()
    sid = uploading(session, release)
    with pytest.raises(JobBusy):
        session.remove_upload(sid)
    with pytest.raises(JobBusy):
        session.start_upload("2", uploads.validate([("a.png", image())]), ocr=ocr_of([]), propose=one_by_one)
    release.set()
    assert session.wait().state == "done"
    session.remove_upload(sid)


def test_series_file_is_replaced_while_a_reader_has_it_open(tmp_path):
    out = tmp_path / "series.json"
    out.write_text("old", encoding="utf-8")
    held = out.open(encoding="utf-8")  # Windows refuses to replace an open file
    threading.Timer(0.2, held.close).start()
    uploads._replace(out, "new")
    assert out.read_text(encoding="utf-8") == "new"


def test_translating_during_an_upload_asks_the_same_as_translating_afterwards(make_session, updir, tmp_path, stub):
    gates, reads = [threading.Event() for _ in "abc"], []

    def ocr(data):
        gates[len(reads)].wait(10)
        reads.append(data)
        return {"width": 300, "height": 400, "regions": [region("r1", "おまえは誰だ"), region("r2", "兄さん", 100)]}

    def speakers(pages, errors):
        for _page in pages:
            yield {"r1": Proposal("Aki", "Ren", "dialogue"), "r2": Proposal("Ren", "Aki", "dialogue")}

    def answers(cache):
        return {f.name: f.read_bytes() for f in cache.glob("*.json")}

    live = make_session(stub, cache=True)
    gates[0].set()
    job = live.start_upload("t", uploads.validate([(f"{n}.png", image()) for n in "abc"]), ocr=ocr, propose=speakers)
    sid = job.series_id
    wait_until(lambda: job.done == 1)
    live.start_translate(sid, None)
    for number, gate in enumerate(gates[1:], 1):
        wait_until(lambda: len(live.translated(sid)) == number)
        gate.set()
    live.wait()
    assert (job.state, live.job.state, live.job.error, len(live.translated(sid))) == ("done", "done", None, 3)

    after = Session({sid: live.registry[sid]}, build_translator=lambda mode: StubTranslator(),
                    cache_dir=tmp_path / "after", backup_dir=tmp_path / "backup2")
    after.start_translate(sid, None)
    assert after.wait().state == "done"
    assert answers(tmp_path / "cache") == answers(tmp_path / "after") != {}


def test_bodyless_posts_refuse_foreign_origin(client):
    evil = {"Origin": "https://evil.example"}
    for url in ("/api/upload/stop", "/api/job/stop", "/api/series/balloon_dream/reset"):
        assert client.post(url, headers=evil).status_code == 403, url
        assert client.post(url, headers={"Origin": "http://localhost:5173"}).status_code == 204, url


def test_replace_temp_names_are_unique(tmp_path, monkeypatch):
    seen = []
    real = os.replace
    monkeypatch.setattr(os, "replace", lambda a, b: (seen.append(Path(a).name), real(a, b)))
    for _ in range(2):
        uploads._replace(tmp_path / "x.json", "{}")
    assert len(set(seen)) == 2 and not list(tmp_path.glob("*.part"))


def test_retranslating_one_upload_keeps_the_cache_of_another(make_session, stub, updir, monkeypatch):
    from fastapi.testclient import TestClient
    from src.web.api import create_app
    session = make_session(stub, cache=True)
    client = TestClient(create_app(session))
    sids = []
    for text in ("a", "b"):  # both uploads name their pages p001, p002
        monkeypatch.setattr(uploads, "sidecar_ocr", ocr_of([region("r1", text)], [region("r1", text * 2)]))
        sids.append(upload(client)[0])
        assert client.post(f"/api/series/{sids[-1]}/translate", json={}).status_code == 200
        wait_job(client)
    cached = lambda: list(session._cache_dir.glob("p001__*.json"))  # noqa: E731
    assert len(cached()) == 2  # one answer per upload: the comparison run is off
    client.post(f"/api/series/{sids[1]}/translate", json={"upto": "p001", "refresh": "page"})
    wait_job(client)
    assert len(cached()) == 2


# ----- text the page left untranslated, and text the detector missed ---------------------------------------------

def test_balloon_text_the_vision_model_called_sfx_is_still_translated():
    """「あっ またっ」 sat in a speech balloon; the vision model said sfx and the line vanished from the translation."""
    page = {"file": "x.png", "width": 300, "height": 400,
            "regions": [region("r1", "あっまたっ"), region("r2", "第2話完"), region("r3", "ドン", kind="free"),
                        region("r4", "ザァァ", kind="free")],
            "proposals": {"r1": Proposal("Nana", None, "sfx"), "r2": Proposal(None, None, "decorative"),
                          "r3": Proposal(None, None, "sfx"), "r4": Proposal(None, None, "sfx")}}
    [saved_page] = uploads.build_series_json("up-x", "t", [page])["pages"]
    assert [(r["id"], r["role"], r.get("vision_role")) for r in saved_page["regions"]] == [
        ("r1", "dialogue", "sfx"), ("r2", "narration", "decorative"), ("r3", "sfx", None), ("r4", "sfx", None)]
    assert [(b["bubble_id"], b["speaker"], b["bubble_type"]) for b in saved_page["bubbles"]] == [
        ("r1", "Nana", "speech"), ("r2", None, "narration")]
    assert [r["id"] for r in uploads.skipped_regions(saved_page)] == ["r3", "r4"]  # drawn sound effects stay art


def test_page_lists_skipped_words_and_the_reader_can_ask_for_one(client, updir):
    sid, _ = upload(client)
    page = client.get(f"/api/series/{sid}/pages/p001").json()
    assert page["editable"] is True and page["untranslated"] == 0
    assert page["skipped"] == [{"id": "r2", "x": 10, "y": 21, "w": 50, "h": 80, "ja": "ドン", "role": "sfx"}]  # r3: no text

    resp = client.post(f"/api/series/{sid}/pages/p001/regions/r2/include")
    assert resp.status_code == 200, resp.text
    page = resp.json()
    assert page["skipped"] == [] and [b["id"] for b in page["bubbles"]] == ["r1", "r2"]
    saved_page = saved(updir, sid)["pages"][0]
    r2 = saved_page["regions"][1]
    assert (r2["role"], r2["vision_role"], r2["reader"]) == ("dialogue", "sfx", True)
    assert [(b["bubble_id"], b["speaker"], b["speaker_source"]) for b in saved_page["bubbles"]] == [
        ("r1", "Aki", "vision"), ("r2", None, "reader")]

    assert client.post(f"/api/series/{sid}/pages/p001/regions/r2/include").status_code == 200  # twice: no change
    assert len(saved(updir, sid)["pages"][0]["bubbles"]) == 2
    assert client.post(f"/api/series/{sid}/pages/p001/regions/r3/include").status_code == 400  # no words
    assert client.post(f"/api/series/{sid}/pages/p001/regions/r9/include").status_code == 404


FOUND = {"ja": "あっ またっ", "box": {"x": 120, "y": 30, "w": 40, "h": 60},
         "members": [{"x": 120, "y": 30, "w": 40, "h": 60}], "bubble": {"x": 110, "y": 20, "w": 60, "h": 80}}


def test_reader_reads_and_adds_text_the_detector_missed(client, updir, monkeypatch):
    sid, _ = upload(client)
    asked = []
    monkeypatch.setattr(uploads, "read_box", lambda image, box: asked.append((image[:2], box)) or FOUND)
    resp = client.post(f"/api/series/{sid}/pages/p001/read", json={"x": 115, "y": 25, "w": 50, "h": 70})
    assert resp.status_code == 200, resp.text
    assert resp.json() == FOUND and asked == [(b"\xff\xd8", {"x": 115, "y": 25, "w": 50, "h": 70})]  # a JPEG
    assert saved(updir, sid)["pages"][0]["regions"][-1]["id"] == "r3"  # reading stores nothing

    resp = client.post(f"/api/series/{sid}/pages/p001/regions", json={**FOUND, "ja": "  あっ またっ!  "})
    assert resp.status_code == 200, resp.text
    region_ = saved(updir, sid)["pages"][0]["regions"][-1]
    assert (region_["id"], region_["kind"], region_["ja"], region_["reader"], region_["order"]) == (
        "r4", "bubble", "あっ またっ!", True, 4)
    assert region_["bubble"] == FOUND["bubble"] and region_["members"] == FOUND["members"]
    assert [b["id"] for b in resp.json()["bubbles"]] == ["r1", "r4"]
    assert client.post(f"/api/series/{sid}/pages/p001/regions", json={**FOUND, "ja": "…!"}).status_code == 400
    assert client.post(f"/api/series/{sid}/pages/p001/read", json={"x": 1, "y": 1, "w": 0, "h": 5}).status_code == 422


def test_read_without_the_sidecar_says_how_to_install_it(client, updir, monkeypatch):
    sid, _ = upload(client)

    def down(image, box):
        raise RedrawUnavailable(INSTALL_MSG)
    monkeypatch.setattr(uploads, "read_box", down)
    resp = client.post(f"/api/series/{sid}/pages/p001/read", json={"x": 1, "y": 1, "w": 20, "h": 20})
    assert (resp.status_code, resp.json()["detail"]) == (503, INSTALL_MSG)


def test_a_line_added_after_translating_waits_for_the_page_to_be_translated_again(client, updir):
    sid, _ = upload(client)
    client.post(f"/api/series/{sid}/translate", json={"upto": "p001"})
    wait_job(client)
    client.post(f"/api/series/{sid}/pages/p001/regions/r2/include")
    page = client.get(f"/api/series/{sid}/pages/p001").json()
    assert [l["bubble_id"] for l in page["lines"]] == ["r1"] and page["untranslated"] == 1
    assert {b["id"]: b["n"] for b in page["bubbles"]} == {"r1": 1, "r2": 2}

    client.post(f"/api/series/{sid}/translate", json={"upto": "p001", "refresh": "page"})
    wait_job(client)
    page = client.get(f"/api/series/{sid}/pages/p001").json()
    assert sorted(l["bubble_id"] for l in page["lines"]) == ["r1", "r2"] and page["untranslated"] == 0


def test_dataset_pages_are_not_edited(client, updir):
    pid = client.get("/api/series/balloon_dream").json()["strip"][0]["page_id"]
    page = client.get(f"/api/series/balloon_dream/pages/{pid}").json()
    assert (page["editable"], page["skipped"]) == (False, [])
    assert client.post(f"/api/series/balloon_dream/pages/{pid}/regions", json=FOUND).status_code == 403
    assert client.post(f"/api/series/balloon_dream/pages/{pid}/read", json=FOUND["box"]).status_code == 403


def test_editing_a_page_while_a_translation_runs_is_409(client, stub, updir, monkeypatch):
    sid, _ = upload(client)
    release = threading.Event()
    monkeypatch.setattr(stub, "translate_page", lambda *a, **kw: release.wait(10) and [])
    assert client.post(f"/api/series/{sid}/translate", json={}).status_code == 200
    try:
        assert client.post(f"/api/series/{sid}/pages/p001/regions/r2/include").status_code == 409
        assert len(saved(updir, sid)["pages"][0]["bubbles"]) == 1
    finally:
        release.set()
        wait_job(client)
