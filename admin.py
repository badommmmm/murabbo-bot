from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMIN_IDS
from database import get_order, get_all_orders, issue_tickets, get_stats
from ticket_generator import generate_ticket_image
from aiogram.types import BufferedInputFile

router = Router()


class IssueState(StatesGroup):
    waiting_order_id = State()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return

    kb = InlineKeyboardBuilder()
    kb.button(text="📋 Все заявки", callback_data="admin_orders")
    kb.button(text="🎫 Выдать билеты", callback_data="admin_issue")
    kb.button(text="📊 Статистика", callback_data="admin_stats")
    kb.adjust(1)

    await message.answer(
        "👨‍💼 <b>Панель администратора</b>\n\nЧто хочешь сделать?",
        reply_markup=kb.as_markup(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_orders")
async def list_orders(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return

    orders = await get_all_orders()
    if not orders:
        await call.message.edit_text("Заявок пока нет.")
        return

    lines = []
    for o in orders[:20]:  # последние 20
        status_emoji = {"pending": "⏳", "paid": "✅", "cancelled": "❌"}.get(o["status"], "❓")
        lines.append(
            f"{status_emoji} <b>#{o['id']}</b> — {o['full_name']} (@{o['username']})\n"
            f"   {o['category_name']}, {o['quantity']} шт. — {o['total_price']:,} сум\n".replace(",", " ")
        )

    kb = InlineKeyboardBuilder()
    kb.button(text="◀️ Назад", callback_data="admin_back")
    await call.message.edit_text(
        "📋 <b>Последние заявки:</b>\n\n" + "\n".join(lines),
        reply_markup=kb.as_markup(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "admin_issue")
async def start_issue(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return

    await state.set_state(IssueState.waiting_order_id)
    await call.message.edit_text(
        "🎫 Введи <b>номер заказа</b> (#ID), для которого хочешь выдать билеты:\n\n"
        "Например: <code>5</code>",
        parse_mode="HTML"
    )


@router.message(IssueState.waiting_order_id)
async def issue_by_order_id(message: Message, state: FSMContext, bot: Bot):
    if not is_admin(message.from_user.id):
        return

    try:
        order_id = int(message.text.strip().lstrip("#"))
    except ValueError:
        await message.answer("❌ Введи числовой ID заказа.")
        return

    order = await get_order(order_id)
    if not order:
        await message.answer(f"❌ Заказ #{order_id} не найден.")
        return

    if order["status"] == "paid":
        await message.answer(f"⚠️ Билеты по заказу #{order_id} уже были выданы.")
        await state.clear()
        return

    # Генерируем билеты
    codes = await issue_tickets(
        order_id=order_id,
        user_id=order["user_id"],
        full_name=order["full_name"],
        category_name=order["category_name"],
        quantity=order["quantity"],
    )

    await message.answer(f"✅ Выдаю {len(codes)} билет(ов) для <b>{order['full_name']}</b>...", parse_mode="HTML")

    # Отправляем уведомление пользователю
    try:
        await bot.send_message(
            order["user_id"],
            f"🎉 <b>Оплата подтверждена!</b>\n\n"
            f"Твои QR-билеты на <b>MURABBO TRIBUTE TO BMTH</b> готовы!\n"
            f"Предъяви их при входе 🤘\n\n"
            f"Билетов: {order['quantity']} шт.",
            parse_mode="HTML"
        )
    except Exception:
        pass

    # Отправляем каждый QR-билет пользователю
    for i, code in enumerate(codes, start=1):
        img_buf = generate_ticket_image(
            ticket_code=code,
            full_name=order["full_name"],
            category_name=order["category_name"],
            ticket_num=i
        )
        photo = BufferedInputFile(img_buf.read(), filename=f"ticket_{code}.png")
        try:
            await bot.send_photo(
                order["user_id"],
                photo=photo,
                caption=f"🎫 Билет {i}/{order['quantity']}\n<code>{code}</code>",
                parse_mode="HTML"
            )
        except Exception as e:
            await message.answer(f"⚠️ Не удалось отправить билет {i} пользователю: {e}")

    await message.answer(f"✅ Все {len(codes)} билетов выданы пользователю @{order['username']}!")
    await state.clear()


@router.callback_query(F.data == "admin_stats")
async def show_stats(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return

    s = await get_stats()
    text = (
        f"📊 <b>Статистика</b>\n\n"
        f"✅ Оплаченных заказов: <b>{s['paid_orders']}</b>\n"
        f"⏳ Ожидают оплаты: <b>{s['pending_orders']}</b>\n"
        f"🎫 Выдано билетов: <b>{s['total_tickets']}</b>\n"
        f"🚪 Прошли на концерт: <b>{s['used_tickets']}</b>\n"
        f"💰 Общая выручка: <b>{s['total_revenue']:,} сум</b>".replace(",", " ")
    )
    kb = InlineKeyboardBuilder()
    kb.button(text="◀️ Назад", callback_data="admin_back")
    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")


@router.callback_query(F.data == "admin_back")
async def admin_back(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return

    kb = InlineKeyboardBuilder()
    kb.button(text="📋 Все заявки", callback_data="admin_orders")
    kb.button(text="🎫 Выдать билеты", callback_data="admin_issue")
    kb.button(text="📊 Статистика", callback_data="admin_stats")
    kb.adjust(1)

    await call.message.edit_text(
        "👨‍💼 <b>Панель администратора</b>\n\nЧто хочешь сделать?",
        reply_markup=kb.as_markup(),
        parse_mode="HTML"
    )
