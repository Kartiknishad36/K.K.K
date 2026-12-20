"""Anti-link — delete links from non-admins (per group)"""
import re
import asyncio
from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ChatType

from bot.client import app, logger
import config

P = config.COMMAND_PREFIX
ANTILINK_ON: set[int] = set()
LINK_RE = re.compile(
    r"(https?://|t\.me/|telegram\.me/|www\.|discord\.gg/)",
    re.I,
)


async def out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["antilink"], prefixes=P))
async def antilink_cmd(client, message: Message):
    if not message.chat or message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await out(message, "❌ Sirf group me.")
        return
    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "toggle").strip()
    if arg in ("on", "1", "true", "enable"):
        ANTILINK_ON.add(chat_id)
        await out(message, "🔗 Anti-link <b>ON</b> — non-admin links delete")
        return
    if arg in ("off", "0", "false", "disable"):
        ANTILINK_ON.discard(chat_id)
        await out(message, "🔗 Anti-link <b>OFF</b>")
        return
    if chat_id in ANTILINK_ON:
        ANTILINK_ON.discard(chat_id)
        await out(message, "🔗 Anti-link <b>OFF</b>")
    else:
        ANTILINK_ON.add(chat_id)
        await out(message, "🔗 Anti-link <b>ON</b>")


def _has_link(message: Message) -> bool:
    text = message.text or message.caption or ""
    if text and LINK_RE.search(text):
        return True
    for e in list(message.entities or []) + list(message.caption_entities or []):
        t = str(getattr(e, "type", "")).lower()
        if "url" in t or "link" in t:
            return True
    return False


@app.on_message(filters.group & filters.incoming & ~filters.me, group=30)
async def antilink_watcher(client, message: Message):
    if message.chat.id not in ANTILINK_ON:
        return
    if not message.from_user:
        return
    if not _has_link(message):
        return
    try:
        member = await client.get_chat_member(message.chat.id, message.from_user.id)
        if member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return
        await message.delete()
        warn = await client.send_message(
            message.chat.id,
            f"⚠️ Links allowed nahi, {message.from_user.mention}",
        )
        await asyncio.sleep(2)
        await warn.delete()
    except Exception as e:
        logger.error(f"antilink: {e}")
