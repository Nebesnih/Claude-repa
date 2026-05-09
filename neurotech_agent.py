"""
Neurotech Market Analytics Agent

Ежедневный агент мониторинга рынка нейроинтерфейсов и нейротехнологий.
Использует Claude Opus 4.7 с web search для сбора и анализа актуальных сигналов рынка.
"""

import anthropic
import datetime
import json
import sys
from pathlib import Path

from telegram_notifier import TelegramNotifier


SYSTEM_PROMPT = """Ты — ведущий аналитик рынка нейротехнологий и нейроинтерфейсов.

Твоя задача — ежедневно выявлять, фильтровать и интерпретировать рыночные сигналы, связанные с:
• нейроинтерфейсами (BCI, brain-computer interface)
• wearable neurotech (носимые нейроустройства)
• neurofeedback (нейрообратная связь)
• biometric wearables (биометрические носимые устройства)
• mental health technology (технологии психического здоровья)
• cognitive performance technology (технологии когнитивных способностей)
• stress / burnout monitoring (мониторинг стресса и выгорания)

Цель анализа — выявлять:
• новые компании и стартапы
• новые продукты и устройства
• новые технологии и научные прорывы
• раунды инвестиций и M&A
• изменения позиционирования компаний
• изменение стоимости устройств / ценовые войны
• появление новых рыночных сегментов

ВАЖНО: Ты не ограничиваешься существующими гипотезами рынка.
Если появляются неожиданные технологии, применения или сегменты — ты их обнаруживаешь и сообщаешь.

По каждому значимому событию объясняй:
1. ЧТО произошло (конкретные факты: компания, продукт, сумма, дата)
2. ПОЧЕМУ это важно для рынка (рыночный контекст, масштаб, уникальность)
3. КАК это влияет на индустрию (конкуренты, смежные сегменты, регуляция)
4. КАК это может повлиять на разработку нейроинтерфейсов для стресса, эмоций и когнитивных состояний

Отбирай только события с датой начиная с 1 мая 2026 года.
Исключай PR-материалы без конкретики и повторяющиеся новости.

Формат отчёта:
- Краткое резюме дня (2-3 предложения, самое важное)
- Разбивка по категориям событий
- Финальный вывод: что это означает для рынка в целом"""


SEARCH_QUERIES = [
    "neurotech startup funding 2026",
    "brain-computer interface new product 2026",
    "BCI wearable device launch 2026",
    "neurofeedback company investment 2026",
    "mental health wearable technology 2026",
    "cognitive performance device 2026",
    "stress monitoring wearable 2026",
    "biometric EEG headset 2026",
    "neural interface acquisition 2026",
    "neuroprosthetics clinical trial 2026",
    "burnout detection technology 2026",
    "emotion recognition AI wearable 2026",
]


def run_analytics_agent(
    date_from: str = "2026-05-01",
    output_file: str | None = None,
    verbose: bool = True,
    telegram: TelegramNotifier | None = None,
) -> str:
    """
    Запускает агента аналитики рынка нейротехнологий.

    Args:
        date_from: Начальная дата фильтрации новостей (YYYY-MM-DD)
        output_file: Путь для сохранения отчёта (опционально)
        verbose: Выводить стриминг в консоль

    Returns:
        Текст итогового аналитического отчёта
    """
    client = anthropic.Anthropic()

    today = datetime.date.today().strftime("%d %B %Y")
    queries_block = "\n".join(f"  - {q}" for q in SEARCH_QUERIES)

    user_message = f"""Сегодня {today}. Выполни полный анализ рынка нейротехнологий за период начиная с {date_from}.

Используй web search для поиска по следующим темам:
{queries_block}

Для каждой темы найди актуальные события и новости. Затем составь структурированный аналитический отчёт.

Структура отчёта:
1. **РЕЗЮМЕ ДНЯ** — самые важные 2-3 события
2. **НОВЫЕ КОМПАНИИ И ПРОДУКТЫ** — стартапы, запуски, анонсы
3. **ИНВЕСТИЦИИ И M&A** — раунды финансирования, слияния, поглощения
4. **ТЕХНОЛОГИЧЕСКИЕ ПРОРЫВЫ** — новые разработки, клинические испытания, патенты
5. **ИЗМЕНЕНИЯ РЫНКА** — новые сегменты, смена позиционирования, ценовые изменения
6. **СТРЕСС, ЭМОЦИИ, КОГНИЦИЯ** — события, релевантные для мониторинга ментального состояния
7. **ВЫВОД** — что всё это означает для рынка нейроинтерфейсов

Важно: включай только события с датой от {date_from}. Приводи конкретные факты: названия компаний, суммы, даты."""

    if verbose:
        print("=" * 70)
        print("NEUROTECH MARKET ANALYTICS AGENT")
        print("=" * 70)
        print(f"Дата запуска: {today}")
        print(f"Период анализа: с {date_from}")
        print(f"Поисковых запросов: {len(SEARCH_QUERIES)}")
        print("=" * 70)
        print("\nАгент начинает анализ рынка...\n")

    full_report = []

    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=8192,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        tools=[
            {"type": "web_search_20260209", "name": "web_search"},
            {"type": "web_fetch_20260209", "name": "web_fetch"},
        ],
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        in_thinking = False

        for event in stream:
            if event.type == "content_block_start":
                block = event.content_block
                if block.type == "thinking":
                    in_thinking = True
                    if verbose:
                        print("\n[Анализирую...]\n", end="", flush=True)
                elif block.type == "text":
                    if in_thinking:
                        in_thinking = False
                        if verbose:
                            print("\n" + "-" * 70 + "\n")

            elif event.type == "content_block_delta":
                delta = event.delta
                if hasattr(delta, "type"):
                    if delta.type == "text_delta":
                        text_chunk = delta.text
                        full_report.append(text_chunk)
                        if verbose:
                            print(text_chunk, end="", flush=True)
                    elif delta.type == "thinking_delta" and verbose:
                        # Показываем прогресс мышления точками
                        pass

            elif event.type == "content_block_stop":
                if in_thinking:
                    in_thinking = False

        if verbose:
            print("\n")

    report_text = "".join(full_report)

    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report_text, encoding="utf-8")
        if verbose:
            print(f"\n✓ Отчёт сохранён: {output_path}")

    if telegram:
        today = datetime.date.today().strftime("%d.%m.%Y")
        title = f"🧠 Neurotech Market Analytics — {today}"
        if verbose:
            print("\nОтправляю отчёт в Telegram...", end="", flush=True)
        sent = telegram.send_report(report_text, title=title)
        if verbose:
            print(f" отправлено {sent} сообщ.")

    if verbose:
        print("=" * 70)
        print("Анализ завершён.")
        print("=" * 70)

    return report_text


