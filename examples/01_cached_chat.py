"""Пример 1: prompt caching в действии.

Делаем два запроса с одинаковым большим системным промптом. На втором запросе
префикс читается из кэша (~0.1x цены) — видно по usage.cache_read_input_tokens.

Запуск:  python examples/01_cached_chat.py
"""

from __future__ import annotations

from dotenv import load_dotenv

from claude_toolkit import ClaudeClient, config

# Большой стабильный системный промпт (он и будет кэшироваться).
BIG_SYSTEM = (
    "Ты эксперт по экономии затрат на LLM. "
    "Отвечай кратко, конкретно, по-русски.\n\n"
    + "Справочные заметки:\n"
    + "\n".join(f"- факт №{i}: кэш и батчи снижают стоимость." for i in range(200))
)


def main() -> None:
    load_dotenv()
    client = ClaudeClient()

    print("Запрос 1 (кэш записывается):")
    client.ask(
        "Назови три способа снизить расходы на Claude.",
        system=BIG_SYSTEM,
        model=config.HAIKU,  # фиксируем дешёвую модель для наглядности
        cache=True,
    )

    print("\nЗапрос 2 (тот же префикс — должен читаться из кэша):")
    client.ask(
        "А теперь назови ещё два способа.",
        system=BIG_SYSTEM,
        model=config.HAIKU,
        cache=True,
    )

    print(
        "\nЕсли во втором запросе 'из кэша' > 0% — кэширование работает, "
        "и ты платишь за повтор ~0.1x вместо полной цены."
    )


if __name__ == "__main__":
    main()
