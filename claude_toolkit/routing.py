"""Роутинг моделей: дешёвую модель — на простое, дорогую — на сложное.

Самая большая экономия — не гонять Opus там, где справится Haiku.
Эвристика простая и предсказуемая; её всегда можно переопределить вручную,
передав model=... в ClaudeClient.ask().
"""

from __future__ import annotations

from . import config

# Простые задачи: классификация, извлечение, разметка -> Haiku (самый дешёвый).
_SIMPLE_HINTS = (
    "классифиц",
    "класс ",
    "извлек",
    "тег",
    "метк",
    "да или нет",
    "одно слово",
    "classify",
    "extract",
    "label",
    "yes or no",
)

# Сложные задачи: анализ, код, агент, многошаговое рассуждение -> Opus.
_HARD_HINTS = (
    "проанализир",
    "анализ",
    "агент",
    "напиши код",
    "отладь",
    "рефактор",
    "докажи",
    "спроектир",
    "пошагово",
    "analyze",
    "agent",
    "refactor",
    "debug",
    "prove",
    "architect",
    "step by step",
)


def pick_model(task: str) -> str:
    """Выбрать модель по тексту задачи.

    Логика:
      - явные простые подсказки -> Haiku;
      - явные сложные подсказки ИЛИ длинный текст (>4000 симв.) -> Opus;
      - иначе золотая середина -> Sonnet.
    """
    low = task.lower()

    if any(h in low for h in _HARD_HINTS):
        return config.OPUS
    if any(h in low for h in _SIMPLE_HINTS):
        return config.HAIKU
    if len(task) > 4000:
        return config.OPUS
    return config.SONNET
