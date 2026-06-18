"""Пример 2: Batch API (-50%).

Отправляем пачку задач на саммаризацию одним батчем — вдвое дешевле обычных
запросов. Подходит для несрочной обработки больших объёмов.

Запуск:  python examples/02_batch_summarize.py
"""

from __future__ import annotations

from dotenv import load_dotenv

from claude_toolkit import ClaudeClient, batch, config

TEXTS = [
    "Кошки спят по 12-16 часов в сутки и охотятся в основном на рассвете.",
    "Промпт-кэширование снижает стоимость повторного префикса примерно на 90%.",
    "Batch API обрабатывает запросы асинхронно со скидкой 50% к цене токенов.",
]


def main() -> None:
    load_dotenv()
    client = ClaudeClient()

    requests = [
        batch.make_request(
            f"sum-{i}",
            f"Сократи до одного предложения:\n{text}",
            model=config.HAIKU,
        )
        for i, text in enumerate(TEXTS)
    ]

    print(f"Отправляю {len(requests)} задач в Batch API (-50%)...")
    batch_id = batch.submit(client.raw, requests)
    print(f"batch_id = {batch_id}. Жду готовности...")

    results = batch.wait_and_collect(client.raw, batch_id, poll_seconds=15)
    for i, text in enumerate(TEXTS):
        print(f"\nИсходник: {text}")
        print(f"Саммари:  {results.get(f'sum-{i}')}")


if __name__ == "__main__":
    main()
