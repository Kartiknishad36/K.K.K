"""Personal notes on users — CRM lite."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
NOTES: dict[int, str] = {}


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["unote", "usernote"], prefixes=P))
async def unote_cmd(client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await _out(message, f"Reply to user: <code>{P}unote text</code>")
        return
    uid = message.reply_to_message.from_user.id
    parts = (message.text or "").split(None, 1)
    if len(parts) < 2:
        await _out(message, NOTES.get(uid, "📭 No note"))
        return
    NOTES[uid] = parts[1][:1000]
    await _out(message, f"✅ Note saved for <code>{uid}</code>")


@app.on_message(filters.command(["getunote"], prefixes=P))
async def getunote_cmd(client, message: Message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        await _out(message, "Reply to a user")
        return
    uid = message.reply_to_message.from_user.id
    await _out(message, NOTES.get(uid, "📭 No note"))
