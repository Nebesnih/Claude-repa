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
import sys
from datetime import datetime
from pathlib import Path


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
