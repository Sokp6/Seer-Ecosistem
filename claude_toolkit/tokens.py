"""Подсчёт токенов и оценка стоимости ДО запроса.

Используем официальный эндпоинт messages.count_tokens — он точный для моделей
Claude. tiktoken здесь НЕ подходит (это токенизатор OpenAI, он сильно врёт на
Claude, особенно на коде и не-английском тексте).
"""

from __future__ import annotations

from typing import Any

from . import config


def count(
    client: Any,
    messages: list[dict[str, Any]],
    *,
    system: Any = None,
    model: str = config.DEFAULT_MODEL,
) -> int:
    """Сколько входных токенов займёт запрос на этой модели."""
    kwargs: dict[str, Any] = {"model": model, "messages": messages}
    if system is not None:
        kwargs["system"] = system
    return client.messages.count_tokens(**kwargs).input_tokens


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    *,
    model: str = config.DEFAULT_MODEL,
) -> float:
    """Оценка стоимости запроса в USD (без учёта скидок кэша/Batch)."""
    p = config.price_for(model)
    return input_tokens / 1_000_000 * p.input + output_tokens / 1_000_000 * p.output


def cost_from_usage(usage: Any, *, model: str = config.DEFAULT_MODEL) -> float:
    """Фактическая стоимость запроса из объекта usage ответа, с учётом кэша.

    - cache_read_input_tokens бьются по ~0.1x,
    - cache_creation_input_tokens по ~1.25x (5m TTL),
    - обычные input_tokens по полной,
    - output_tokens по выходной цене.
    """
    p = config.price_for(model)
    read = getattr(usage, "cache_read_input_tokens", 0) or 0
    created = getattr(usage, "cache_creation_input_tokens", 0) or 0
    fresh = getattr(usage, "input_tokens", 0) or 0
    out = getattr(usage, "output_tokens", 0) or 0

    input_units = (
        fresh
        + read * config.CACHE_READ_MULT
        + created * config.CACHE_WRITE_MULT_5M
    )
    return input_units / 1_000_000 * p.input + out / 1_000_000 * p.output
