"""Модели Claude, их цены и дефолтные параметры.

ВАЖНО: используем точные ID моделей как есть, без дат-суффиксов.
Цены — за 1 млн токенов (USD), input / output.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- ID моделей (точные строки, не дописывать дату) ---
OPUS = "claude-opus-4-8"
SONNET = "claude-sonnet-4-6"
HAIKU = "claude-haiku-4-5"

DEFAULT_MODEL = OPUS

# Дефолтные max_tokens.
# Для нестриминга держим под HTTP-таймаутом SDK (~16K),
# для стриминга можно больше (таймаут не мешает).
MAX_TOKENS_NONSTREAM = 16_000
MAX_TOKENS_STREAM = 64_000


@dataclass(frozen=True)
class Price:
    """Цена модели за 1M токенов, USD."""

    input: float
    output: float


# Цены за 1M токенов (USD). Источник — актуальный справочник моделей.
PRICING: dict[str, Price] = {
    OPUS: Price(input=5.0, output=25.0),
    SONNET: Price(input=3.0, output=15.0),
    HAIKU: Price(input=1.0, output=5.0),
}

# Множители стоимости кэша относительно обычного input-токена.
# Запись в кэш дороже (~1.25x за 5m / 2x за 1h), чтение — сильно дешевле (~0.1x).
CACHE_WRITE_MULT_5M = 1.25
CACHE_WRITE_MULT_1H = 2.0
CACHE_READ_MULT = 0.1


def price_for(model: str) -> Price:
    """Вернуть цену для модели; по умолчанию — цена Opus."""
    return PRICING.get(model, PRICING[OPUS])
