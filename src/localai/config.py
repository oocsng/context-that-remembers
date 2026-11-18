"""Cấu hình Local AI Gateway — đọc từ biến môi trường (hỗ trợ nạp .env).

Quy ước đặt tên:
  LOCALAI_*   : cấu hình của gateway (backend cục bộ, ngưỡng chất lượng...)
  MVP_API_*   : API ngoài như MVP đang dùng (DeepSeek/Gemini proxy...) —
                gateway kế thừa để làm lớp fallback, KHÔNG sửa code MVP.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


_DOTENV_VALUES: dict[str, str] = {}


def load_dotenv(path: str | Path = ".env") -> None:
    """Nạp .env tối giản bằng stdlib — biến môi trường đặt sẵn từ ngoài thì KHÔNG ghi đè."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if not key:
            continue
        if key not in os.environ or (key in _DOTENV_VALUES and os.environ[key] == _DOTENV_VALUES[key]):
            os.environ[key] = val
            _DOTENV_VALUES[key] = val


@dataclass
class LocalAIConfig:
    # ----- backend cục bộ (bất kỳ server nào tương thích OpenAI) -----------
    local_base: str = "http://127.0.0.1:11434/v1"   # Ollama mặc định
    local_key: str = "ollama"                       # Ollama không kiểm tra key
    local_model: str = "qwen2.5:3b-instruct"        # Ja/Vi tốt, ~1.9GB, vừa M4 16GB
    local_timeout_s: float = 180.0                  # CPU 3B có thể chậm trang dài

    # ----- API ngoài (fallback) ---------------------------------------------
    external_base: str = ""        # trống = tắt fallback
    external_key: str = ""
    external_model: str = "deepseek-chat"
    external_timeout_s: float = 90.0

    # ----- ngưỡng chất lượng của bộ cổng (Bước 7 mở rộng) --------------------
    min_confidence: float = 0.35   # model tự chấm < 0.35 -> đẩy lên API ngoài
    max_len_ratio: float = 6.0     # len(vi)/len(ja) — tràn bong bóng thảm khốc
    min_len_ratio: float = 0.2     # dịch cụt lủn / mất câu
    max_repeat_count: int = 4      # một từ lặp >= 4 lần liên tiếp = loop chữ

    # ----- vận hành ----------------------------------------------------------
    gateway_host: str = "127.0.0.1"
    gateway_port: int = 8001
    log_file: Path = Path("results/localai_gateway_log.jsonl")
    cost_per_1k_out: float = 0.0   # USD / 1K ký tự đầu ra API ngoài (tuỳ bảng giá)

    @property
    def external_enabled(self) -> bool:
        return bool(self.external_base and self.external_key)

    @classmethod
    def from_env(cls) -> "LocalAIConfig":
        def f(key: str, default: str) -> str:
            return os.environ.get(key, default)

        return cls(
            local_base=f("LOCALAI_LOCAL_BASE", cls.local_base).rstrip("/"),
            local_key=f("LOCALAI_LOCAL_KEY", cls.local_key),
            local_model=f("LOCALAI_MODEL", cls.local_model),
            local_timeout_s=float(f("LOCALAI_LOCAL_TIMEOUT_S", "180")),
            external_base=f("MVP_API_BASE", "").rstrip("/"),
            external_key=f("MVP_API_KEY", ""),
            external_model=f("MVP_API_MODEL", "deepseek-chat"),
            external_timeout_s=float(f("LOCALAI_EXTERNAL_TIMEOUT_S", "90")),
            min_confidence=float(f("LOCALAI_MIN_CONFIDENCE", "0.35")),
            max_len_ratio=float(f("LOCALAI_MAX_LEN_RATIO", "6.0")),
            min_len_ratio=float(f("LOCALAI_MIN_LEN_RATIO", "0.2")),
            max_repeat_count=int(f("LOCALAI_MAX_REPEAT", "4")),
            gateway_host=f("LOCALAI_GATEWAY_HOST", "127.0.0.1"),
            gateway_port=int(f("LOCALAI_GATEWAY_PORT", "8001")),
            log_file=Path(f("LOCALAI_LOG_FILE", "results/localai_gateway_log.jsonl")),
            cost_per_1k_out=float(f("LOCALAI_COST_PER_1K_OUT", "0")),
        )
