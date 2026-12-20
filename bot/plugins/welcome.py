"""
Group join + VC welcome — per-group only (default OFF)

.welcome on|off
.vcwelcome on|off
.welcomestatus
"""
from __future__ import annotations

from pyrogram import filters
from pyrogram.types import Message, ChatMemberUpdated
from pyrogram.enums import ChatMemberStatus, ChatType

from bot.client import app, logger
import config

P = config.COMMAND_PREFIX

WELCOME_ON: dict[int, bool] = {}
VC_WELCOME_ON: dict[int, bool] = {}

JOIN_TEXT = "Target {name} 💚𝐖𝐄𝐋𝐂𝐎𝐌𝐄💙☺️ 𝐊𝐄𝐒𝐄💞 𝐇𝐎 𝐀𝐀𝐏  🪷"
VC_TEXT = "Radhe radhe kese ho {name}"


def _is_group(message: Message) -> bool:
    return bool(message.chat and message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP))


def _name(user) -> str:
    if not user:
        return "User"
    n = (user.first_name or "").strip()
    if user.last_name:
        n = f"{n} {user.last_name}".strip()
    return n or (f"@{user.username}" if user.username else "User")


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["welcome"], prefixes=P))
async def welcome_cmd(client, message: Message):
    if not _is_group(message):
        await _out(message, "❌ Sirf group me.")
        return
    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()
    if arg in ("on", "1", "true", "enable"):
        WELCOME_ON[chat_id] = True
        await _out(message, f"✅ Welcome <b>ON</b>\n<code>{JOIN_TEXT.format(name='Name')}</code>")
        return
    if arg in ("off", "0", "false", "disable"):
        WELCOME_ON[chat_id] = False
        await _out(message, "🛑 Welcome <b>OFF</b>")
        return
    st = "ON ✅" if WELCOME_ON.get(chat_id) else "OFF ❌"
    await _out(message, f"👋 Welcome: {st}\n<code>{P}welcome on</code> | <code>{P}welcome off</code>")


@app.on_message(filters.command(["vcwelcome", "vcwel"], prefixes=P))
async def vcwelcome_cmd(client, message: Message):
    if not _is_group(message):
        await _out(message, "❌ Sirf group me.")
        return
    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()
    if arg in ("on", "1", "true", "enable"):
        VC_WELCOME_ON[chat_id] = True
        await _out(message, f"✅ VC Welcome <b>ON</b>\n<code>{VC_TEXT.format(name='Name')}</code>")
        return
    if arg in ("off", "0", "false", "disable"):
        VC_WELCOME_ON[chat_id] = False
        await _out(message, "🛑 VC Welcome <b>OFF</b>")
        return
    st = "ON ✅" if VC_WELCOME_ON.get(chat_id) else "OFF ❌"
    await _out(message, f"🎙️ VC Welcome: {st}\n<code>{P}vcwelcome on</code> | <code>{P}vcwelcome off</code>")


@app.on_message(filters.command(["welcomestatus", "wstatus"], prefixes=P))
async def welcome_status(client, message: Message):
    if not _is_group(message):
        return
    cid = message.chat.id
    await _out(
        message,
        f"📊 Welcome: <b>{'ON' if WELCOME_ON.get(cid) else 'OFF'}</b>\n"
        f"🎙️ VC Welcome: <b>{'ON' if VC_WELCOME_ON.get(cid) else 'OFF'}</b>",
    )


async def _send_join_welcome(client, chat_id: int, user):
    if not WELCOME_ON.get(chat_id, False):
        return
    if not user or getattr(user, "is_bot", False):
        return
    try:
        await client.send_message(chat_id, JOIN_TEXT.format(name=_name(user)))
        logger.info(f"welcome sent chat={chat_id} user={user.id}")
    except Exception as e:
        logger.error(f"welcome send: {e}")


@app.on_message(filters.group & filters.new_chat_members, group=-3)
async def on_new_members(client, message: Message):
    try:
        for user in message.new_chat_members or []:
            await _send_join_welcome(client, message.chat.id, user)
    except Exception as e:
        logger.error(f"new_chat_members: {e}")


@app.on_chat_member_updated()
async def on_member_updated(client, update: ChatMemberUpdated):
    try:
        if not update.chat or update.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
            return
        new = update.new_chat_member
        old = update.old_chat_member
        if not new or not new.user or new.user.is_bot:
            return
        if new.status not in (ChatMemberStatus.MEMBER, ChatMemberStatus.RESTRICTED):
            return
        if old and old.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
            ChatMemberStatus.RESTRICTED,
        ):
            return
        await _send_join_welcome(client, update.chat.id, new.user)
    except Exception as e:
        logger.error(f"member_updated: {e}")


@app.on_message(filters.group & filters.service, group=40)
async def on_vc_service(client, message: Message):
    try:
        chat_id = message.chat.id
        if not VC_WELCOME_ON.get(chat_id, False):
            return
        invited = getattr(message, "video_chat_members_invited", None)
        if not invited:
            return
        for user in getattr(invited, "users", None) or []:
            if not user or getattr(user, "is_bot", False):
                continue
            try:
                await client.send_message(chat_id, VC_TEXT.format(name=_name(user)))
            except Exception:
                pass
    except Exception as e:
        logger.error(f"vc welcome: {e}")
