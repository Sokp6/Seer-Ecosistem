"""Пример 3: адаптация под задачу через few-shot (замена «дообучению»).

Показываем Клоду 3 примера нужного формата — и он отвечает так же, без всякого
дообучения модели. Это и есть практичная «настройка под себя».

Запуск:  python examples/03_adapt_fewshot.py
"""

from __future__ import annotations

from dotenv import load_dotenv

from claude_toolkit import ClaudeClient
from claude_toolkit.adapt import SystemPromptBuilder, few_shot

# Роль и правила — стабильный системный промпт (кэшируется).
SYSTEM = (
    SystemPromptBuilder(role="Ты определяешь тональность отзыва.")
    .add_rule("Отвечай ровно одним словом: ПОЗИТИВ, НЕГАТИВ или НЕЙТРАЛ.")
    .add_rule("Никаких пояснений.")
    .build()
)

# Примеры вход->выход задают формат без дообучения.
EXAMPLES = [
    ("Отличный товар, всем советую!", "ПОЗИТИВ"),
    ("Ужас, деньги на ветер.", "НЕГАТИВ"),
    ("Обычный продукт, ничего особенного.", "НЕЙТРАЛ"),
]


def main() -> None:
    load_dotenv()
    client = ClaudeClient()

    shots = few_shot(EXAMPLES)
    for review in [
        "Прекрасное обслуживание, вернусь снова!",
        "Сломалось через день.",
        "Норм, но дороговато.",
    ]:
        msg = client.ask(review, system=SYSTEM, few_shot=shots, thinking=False)
        print(f"{review!r} -> {ClaudeClient.text_of(msg)}")


if __name__ == "__main__":
    main()
