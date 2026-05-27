from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

from config import ADMIN_IDS
from database import get_ticket, mark_ticket_used

router = Router()

# Список ID контролёров (можно добавить отдельно от админов)
CHECKER_IDS = ADMIN_IDS  # или задай отдельный список


def is_checker(user_id: int) -> bool:
    return user_id in CHECKER_IDS


@router.message(Command("check"))
async def check_start(message: Message):
    if not is_checker(message.from_user.id):
        return
    await message.answer(
        "🔍 <b>Режим проверки билетов</b>\n\n"
        "Отправь код билета (16 символов) или просто введи его вручную.\n"
        "Например: <code>ABCD1234EFGH5678</code>",
        parse_mode="HTML"
    )


@router.message(F.text.regexp(r'^[A-Z0-9]{16}$'))
async def check_ticket(message: Message):
    if not is_checker(message.from_user.id):
        return

    code = message.text.strip().upper()
    ticket = await get_ticket(code)

    if not ticket:
        await message.answer(
            "❌ <b>БИЛЕТ НЕДЕЙСТВИТЕЛЕН</b>\n\n"
            f"Код <code>{code}</code> не найден в системе.",
            parse_mode="HTML"
        )
        return

    if ticket["is_used"]:
        used_at = ticket["used_at"] or "неизвестно"
        await message.answer(
            f"⚠️ <b>БИЛЕТ УЖЕ ИСПОЛЬЗОВАН</b>\n\n"
            f"👤 {ticket['full_name']}\n"
            f"🎟 {ticket['category_name']}\n"
            f"🕐 Использован: {used_at[:16].replace('T', ' ')}\n\n"
            f"<code>{code}</code>",
            parse_mode="HTML"
        )
        return

    # Билет действителен — помечаем использованным
    await mark_ticket_used(code)

    await message.answer(
        f"✅ <b>БИЛЕТ ДЕЙСТВИТЕЛЕН — ПРОХОД РАЗРЕШЁН</b>\n\n"
        f"👤 {ticket['full_name']}\n"
        f"🎟 {ticket['category_name']}\n\n"
        f"<code>{code}</code>\n\n"
        f"✔️ Билет помечен как использованный.",
        parse_mode="HTML"
    )
