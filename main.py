import asyncio
import os
import os
print("BOT_TOKEN visible:", bool(os.environ.get("9081620733:AAHNX2TrOJjIOERhAOxHejrsfxR83Is88tE")))
import random
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

TOKEN = os.environ.get("9081620733:AAHNX2TrOJjIOERhAOxHejrsfxR83Is88tE", "")

PAIRS = [
    "AUD/USD OTC", "EUR/USD OTC", "GBP/USD OTC",
    "USD/JPY OTC", "EUR/GBP OTC", "AUD/CAD OTC",
    "USD/CHF OTC", "NZD/USD OTC", "CAD/JPY OTC",
    "EUR/JPY OTC", "GBP/JPY OTC", "USD/CAD OTC",
]

bot = Bot("9081620733:AAHNX2TrOJjIOERhAOxHejrsfxR83Is88tE", )
dp = Dispatcher()


def db():
    conn = sqlite3.connect("trades.db")
    conn.execute("""CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        pair TEXT,
        direction TEXT,
        result TEXT,
        created TEXT
    )""")
    conn.commit()
    return conn


def save_trade(user_id, pair, direction, result):
    conn = db()
    conn.execute(
        "INSERT INTO trades (user_id, pair, direction, result, created) VALUES (?,?,?,?,?)",
        (user_id, pair, direction, result, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def stats(user_id):
    conn = db()
    rows = conn.execute("SELECT result FROM trades WHERE user_id=?", (user_id,)).fetchall()
    conn.close()
    total = len(rows)
    wins = sum(1 for r in rows if r[0] == "WIN")
    loss = total - wins
    wr = (wins / total * 100) if total else 0
    return total, wins, loss, wr


def reset_trades(user_id):
    conn = db()
    conn.execute("DELETE FROM trades WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()


def _keyboard(rows):
    """Собирает ряды InlineKeyboardButton в InlineKeyboardMarkup."""
    return InlineKeyboardMarkup(inline_keyboard=rows)


def main_kb():
    return _keyboard([
        [
            InlineKeyboardButton(text="📊 Сигнал", callback_data="signal"),
            InlineKeyboardButton(text="📈 Статистика", callback_data="stats"),
        ],
        [
            InlineKeyboardButton(text="🎯 Пары OTC", callback_data="pairs"),
            InlineKeyboardButton(text="♻️ Сброс", callback_data="reset"),
        ],
    ])


def pairs_kb():
    buttons = [
        InlineKeyboardButton(text=p, callback_data=f"pair:{p}")
        for p in PAIRS
    ]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back")])
    return _keyboard(rows)


def direction_kb(pair):
    return _keyboard([
        [
            InlineKeyboardButton(text="🟢 BUY", callback_data=f"dir:BUY:{pair}"),
            InlineKeyboardButton(text="🔴 SELL", callback_data=f"dir:SELL:{pair}"),
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="pairs")],
    ])


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(
        "🤖 <b>OTC Signal Bot</b>\n\nВыбери действие:",
        reply_markup=main_kb(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "signal")
async def signal(c: CallbackQuery):
    pair = random.choice(PAIRS)
    direction = random.choice(["BUY", "SELL"])
    result = "WIN" if random.random() < 0.55 else "LOSS"
    save_trade(c.from_user.id, pair, direction, result)
    emoji = "🟢" if direction == "BUY" else "🔴"
    res_emoji = "✅" if result == "WIN" else "❌"
    await c.message.answer(
        f"📊 <b>Сигнал</b>\nПара: <b>{pair}</b>\nНаправление: {emoji} <b>{direction}</b>\n"
        f"Результат (демо): {res_emoji} <b>{result}</b>",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )
    await c.answer()


@dp.callback_query(F.data == "pairs")
async def pairs(c: CallbackQuery):
    await c.message.edit_text("🎯 Выбери пару OTC:", reply_markup=pairs_kb())
    await c.answer()


@dp.callback_query(F.data.startswith("pair:"))
async def pair_selected(c: CallbackQuery):
    pair = c.data.split(":", 1)[1]
    await c.message.edit_text(
        f"Пара: <b>{pair}</b>\nВыбери направление:",
        parse_mode="HTML",
        reply_markup=direction_kb(pair),
    )
    await c.answer()


@dp.callback_query(F.data.startswith("dir:"))
async def dir_selected(c: CallbackQuery):
    _, direction, pair = c.data.split(":", 2)
    result = "WIN" if random.random() < 0.55 else "LOSS"
    save_trade(c.from_user.id, pair, direction, result)
    emoji = "🟢" if direction == "BUY" else "🔴"
    res_emoji = "✅" if result == "WIN" else "❌"
    await c.message.edit_text(
        f"📊 <b>Сделка (демо)</b>\nПара: <b>{pair}</b>\nНаправление: {emoji} <b>{direction}</b>\n"
        f"Результат: {res_emoji} <b>{result}</b>",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )
    await c.answer()


@dp.callback_query(F.data == "stats")
async def stats_cb(c: CallbackQuery):
    total, wins, loss, wr = stats(c.from_user.id)
    await c.message.edit_text(
        f"📈 <b>Статистика (демо)</b>\n\n"
        f"Всего сделок: <b>{total}</b>\n"
        f"Побед: ✅ <b>{wins}</b>\n"
        f"Поражений: ❌ <b>{loss}</b>\n"
        f"Винрейт: <b>{wr:.1f}%</b>",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )
    await c.answer()


@dp.callback_query(F.data == "reset")
async def reset_cb(c: CallbackQuery):
    reset_trades(c.from_user.id)
    await c.message.edit_text(
        "♻️ <b>Статистика сброшена</b>\n\nВыбери действие:",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )
    await c.answer("Сброшено")


@dp.callback_query(F.data == "back")
async def back(c: CallbackQuery):
    await c.message.edit_text(
        "🤖 <b>OTC Signal Bot</b>\n\nВыбери действие:",
        parse_mode="HTML",
        reply_markup=main_kb(),
    )
    await c.answer()


async def main():
    if not TOKEN:
        raise SystemExit("Переменная окружения BOT_TOKEN не задана")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
