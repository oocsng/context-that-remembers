"""Run the redraw sidecar (redraw/) next to the web app."""
from __future__ import annotations

import atexit
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from src.web.redraw_client import INSTALL_MSG


def sidecar_command(root: Path) -> list[str] | None:
    """None when Node or the sidecar's dependencies are missing."""
    node = shutil.which("node")
    if not node or not (root / "redraw" / "node_modules").is_dir():
        return None
    # node itself, not npx: on Windows terminate() on an npx chain leaves node holding the port
    return [node, "--import", "tsx", "server/src/main.ts"]


def start_sidecar(root: Path) -> None:
    """Start it unless REDRAW_URL is another machine or its port is already taken."""
    url = urlsplit(os.environ.get("REDRAW_URL", "http://127.0.0.1:8788"))
    if url.hostname not in ("127.0.0.1", "localhost"):
        return
    port = url.port or 80
    try:
        # a connect, not GET /health: a sidecar busy with a page accepts but does not answer for a while
        socket.create_connection(("127.0.0.1", port), timeout=0.3).close()
        return
    except OSError:
        pass
    command = sidecar_command(root)
    if command is None:
        print(INSTALL_MSG, file=sys.stderr)  # stderr: a cp1252 pipe escapes it where stdout would raise
        return
    try:
        child = subprocess.Popen(command, cwd=root / "redraw", env={**os.environ, "PORT": str(port)})
    except OSError as e:
        print(f"{INSTALL_MSG} ({e})", file=sys.stderr)
        return
    atexit.register(child.terminate)
