# Агент мониторинга рынка нейроинтерфейсов

Ежедневный аналитический агент на базе Claude Opus 4.7.  
Ищет актуальные события по рынку нейротехнологий и генерирует структурированный отчёт на русском языке.

## Что анализирует

**Домены:**
- Нейроинтерфейсы (BCI, инвазивные и неинвазивные)
- Wearable neurotech (EEG-гарнитуры, нейробэнды)
- Neurofeedback устройства и платформы
- Biometric wearables (ЧСС, ЭКГ, ЭДК, температура)
- Mental health technology
- Cognitive performance technology
- Stress / burnout monitoring

**Типы сигналов:**
- Новые компании и продукты
- Инвестиции и финансирование
- Технологические исследования
- Изменения позиционирования и цен
- Новые рыночные сегменты

## Быстрый старт

### 1. Установка

```bash
pip install -r requirements.txt
```

### 2. API-ключ

Получи ключ на [console.anthropic.com](https://console.anthropic.com/) → Settings → API Keys

```bash
export ANTHROPIC_API_KEY='sk-ant-...'
```

Или создай файл `.env` (скопируй из `.env.example`):
```
ANTHROPIC_API_KEY=sk-ant-...
```

Если используешь `.env`, установи `python-dotenv` и добавь в начало `agent.py`:
```python
from dotenv import load_dotenv
load_dotenv()
```

### 3. Запуск

```bash
python agent.py
```

Анализ занимает **2–4 минуты**. Отчёт сохраняется в папку `reports/YYYY-MM-DD.md`.

## Структура отчёта

- 📌 Ключевые события недели
- 🚀 Новые компании и продукты  
- 💰 Инвестиции и финансирование
- 🔬 Технологические и научные сигналы
- 📊 Изменения рынка и позиционирования
- 🧩 Аналитические выводы
- 🎯 Влияние на нейроинтерфейсы для стресса и когниций

## Notion — отчёты на телефоне и планшете

Если хочешь получать отчёты в Notion (открываются на любом устройстве):

### 1. Создай интеграцию Notion

1. Зайди на [notion.so/my-integrations](https://www.notion.so/my-integrations)
2. Нажми **New integration** → дай любое имя (например, `Нейротех агент`) → **Save**
3. Скопируй **Internal Integration Token** — это твой `NOTION_TOKEN` (начинается с `ntn_`)

### 2. Создай базу данных в Notion

1. В Notion создай новую страницу → выбери **Table** (таблица)
2. Назови её, например, `Нейротех дайджест`
3. Нажми `···` (три точки) → **Connections** → найди свою интеграцию → подключи
4. Открой таблицу в браузере — в адресной строке будет URL вида:
   `https://www.notion.so/abc123def456abc123def456abc123de?v=...`
   Скопируй часть между `/` и `?` — это твой `NOTION_DATABASE_ID`

### 3. Добавь переменные окружения

В файле `.env` добавь строки:
```
NOTION_TOKEN=ntn_твойтокен
NOTION_DATABASE_ID=abc123def456abc123def456abc123de
```

### 4. Установи пакет requests

```bash
pip install requests
```

После этого каждый запуск `python agent.py` будет автоматически создавать новую страницу в твоей Notion-таблице.

---

## Автоматизация (ежедневный запуск)

**macOS/Linux — через cron:**
```bash
# Каждый день в 8:00
crontab -e
0 8 * * * cd /path/to/Claude-repa && ANTHROPIC_API_KEY=sk-ant-... python agent.py
```

## Примерная стоимость

~$0.20–0.40 за один отчёт (зависит от объёма найденных данных).
