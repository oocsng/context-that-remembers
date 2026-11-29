"""Client of the redraw sidecar: a missing sidecar or model is one clear error."""
import pytest

from src.web import redraw_client
from src.web.redraw_client import INSTALL_MSG, RedrawUnavailable


def test_call_raises_unavailable_when_nothing_listens(monkeypatch):
    monkeypatch.setenv("REDRAW_URL", "http://127.0.0.1:9")
    with pytest.raises(RedrawUnavailable) as e:
        redraw_client.call("/detect", {})
    assert str(e.value) == INSTALL_MSG


def test_call_maps_503_to_unavailable(monkeypatch):
    class Response:
        status_code = 503
        ok = False

    monkeypatch.setattr("requests.post", lambda *a, **k: Response())
    with pytest.raises(RedrawUnavailable) as e:
        redraw_client.call("/detect", {})
    assert str(e.value) == INSTALL_MSG
