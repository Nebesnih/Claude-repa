"""
Telegram Bot для запуска Neurotech Analytics Agent.

Команды:
    /run   — запустить полный анализ рынка
    /help  — показать справку

Переменные окружения:
    TELEGRAM_BOT_TOKEN  — токен бота
    TELEGRAM_CHAT_ID    — разрешённый chat_id (только этот пользователь может запускать)
    ANTHROPIC_API_KEY   — ключ Anthropic API
"""

import os
import time
import json
import threading
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime

from telegram_notifier import TelegramNotifier
from neurotech_agent import run_analytics_agent


TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/{method}"


def api_call(token: str, method: str, payload: dict = {}) -> dict:
    url = TELEGRAM_API_BASE.format(token=token, method=method)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_updates(token: str, offset: int = 0) -> list:
    try:
        result = api_call(token, "getUpdates", {
            "offset": offset,
            "timeout": 30,
            "allowed_updates": ["message"],
        })
        return result.get("result", [])
    except Exception:
        return []


def send_message(token: str, chat_id: str, text: str) -> None:
    try:
        api_call(token, "sendMessage", {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
        })
    except Exception as e:
        print(f"Ошибка отправки сообщения: {e}")


def handle_run(token: str, chat_id: str, notifier: TelegramNotifier) -> None:
    """Запускает агента в отдельном потоке."""
    send_message(token, chat_id, "⏳ Запускаю анализ рынка нейротехнологий... Это займёт 5-10 минут.")

    def run():
        try:
            run_analytics_agent(
                date_from="2026-05-01",
                verbose=False,
                telegram=notifier,
            )
        except Exception as e:
            send_message(token, chat_id, f"❌ Ошибка при анализе: {e}")

    thread = threading.Thread(target=run, daemon=True)
    thread.start()


def run_bot() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    allowed_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    if not token:
        raise ValueError("Укажи TELEGRAM_BOT_TOKEN")
    if not allowed_chat_id:
        raise ValueError("Укажи TELEGRAM_CHAT_ID")

    notifier = TelegramNotifier(bot_token=token, chat_id=allowed_chat_id)

    print(f"[{datetime.now():%H:%M:%S}] Бот запущен. Ожидаю команды...")
    send_message(token, allowed_chat_id, "✅ <b>Neurotech Bot</b> запущен и готов к работе.\n\nКоманды:\n/run — запустить анализ рынка\n/help — справка")

    offset = 0
    while True:
        updates = get_updates(token, offset)

        for update in updates:
            offset = update["update_id"] + 1
            message = update.get("message", {})
            chat_id = str(message.get("chat", {}).get("id", ""))
            text = message.get("text", "").strip()

            # Игнорируем сообщения не от разрешённого пользователя
            if chat_id != allowed_chat_id:
                continue

            print(f"[{datetime.now():%H:%M:%S}] Команда: {text}")

            if text in ("/run", "/run@" + token.split(":")[0]):
                handle_run(token, chat_id, notifier)

            elif text in ("/help", "/start"):
                send_message(token, chat_id,
                    "🧠 <b>Neurotech Analytics Bot</b>\n\n"
                    "Команды:\n"
                    "/run — запустить полный анализ рынка нейротехнологий\n"
                    "/help — показать эту справку\n\n"
                    "Анализ занимает 5-10 минут. Результат придёт сюда же."
                )

            else:
                send_message(token, chat_id, "Неизвестная команда. Напиши /help для справки.")

        time.sleep(1)


if __name__ == "__main__":
    run_bot()
