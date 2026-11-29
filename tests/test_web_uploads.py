"""Uploaded pages become a series. Fake OCR and fake speaker proposals: no sidecar, no model, no network."""
import io
import json
import os
import threading
from pathlib import Path

import pytest
import requests
from PIL import Image

from src.mt.speakers import Proposal
from src.mt.translate_api import ApiTranslator
from src.web import uploads
from src.web.redraw_client import INSTALL_MSG, RedrawUnavailable
from src.web.series import build_registry
from tests.test_web_api import wait_job


def image(fmt="PNG", size=(300, 400)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, "white").save(buf, fmt)
    return buf.getvalue()


def region(rid, ja, x=10.4):
    return {"id": rid, "kind": "bubble", "box": {"x": x, "y": 20.6, "w": 50, "h": 80}, "members": [],
            "score": 0.9, "order": int(rid[1:]), "ja": ja}


def ocr_of(*pages):
    """Fake sidecar: the n-th call answers with the n-th list of regions."""
    todo = list(pages)
    return lambda data: {"width": 300, "height": 400, "regions": todo.pop(0)}


TWO_PAGES = ([region("r1", "おはよう", 200), region("r2", "ドン"), region("r3", "")],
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


def upload(client, files=None, title="Truyện thử"):
    resp = post(client, files or [("b.png", image()), ("a.jpg", image("JPEG"))], title)
    assert resp.status_code == 200, resp.text
    wait_job(client)
    return resp.json()["series_id"], client.get("/api/job").json()


def saved(updir, sid):
    return json.loads((updir / sid / "series.json").read_text(encoding="utf-8"))


def files_in(updir):
    return sorted(p.relative_to(updir).as_posix() for p in updir.rglob("*")) if updir.exists() else []


def test_upload_creates_translatable_series(client, session, registry, updir):
    sid, job = upload(client)
    assert (job["kind"], job["state"], job["done"], job["total"], job["error"]) == ("upload", "done", 4, 4, None)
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
    session.stop()
    release.set()
    job = session.wait()
    assert job.state == "stopped"
    assert len(asked) == (1 if stop_in == "propose" else 0)  # no model call after the stop
    assert set(session.registry) == before and files_in(updir) == []


def test_upload_progress_advances_during_the_vision_step(session, updir):
    seen = []

    def watching(pages, errors):
        for _page in pages:  # one model call per page taken
            seen.append((session.job.done, session.job.total))
        seen.append((session.job.done, session.job.total))
        return [{}, {}]

    session.start_upload("t", uploads.validate([("a.png", image()), ("b.png", image())]),
                         ocr=ocr_of([], []), propose=watching)
    job = session.wait()
    assert seen == [(2, 4), (3, 4), (4, 4)]
    assert (job.state, job.done, job.total) == ("done", 4, 4)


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
    assert (client.get("/api/job").json()["done"], client.get("/api/job").json()["total"]) == (4, 4)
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
    for name in ("API_BASE", "API_KEY", "MODEL"):
        monkeypatch.delenv(f"MVP_VISION_{name}", raising=False)
    session.start_upload("t", uploads.validate([("a.png", image())]), ocr=ocr_of([region("r1", "あ")]))
    job = session.wait()
    assert (job.state, job.done, job.total) == ("done", 2, 2)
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
    assert list(reg)[-1] == sid and len(reg) == 11


def test_upload_refuses_a_foreign_origin(client, updir):
    for origin in ("https://evil.example", "null", "http://localhost.evil.example", "http://["):
        resp = post(client, [("a.png", image())], headers={"Origin": origin})
        assert resp.status_code == 403, origin
        assert isinstance(resp.json()["detail"], str)
    assert files_in(updir) == []
    for origin in ("http://localhost:5173", "http://127.0.0.1:8000"):
        assert post(client, [("a.png", image())], headers={"Origin": origin}).status_code == 200, origin
        wait_job(client)


def test_upload_while_a_job_runs_is_409(client, updir, monkeypatch):
    release = threading.Event()
    monkeypatch.setattr(uploads, "sidecar_ocr",
                        lambda data: release.wait(10) and {"width": 300, "height": 400, "regions": []})
    assert post(client, [("a.png", image())]).status_code == 200
    assert post(client, [("a.png", image())]).status_code == 409
    release.set()
    wait_job(client)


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


def test_delete_while_a_job_runs_is_409(client, updir, monkeypatch):
    sid, _ = upload(client)
    release = threading.Event()
    monkeypatch.setattr(uploads, "sidecar_ocr",
                        lambda data: release.wait(10) and {"width": 300, "height": 400, "regions": []})
    post(client, [("a.png", image())])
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
