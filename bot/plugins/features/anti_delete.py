"""Anti-Delete Logger — save deleted messages to a log chat / Saved Messages."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
# chat_id -> enabled
_STATE: dict[int, bool] = {}
# message_id cache for text (limited)
_CACHE: dict[int, dict] = {}
MAX_CACHE = 2000


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["antidel", "antidelete", "dellog"], prefixes=P))
async def antidel_cmd(client, message: Message):
    if not message.from_user:
        return
    if message.from_user.id != config.OWNER_ID and not message.outgoing:
        await _out(message, "⛔ Owner only")
        return
    chat_id = message.chat.id
    args = (message.text or "").split(None, 1)
    if len(args) > 1 and args[1].lower() in ("on", "off"):
        on = args[1].lower() == "on"
        _STATE[chat_id] = on
        await _out(message, f"✅ Anti-Delete **{'ON' if on else 'OFF'}** for this chat")
        return
    cur = _STATE.get(chat_id, False)
    _STATE[chat_id] = not cur
    await _out(
        message,
        f"✅ Anti-Delete **{'ON' if _STATE[chat_id] else 'OFF'}**\n"
        f"Deleted text/media notices → Saved Messages",
    )


@app.on_message(filters.incoming & filters.group, group=50)
async def _cache_msg(client, message: Message):
    if not _STATE.get(message.chat.id):
        return
    if not message.id:
        return
    text = message.text or message.caption or ""
    _CACHE[message.id] = {
        "chat_id": message.chat.id,
        "user_id": message.from_user.id if message.from_user else 0,
        "name": (message.from_user.first_name if message.from_user else "?")[:40],
        "text": text[:500],
        "media": bool(message.media),
    }
    if len(_CACHE) > MAX_CACHE:
        for k in list(_CACHE.keys())[: max(1, len(_CACHE) - MAX_CACHE)]:
            _CACHE.pop(k, None)


@app.on_deleted_messages()
async def on_deleted(client, messages):
    for msg in messages:
        data = _CACHE.pop(msg.id, None)
        if not data:
            continue
        if not _STATE.get(data["chat_id"]):
            continue
        body = (
            f"🗑 <b>Deleted Message</b>\n"
            f"👤 {data['name']} (<code>{data['user_id']}</code>)\n"
            f"💬 Chat: <code>{data['chat_id']}</code>\n"
            f"📎 Media: {'Yes' if data['media'] else 'No'}\n"
            f"📝 {data['text'] or '(empty/media only)'}"
        )
        try:
            await client.send_message("me", body)
        except Exception:
            pass
