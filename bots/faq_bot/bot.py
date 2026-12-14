"""Демо-бот FAQ и сбора заявок (стоматология). Aiogram 3.

Отвечает на частые вопросы, собирает контакты клиента
и пересылает заявку менеджеру.
"""
import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

FAQ = {
    "price": ("Сколько стоит осмотр?", "Первичный осмотр и план лечения бесплатны."),
    "pain": ("Это больно?", "Мы используем современную анестезию, процедуры проходят комфортно."),
    "kids": ("Лечите детей?", "Да, у нас принимает детский стоматолог."),
    "hours": ("Часы работы", "Ежедневно с 9:00 до 21:00."),
    "pay": ("Есть рассрочка?", "Да, на сложное лечение возможна рассрочка."),
}

dp = Dispatcher()


class Lead(StatesGroup):
    name = State()
    phone = State()


def main_kb():
    kb = InlineKeyboardBuilder()
    for key, (q, _) in FAQ.items():
        kb.button(text=q, callback_data=f"q:{key}")
    kb.button(text="Оставить заявку", callback_data="lead")
    kb.adjust(1)
    return kb.as_markup()


@dp.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Здравствуйте! Это демо-бот клиники «Белая линия». Выберите вопрос:",
                   reply_markup=main_kb())


@dp.callback_query(F.data.startswith("q:"))
async def answer(c: CallbackQuery):
    q, a = FAQ[c.data[2:]]
    await c.message.answer(f"{q}\n\n{a}", reply_markup=main_kb())
    await c.answer()


@dp.callback_query(F.data == "lead")
async def lead(c: CallbackQuery, state: FSMContext):
    await c.message.answer("Как вас зовут?")
    await state.set_state(Lead.name)
    await c.answer()


@dp.message(Lead.name)
async def get_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer("Оставьте номер телефона:")
    await state.set_state(Lead.phone)


@dp.message(Lead.phone)
async def get_phone(m: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await m.answer("Спасибо! Менеджер свяжется с вами в ближайшее время.",
                   reply_markup=main_kb())
    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            f"Новая заявка\nИмя: {data['name']}\nТелефон: {m.text}\n"
            f"Telegram: @{m.from_user.username or 'нет'}")
    await state.clear()


@dp.message()
async def fallback(m: Message):
    await m.answer("Выберите вопрос из списка или оставьте заявку:", reply_markup=main_kb())


async def main():
    if not TOKEN:
        raise SystemExit("Укажите BOT_TOKEN в файле .env")
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(Bot(TOKEN))


if __name__ == "__main__":
    asyncio.run(main())
