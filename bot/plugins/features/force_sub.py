"""Force Subscribe — require channel join before using bot in a group."""
from pyrogram import filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ChatMemberStatus
from bot.client import app
import config

P = config.COMMAND_PREFIX
_FSUB: dict[int, str] = {}


async def _out(m, t, **kw):
    try:
        return await m.reply_text(t, **kw)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["fsub", "forcesub"], prefixes=P))
async def fsub_cmd(client, message: Message):
    if message.chat.type.name not in ("GROUP", "SUPERGROUP"):
        await _out(message, "⛔ Groups only")
        return
    args = (message.text or "").split()
    if len(args) < 2:
        cur = _FSUB.get(message.chat.id)
        await _out(
            message,
            f"Current: <code>{cur or 'OFF'}</code>\n"
            f"Usage: <code>{P}fsub @channel</code> | <code>{P}fsub off</code>",
        )
        return
    val = args[1]
    if val.lower() in ("off", "disable", "0"):
        _FSUB.pop(message.chat.id, None)
        await _out(message, "✅ Force Subscribe disabled")
        return
    _FSUB[message.chat.id] = val
    await _out(message, f"✅ Force Subscribe set to <code>{val}</code>")


@app.on_message(filters.group & filters.incoming & filters.text, group=5)
async def fsub_gate(client, message: Message):
    ch = _FSUB.get(message.chat.id)
    if not ch or not message.from_user:
        return
    if message.text and message.text.startswith(P):
        try:
            member = await client.get_chat_member(ch, message.from_user.id)
            if member.status in (
                ChatMemberStatus.MEMBER,
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            ):
                return
        except Exception:
            pass
        link = ch if str(ch).startswith("http") else f"https://t.me/{str(ch).lstrip('@')}"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📢 Join Channel", url=link)]])
        await _out(
            message,
            "🔒 Join the required channel first, then use commands.",
            reply_markup=kb,
        )
        message.stop_propagation()
