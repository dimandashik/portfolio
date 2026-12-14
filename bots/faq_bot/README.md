# Telegram-бот: FAQ и заявки (демо-проект)

Бот-FAQ: ответы на частые вопросы клиники, сбор заявок и пересылка менеджеру.

**Стек:** Python 3.10+, aiogram 3, FSM (машина состояний), inline-клавиатуры.

## Запуск
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # впишите BOT_TOKEN (от @BotFather) и ADMIN_ID (ваш Telegram ID, узнать у @userinfobot)
python bot.py
```

Это демонстрационный проект для портфолио. Бизнес и данные вымышлены.
