BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# Telegram username менеджера (без @)
MANAGER_USERNAME = "MurabboPassesBot"

# ID администратора (замени на свой Telegram ID)
ADMIN_IDS = [123456789]

# Информация о концерте
CONCERT = {
    "name": "⚡️ MURABBO TRIBUTE TO BMTH",
    "date": "18 июля в 19:00",
    "venue": "VM Бар",
    "address": "Садыка Азимова, 59",
    "poster": None,  # Можно вставить file_id фото афиши
}

# Категории билетов
TICKET_CATEGORIES = [
    {
        "id": "repost",
        "name": "🗣️ Билет с репостом в Instagram",
        "price": 100_000,
        "description": "Сделай репост нашего поста в Instagram и получи билет за 100 000 сум"
    },
    {
        "id": "standard",
        "name": "🎫 Входной билет",
        "price": 200_000,
        "description": "Стандартный входной билет без условий — 200 000 сум"
    },
    {
        "id": "special",
        "name": "❗️ СПЕЦПРЕДЛОЖЕНИЕ — Репост + Подписка",
        "price": 50_000,
        "description": "Репост в Instagram + Подписка на Telegram-канал — всего 50 000 сум"
    },
]
