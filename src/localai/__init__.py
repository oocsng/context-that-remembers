"""Local AI cho MVP realtime manga translator (Ja→Vi).

Ba mảng chính:
  - Gateway  : server tương thích OpenAI, local-first + fallback API ngoài.
  - Quality  : bộ cổng chất lượng quyết định khi nào cần đẩy lên API ngoài.
  - train/   : pipeline sinh dữ liệu + fine-tune LoRA (mlx-lm, Apple Silicon).

Xem official docs/local_ai_guide.md để vận hành đầy đủ.
"""
from .config import LocalAIConfig, load_dotenv
from .router import LocalFirstRouter, RouteDecision, RouterStats

__all__ = ["LocalAIConfig", "load_dotenv", "LocalFirstRouter",
           "RouteDecision", "RouterStats"]
