"""
👤 User Info — 20 fields + DP
.info / .whois / .userinfo  [reply | @user | id]
"""
from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatType

from bot.client import app
import config

P = config.COMMAND_PREFIX


async def _out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


async def _resolve_user(client, message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if len(message.command) > 1:
        try:
            return await client.get_users(message.command[1])
        except Exception:
            return None
    return message.from_user


@app.on_message(filters.command(["info", "whois", "userinfo"], prefixes=P))
async def info_cmd(client, message: Message):
    user = await _resolve_user(client, message)
    if not user:
        await _out(message, f"❌ User nahi mila\n<code>{P}info</code> reply / @user / id")
        return

    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "User"
    username = f"@{user.username}" if user.username else "None"

    bio = "None"
    try:
        chat = await client.get_chat(user.id)
        bio = (getattr(chat, "bio", None) or "None")[:100]
    except Exception:
        pass

    group_status = "—"
    if message.chat and message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            m = await client.get_chat_member(message.chat.id, user.id)
            group_status = str(getattr(m.status, "value", m.status))
        except Exception:
            group_status = "Not in chat / N/A"

    lines = [
        "╔══════════════════════╗",
        "║  👤 <b>USER INFO</b> (20)  ║",
        "╚══════════════════════╝",
        f"01 Name: <b>{full_name}</b>",
        f"02 ID: <code>{user.id}</code>",
        f"03 Username: {username}",
        f"04 Mention: {user.mention}",
        f"05 Link: <a href=\"tg://user?id={user.id}\">Open profile</a>",
        f"06 Premium: {'Yes ✅' if getattr(user, 'is_premium', False) else 'No'}",
        f"07 Verified: {getattr(user, 'is_verified', False)}",
        f"08 Bot: {'Yes' if user.is_bot else 'No'}",
        f"09 Scam: {getattr(user, 'is_scam', False)}",
        f"10 Fake: {getattr(user, 'is_fake', False)}",
        f"11 Restricted: {getattr(user, 'is_restricted', False)}",
        f"12 Deleted: {getattr(user, 'is_deleted', False)}",
        f"13 DC ID: {getattr(user, 'dc_id', 'N/A')}",
        f"14 Lang: {getattr(user, 'language_code', None) or 'N/A'}",
        f"15 Status: {getattr(user, 'status', 'N/A')}",
        f"16 Bio: {bio}",
        f"17 DP: {'Yes ✅' if user.photo else 'No'}",
        f"18 Contact: {getattr(user, 'is_contact', False)}",
        f"19 Group status: {group_status}",
        f"20 t.me: {'t.me/' + user.username if user.username else 'None'}",
        "└──────────────────────",
    ]
    text = "\n".join(lines)

    try:
        if user.photo:
            path = await client.download_media(user.photo.big_file_id)
            await message.reply_photo(path, caption=text[:1024])
            return
    except Exception:
        pass

    await _out(message, text)
