# Claude Toolkit — максимум пользы от Claude при минимуме затрат

Python-тулкит поверх официального SDK `anthropic`. Помогает Claude «работать
больше, а тратить меньше» и адаптироваться под твои задачи.

## Сначала — честно

Две вещи, которые часто просят, в реальности **не существуют**, и этот репозиторий
их не делает (потому что их нельзя сделать):

- **Дообучение (fine-tuning) моделей Claude** — у Anthropic **нет публичного API**
  для дотренировки Claude своими данными. Веса модели менять нельзя.
- **«9 видов кэширования, улучшенных в 200х»** — такого нет. Реальный кэш —
  один (prompt caching), и он даёт до ~90% экономии, а не 200х.

Что **реально работает** и собрано здесь:

| Возможность | Эффект |
|---|---|
| **Prompt caching** | повторный префикс читается за ~0.1× цены → до ~90% дешевле |
| **Batch API** | −50% к цене на несрочных пачках запросов |
| **Роутинг моделей** | дешёвый Haiku для простого, Opus для сложного |
| **Подсчёт токенов** | оценка стоимости запроса **до** отправки |
| **Адаптация под задачи** | системные промпты + few-shot + memory tool — практичная замена «дообучению» |

## Установка

```bash
pip install -r requirements.txt
cp .env.example .env          # впиши свой ANTHROPIC_API_KEY
```

Ключ берётся в [консоли Anthropic](https://console.anthropic.com/).

## Быстрый старт

```python
from dotenv import load_dotenv
from claude_toolkit import ClaudeClient

load_dotenv()
client = ClaudeClient()

# Модель выбирается автоматически по сложности задачи, кэш включён.
msg = client.ask(
    "Назови три способа снизить расходы на Claude.",
    system="Ты эксперт по экономии на LLM. Отвечай кратко.",
)
print(ClaudeClient.text_of(msg))
# В консоль печатается сводка: модель, токены, % из кэша, ~стоимость.
```

## CLI

```bash
python cli.py chat                 # интерактивный чат (с кэшем и сводкой цены)
python cli.py chat -m haiku        # принудительно дешёвая модель
python cli.py batch tasks.txt      # пачка задач (строка = задача) через Batch API (-50%)
```

## Адаптация под задачи (вместо fine-tuning)

```python
from claude_toolkit import ClaudeClient
from claude_toolkit.adapt import SystemPromptBuilder, few_shot

system = (
    SystemPromptBuilder(role="Ты определяешь тональность отзыва.")
    .add_rule("Отвечай одним словом: ПОЗИТИВ / НЕГАТИВ / НЕЙТРАЛ.")
    .build()
)
shots = few_shot([
    ("Отличный товар!", "ПОЗИТИВ"),
    ("Деньги на ветер.", "НЕГАТИВ"),
])

client = ClaudeClient()
msg = client.ask("Сломалось через день.", system=system, few_shot=shots, thinking=False)
print(ClaudeClient.text_of(msg))   # -> НЕГАТИВ
```

Плюс **memory tool** (`claude_toolkit.adapt.FileMemory`) даёт Клоду файловую память
между сессиями — знания копятся в каталоге `memories/`, а не в весах модели.

## Структура

```
claude_toolkit/
  config.py     ID моделей и цены
  client.py     ClaudeClient: авто-кэш + роутинг + сводка стоимости
  caching.py    prompt caching: точки кэша, 1h TTL, прогрев
  batch.py      Batch API (-50%)
  tokens.py     подсчёт токенов и оценка стоимости
  routing.py    выбор модели по сложности
  adapt.py      системные промпты, few-shot, memory tool
cli.py          чат и пачковый режим из терминала
examples/       4 рабочих примера
tests/          тесты без обращения к сети
```

## Примеры

```bash
python examples/01_cached_chat.py      # кэш в действии (второй запрос дешевле)
python examples/02_batch_summarize.py  # Batch API, -50%
python examples/03_adapt_fewshot.py    # few-shot вместо дообучения
python examples/04_memory.py           # память между сессиями
```

## Тесты

```bash
pytest        # проверяют токены, роутинг и расстановку кэша (без сети)
```

## Модели по умолчанию

`claude-opus-4-8` (сложное) · `claude-sonnet-4-6` (баланс) · `claude-haiku-4-5` (дёшево/быстро).
Можно переопределить в любом вызове через `model=...`.
