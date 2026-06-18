"""Batch API — обработка пачек запросов со скидкой 50%.

Подходит для несрочных задач (саммаризация, классификация большого объёма):
платишь вдвое меньше, результаты обычно готовы в течение часа (максимум 24ч).
"""

from __future__ import annotations

import time
from typing import Any

import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

from . import config


def make_request(
    custom_id: str,
    prompt: str,
    *,
    system: str | None = None,
    model: str = config.DEFAULT_MODEL,
    max_tokens: int = config.MAX_TOKENS_NONSTREAM,
) -> Request:
    """Собрать одну запись для пачки."""
    params: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        params["system"] = system
    return Request(custom_id=custom_id, params=MessageCreateParamsNonStreaming(**params))


def submit(client: anthropic.Anthropic, requests: list[Request]) -> str:
    """Отправить пачку, вернуть batch_id."""
    batch = client.messages.batches.create(requests=requests)
    return batch.id


def wait_and_collect(
    client: anthropic.Anthropic,
    batch_id: str,
    *,
    poll_seconds: int = 30,
    timeout_seconds: int = 24 * 3600,
) -> dict[str, str]:
    """Дождаться готовности пачки и собрать результаты в {custom_id: текст}.

    Ошибочные/просроченные записи помечаются строкой с префиксом '[ошибка]'.
    """
    deadline = time.monotonic() + timeout_seconds
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        if batch.processing_status == "ended":
            break
        if time.monotonic() > deadline:
            raise TimeoutError(f"пачка {batch_id} не завершилась за отведённое время")
        time.sleep(poll_seconds)

    results: dict[str, str] = {}
    for result in client.messages.batches.results(batch_id):
        rid = result.custom_id
        rtype = result.result.type
        if rtype == "succeeded":
            msg = result.result.message
            results[rid] = "".join(b.text for b in msg.content if b.type == "text")
        else:
            results[rid] = f"[ошибка] статус={rtype}"
    return results
