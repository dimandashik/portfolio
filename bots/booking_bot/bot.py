"""Демо-бот онлайн-записи (барбершоп). Aiogram 3.

Клиент выбирает услугу, дату и время, оставляет телефон.
Занятые слоты скрываются, владельцу приходит уведомление.
"""
import asyncio
import json
import logging
import os
from datetime import date, timedelta
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (CallbackQuery, KeyboardButton, Message,
                           ReplyKeyboardMarkup, ReplyKeyboardRemove)
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATA = Path(__file__).with_name("bookings.json")

SERVICES = {
    "cut": ("Мужская стрижка", 1500),
    "beard": ("Стрижка бороды", 1000),
    "combo": ("Комплекс", 2200),
}
TIMES = [f"{h}:00" for h in range(10, 20)]

dp = Dispatcher()


class Booking(StatesGroup):
    service = State()
    day = State()
    time = State()
    phone = State()


def load() -> list:
    return json.loads(DATA.read_text("utf-8")) if DATA.exists() else []


def save(items: list) -> None:
    DATA.write_text(json.dumps(items, ensure_ascii=False, indent=2), "utf-8")


def busy(day: str) -> set:
    return {b["time"] for b in load() if b["date"] == day}


@dp.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    kb = InlineKeyboardBuilder()
    for key, (name, price) in SERVICES.items():
        kb.button(text=f"{name} — {price} ₽", callback_data=f"s:{key}")
    kb.adjust(1)
    await m.answer("Привет! Это демо-бот записи в барбершоп BLADE.\nВыберите услугу:",
                   reply_markup=kb.as_markup())
    await state.set_state(Booking.service)


@dp.callback_query(Booking.service, F.data.startswith("s:"))
async def pick_service(c: CallbackQuery, state: FSMContext):
    await state.update_data(service=c.data[2:])
    kb = InlineKeyboardBuilder()
    for i in range(7):
        d = date.today() + timedelta(days=i)
        kb.button(text=d.strftime("%d.%m"), callback_data=f"d:{d.isoformat()}")
    kb.adjust(4)
    await c.message.edit_text("Выберите дату:", reply_markup=kb.as_markup())
    await state.set_state(Booking.day)
    await c.answer()


@dp.callback_query(Booking.day, F.data.startswith("d:"))
async def pick_day(c: CallbackQuery, state: FSMContext):
    day = c.data[2:]
    taken = busy(day)
    free = [t for t in TIMES if t not in taken]
    if not free:
        await c.answer("На этот день всё занято, выберите другой", show_alert=True)
        return
    await state.update_data(day=day)
    kb = InlineKeyboardBuilder()
    for t in free:
        kb.button(text=t, callback_data=f"t:{t}")
    kb.adjust(4)
    await c.message.edit_text("Выберите время:", reply_markup=kb.as_markup())
    await state.set_state(Booking.time)
    await c.answer()


@dp.callback_query(Booking.time, F.data.startswith("t:"))
async def pick_time(c: CallbackQuery, state: FSMContext):
    await state.update_data(time=c.data[2:])
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Отправить мой номер", request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True)
    await c.message.answer("Отправьте номер телефона кнопкой или напишите его текстом:",
                           reply_markup=kb)
    await state.set_state(Booking.phone)
    await c.answer()


@dp.message(Booking.phone)
async def finish(m: Message, state: FSMContext, bot: Bot):
    phone = m.contact.phone_number if m.contact else (m.text or "").strip()
    if len(phone) < 7:
        await m.answer("Не похоже на номер, попробуйте ещё раз.")
        return
    data = await state.get_data()
    # повторная проверка: слот мог занять другой клиент
    if data["time"] in busy(data["day"]):
        await m.answer("Увы, это время уже заняли. Нажмите /start и выберите другое.",
                       reply_markup=ReplyKeyboardRemove())
        await state.clear()
        return
    name, price = SERVICES[data["service"]]
    items = load()
    items.append({"date": data["day"], "time": data["time"], "service": name,
                  "phone": phone, "user": m.from_user.full_name})
    save(items)
    await m.answer(f"Готово! Вы записаны:\n{name}, {data['day']} в {data['time']}\n"
                   f"Стоимость: {price} ₽\nЖдём вас!", reply_markup=ReplyKeyboardRemove())
    if ADMIN_ID:
        await bot.send_message(
            ADMIN_ID,
            f"Новая запись\n{name}\n{data['day']} {data['time']}\n"
            f"{m.from_user.full_name}, {phone}")
    await state.clear()


async def main():
    if not TOKEN:
        raise SystemExit("Укажите BOT_TOKEN в файле .env")
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(Bot(TOKEN))


if __name__ == "__main__":
    asyncio.run(main())
