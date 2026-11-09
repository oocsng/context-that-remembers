"""Chạy gateway:  python3 -m src.localai  (hoặc python3 -m src.localai --port 8001)

Tự nạp .env ở gốc repo (nếu có) trước khi đọc cấu hình.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .config import LocalAIConfig, load_dotenv


def main() -> None:
    ap = argparse.ArgumentParser(description="Local AI Gateway — local-first Ja→Vi")
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--no-external", action="store_true",
                    help="tắt fallback API ngoài (chỉ dùng model cục bộ)")
    args = ap.parse_args()

    load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")
    cfg = LocalAIConfig.from_env()
    host = args.host or cfg.gateway_host
    port = args.port or cfg.gateway_port
    if args.no_external:
        cfg.external_base = cfg.external_key = ""

    import uvicorn
    from .gateway import create_app
    app = create_app(cfg)

    print(f"Local AI Gateway  →  http://{host}:{port}/v1/chat/completions")
    print(f"  backend cục bộ  : {cfg.local_base}  (model: {cfg.local_model})")
    print(f"  fallback ngoài  : "
          f"{cfg.external_base + '  (model: ' + cfg.external_model + ')' if cfg.external_enabled else 'TẮT'}")
    print("MVP chỉ cần:  MVP_API_BASE="
          f"http://{host}:{port}/v1  MVP_API_KEY=local  MVP_API_MODEL={cfg.local_model}")
    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
