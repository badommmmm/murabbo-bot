from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import CONCERT, TICKET_CATEGORIES, MANAGER_USERNAME
from database import create_order

router = Router()


class OrderState(StatesGroup):
    choosing_category = State()
    choosing_quantity = State()
    confirming = State()


def main_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎫 Купить билет", callback_data="buy")
    kb.button(text="ℹ️ О концерте", callback_data="info")
    kb.adjust(1)
    return kb.as_markup()


def categories_kb():
    kb = InlineKeyboardBuilder()
    for cat in TICKET_CATEGORIES:
        kb.button(
            text=f"{cat['name']} — {cat['price']:,} сум".replace(",", " "),
            callback_data=f"cat:{cat['id']}"
        )
    kb.button(text="◀️ Назад", callback_data="back_main")
    kb.adjust(1)
    return kb.as_markup()


def quantity_kb():
    kb = InlineKeyboardBuilder()
    for q in [1, 2, 3, 4, 5]:
        kb.button(text=str(q), callback_data=f"qty:{q}")
    kb.button(text="◀️ Назад", callback_data="back_categories")
    kb.adjust(5, 1)
    return kb.as_markup()


def confirm_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить и связаться с менеджером", callback_data="confirm")
    kb.button(text="✏️ Изменить", callback_data="buy")
    kb.adjust(1)
    return kb.as_markup()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    c = CONCERT
    text = (
        f"<b>{c['name']}</b>\n\n"
        f"📆 {c['date']}\n"
        f"📍 {c['venue']}, {c['address']}\n\n"
        f"Привет! Здесь ты можешь купить билет на концерт прямо в Telegram. "
        f"Выбери действие ниже 👇"
    )
    await message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.callback_query(F.data == "back_main")
async def back_main(call: CallbackQuery, state: FSMContext):
    await state.clear()
    c = CONCERT
    text = (
        f"<b>{c['name']}</b>\n\n"
        f"📆 {c['date']}\n"
        f"📍 {c['venue']}, {c['address']}\n\n"
        f"Выбери действие 👇"
    )
    await call.message.edit_text(text, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.callback_query(F.data == "info")
async def show_info(call: CallbackQuery):
    c = CONCERT
    prices = "\n".join(
        f"• {cat['name']} — <b>{cat['price']:,} сум</b>".replace(",", " ")
        for cat in TICKET_CATEGORIES
    )
    text = (
        f"<b>{c['name']}</b>\n\n"
        f"📆 Дата: {c['date']}\n"
        f"📍 Место: {c['venue']}\n"
        f"🗺 Адрес: {c['address']}\n\n"
        f"<b>Цены на билеты:</b>\n{prices}\n\n"
        f"Все билеты приходят прямо в Telegram в виде QR-кода. "
        f"Предъяви QR на входе — и добро пожаловать! 🤘"
    )
    kb = InlineKeyboardBuilder()
    kb.button(text="🎫 Купить билет", callback_data="buy")
    kb.button(text="◀️ Назад", callback_data="back_main")
    kb.adjust(1)
    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data == "buy")
async def buy_ticket(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderState.choosing_category)
    text = (
        "🎟 <b>Выбери категорию билета:</b>\n\n"
        "🗣️ <b>Билет с репостом в Instagram</b> — 100 000 сум\n"
        "Сделай репост нашего поста в Instagram\n\n"
        "🎫 <b>Входной билет</b> — 200 000 сум\n"
        "Стандартный билет без условий\n\n"
        "❗️ <b>СПЕЦПРЕДЛОЖЕНИЕ</b> — 50 000 сум\n"
        "Репост в Instagram + подписка на Telegram-канал"
    )
    await call.message.edit_text(text, reply_markup=categories_kb(), parse_mode="HTML")


@router.callback_query(F.data.startswith("cat:"))
async def choose_category(call: CallbackQuery, state: FSMContext):
    cat_id = call.data.split(":")[1]
    cat = next((c for c in TICKET_CATEGORIES if c["id"] == cat_id), None)
    if not cat:
        return

    await state.update_data(category=cat)
    await state.set_state(OrderState.choosing_quantity)

    text = (
        f"Выбрано: <b>{cat['name']}</b>\n"
        f"Цена: <b>{cat['price']:,} сум</b>\n\n".replace(",", " ") +
        f"Сколько билетов тебе нужно?"
    )
    await call.message.edit_text(text, reply_markup=quantity_kb(), parse_mode="HTML")


@router.callback_query(F.data == "back_categories")
async def back_categories(call: CallbackQuery, state: FSMContext):
    await state.set_state(OrderState.choosing_category)
    text = "🎟 <b>Выбери категорию билета:</b>"
    await call.message.edit_text(text, reply_markup=categories_kb(), parse_mode="HTML")


@router.callback_query(F.data.startswith("qty:"))
async def choose_quantity(call: CallbackQuery, state: FSMContext):
    qty = int(call.data.split(":")[1])
    data = await state.get_data()
    cat = data["category"]
    total = qty * cat["price"]

    await state.update_data(quantity=qty, total=total)
    await state.set_state(OrderState.confirming)

    text = (
        f"📋 <b>Подтверди заказ:</b>\n\n"
        f"🎟 Категория: {cat['name']}\n"
        f"🔢 Количество: {qty} шт.\n"
        f"💰 Цена за билет: {cat['price']:,} сум\n".replace(",", " ") +
        f"💳 <b>Итого: {total:,} сум</b>\n\n".replace(",", " ") +
        f"После подтверждения тебя свяжут с менеджером для оплаты. "
        f"После оплаты получишь QR-билет прямо здесь 👇"
    )
    await call.message.edit_text(text, reply_markup=confirm_kb(), parse_mode="HTML")


@router.callback_query(F.data == "confirm")
async def confirm_order(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    cat = data["category"]
    qty = data["quantity"]
    user = call.from_user

    order_id = await create_order(
        user_id=user.id,
        username=user.username or "",
        full_name=user.full_name,
        category_id=cat["id"],
        category_name=cat["name"],
        quantity=qty,
        price_per_ticket=cat["price"],
    )

    await state.clear()

    total = qty * cat["price"]
    text = (
        f"✅ <b>Заказ #{order_id} принят!</b>\n\n"
        f"🎟 {cat['name']}\n"
        f"🔢 Количество: {qty} шт.\n"
        f"💳 К оплате: <b>{total:,} сум</b>\n\n".replace(",", " ") +
        f"Напиши менеджеру для оплаты и укажи номер заказа <b>#{order_id}</b>:\n"
        f"👉 @{MANAGER_USERNAME}\n\n"
        f"После подтверждения оплаты менеджер отправит тебе QR-билет прямо сюда 🎫"
    )

    kb = InlineKeyboardBuilder()
    kb.button(text=f"💬 Написать менеджеру", url=f"https://t.me/{MANAGER_USERNAME}")
    kb.button(text="🏠 На главную", callback_data="back_main")
    kb.adjust(1)

    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")
