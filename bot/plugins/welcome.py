"""
Group join welcome + VC join welcome — per-group only.

Commands (sirf usi group me effect):
  .welcome on
  .welcome off
  .vcwelcome on
  .vcwelcome off
  .welcomestatus

Default: dono OFF (kisi bhi group me auto nahi)
"""
from __future__ import annotations

from pyrogram import filters
from pyrogram.types import Message, ChatMemberUpdated
from pyrogram.enums import ChatMemberStatus, ChatType

from bot.client import app
import config

P = config.COMMAND_PREFIX

# chat_id -> bool  (default OFF)
WELCOME_ON: dict[int, bool] = {}
VC_WELCOME_ON: dict[int, bool] = {}

# Fixed texts (user request)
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


# ───────────────────── commands ─────────────────────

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


# ───────────────────── new member join ─────────────────────

@app.on_chat_member_updated(filters.group)
async def on_member_join(client, update: ChatMemberUpdated):
    try:
        new = update.new_chat_member
        old = update.old_chat_member
        if not new or not new.user:
            return
        if new.user.is_bot:
            return

        # only pure join (not already member/admin)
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
        # default OFF — only groups where .welcome on
        if not WELCOME_ON.get(chat_id, False):
            return

        name = _name(new.user)
        text = JOIN_TEXT.format(name=name)
        await client.send_message(chat_id, text)
    except Exception:
        pass


# ───────────────────── VC join welcome ─────────────────────
# Telegram service: video_chat_members_invited when people join VC

@app.on_message(filters.group & filters.service, group=40)
async def on_vc_service(client, message: Message):
    try:
        chat_id = message.chat.id
        if not VC_WELCOME_ON.get(chat_id, False):
            return

        invited = getattr(message, "video_chat_members_invited", None)
        if not invited:
            return

        users = getattr(invited, "users", None) or []
        for user in users:
            if not user or getattr(user, "is_bot", False):
                continue
            name = _name(user)
            text = VC_TEXT.format(name=name)
            try:
                await client.send_message(chat_id, text)
            except Exception:
                pass
    except Exception:
        pass


# Raw update fallback for group call participants (some clients don't send service msg)
@app.on_raw_update(group=41)
async def on_raw_vc(client, update, users, chats):
    try:
        from pyrogram.raw.types import UpdateGroupCallParticipants

        if not isinstance(update, UpdateGroupCallParticipants):
            return

        # find chat_id from chats map
        chat_id = None
        for cid, chat in (chats or {}).items():
            try:
                # group call updates often map to channel/supergroup id
                if hasattr(chat, "id"):
                    # pyrogram chats dict key is already peer id style
                    chat_id = int(f"-100{chat.id}") if not str(cid).startswith("-") else int(cid)
                    break
            except Exception:
                continue

        if chat_id is None:
            # try peer from participants
            return

        if not VC_WELCOME_ON.get(chat_id, False):
            return

        for p in getattr(update, "participants", []) or []:
            # only just-joined style participants
            uid = getattr(getattr(p, "peer", None), "user_id", None) or getattr(p, "user_id", None)
            if not uid:
                continue
            # left / muted churn ignore if possible
            left = getattr(p, "left", None)
            if left is True:
                continue
            user = (users or {}).get(uid)
            if not user:
                try:
                    u = await client.get_users(uid)
                    name = _name(u)
                except Exception:
                    name = str(uid)
            else:
                first = getattr(user, "first_name", None) or "User"
                last = getattr(user, "last_name", None) or ""
                name = f"{first} {last}".strip()

            text = VC_TEXT.format(name=name)
            try:
                await client.send_message(chat_id, text)
            except Exception:
                pass
    except Exception:
        pass
