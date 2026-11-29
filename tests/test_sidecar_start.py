"""The web app starts the redraw sidecar only when it can, and never fails because of it."""
import socket

import pytest

from src.web import sidecar
from src.web.redraw_client import INSTALL_MSG


@pytest.fixture
def installed(tmp_path, monkeypatch):
    (tmp_path / "redraw" / "node_modules").mkdir(parents=True)
    monkeypatch.setattr("shutil.which", lambda name: f"/bin/{name}")
    return tmp_path


@pytest.fixture
def spawned(monkeypatch):
    """Popen and atexit replaced: records what would have run."""
    calls = {"popen": [], "atexit": []}

    class Child:
        def __init__(self, cmd, **kwargs):
            calls["popen"].append((cmd, kwargs))

        def terminate(self):
            pass

    monkeypatch.setattr("subprocess.Popen", Child)
    monkeypatch.setattr("atexit.register", calls["atexit"].append)
    return calls


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_no_command_without_node_modules(tmp_path, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: f"/bin/{name}")
    assert sidecar.sidecar_command(tmp_path) is None


def test_no_command_without_node(installed, monkeypatch):
    monkeypatch.setattr("shutil.which", lambda name: None)
    assert sidecar.sidecar_command(installed) is None


def test_command_runs_tsx_main(installed):
    command = sidecar.sidecar_command(installed)
    assert command[0] == "/bin/node"
    assert command[-1] == "server/src/main.ts"


def test_start_passes_the_url_port_and_terminates_at_exit(installed, spawned, monkeypatch):
    port = free_port()
    monkeypatch.setenv("REDRAW_URL", f"http://localhost:{port}")
    sidecar.start_sidecar(installed)
    [(_, kwargs)] = spawned["popen"]
    assert kwargs["cwd"] == installed / "redraw"
    assert kwargs["env"]["PORT"] == str(port)
    assert [f.__name__ for f in spawned["atexit"]] == ["terminate"]


def test_no_start_when_the_port_is_taken(installed, spawned, monkeypatch):
    with socket.socket() as busy:  # listens but never answers, like a sidecar in the middle of a page
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        monkeypatch.setenv("REDRAW_URL", f"http://127.0.0.1:{busy.getsockname()[1]}")
        sidecar.start_sidecar(installed)
    assert spawned["popen"] == []


def test_no_start_for_another_machine(installed, spawned, monkeypatch):
    monkeypatch.setenv("REDRAW_URL", "http://redraw.example:8788")
    sidecar.start_sidecar(installed)
    assert spawned["popen"] == []


def test_prints_install_message_without_dependencies(tmp_path, spawned, monkeypatch, capsys):
    monkeypatch.setenv("REDRAW_URL", f"http://127.0.0.1:{free_port()}")
    sidecar.start_sidecar(tmp_path)
    assert capsys.readouterr().err == INSTALL_MSG + "\n"
    assert spawned["popen"] == []


def test_a_node_that_cannot_start_does_not_stop_the_app(installed, monkeypatch, capsys):
    def broken(*args, **kwargs):
        raise OSError("no exec")

    monkeypatch.setattr("subprocess.Popen", broken)
    monkeypatch.setenv("REDRAW_URL", f"http://127.0.0.1:{free_port()}")
    sidecar.start_sidecar(installed)
    assert "no exec" in capsys.readouterr().err
