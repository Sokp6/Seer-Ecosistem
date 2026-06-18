"""Тесты подсчёта токенов и оценки стоимости (без обращения к сети)."""

from __future__ import annotations

from types import SimpleNamespace

from claude_toolkit import config, tokens


def test_estimate_cost_opus():
    # 1M входных + 1M выходных по цене Opus (5 / 25) = 30 USD.
    cost = tokens.estimate_cost(1_000_000, 1_000_000, model=config.OPUS)
    assert abs(cost - 30.0) < 1e-9


def test_estimate_cost_haiku_cheaper_than_opus():
    in_t, out_t = 500_000, 100_000
    assert tokens.estimate_cost(in_t, out_t, model=config.HAIKU) < tokens.estimate_cost(
        in_t, out_t, model=config.OPUS
    )


def test_cost_from_usage_cache_read_is_cheap():
    """Чтение из кэша должно быть дешевле, чем те же токены без кэша."""
    cached = SimpleNamespace(
        input_tokens=0,
        cache_read_input_tokens=1_000_000,
        cache_creation_input_tokens=0,
        output_tokens=0,
    )
    fresh = SimpleNamespace(
        input_tokens=1_000_000,
        cache_read_input_tokens=0,
        cache_creation_input_tokens=0,
        output_tokens=0,
    )
    assert tokens.cost_from_usage(cached, model=config.OPUS) < tokens.cost_from_usage(
        fresh, model=config.OPUS
    )


def test_cost_from_usage_read_multiplier():
    # 1M токенов из кэша по Opus: 1M * 0.1 / 1M * $5 = $0.5
    usage = SimpleNamespace(
        input_tokens=0,
        cache_read_input_tokens=1_000_000,
        cache_creation_input_tokens=0,
        output_tokens=0,
    )
    assert abs(tokens.cost_from_usage(usage, model=config.OPUS) - 0.5) < 1e-9
