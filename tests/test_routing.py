"""Тесты роутинга моделей по сложности задачи."""

from __future__ import annotations

from claude_toolkit import config, routing


def test_simple_task_goes_to_haiku():
    assert routing.pick_model("Классифицируй отзыв: позитив или негатив") == config.HAIKU


def test_hard_task_goes_to_opus():
    assert routing.pick_model("Проанализируй архитектуру и напиши код агента") == config.OPUS


def test_medium_task_goes_to_sonnet():
    assert routing.pick_model("Расскажи коротко про погоду в Москве") == config.SONNET


def test_very_long_task_goes_to_opus():
    assert routing.pick_model("a" * 5000) == config.OPUS
