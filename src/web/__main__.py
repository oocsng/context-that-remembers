"""python -m src.web: serve the demo on 127.0.0.1 and open the browser."""
import argparse
import threading
import webbrowser

import uvicorn

from src.localai.config import load_dotenv
from src.web.api import create_app
from src.web.series import ROOT
from src.web.sidecar import start_sidecar

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    load_dotenv(ROOT / ".env")
    start_sidecar(ROOT)
    app = create_app()  # slow (exports every series): the browser timer starts only after it
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, [f"http://127.0.0.1:{args.port}"]).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port)
