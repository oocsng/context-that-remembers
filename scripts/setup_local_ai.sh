#!/usr/bin/env bash
# Cài môi trường Local AI (chỉ chạy lần đầu trên macOS Apple Silicon):
#   1. Ollama (runtime model cục bộ)
#   2. Model dịch qwen2.5:3b-instruct (~1.9GB)
#   3. Python deps của gateway (fastapi/uvicorn)
# Cách chạy:  ./scripts/setup_local_ai.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> 1/3 Ollama"
if ! command -v ollama >/dev/null 2>&1; then
  brew install ollama
fi
# Daemon chạy nền (nếu chưa có).
if ! curl -sf http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  (ollama serve >/tmp/ollama_serve.log 2>&1 &)
  sleep 2
fi
ollama --version

echo "==> 2/3 Kéo model qwen2.5:3b-instruct (~1.9GB, tải lần đầu)"
ollama pull "${LOCALAI_MODEL:-qwen2.5:3b-instruct}"

echo "==> 3/3 Python deps cho gateway"
pip3 install -q fastapi uvicorn

cat <<'EOF'

Hoàn tất! Khởi động theo thứ tự:
  1) python3 -m src.localai                 # gateway trên :8001
  2) python3 -m src.cli --mode local        # MVP dịch qua Local AI

Xem official docs/local_ai_guide.md để train LoRA và tinh chỉnh ngưỡng fallback.
EOF
