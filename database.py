import aiosqlite
import uuid
from datetime import datetime

DB_PATH = "tickets.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                full_name TEXT,
                category_id TEXT NOT NULL,
                category_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price_per_ticket INTEGER NOT NULL,
                total_price INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                ticket_code TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                full_name TEXT,
                category_name TEXT NOT NULL,
                is_used INTEGER DEFAULT 0,
                used_at TEXT,
                issued_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            )
        """)
        await db.commit()


async def create_order(user_id, username, full_name, category_id, category_name, quantity, price_per_ticket):
    total = quantity * price_per_ticket
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO orders (user_id, username, full_name, category_id, category_name, quantity, price_per_ticket, total_price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, username, full_name, category_id, category_name, quantity, price_per_ticket, total))
        await db.commit()
        return cursor.lastrowid


async def get_order(order_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)) as cursor:
            return await cursor.fetchone()


async def get_all_orders():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders ORDER BY created_at DESC") as cursor:
            return await cursor.fetchall()


async def update_order_status(order_id, status):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        await db.commit()


async def issue_tickets(order_id, user_id, full_name, category_name, quantity):
    """Генерирует уникальные билеты для заказа, возвращает список ticket_code"""
    codes = []
    async with aiosqlite.connect(DB_PATH) as db:
        for _ in range(quantity):
            code = str(uuid.uuid4()).replace("-", "").upper()[:16]
            await db.execute("""
                INSERT INTO tickets (order_id, ticket_code, user_id, full_name, category_name)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, code, user_id, full_name, category_name))
            codes.append(code)
        await db.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
        await db.commit()
    return codes


async def get_ticket(ticket_code):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM tickets WHERE ticket_code = ?", (ticket_code,)) as cursor:
            return await cursor.fetchone()


async def mark_ticket_used(ticket_code):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE tickets SET is_used = 1, used_at = ? WHERE ticket_code = ?",
            (datetime.now().isoformat(), ticket_code)
        )
        await db.commit()


async def get_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        async with db.execute("SELECT COUNT(*) as cnt FROM orders WHERE status = 'paid'") as cur:
            paid_orders = (await cur.fetchone())["cnt"]

        async with db.execute("SELECT COUNT(*) as cnt FROM orders WHERE status = 'pending'") as cur:
            pending_orders = (await cur.fetchone())["cnt"]

        async with db.execute("SELECT SUM(quantity) as cnt FROM orders WHERE status = 'paid'") as cur:
            total_tickets = (await cur.fetchone())["cnt"] or 0

        async with db.execute("SELECT SUM(total_price) as s FROM orders WHERE status = 'paid'") as cur:
            total_revenue = (await cur.fetchone())["s"] or 0

        async with db.execute("SELECT COUNT(*) as cnt FROM tickets WHERE is_used = 1") as cur:
            used_tickets = (await cur.fetchone())["cnt"]

        return {
            "paid_orders": paid_orders,
            "pending_orders": pending_orders,
            "total_tickets": total_tickets,
            "total_revenue": total_revenue,
            "used_tickets": used_tickets,
        }
