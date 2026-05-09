"""
Telegram Notifier для Neurotech Analytics Agent

Отправляет аналитические отчёты в Telegram чат/канал.

Переменные окружения:
    TELEGRAM_BOT_TOKEN  — токен бота от @BotFather
    TELEGRAM_CHAT_ID    — ID чата, канала или группы

Как получить:
    1. Создать бота: @BotFather → /newbot → скопировать токен
    2. Узнать chat_id: написать боту, открыть
       https://api.telegram.org/bot<TOKEN>/getUpdates
       и найти "chat":{"id": ...}
    3. Для канала: добавить бота как администратора, использовать @channel_name или числовой ID
"""

import os
import time
import urllib.request
import urllib.parse
import urllib.error
import json


TELEGRAM_MAX_LENGTH = 4096
TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/{method}"


class TelegramNotifier:
    def __init__(self, bot_token: str | None = None, chat_id: str | None = None):
        self.bot_token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")

        if not self.bot_token:
            raise ValueError(
                "Укажи TELEGRAM_BOT_TOKEN через переменную окружения или параметр bot_token"
            )
        if not self.chat_id:
            raise ValueError(
                "Укажи TELEGRAM_CHAT_ID через переменную окружения или параметр chat_id"
            )

    def _api_url(self, method: str) -> str:
        return TELEGRAM_API_BASE.format(token=self.bot_token, method=method)

    def _post(self, method: str, payload: dict) -> dict:
        url = self._api_url(method)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            raise RuntimeError(f"Telegram API error {e.code}: {body}") from e

    def send_message(self, text: str, parse_mode: str = "HTML") -> dict:
        """Отправляет одно сообщение (до 4096 символов)."""
        return self._post("sendMessage", {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        })

    def send_report(self, report: str, title: str = "") -> int:
        """
        Отправляет длинный отчёт, разбивая на части по абзацам.

        Returns:
            Количество отправленных сообщений
        """
        chunks = _split_report(report, title)
        sent = 0
        for i, chunk in enumerate(chunks):
            self.send_message(chunk)
            sent += 1
            # Небольшая пауза между сообщениями, чтобы не задеть rate limit
            if i < len(chunks) - 1:
                time.sleep(0.5)
        return sent

    def test_connection(self) -> bool:
        """Проверяет подключение, отправляя тестовое сообщение."""
        try:
            self.send_message("✅ <b>Neurotech Analytics Agent</b> подключён и готов к работе.")
            return True
        except Exception as e:
            print(f"Ошибка подключения к Telegram: {e}")
            return False


def _split_report(report: str, title: str = "") -> list[str]:
    """
    Разбивает отчёт на части, не превышающие TELEGRAM_MAX_LENGTH.
    Старается разрезать по границам абзацев.
    """
    # Конвертируем Markdown в безопасный HTML для Telegram
    formatted = _md_to_telegram_html(report)

    header = ""
    if title:
        header = f"<b>{_escape_html(title)}</b>\n\n"

    chunks: list[str] = []
    paragraphs = formatted.split("\n\n")
    current = header
    is_first = True

    for para in paragraphs:
        candidate = (current + "\n\n" + para) if current.strip() else para
        if len(candidate) <= TELEGRAM_MAX_LENGTH:
            current = candidate
        else:
            # Текущий чанк заполнен — сохраняем и начинаем новый
            if current.strip():
                chunks.append(current.strip())
            # Если сам абзац длиннее лимита — режем по символам
            if len(para) > TELEGRAM_MAX_LENGTH:
                for sub in _split_by_length(para, TELEGRAM_MAX_LENGTH):
                    chunks.append(sub)
                current = ""
            else:
                current = para
        is_first = False

    if current.strip():
        chunks.append(current.strip())

    # Добавляем номера частей если их больше одной
    if len(chunks) > 1:
        total = len(chunks)
        chunks = [
            f"({i + 1}/{total})\n\n{chunk}"
            for i, chunk in enumerate(chunks)
        ]

    return chunks if chunks else [header or report[:TELEGRAM_MAX_LENGTH]]


def _split_by_length(text: str, max_len: int) -> list[str]:
    """Разбивает текст на части по max_len символов."""
    parts = []
    while len(text) > max_len:
        # Ищем последний перенос строки в пределах лимита
        cut = text.rfind("\n", 0, max_len)
        if cut == -1:
            cut = max_len
        parts.append(text[:cut].strip())
        text = text[cut:].strip()
    if text:
        parts.append(text)
    return parts


def _escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _md_to_telegram_html(text: str) -> str:
    """
    Конвертирует базовый Markdown в HTML для Telegram.
    Поддерживает: **bold**, # заголовки, - списки, `code`.
    """
    import re

    lines = text.split("\n")
    result = []

    for line in lines:
        # Заголовки ## → <b>
        if line.startswith("### "):
            line = "<b>" + _escape_html(line[4:]) + "</b>"
        elif line.startswith("## "):
            line = "<b>" + _escape_html(line[3:]) + "</b>"
        elif line.startswith("# "):
            line = "<b>" + _escape_html(line[2:]) + "</b>"
        else:
            # Экранируем HTML-спецсимволы в обычном тексте
            line = _escape_html(line)
            # **bold** → <b>bold</b>
            line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
            # *italic* → <i>italic</i>
            line = re.sub(r"\*(.+?)\*", r"<i>\1</i>", line)
            # `code` → <code>code</code>
            line = re.sub(r"`(.+?)`", r"<code>\1</code>", line)

        result.append(line)

    return "\n".join(result)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Проверка Telegram подключения")
    parser.add_argument("--token", help="Bot token (или из TELEGRAM_BOT_TOKEN)")
    parser.add_argument("--chat", help="Chat ID (или из TELEGRAM_CHAT_ID)")
    args = parser.parse_args()

    notifier = TelegramNotifier(
        bot_token=args.token,
        chat_id=args.chat,
    )
    ok = notifier.test_connection()
    print("Подключение успешно!" if ok else "Ошибка подключения.")
