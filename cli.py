"""CLI: чат с Claude (с кэшем и сводкой стоимости) и пачковый режим.

Запуск:
  python cli.py chat                 # интерактивный диалог
  python cli.py chat -m opus         # принудительно модель
  python cli.py batch tasks.txt      # пачка строк -> Batch API (-50%)

Перед запуском: скопируй .env.example в .env и впиши ANTHROPIC_API_KEY
(или экспортируй переменную окружения).
"""

from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv

from claude_toolkit import ClaudeClient, batch, config

_MODEL_ALIAS = {"opus": config.OPUS, "sonnet": config.SONNET, "haiku": config.HAIKU}


def cmd_chat(args: argparse.Namespace) -> int:
    client = ClaudeClient()
    model = _MODEL_ALIAS.get(args.model) if args.model else None
    system = args.system or "Ты полезный ассистент. Отвечай по делу и кратко."

    print("Чат с Claude. Пустая строка или Ctrl-D — выход.\n")
    history: list[dict[str, str]] = []
    while True:
        try:
            prompt = input("Ты: ").strip()
        except EOFError:
            break
        if not prompt:
            break

        # Передаём накопленную историю как few_shot-подобный префикс диалога.
        msg = client.ask(
            prompt,
            system=system,
            model=model,
            few_shot=history or None,
            cache=True,
        )
        answer = ClaudeClient.text_of(msg)
        print(f"Claude: {answer}\n")
        history.append({"role": "user", "content": prompt})
        history.append({"role": "assistant", "content": answer})
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    with open(args.file, encoding="utf-8") as f:
        tasks = [line.strip() for line in f if line.strip()]
    if not tasks:
        print("Файл пуст — нечего отправлять.", file=sys.stderr)
        return 1

    model = _MODEL_ALIAS.get(args.model, config.DEFAULT_MODEL) if args.model else config.DEFAULT_MODEL
    client = ClaudeClient()
    requests = [
        batch.make_request(f"task-{i}", task, model=model)
        for i, task in enumerate(tasks)
    ]

    print(f"Отправляю {len(requests)} задач в Batch API (модель {model}, -50%)...")
    batch_id = batch.submit(client.raw, requests)
    print(f"batch_id = {batch_id}. Жду готовности (обычно до часа)...")

    results = batch.wait_and_collect(client.raw, batch_id)
    print("\nГотово:\n")
    for i, task in enumerate(tasks):
        rid = f"task-{i}"
        print(f"--- {task[:60]} ---")
        print(results.get(rid, "(нет результата)"))
        print()
    return 0


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Claude Toolkit CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_chat = sub.add_parser("chat", help="интерактивный диалог")
    p_chat.add_argument("-m", "--model", choices=list(_MODEL_ALIAS), help="модель")
    p_chat.add_argument("-s", "--system", help="системный промпт")
    p_chat.set_defaults(func=cmd_chat)

    p_batch = sub.add_parser("batch", help="пачка задач из файла (по строке)")
    p_batch.add_argument("file", help="текстовый файл, одна задача на строку")
    p_batch.add_argument("-m", "--model", choices=list(_MODEL_ALIAS), help="модель")
    p_batch.set_defaults(func=cmd_batch)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
