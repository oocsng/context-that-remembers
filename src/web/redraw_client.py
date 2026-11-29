"""Client for the redraw sidecar (redraw/): detection, OCR, marking and inpainting."""
from __future__ import annotations

import base64
import os

import requests

INSTALL_MSG = "Chưa cài OCR/vẽ lại: chạy npm run models trong redraw/"


class RedrawUnavailable(Exception):
    """The sidecar is not listening, or one of its models is missing."""


def call(route: str, payload: dict, timeout: float = 300) -> dict:
    url = os.environ.get("REDRAW_URL", "http://127.0.0.1:8788")
    try:
        resp = requests.post(url + route, json=payload, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        raise RedrawUnavailable(INSTALL_MSG) from e
    if resp.status_code == 503:
        raise RedrawUnavailable(INSTALL_MSG)
    if not resp.ok:
        try:
            error = resp.json()["error"]
        except (ValueError, KeyError):  # an unknown route answers in plain text
            error = resp.text
        raise RuntimeError(error)
    return resp.json()


def b64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("ascii")
