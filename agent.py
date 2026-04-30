#!/usr/bin/env python3
"""
Агент ежедневного мониторинга рынка нейроинтерфейсов.

Использует Claude Opus 4.7 со встроенным веб-поиском для генерации
структурированных аналитических отчётов на русском языке.

Запуск:
    python agent.py
"""

import anthropic
import os
import re
import sys
from datetime import datetime
from pathlib import Path

try:
    import requests as _requests_lib
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False


SYSTEM_PROMPT = """Ты — старший аналитик рынка нейротехнологий. Твоя специализация — ежедневный мониторинг и глубокий анализ рыночных сигналов.

## Домены мониторинга

- Нейроинтерфейсы (BCI, инвазивные и неинвазивные)
- Wearable neurotech (EEG-гарнитуры, нейробэнды, нейростимуляторы)
- Neurofeedback устройства и платформы
- Biometric wearables (ЧСС, ЭКГ, ЭДК, температура, ГРВ)
- Mental health technology (цифровая психиатрия, цифровые терапии)
- Cognitive performance technology (когнитивное усиление, nootropics tech)
- Stress / burnout monitoring (мониторинг стресса, выгорания, восстановления)

## Типы сигналов для обнаружения

1. Новые компании и стартапы
2. Новые продукты и устройства (анонсы, запуски, бета-версии)
3. Новые технологии и исследования (патенты, статьи, клинические испытания)
4. Инвестиции и раунды финансирования (seed, Series A/B/C, M&A)
5. Изменения позиционирования компаний
6. Изменения стоимости и доступности устройств
7. Появление новых рыночных сегментов и применений

## Принципы анализа

Для каждого значимого сигнала обязательно объясняй:
- **Что произошло** — конкретный факт, без лишнего пересказа
- **Почему это важно** — рыночное значение события
- **Влияние на индустрию** — как это меняет расклад сил, тренды, конкуренцию
- **Влияние на нейроинтерфейсы для стресса и когниций** — как это затрагивает разработку устройств для мониторинга стресса, эмоций и когнитивных состояний

Не ограничивайся известными гипотезами и крупными игроками. Обращай особое внимание на:
- Нишевые применения нейротехнологий
- Неожиданные конвергенции с другими индустриями
- Ранние сигналы новых сегментов

Пиши по-русски. Используй структурированный Markdown с эмодзи-иконками для разделов."""


def build_user_prompt(date_str: str) -> str:
    return f"""Сегодня {date_str}. Проведи ежедневный мониторинг рынка нейроинтерфейсов и нейротехнологий.

Используй веб-поиск для поиска актуальных новостей и событий за последние 7-14 дней. Ищи по следующим направлениям:

**Продукты и технологии:**
- Новые BCI-устройства, EEG-гарнитуры, нейростимуляторы
- Wearable стресс-мониторы, биометрические трекеры
- Neurofeedback приложения и платформы
- Mental health tech, digital therapeutics

**Компании (включая, но не ограничиваясь):**
- Neuralink, Synchron, Precision Neuroscience (инвазивные BCI)
- Emotiv, Neurosity, OpenBCI, Muse/InteraXon (потребительские EEG)
- Kernel, Cognixion, BrainCo (нейроинтерфейсы)
- Myndlift, Neurotherapy, neurofeedback платформы
- Whoop, Oura, Garmin (биометрические wearables)
- Calm, Headspace + hardware партнёры

**Финансирование и рынок:**
- Раунды финансирования нейротех-стартапов
- M&A сделки в нейротех-пространстве
- Регуляторные одобрения (FDA, CE) нейроустройств

**Наука и исследования:**
- Клинические испытания нейроинтерфейсов
- Новые исследования по EEG, биометрии, когнитивным состояниям
- Патенты крупных игроков

---

Составь структурированный аналитический отчёт строго в следующем формате:

# 🧠 Дайджест рынка нейроинтерфейсов
## {date_str}

---

## 📌 Ключевые события недели
*Топ-5 самых важных событий с кратким объяснением значимости каждого*

---

## 🚀 Новые компании и продукты
*Стартапы, анонсы устройств, запуски, обновления продуктов*

---

## 💰 Инвестиции и финансирование
*Раунды, M&A, партнёрства, регуляторные одобрения*

---

## 🔬 Технологические и научные сигналы
*Исследования, патенты, клинические испытания, технологические прорывы*

---

## 📊 Изменения рынка и позиционирования
*Смена стратегий компаний, изменения цен, новые сегменты*

---

## 🧩 Аналитические выводы
*Тренды, паттерны, прогнозы, скрытые сигналы*

---

## 🎯 Влияние на разработку нейроинтерфейсов для стресса и когниций
*Конкретные выводы: как найденные события влияют на разработку устройств для мониторинга стресса, эмоций, когнитивных состояний и выгорания*

---
*Отчёт сгенерирован автоматически | Источники указаны в тексте*"""


