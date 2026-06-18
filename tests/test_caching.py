"""Тесты расстановки точек кэша (структура payload, без сети)."""

from __future__ import annotations

from claude_toolkit import caching
from claude_toolkit.adapt import FileMemory, SystemPromptBuilder, few_shot


def test_cached_system_puts_cache_control_on_last_block():
    blocks = caching.cached_system("инструкция", ttl="5m")
    assert blocks[-1]["cache_control"] == {"type": "ephemeral"}
    assert blocks[-1]["text"] == "инструкция"


def test_cached_system_1h_ttl():
    blocks = caching.cached_system("инструкция", ttl="1h")
    assert blocks[-1]["cache_control"]["ttl"] == "1h"


def test_cache_last_block_does_not_mutate_input():
    original = [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]
    result = caching.cache_last_block(original)
    assert "cache_control" not in original[-1]  # вход не тронут
    assert result[-1]["cache_control"] == {"type": "ephemeral"}


def test_few_shot_alternates_roles():
    msgs = few_shot([("вход1", "выход1"), ("вход2", "выход2")])
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]
    assert msgs[0]["content"] == "вход1"
    assert msgs[1]["content"] == "выход1"


def test_system_prompt_builder():
    sp = SystemPromptBuilder(role="Ты бот").add_rule("Будь краток").build()
    assert "Ты бот" in sp
    assert "Будь краток" in sp


def test_file_memory_create_and_view(tmp_path):
    mem = FileMemory(tmp_path / "mem")
    mem.handle({"command": "create", "path": "/memories/note.txt", "file_text": "привет"})
    out = mem.handle({"command": "view", "path": "/memories/note.txt"})
    assert out == "привет"


def test_file_memory_blocks_path_traversal(tmp_path):
    mem = FileMemory(tmp_path / "mem")
    try:
        mem.handle({"command": "view", "path": "../../etc/passwd"})
    except ValueError:
        return
    raise AssertionError("обход каталога должен быть запрещён")
