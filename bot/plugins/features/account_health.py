"""Account health snapshot."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["health", "accstatus"], prefixes=P))
async def health_cmd(client, message: Message):
    me = await client.get_me()
    lines = [
        "🩺 <b>Account Health</b>",
        f"Name: {me.first_name}",
        f"ID: <code>{me.id}</code>",
        f"Username: @{me.username or '—'}",
        f"Premium: {getattr(me, 'is_premium', False)}",
        f"Restricted: {getattr(me, 'is_restricted', False)}",
        f"Verified: {getattr(me, 'is_verified', False)}",
        f"Bot: {me.is_bot}",
    ]
    try:
        n = 0
        async for _ in client.get_dialogs(limit=50):
            n += 1
        lines.append(f"Dialogs (sample): {n}+")
    except Exception:
        pass
    await _out(message, "\n".join(lines))