def _split_text(text: str, max_len: int = 1900) -> list[str]:
    """Split long text into chunks that fit Notion's 2000-char limit."""
    if len(text) <= max_len:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:max_len])
        text = text[max_len:]
    return chunks


def _rich_text(content: str) -> list[dict]:
    return [{"type": "text", "text": {"content": chunk}} for chunk in _split_text(content)]


def markdown_to_notion_blocks(text: str) -> list[dict]:
    """Convert a Markdown report to a list of Notion block objects."""
    blocks = []
    for line in text.splitlines():
        # Strip inline bold markers for simplicity
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", line)

        if clean.startswith("# "):
            blocks.append({"object": "block", "type": "heading_1",
                           "heading_1": {"rich_text": _rich_text(clean[2:].strip())}})
        elif clean.startswith("## "):
            blocks.append({"object": "block", "type": "heading_2",
                           "heading_2": {"rich_text": _rich_text(clean[3:].strip())}})
        elif clean.startswith("### "):
            blocks.append({"object": "block", "type": "heading_3",
                           "heading_3": {"rich_text": _rich_text(clean[4:].strip())}})
        elif re.match(r"^---+$", clean.strip()):
            blocks.append({"object": "block", "type": "divider", "divider": {}})
        elif clean.startswith("- ") or clean.startswith("* "):
            content = clean[2:].strip()
            # Handle italic markers inside bullets
            content = re.sub(r"\*(.+?)\*", r"\1", content)
            blocks.append({"object": "block", "type": "bulleted_list_item",
                           "bulleted_list_item": {"rich_text": _rich_text(content)}})
        elif clean.strip() == "":
            # Skip blank lines — Notion handles spacing automatically
            pass
        else:
            # Paragraph — handle italic
            content = re.sub(r"\*(.+?)\*", r"\1", clean.strip())
            blocks.append({"object": "block", "type": "paragraph",
                           "paragraph": {"rich_text": _rich_text(content)}})
    return blocks


def post_to_notion(report_text: str, date_str: str) -> None:
    """Post the report to a Notion database page. No-op if env vars are missing."""
    if not _REQUESTS_AVAILABLE:
        print("\n  ⚠️  Пакет requests не установлен — Notion интеграция пропущена.")
        print("     Установи его командой:  pip install requests")
        return

    token = os.environ.get("NOTION_TOKEN")
    database_id = os.environ.get("NOTION_DATABASE_ID")
    if not token or not database_id:
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28",
    }

    blocks = markdown_to_notion_blocks(report_text)

    # Notion allows max 100 children blocks in a single request
    first_batch = blocks[:100]

    payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "title": {
                "title": [{"type": "text", "text": {"content": f"Нейротех дайджест {date_str}"}}]
            }
        },
        "children": first_batch,
    }

    print("\n  📤 Публикация в Notion...", end="", flush=True)

    resp = _requests_lib.post("https://api.notion.com/v1/pages", headers=headers, json=payload)
    if resp.status_code not in (200, 201):
        print(f"\n  ❌ Ошибка Notion ({resp.status_code}): {resp.text[:200]}")
        return

    page_id = resp.json()["id"]

    # Append remaining blocks in batches of 100
    remaining = blocks[100:]
    while remaining:
        batch = remaining[:100]
        remaining = remaining[100:]
        patch_resp = _requests_lib.patch(
            f"https://api.notion.com/v1/blocks/{page_id}/children",
            headers=headers,
            json={"children": batch},
        )
        if patch_resp.status_code not in (200, 201):
            print(f"\n  ⚠️  Часть блоков не добавлена ({patch_resp.status_code}): {patch_resp.text[:200]}")
            break

    notion_url = f"https://notion.so/{page_id.replace('-', '')}"
    print(f" готово!")
    print(f"  🔗 Notion: {notion_url}")


