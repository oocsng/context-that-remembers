"""Regions and patches routes. Fake sidecar: no models, no network."""
import base64
import io
from dataclasses import replace

import pytest
import requests
from PIL import Image

from src.data_model import Bubble
from src.page_image import open_page_image
from src.web import redraw_client, regions
from src.web.redraw_client import INSTALL_MSG
from src.web.series import IMG_DIR
from tests.test_web_session import TOJ, seq_of
from tests.test_web_uploads import TWO_PAGES, updir, upload  # noqa: F401 - updir is a fixture


@pytest.fixture(autouse=True)
def empty_cache(monkeypatch):
    monkeypatch.setattr(regions, "_cache", {})


def det(x, y, w, h, cls="bubble"):
    return {"cls": cls, "box": {"x": x, "y": y, "w": w, "h": h}, "score": 0.9}


def fake_sidecar(monkeypatch, detections=()):
    calls = []

    def call(route, payload, timeout=300):
        calls.append((route, payload))
        return {"detections": list(detections)} if route == "/detect" else {"patches": ["p"], "rejected": []}

    monkeypatch.setattr(redraw_client, "call", call)
    return calls


def url(sid, pid, tail="regions"):
    return f"/api/series/{sid}/pages/{pid}/{tail}"


BUBBLE = Bubble("b1", 100, 100, 40, 60, "あ")
TEXT_BOX = {"x": 100, "y": 100, "w": 40, "h": 60}


def test_attach_balloons_picks_smallest_containing_bubble():
    found = [det(90, 90, 80, 90), det(50, 50, 300, 300), det(100, 100, 40, 60, "text_bubble")]
    assert regions.attach_balloons([BUBBLE], found) == [{
        "id": "b1", "kind": "bubble", "box": TEXT_BOX, "members": [TEXT_BOX], "score": 1, "order": 0,
        "bubble": {"x": 90, "y": 90, "w": 80, "h": 90}}]


def test_attach_balloons_without_match_is_free():
    # 75% of the text box, nowhere near it, and a full cover that is not a balloon
    found = [det(100, 100, 30, 60), det(500, 500, 80, 90), det(90, 90, 80, 90, "text_free")]
    [region] = regions.attach_balloons([BUBBLE], found)
    assert region["kind"] == "free" and "bubble" not in region


def test_regions_route_dataset_page(client, session, monkeypatch):
    calls = fake_sidecar(monkeypatch, [det(0, 0, 5000, 5000)])
    page = next(p for p in session.pages(TOJ) if p.bubbles)
    first = client.get(url(TOJ, page.page_id))
    assert first.status_code == 200, first.text
    assert [r["id"] for r in first.json()] == [b.bubble_id for b in page.bubbles]
    assert client.get(url(TOJ, page.page_id)).json() == first.json()
    assert [route for route, _ in calls] == ["/detect"]  # cached


@pytest.mark.manga109
def test_regions_route_half_spread_uses_cropped_image(client, session, monkeypatch):
    calls = fake_sidecar(monkeypatch)
    # no registry series has half-spread pages today; the MVP annotation does
    sid = "mvp"
    session.registry[sid] = replace(session.registry[TOJ], id=sid, path=IMG_DIR / "Manga109/annotations_mvp.json")
    page = next(p for p in session.pages(sid) if p.image_half)
    assert client.get(url(sid, page.page_id)).status_code == 200
    sent = Image.open(io.BytesIO(base64.b64decode(calls[0][1]["image"])))
    assert sent.size == open_page_image(IMG_DIR, page).size
    assert sent.width < Image.open(IMG_DIR / page.image_file).width


def test_regions_and_patches_503_without_sidecar(client, session, monkeypatch):
    monkeypatch.setenv("REDRAW_URL", "http://127.0.0.1:9")
    pid = seq_of(session)[0]
    for resp in (client.get(url(TOJ, pid)), client.post(url(TOJ, pid, "patches"), json={"ids": []})):
        assert (resp.status_code, resp.json()) == (503, {"detail": INSTALL_MSG})


@pytest.mark.parametrize("error", [RuntimeError("boom"), requests.exceptions.ReadTimeout()])
def test_sidecar_failure_is_502(client, session, monkeypatch, error):
    def call(route, payload, timeout=300):
        raise error

    monkeypatch.setattr(redraw_client, "call", call)
    pid = seq_of(session)[0]
    for resp in (client.get(url(TOJ, pid)), client.post(url(TOJ, pid, "patches"), json={"ids": []})):
        assert resp.status_code == 502 and "OCR/vẽ lại" in resp.json()["detail"]


