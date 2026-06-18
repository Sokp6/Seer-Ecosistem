"""Адаптация Claude под задачи — практичная замена «дообучению».

Fine-tuning моделей Claude в API недоступен. Но адаптировать поведение под
конкретную задачу можно несколькими реальными способами:

  1. Системный промпт — задать роль, правила, стиль (SystemPromptBuilder).
  2. Few-shot — показать примеры вход->выход (few_shot).
  3. Memory tool — дать Клоду файловую память между сессиями (FileMemory).

Few-shot примеры стоит держать в стабильном префиксе (до точки кэша), чтобы
они кэшировались и не оплачивались на каждом запросе по полной.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SystemPromptBuilder:
    """Собрать системный промпт из роли, правил и примера стиля.

    Держим текст СТАБИЛЬНЫМ: не вставляй сюда дату/uuid/имя пользователя —
    иначе сломаешь prompt caching. Динамику клади в сообщения.
    """

    role: str = ""
    rules: list[str] = field(default_factory=list)
    style: str = ""

    def add_rule(self, rule: str) -> "SystemPromptBuilder":
        self.rules.append(rule)
        return self

    def build(self) -> str:
        parts: list[str] = []
        if self.role:
            parts.append(self.role.strip())
        if self.rules:
            parts.append("Правила:\n" + "\n".join(f"- {r}" for r in self.rules))
        if self.style:
            parts.append("Стиль ответа:\n" + self.style.strip())
        return "\n\n".join(parts)


def few_shot(examples: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """Превратить пары (вход, выход) в messages для few-shot обучения в контексте.

    Эти сообщения идут В НАЧАЛЕ messages (до реального вопроса), демонстрируя
    Клоду нужный формат ответа без всякого дообучения.
    """
    msgs: list[dict[str, Any]] = []
    for user_in, assistant_out in examples:
        msgs.append({"role": "user", "content": user_in})
        msgs.append({"role": "assistant", "content": assistant_out})
    return msgs


# Описание memory-tool для передачи в tools=[...]
MEMORY_TOOL = {"type": "memory_20250818", "name": "memory"}


class FileMemory:
    """Файловый бэкенд memory tool: Claude читает/пишет файлы в каталоге памяти.

    Это даёт «память между сессиями» — Клод сам складывает заметки и сверяется
    с ними в будущих задачах. Практичная замена дообучению: знания накапливаются
    в файлах, а не в весах модели.

    Поддерживает команды memory tool: view, create, str_replace, insert,
    delete, rename. Все пути ограничены каталогом памяти (без выхода наружу).
    """

    def __init__(self, root: str | os.PathLike[str] = "memories") -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve(self, rel: str) -> Path:
        # /memories/foo -> root/foo ; защита от обхода каталога
        rel = rel.lstrip("/")
        if rel.startswith("memories/"):
            rel = rel[len("memories/") :]
        target = (self.root / rel).resolve()
        if not str(target).startswith(str(self.root)):
            raise ValueError(f"путь вне каталога памяти: {rel}")
        return target

    def handle(self, command: dict[str, Any]) -> str:
        """Выполнить одну команду memory tool и вернуть текстовый результат."""
        cmd = command.get("command")
        path = command.get("path", "")

        if cmd == "view":
            target = self._resolve(path)
            if target.is_dir():
                return "\n".join(sorted(p.name for p in target.iterdir())) or "(пусто)"
            return target.read_text(encoding="utf-8") if target.exists() else "(нет файла)"

        if cmd == "create":
            target = self._resolve(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(command.get("file_text", ""), encoding="utf-8")
            return f"создан {path}"

        if cmd == "str_replace":
            target = self._resolve(path)
            text = target.read_text(encoding="utf-8")
            text = text.replace(command.get("old_str", ""), command.get("new_str", ""))
            target.write_text(text, encoding="utf-8")
            return f"обновлён {path}"

        if cmd == "insert":
            target = self._resolve(path)
            lines = target.read_text(encoding="utf-8").splitlines(keepends=True)
            idx = int(command.get("insert_line", len(lines)))
            lines.insert(idx, command.get("insert_text", ""))
            target.write_text("".join(lines), encoding="utf-8")
            return f"вставлено в {path}"

        if cmd == "delete":
            target = self._resolve(path)
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
            return f"удалён {path}"

        if cmd == "rename":
            src = self._resolve(path)
            dst = self._resolve(command.get("new_path", ""))
            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)
            return f"переименован {path} -> {command.get('new_path')}"

        return f"неизвестная команда memory tool: {cmd}"
