#!/usr/bin/env bash
# Fine-tune LoRA cho model cục bộ trên Apple Silicon (mlx-lm) — M4 16GB chạy ổn.
#
# Trước khi chạy:
#   1. python3 -m src.localai.train.build_dataset --augment
#   2. ./scripts/train_lora.sh            (train + fuse + hướng dẫn phục hồi)
#
# Sau khi xong, phục hồi model đã học bằng mlx_lm.server (tương thích OpenAI):
#   python3 -m mlx_lm.server --model models/qwen25-manga-vi --port 8002
# rồi trỏ gateway sang nó:  LOCALAI_LOCAL_BASE=http://127.0.0.1:8002/v1
set -euo pipefail
cd "$(dirname "$0")/.."

BASE_MODEL="${BASE_MODEL:-mlx-community/Qwen2.5-3B-Instruct-4bit}"
ADAPTER="${ADAPTER:-adapters/manga-ja-vi}"
FUSED="${FUSED:-models/qwen25-manga-vi}"
ITERS="${ITERS:-600}"

# mlx-lm cần môi trường riêng để không xung đột với deps của MVP.
if [ ! -d .venv-lora ]; then
  python3 -m venv .venv-lora
fi
source .venv-lora/bin/activate
pip install -q -U mlx-lm

echo "==> Dữ liệu: $(wc -l < dataset/lora/train.jsonl | tr -d ' ') train / $(wc -l < dataset/lora/valid.jsonl | tr -d ' ') valid"
echo "==> Base model: $BASE_MODEL (tải ~2GB lần đầu)"

# Học adapter LoRA (~15-40 phút trên M4 tuỳ ITERS).
python -m mlx_lm.lora \
  --model "$BASE_MODEL" \
  --data dataset/lora \
  --train \
  --iters "$ITERS" \
  --batch-size 2 \
  --adapter-path "$ADAPTER"

# Gộp adapter vào weights gốc -> model độc lập.
python -m mlx_lm.fuse \
  --model "$BASE_MODEL" \
  --adapter-path "$ADAPTER" \
  --save-path "$FUSED" \
  --de-quantize

echo ""
echo "XONG. Kiểm tra nhanh:"
echo "  python -m mlx_lm.generate --model $FUSED --max-tokens 200 --prompt 'Dịch: お前は誰だ？'"
echo "Phục hồi qua gateway (tương thích OpenAI):"
echo "  LOCALAI_LOCAL_BASE=http://127.0.0.1:8002/v1 LOCALAI_MODEL=$FUSED \\"
echo "    python3 -m mlx_lm.server --model $FUSED --port 8002 &"
echo "  python3 -m src.localai"
