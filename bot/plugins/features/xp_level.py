"""Simple XP + Level system for groups."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
XP: dict[tuple, int] = {}


def level_of(xp: int) -> int:
    return int((xp / 100) ** 0.5) + 1


def xp_for_level(lv: int) -> int:
    return (lv - 1) ** 2 * 100


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.group & filters.incoming & filters.text, group=40)
async def xp_gain(client, message: Message):
    if not message.from_user or message.from_user.is_bot:
        return
    if message.text and message.text.startswith(P):
        return
    key = (message.chat.id, message.from_user.id)
    XP[key] = XP.get(key, 0) + 3


@app.on_message(filters.command(["rank", "level", "xp"], prefixes=P))
async def rank_cmd(client, message: Message):
    user = message.from_user
    if message.reply_to_message and message.reply_to_message.from_user:
        user = message.reply_to_message.from_user
    if not user:
        return
    key = (message.chat.id, user.id)
    xp = XP.get(key, 0)
    lv = level_of(xp)
    nxt = xp_for_level(lv + 1)
    await _out(
        message,
        f"🏆 <b>{user.first_name}</b>\n"
        f"Level: <b>{lv}</b>\n"
        f"XP: <code>{xp}</code> / <code>{nxt}</code>",
    )


@app.on_message(filters.command(["top", "leaderboard"], prefixes=P))
async def top_cmd(client, message: Message):
    chat_id = message.chat.id
    rows = [(uid, xp) for (c, uid), xp in XP.items() if c == chat_id]
    rows.sort(key=lambda x: x[1], reverse=True)
    if not rows:
        await _out(message, "📭 No XP data yet")
        return
    lines = ["🏆 <b>Top 10</b>"]
    for i, (uid, xp) in enumerate(rows[:10], 1):
        lines.append(f"{i}. <code>{uid}</code> — {xp} XP (Lv {level_of(xp)})")
    await _out(message, "\n".join(lines))
