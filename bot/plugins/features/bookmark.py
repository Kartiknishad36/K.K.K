"""Save messages/links for later."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
BOOK: list[dict] = []


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["bookmark", "later"], prefixes=P))
async def bookmark_cmd(client, message: Message):
    text = ""
    if message.reply_to_message:
        text = message.reply_to_message.text or message.reply_to_message.caption or ""
        if message.reply_to_message.link:
            text = f"{text}\n{message.reply_to_message.link}"
    parts = (message.text or "").split(None, 1)
    if len(parts) > 1:
        text = (text + "\n" + parts[1]).strip() if text else parts[1]
    if not text:
        await _out(message, f"Reply or <code>{P}bookmark url/text</code>")
        return
    BOOK.append({"text": text[:1500]})
    await _out(message, f"✅ Saved (#{len(BOOK)})")


@app.on_message(filters.command(["bookmarks", "savedlist"], prefixes=P))
async def bookmarks_list(client, message: Message):
    if not BOOK:
        await _out(message, "📭 Empty")
        return
    lines = ["📌 <b>Bookmarks</b>"]
    for i, b in enumerate(BOOK[-20:], 1):
        lines.append(f"{i}. {b['text'][:120]}")
    await _out(message, "\n".join(lines))


@app.on_message(filters.command(["clearbookmarks"], prefixes=P))
async def clear_bm(client, message: Message):
    BOOK.clear()
    await _out(message, "✅ Bookmarks cleared")
