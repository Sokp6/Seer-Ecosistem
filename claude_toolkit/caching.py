"""Prompt caching — главный инструмент экономии.

Кэширование работает по принципу префикса: любое изменение байтов в начале
запроса инвалидирует кэш для всего, что идёт дальше. Поэтому:

  - стабильное (роль, инструкции, документы) -> в начало, под точку кэша;
  - волатильное (вопрос пользователя, дата, id) -> в конец, ПОСЛЕ точки кэша.

Чтение из кэша стоит ~0.1x от обычного input-токена -> до ~90% экономии
на повторяющемся префиксе.
"""

from __future__ import annotations

from typing import Any, Literal

Ttl = Literal["5m", "1h"]


def cached_system(text: str, ttl: Ttl = "5m") -> list[dict[str, Any]]:
    """Собрать блок system с точкой кэша на конце.

    ttl="5m" — дешевле запись, живёт 5 минут (хватает для серий запросов).
    ttl="1h" — запись дороже, но кэш переживает паузы в трафике.
    """
    cache_control: dict[str, Any] = {"type": "ephemeral"}
    if ttl == "1h":
        cache_control["ttl"] = "1h"
    return [{"type": "text", "text": text, "cache_control": cache_control}]


def cache_last_block(blocks: list[dict[str, Any]], ttl: Ttl = "5m") -> list[dict[str, Any]]:
    """Поставить точку кэша на последний блок списка контента.

    Полезно для многоходовых диалогов: кэшируем весь накопленный префикс,
    а новый вопрос дописываем уже после.
    """
    if not blocks:
        return blocks
    cache_control: dict[str, Any] = {"type": "ephemeral"}
    if ttl == "1h":
        cache_control["ttl"] = "1h"
    blocks = [dict(b) for b in blocks]  # не мутируем вход
    blocks[-1]["cache_control"] = cache_control
    return blocks


def cache_hit_summary(usage: Any) -> str:
    """Короткая строка про попадание в кэш по объекту usage из ответа."""
    read = getattr(usage, "cache_read_input_tokens", 0) or 0
    created = getattr(usage, "cache_creation_input_tokens", 0) or 0
    fresh = getattr(usage, "input_tokens", 0) or 0
    total_in = read + created + fresh
    pct = (read / total_in * 100) if total_in else 0.0
    return (
        f"кэш: прочитано {read} | записано {created} | без кэша {fresh} "
        f"| из кэша {pct:.0f}%"
    )


def prewarm(client: Any, *, model: str, system: list[dict[str, Any]]) -> Any:
    """Прогреть кэш заранее запросом с max_tokens=0.

    Модель делает prefill (запишет кэш на твоей точке cache_control) и сразу
    вернётся с пустым content. Это убирает задержку «холодного» кэша на
    ПЕРВОМ реальном запросе.

    Ограничения API: max_tokens=0 нельзя со stream/thinking/format/tool_choice.
    """
    return client.messages.create(
        model=model,
        max_tokens=0,
        system=system,
        messages=[{"role": "user", "content": "warmup"}],
    )