def test_unknown_page_is_404(client):
    assert client.get(url(TOJ, "nope")).status_code == 404
    assert client.post(url("nope", "nope", "patches"), json={"ids": []}).status_code == 404


def test_patches_passes_ids(client, session, monkeypatch):
    calls = fake_sidecar(monkeypatch)
    page = next(p for p in session.pages(TOJ) if p.bubbles)
    ids = [page.bubbles[0].bubble_id]
    resp = client.post(url(TOJ, page.page_id, "patches"), json={"ids": ids})
    assert resp.json() == {"patches": ["p"], "rejected": []}
    route, payload = calls[-1]
    assert route == "/inpaint" and payload["ids"] == ids
    assert payload["regions"] == regions.attach_balloons(page.bubbles, [])
    assert payload["image"] == redraw_client.b64(client.get(url(TOJ, page.page_id, "image")).content)


def test_upload_page_returns_stored_regions(client, updir, monkeypatch):  # noqa: F811
    sid, _ = upload(client)
    calls = fake_sidecar(monkeypatch)
    got = client.get(url(sid, "p001")).json()
    assert [(r["id"], r["ja"]) for r in got] == [(r["id"], r["ja"]) for r in TWO_PAGES[0]]
    assert calls == []  # no second detection


def test_regions_and_patches_are_kept_on_disk(client, session, monkeypatch):
    calls = fake_sidecar(monkeypatch)
    page = next(p for p in session.pages(TOJ) if p.bubbles)
    ids = [page.bubbles[0].bubble_id]
    first = client.post(url(TOJ, page.page_id, "patches"), json={"ids": ids}).json()
    monkeypatch.setattr(regions, "_cache", {})  # a restarted server
    assert client.get(url(TOJ, page.page_id)).json() == regions.attach_balloons(page.bubbles, [])
    assert client.post(url(TOJ, page.page_id, "patches"), json={"ids": ids}).json() == first
    assert [route for route, _ in calls] == ["/detect", "/inpaint"]
    client.post(url(TOJ, page.page_id, "patches"), json={"ids": []})
    assert [route for route, _ in calls][-1] == "/inpaint"  # other ids, another answer


def test_clear_cache_forgets_translations_and_redraws(client, session, monkeypatch, redraw_cache):
    calls = fake_sidecar(monkeypatch)
    session.settings = replace(session.settings, cache=True)
    seq = seq_of(session)
    client.post(f"/api/series/{TOJ}/translate", json={"upto": seq[1]})
    session.wait()
    client.post(url(TOJ, seq[0], "patches"), json={"ids": []})
    assert any(session._cache_dir.iterdir()) and redraw_cache.exists()

    assert client.post("/api/cache/clear").status_code == 204
    assert session.translated(TOJ) == []
    assert not session._cache_dir.exists() and not redraw_cache.exists()
    client.post(url(TOJ, seq[0], "patches"), json={"ids": []})
    assert [route for route, _ in calls].count("/inpaint") == 2  # asked again
    client.post(f"/api/series/{TOJ}/translate", json={"upto": seq[0]})
    session.wait()
    assert client.get("/api/status").json()["cache_hits"] == 0  # the model is asked again too


def test_clear_cache_refuses_foreign_origin(client):
    assert client.post("/api/cache/clear", headers={"origin": "https://evil.example"}).status_code == 403


def test_clear_cache_while_a_job_runs_is_409(make_session):
    from tests.test_web_api import blocked_client, wait_job
    c, _seq, release = blocked_client(make_session)
    try:
        assert c.post("/api/cache/clear").status_code == 409
    finally:
        release.set()
        wait_job(c)


def test_deleting_an_upload_drops_its_redraws(client, updir, monkeypatch, redraw_cache):  # noqa: F811
    sid, _ = upload(client)
    fake_sidecar(monkeypatch)
    client.post(url(sid, "p001", "patches"), json={"ids": []})
    assert (redraw_cache / sid).exists()
    assert client.delete(f"/api/series/{sid}").status_code == 204
    assert not (redraw_cache / sid).exists()
