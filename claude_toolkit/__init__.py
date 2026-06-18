"""claude_toolkit — максимум пользы от Claude при минимуме затрат.

Что внутри:
  - prompt caching (до ~90% экономии на повторяющемся префиксе);
  - Batch API (-50% на несрочных пачках);
  - роутинг моделей (Haiku/Sonnet/Opus по сложности);
  - подсчёт токенов и оценка стоимости до запроса;
  - адаптация под задачи (системные промпты, few-shot, memory tool) —
    реальная замена недоступному fine-tuning Claude.

Все вызовы Claude идут через официальный SDK `anthropic`.
"""

from __future__ import annotations

from . import adapt, batch, caching, config, routing, tokens
from .client import ClaudeClient

__all__ = [
    "ClaudeClient",
    "adapt",
    "batch",
    "caching",
    "config",
    "routing",
    "tokens",
]