def run_agent() -> None:
    client = anthropic.Anthropic()

    today = datetime.now()
    date_str = today.strftime("%d.%m.%Y")
    file_date = today.strftime("%Y-%m-%d")

    print(f"\n{'═' * 62}")
    print(f"  🧠 Мониторинг рынка нейроинтерфейсов — {date_str}")
    print(f"{'═' * 62}")
    print("  Модель: Claude Opus 4.7")
    print("  Веб-поиск: активен")
    if os.environ.get("NOTION_TOKEN") and os.environ.get("NOTION_DATABASE_ID"):
        print("  Notion:    активен")
    print(f"{'─' * 62}\n")
    print("⏳ Запуск анализа (обычно 2–4 минуты)...\n")

    system = [
        {
            "type": "text",
            "text": SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }
    ]

    user_message = {"role": "user", "content": build_user_prompt(date_str)}
    messages = [user_message]
    full_report = ""
    final_response = None
    max_continuations = 5

    for iteration in range(max_continuations):
        if iteration > 0:
            print(f"\n[Продолжение поиска, итерация {iteration + 1}...]\n")

        with client.messages.stream(
            model="claude-opus-4-7",
            max_tokens=8000,
            system=system,
            thinking={"type": "adaptive"},
            tools=[{"type": "web_search_20260209", "name": "web_search"}],
            messages=messages,
        ) as stream:
            for event in stream:
                if event.type == "content_block_start":
                    block = getattr(event, "content_block", None)
                    if block and getattr(block, "type", None) == "server_tool_use":
                        query = getattr(block, "input", {})
                        if isinstance(query, dict) and "query" in query:
                            print(
                                f"\n  🔍 Поиск: «{query['query']}»",
                                end="",
                                flush=True,
                            )
                        else:
                            print(f"\n  🔍 Поиск...", end="", flush=True)

                elif event.type == "content_block_delta":
                    delta = getattr(event, "delta", None)
                    if delta and getattr(delta, "type", None) == "text_delta":
                        text = delta.text
                        print(text, end="", flush=True)
                        full_report += text

            final_response = stream.get_final_message()

        if final_response.stop_reason == "end_turn":
            break
        elif final_response.stop_reason == "pause_turn":
            messages = [
                user_message,
                {"role": "assistant", "content": final_response.content},
            ]
        else:
            break

    reports_dir = Path("reports")
    reports_dir.mkdir(exist_ok=True)
    report_path = reports_dir / f"{file_date}.md"

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(full_report)

    post_to_notion(full_report, date_str)

    usage = final_response.usage if final_response else None
    cost_usd = 0.0
    if usage:
        inp = usage.input_tokens
        out = usage.output_tokens
        cached = getattr(usage, "cache_read_input_tokens", 0) or 0
        cost_usd = (inp * 5 + out * 25 - cached * 4.5) / 1_000_000

    print(f"\n\n{'═' * 62}")
    print(f"  ✅ Готово!")
    print(f"{'─' * 62}")
    print(f"  📄 Отчёт: {report_path}")
    if usage:
        print(f"  📊 Токены: вход {usage.input_tokens:,} | выход {usage.output_tokens:,}")
        if cached:
            print(f"  ♻️  Кэш:   {cached:,} токенов из кэша")
        print(f"  💵 Стоимость: ~${cost_usd:.3f}")
    print(f"{'═' * 62}\n")


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\n❌ Ошибка: переменная ANTHROPIC_API_KEY не установлена")
        print()
        print("   Как получить ключ:")
        print("   1. Зайди на https://console.anthropic.com/")
        print("   2. Settings → API Keys → Create Key")
        print()
        print("   Как установить:")
        print("   export ANTHROPIC_API_KEY='sk-ant-...'")
        print()
        print("   Или создай файл .env и добавь строку:")
        print("   ANTHROPIC_API_KEY=sk-ant-...")
        print()
        sys.exit(1)

    try:
        run_agent()
    except anthropic.AuthenticationError:
        print("\n❌ Неверный API-ключ. Проверь ANTHROPIC_API_KEY.")
        sys.exit(1)
    except anthropic.RateLimitError:
        print("\n⚠️  Превышен лимит запросов. Подожди минуту и попробуй снова.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⛔ Анализ прерван пользователем.")
        sys.exit(0)
