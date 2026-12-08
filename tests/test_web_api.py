"""HTTP API: routes over a Session with a stub translator."""
import threading
import time

from tests.conftest import MANGA109
from tests.test_web_session import TOJ, BlockingStub, seq_of

BUSY = "Đang có một tác vụ chạy. Bấm Dừng trước."


def wait_job(client, timeout=30):
    end = time.monotonic() + timeout
    while client.get("/api/job").json()["state"] == "running":
        assert time.monotonic() < end, "job did not finish"
        time.sleep(0.02)


def test_series_and_status(client):
    series = client.get("/api/series").json()
    assert len(series) == (10 if MANGA109 else 5)
    assert {"id", "title", "group", "pages", "translatable", "speakers"} <= series[0].keys()
    by_id = {s["id"]: s for s in series}
    assert by_id[TOJ]["speakers"] == ["Bill", "Don", "Lene", "Siora"]
    assert by_id["balloon_dream"]["speakers"]  # labelled; names may change when checked
    assert client.get("/api/status").json()["settings"]["theta"] == 0.7
    assert client.get("/api/job").json() is None


def test_translate_then_page_has_lines(client, session):
    seq = seq_of(session)
    url = f"/api/series/{TOJ}/metrics"
    assert client.get(url).json()["bubble_length"] is None
    assert client.post(f"/api/series/{TOJ}/translate", json={"upto": seq[1]}).json()["state"] == "running"
    wait_job(client)
    assert isinstance(client.get(f"/api/series/{TOJ}/pages/{seq[1]}").json()["lines"], list)
    metrics = client.get(url).json()
    assert metrics["pages_done"] == 2
    assert metrics["bubble_length"]["c0"] is None  # reading translates with the ledger only; no comparison run yet
    for row in [metrics["bubble_length"]["c1"]]:
        assert row["fit_rate"] == row["fit"] / row["checked"]
        assert row["checked"] == row["fit"] + row["overflow"]
        assert row["provided"] == row["checked"] + row["blank"]


def blocked_client(make_session):
    from fastapi.testclient import TestClient
    from src.web.api import create_app
    release = threading.Event()
    stub = BlockingStub(release)
    session = make_session(stub)
    seq = seq_of(session)
    stub.page_id = seq[0]
    c = TestClient(create_app(session))
    c.post(f"/api/series/{TOJ}/translate", json={"upto": seq[2]})
    return c, seq, release


def test_second_job_is_refused_with_409(make_session):
    c, seq, release = blocked_client(make_session)
    try:
        r = c.post(f"/api/series/{TOJ}/translate", json={"upto": seq[1]})
        assert (r.status_code, r.json()["detail"]) == (409, BUSY)
    finally:
        release.set()
        wait_job(c)


def test_stop_route_stops_the_job(make_session):
    c, seq, release = blocked_client(make_session)
    assert c.post("/api/job/stop").status_code == 204
    release.set()
    wait_job(c)
    assert c.get("/api/job").json()["state"] == "stopped"


def test_missing_image_is_404(client, session, monkeypatch):
    page = session.pages(TOJ)[0]
    monkeypatch.setattr(page, "image_file", "does_not_exist.jpg")
    assert client.get(f"/api/series/{TOJ}/pages/{page.page_id}/image").status_code == 404
    assert client.get(f"/api/series/{TOJ}/pages/{page.page_id}").status_code == 200


def test_image_is_jpeg(client, session):
    r = client.get(f"/api/series/{TOJ}/pages/{seq_of(session)[0]}/image")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/jpeg"
    assert r.headers["cache-control"] == "max-age=86400"


def test_settings_are_validated(client):
    body = client.get("/api/status").json()["settings"]
    assert client.put("/api/settings", json={**body, "theta": 0.95}).status_code == 422
    assert client.put("/api/settings", json={**body, "theta": 0.8}).status_code == 200
    assert client.get("/api/status").json()["settings"]["theta"] == 0.8


def test_unknown_series_and_page_are_404(client):
    assert client.get("/api/series/nope").status_code == 404
    assert client.get("/api/series/nope/metrics").status_code == 404
    assert client.post("/api/series/nope/reset").status_code == 404
    assert client.get(f"/api/series/{TOJ}/pages/nope").status_code == 404
    assert client.post(f"/api/series/{TOJ}/translate", json={"upto": "nope"}).status_code == 404


def test_refresh_page_needs_upto(client):
    r = client.post(f"/api/series/{TOJ}/translate", json={"refresh": "page"})
    assert r.status_code == 422
    assert client.get("/api/job").json() is None


def test_lock_scope_is_validated_and_lock_round_trips(client):
    lock = dict(speaker="a", addressee="b", self_term="tôi", target_term="cậu")
    assert client.post(f"/api/series/{TOJ}/locks", json={**lock, "scope": "past"}).status_code == 422
    assert client.post(f"/api/series/{TOJ}/locks", json={**lock, "scope": "present"}).status_code == 200
    assert len(client.get(f"/api/series/{TOJ}").json()["locks"]) == 1
    assert client.post(f"/api/series/{TOJ}/locks/remove",
                       json=dict(speaker="a", addressee="b", scope="present")).status_code == 200
    assert client.get(f"/api/series/{TOJ}").json()["locks"] == []
    assert client.post(f"/api/series/{TOJ}/locks", json={**lock, "scope": "present",
                                                         "from_page": "nope"}).status_code == 404
    start = client.get(f"/api/series/{TOJ}").json()["strip"][3]["page_id"]
    assert client.post(f"/api/series/{TOJ}/locks", json={**lock, "scope": "present", "from_page": start}).status_code == 200
    [staged] = client.get(f"/api/series/{TOJ}").json()["locks"]
    assert (staged["from_page"], staged["from_number"]) == (start, 4)
    assert client.post(f"/api/series/{TOJ}/proposals/dismiss",
                       json=dict(speaker="a", addressee="b", scope="present", pair=["em", "anh"])).status_code == 204
    assert client.post(f"/api/series/{TOJ}/reset").status_code == 204


def app_client(session, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from src.web import api
    monkeypatch.setattr(api, "STATIC", tmp_path)  # create_app reads STATIC at call time
    return TestClient(api.create_app(session))


def test_root_without_build_is_plain_text(session, monkeypatch, tmp_path):
    r = app_client(session, monkeypatch, tmp_path).get("/")
    assert r.status_code == 200 and "npm run build" in r.text


def test_root_serves_built_index(session, monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text("<p>built</p>", encoding="utf-8")
    r = app_client(session, monkeypatch, tmp_path).get("/")
    assert r.status_code == 200 and r.text == "<p>built</p>"


def test_confirm_speaker_round_trips_and_checks_the_line(client):
    pid = client.get(f"/api/series/{TOJ}").json()["strip"][0]["page_id"]
    bad = dict(page_id=pid, bubble_id="nope", speaker="Lene", addressee="Siora")
    assert client.post(f"/api/series/{TOJ}/speakers", json=bad).status_code == 404
    bid = client.get(f"/api/series/{TOJ}/pages/{pid}").json()["bubbles"][0]["id"]
    ok = dict(page_id=pid, bubble_id=bid, speaker=" Lene ", addressee="")
    assert client.post(f"/api/series/{TOJ}/speakers", json=ok).status_code == 200
    assert client.post(f"/api/series/{TOJ}/speakers/remove", json=dict(page_id=pid, bubble_id=bid)).status_code == 200
