"""Демо-бот интернет-магазина (кофе и аксессуары). Aiogram 3.

Каталог, корзина, оформление заказа, уведомление владельцу.
"""
import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

PRODUCTS = {
    1: ("Кофе в зёрнах 250 г", 690),
    2: ("Кофе молотый 250 г", 650),
    3: ("Френч-пресс", 1490),
    4: ("Кружка керамическая", 590),
    5: ("Дрип-пакеты (10 шт)", 450),
}
carts: dict[int, dict[int, int]] = {}  # user_id -> {product_id: qty}

dp = Dispatcher()


class Order(StatesGroup):
    address = State()
    phone = State()


def menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="Каталог", callback_data="catalog")
    kb.button(text="Корзина", callback_data="cart")
    kb.adjust(2)
    return kb.as_markup()


def cart_text(uid: int):
    cart = carts.get(uid, {})
    lines, total = [], 0
    for pid, qty in cart.items():
        name, price = PRODUCTS[pid]
        lines.append(f"{name} x{qty} = {price * qty} ₽")
        total += price * qty
    return lines, total


@dp.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Привет! Это демо-бот магазина «Зерно».", reply_markup=menu_kb())


def catalog_view(uid: int):
    """Текст и клавиатура каталога: вверху видно, что уже лежит в корзине."""
    cart = carts.get(uid, {})
    lines, total = cart_text(uid)
    text = "Нажмите на товар, чтобы добавить в корзину."
    if lines:
        text += "\n\n🛒 В корзине:\n" + "\n".join(lines) + f"\n\nИтого: {total} ₽"
    kb = InlineKeyboardBuilder()
    for pid, (name, price) in PRODUCTS.items():
        qty = cart.get(pid, 0)
        mark = f" ✅ ×{qty}" if qty else ""
        kb.button(text=f"{name} — {price} ₽{mark}", callback_data=f"add:{pid}")
    count = sum(cart.values())
    kb.button(text=f"Корзина ({count})" if count else "Корзина", callback_data="cart")
    kb.adjust(1)
    return text, kb.as_markup()


@dp.callback_query(F.data == "catalog")
async def catalog(c: CallbackQuery):
    text, markup = catalog_view(c.from_user.id)
    await c.message.edit_text(text, reply_markup=markup)
    await c.answer()


@dp.callback_query(F.data.startswith("add:"))
async def add(c: CallbackQuery):
    pid = int(c.data[4:])
    cart = carts.setdefault(c.from_user.id, {})
    cart[pid] = cart.get(pid, 0) + 1
    text, markup = catalog_view(c.from_user.id)
    await c.message.edit_text(text, reply_markup=markup)
    await c.answer(f"Добавлено: {PRODUCTS[pid][0]} (в корзине {cart[pid]})")


@dp.callback_query(F.data == "cart")
async def show_cart(c: CallbackQuery):
    lines, total = cart_text(c.from_user.id)
    kb = InlineKeyboardBuilder()
    if lines:
        kb.button(text="Оформить заказ", callback_data="checkout")
        kb.button(text="Очистить", callback_data="clear")
    kb.button(text="В каталог", callback_data="catalog")
    kb.adjust(1)
    text = "Корзина:\n" + "\n".join(lines) + f"\n\nИтого: {total} ₽" if lines else "Корзина пуста."
    await c.message.edit_text(text, reply_markup=kb.as_markup())
    await c.answer()


@dp.callback_query(F.data == "clear")
async def clear(c: CallbackQuery):
    carts.pop(c.from_user.id, None)
    await c.message.edit_text("Корзина очищена.", reply_markup=menu_kb())
    await c.answer()


@dp.callback_query(F.data == "checkout")
async def checkout(c: CallbackQuery, state: FSMContext):
    await c.message.answer("Напишите адрес доставки:")
    await state.set_state(Order.address)
    await c.answer()


@dp.message(Order.address)
async def get_address(m: Message, state: FSMContext):
    await state.update_data(address=m.text)
    await m.answer("Теперь номер телефона:")
    await state.set_state(Order.phone)


@dp.message(Order.phone)
async def get_phone(m: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    lines, total = cart_text(m.from_user.id)
    if not lines:
        await m.answer("Корзина пуста. Нажмите /start.")
        await state.clear()
        return
    summary = "\n".join(lines) + f"\nИтого: {total} ₽\nАдрес: {data['address']}\nТелефон: {m.text}"
    await m.answer("Заказ принят! Мы скоро свяжемся.\n\n" + summary)
    if ADMIN_ID:
        await bot.send_message(ADMIN_ID, f"Новый заказ от {m.from_user.full_name}\n\n{summary}")
    carts.pop(m.from_user.id, None)
    await state.clear()


async def main():
    if not TOKEN:
        raise SystemExit("Укажите BOT_TOKEN в файле .env")
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(Bot(TOKEN))


if __name__ == "__main__":
    asyncio.run(main())
