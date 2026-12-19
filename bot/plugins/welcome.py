"""
Group join welcome + VC join welcome — per-group only.

  .welcome on | off
  .vcwelcome on | off
  .welcomestatus

Default: dono OFF (sirf jis group me on karo wahi)
"""
from __future__ import annotations

from pyrogram import filters
from pyrogram.types import Message, ChatMemberUpdated
from pyrogram.enums import ChatMemberStatus, ChatType

from bot.client import app
import config

P = config.COMMAND_PREFIX

# chat_id -> bool (default OFF)
WELCOME_ON: dict[int, bool] = {}
VC_WELCOME_ON: dict[int, bool] = {}

JOIN_TEXT = "Target {name} 💚𝐖𝐄𝐋𝐂𝐎𝐌𝐄💙☺️ 𝐊𝐄𝐒𝐄💞 𝐇𝐎 𝐀𝐀𝐏  🪷"
VC_TEXT = "Radhe radhe kese ho {name}"


def _is_group(message: Message) -> bool:
    return bool(
        message.chat
        and message.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)
    )


def _name(user) -> str:
    if not user:
        return "User"
    n = (user.first_name or "").strip()
    if user.last_name:
        n = f"{n} {user.last_name}".strip()
    return n or (user.username and f"@{user.username}") or "User"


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
        await _out(message, "❌ Sirf <b>group</b> me use karo.")
        return

    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()

    if arg in ("on", "1", "true", "enable", "start"):
        WELCOME_ON[chat_id] = True
        await _out(
            message,
            "✅ <b>Welcome ON</b> is group me\n"
            f"Msg: <code>{JOIN_TEXT.format(name='Name')}</code>\n"
            f"Off: <code>{P}welcome off</code>",
        )
        return

    if arg in ("off", "0", "false", "disable", "stop"):
        WELCOME_ON[chat_id] = False
        await _out(message, "🛑 <b>Welcome OFF</b> is group me")
        return

    state = "ON ✅" if WELCOME_ON.get(chat_id, False) else "OFF ❌"
    await _out(
        message,
        f"👋 <b>Group Welcome</b>: {state}\n\n"
        f"<code>{P}welcome on</code> — is group me on\n"
        f"<code>{P}welcome off</code> — is group me off\n\n"
        f"Fixed msg:\n<code>{JOIN_TEXT.format(name='User')}</code>",
    )


@app.on_message(filters.command(["vcwelcome", "vcwel"], prefixes=P))
async def vcwelcome_cmd(client, message: Message):
    if not _is_group(message):
        await _out(message, "❌ Sirf <b>group</b> me use karo.")
        return

    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()

    if arg in ("on", "1", "true", "enable", "start"):
        VC_WELCOME_ON[chat_id] = True
        await _out(
            message,
            "✅ <b>VC Welcome ON</b> is group me\n"
            f"Msg: <code>{VC_TEXT.format(name='Name')}</code>\n"
            f"Off: <code>{P}vcwelcome off</code>",
        )
        return

    if arg in ("off", "0", "false", "disable", "stop"):
        VC_WELCOME_ON[chat_id] = False
        await _out(message, "🛑 <b>VC Welcome OFF</b> is group me")
        return

    state = "ON ✅" if VC_WELCOME_ON.get(chat_id, False) else "OFF ❌"
    await _out(
        message,
        f"🎙️ <b>VC Welcome</b>: {state}\n\n"
        f"<code>{P}vcwelcome on</code>\n"
        f"<code>{P}vcwelcome off</code>\n\n"
        f"Fixed msg:\n<code>{VC_TEXT.format(name='User')}</code>",
    )


@app.on_message(filters.command(["welcomestatus", "wstatus"], prefixes=P))
async def welcome_status(client, message: Message):
    if not _is_group(message):
        await _out(message, "❌ Sirf group me.")
        return
    cid = message.chat.id
    await _out(
        message,
        f"📊 <b>Welcome status</b> (is group)\n"
        f"👋 Join welcome: <b>{'ON' if WELCOME_ON.get(cid) else 'OFF'}</b>\n"
        f"🎙️ VC welcome: <b>{'ON' if VC_WELCOME_ON.get(cid) else 'OFF'}</b>",
    )


@app.on_chat_member_updated(filters.group)
async def on_member_join(client, update: ChatMemberUpdated):
    try:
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

        chat_id = update.chat.id
        if not WELCOME_ON.get(chat_id, False):
            return

        await client.send_message(chat_id, JOIN_TEXT.format(name=_name(new.user)))
    except Exception:
        pass


@app.on_message(filters.group & filters.service, group=40)
async def on_vc_service(client, message: Message):
    """VC join service message → welcome (only if .vcwelcome on)."""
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
    except Exception:
        pass
