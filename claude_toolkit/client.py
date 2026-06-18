"""ClaudeClient — обёртка над anthropic.Anthropic с авто-кэшем и роутингом.

Все вызовы идут через официальный SDK anthropic.
"""

from __future__ import annotations

from typing import Any

import anthropic

from . import caching, config, routing, tokens


class ClaudeClient:
    """Удобная обёртка: авто prompt caching, роутинг модели, сводка стоимости."""

    def __init__(self, *, api_key: str | None = None, verbose: bool = True) -> None:
        # Если api_key=None, SDK сам возьмёт ANTHROPIC_API_KEY из окружения.
        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
        self.verbose = verbose

    @property
    def raw(self) -> anthropic.Anthropic:
        """Доступ к «сырому» SDK-клиенту для продвинутых сценариев."""
        return self._client

    def ask(
        self,
        prompt: str,
        *,
        system: str | None = None,
        model: str | None = None,
        few_shot: list[dict[str, Any]] | None = None,
        cache: bool = True,
        cache_ttl: caching.Ttl = "5m",
        thinking: bool = True,
        max_tokens: int | None = None,
        stream: bool | None = None,
    ) -> anthropic.types.Message:
        """Задать вопрос с включённым кэшем и (опц.) автoроутингом модели.

        model=None -> модель выбирается автоматически по сложности задачи.
        cache=True -> на system ставится точка кэша (экономия на повторах).
        few_shot   -> messages с примерами вход->выход (идут перед вопросом).
        """
        chosen = model or routing.pick_model(prompt)

        # Стримим автоматически, когда max_tokens большой (защита от таймаута).
        if stream is None:
            stream = (max_tokens or config.MAX_TOKENS_NONSTREAM) > config.MAX_TOKENS_NONSTREAM
        if max_tokens is None:
            max_tokens = config.MAX_TOKENS_STREAM if stream else config.MAX_TOKENS_NONSTREAM

        kwargs: dict[str, Any] = {"model": chosen, "max_tokens": max_tokens}

        if system:
            kwargs["system"] = caching.cached_system(system, ttl=cache_ttl) if cache else system

        messages: list[dict[str, Any]] = list(few_shot or [])
        messages.append({"role": "user", "content": prompt})
        kwargs["messages"] = messages

        if thinking:
            kwargs["thinking"] = {"type": "adaptive"}

        if stream:
            with self._client.messages.stream(**kwargs) as s:
                message = s.get_final_message()
        else:
            message = self._client.messages.create(**kwargs)

        if self.verbose:
            self._print_summary(message, chosen)
        return message

    def count_tokens(
        self,
        prompt: str,
        *,
        system: str | None = None,
        model: str | None = None,
    ) -> int:
        """Сколько входных токенов займёт запрос — до его отправки."""
        chosen = model or routing.pick_model(prompt)
        return tokens.count(
            self._client,
            [{"role": "user", "content": prompt}],
            system=system,
            model=chosen,
        )

    def _print_summary(self, message: anthropic.types.Message, model: str) -> None:
        usage = message.usage
        cost = tokens.cost_from_usage(usage, model=model)
        print(
            f"[{model}] вход {usage.input_tokens} / выход {usage.output_tokens} "
            f"| {caching.cache_hit_summary(usage)} | ~${cost:.5f}"
        )

    @staticmethod
    def text_of(message: anthropic.types.Message) -> str:
        """Достать текст из ответа (склеить все text-блоки)."""
        return "".join(b.text for b in message.content if b.type == "text")
