"""Пример 4: память между сессиями через memory tool (замена «дообучению»).

Claude сам пишет заметки в файловую память и читает их в будущем. Знания
накапливаются в файлах каталога memories/, а не в весах модели.

Здесь — ручной агентный цикл: ловим вызовы memory tool, выполняем их через
FileMemory и возвращаем результат обратно модели.

Запуск:  python examples/04_memory.py
"""

from __future__ import annotations

from dotenv import load_dotenv

from claude_toolkit import ClaudeClient, config
from claude_toolkit.adapt import MEMORY_TOOL, FileMemory


def run_turn(client: ClaudeClient, memory: FileMemory, user_text: str) -> str:
    """Один ход диалога с обработкой вызовов memory tool до финального ответа."""
    messages: list[dict] = [{"role": "user", "content": user_text}]

    while True:
        resp = client.raw.messages.create(
            model=config.SONNET,
            max_tokens=2048,
            tools=[MEMORY_TOOL],
            messages=messages,
        )

        if resp.stop_reason != "tool_use":
            return "".join(b.text for b in resp.content if b.type == "text")

        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if block.type == "tool_use" and block.name == "memory":
                output = memory.handle(block.input)
                results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": output}
                )
        messages.append({"role": "user", "content": results})


def main() -> None:
    load_dotenv()
    client = ClaudeClient(verbose=False)
    memory = FileMemory("memories")

    print("Сессия 1: сообщаю предпочтение.")
    print(run_turn(client, memory, "Запомни: мой любимый язык — Python. Сохрани это в память."))

    print("\nСессия 2 (новый запрос): проверяю, что Клод помнит.")
    print(run_turn(client, memory, "Какой мой любимый язык программирования? Загляни в память."))


if __name__ == "__main__":
    main()