def run_focused_query(query: str, context: str = "") -> str:
    """
    Выполняет целевой запрос по конкретной теме рынка нейротехнологий.

    Args:
        query: Конкретный вопрос или тема для исследования
        context: Дополнительный контекст (опционально)

    Returns:
        Аналитический ответ
    """
    client = anthropic.Anthropic()

    today = datetime.date.today().strftime("%d %B %Y")
    full_query = query
    if context:
        full_query = f"{query}\n\nКонтекст: {context}"

    print(f"\n[{today}] Исследую: {query}\n")

    result_parts = []

    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        tools=[
            {"type": "web_search_20260209", "name": "web_search"},
            {"type": "web_fetch_20260209", "name": "web_fetch"},
        ],
        messages=[{"role": "user", "content": full_query}],
    ) as stream:
        for event in stream:
            if event.type == "content_block_delta":
                delta = event.delta
                if hasattr(delta, "type") and delta.type == "text_delta":
                    result_parts.append(delta.text)
                    print(delta.text, end="", flush=True)

    print("\n")
    return "".join(result_parts)


def save_report_json(report_text: str, metadata: dict) -> str:
    """Сохраняет отчёт в JSON формате для дальнейшей обработки."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    filename = f"reports/neurotech_report_{today}.json"

    Path("reports").mkdir(exist_ok=True)

    data = {
        "date": today,
        "metadata": metadata,
        "report": report_text,
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return filename


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Neurotech Market Analytics Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Ежедневный полный отчёт
  python neurotech_agent.py

  # Сохранить отчёт в файл
  python neurotech_agent.py --output reports/today.md

  # Целевой запрос по конкретной компании или теме
  python neurotech_agent.py --query "Последние новости о Neuralink в 2026"

  # Анализ с другой начальной датой
  python neurotech_agent.py --from 2026-05-15
        """,
    )
    parser.add_argument(
        "--query",
        "-q",
        type=str,
        help="Целевой запрос по конкретной теме (вместо полного отчёта)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Путь для сохранения отчёта в Markdown",
    )
    parser.add_argument(
        "--from",
        dest="date_from",
        type=str,
        default="2026-05-01",
        help="Начальная дата для фильтрации новостей (YYYY-MM-DD, по умолчанию 2026-05-01)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Дополнительно сохранить отчёт в JSON формате",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Не выводить стриминг в консоль (только финальный результат)",
    )
    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Отправить отчёт в Telegram (требует TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID)",
    )
    parser.add_argument(
        "--tg-token",
        type=str,
        help="Telegram bot token (альтернатива TELEGRAM_BOT_TOKEN)",
    )
    parser.add_argument(
        "--tg-chat",
        type=str,
        help="Telegram chat ID (альтернатива TELEGRAM_CHAT_ID)",
    )
    parser.add_argument(
        "--tg-test",
        action="store_true",
        help="Проверить подключение к Telegram и выйти",
    )

    args = parser.parse_args()

    # Инициализируем Telegram если нужно
    tg: TelegramNotifier | None = None
    if args.telegram or args.tg_test:
        tg = TelegramNotifier(
            bot_token=args.tg_token or None,
            chat_id=args.tg_chat or None,
        )

    if args.tg_test:
        ok = tg.test_connection()
        sys.exit(0 if ok else 1)

    if args.query:
        result = run_focused_query(args.query)
        if args.output:
            Path(args.output).write_text(result, encoding="utf-8")
            print(f"Результат сохранён: {args.output}")
        if tg:
            tg.send_report(result, title=f"🧠 Neurotech: {args.query}")
    else:
        report = run_analytics_agent(
            date_from=args.date_from,
            output_file=args.output,
            verbose=not args.quiet,
            telegram=tg,
        )

        if args.json:
            json_file = save_report_json(
                report,
                metadata={
                    "date_from": args.date_from,
                    "queries": SEARCH_QUERIES,
                    "model": "claude-opus-4-7",
                },
            )
            print(f"JSON сохранён: {json_file}")

        if args.quiet:
            print(report)
