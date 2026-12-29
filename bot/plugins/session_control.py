"""
Multi-Session Remote Control
============================
Owner/Sudo only.

Control any account YOU added (session string / login).
Target: session (index | user_id | @username) + group (id | @username)

Examples:
  .acc                    → help + running sessions
  .acc list               → all saved sessions
  .acc 2 info             → account #2 info
  .acc @helper info
  .acc 2 join @mygroup
  .acc 2 leave -100123
  .acc 2 ban -100123 987654321
  .acc 2 ban @group @spammer reason here
  .acc 2 kick -100123 987654321
  .acc 2 mute -100123 987654321
  .acc 2 unmute -100123 987654321
  .acc 2 promote -100123 987654321
  .acc 2 demote -100123 987654321
  .acc 2 send -100123 Hello from controlled session
  .acc 2 me               → whoami on that session

NOT included: banall / mass wipe / raid tools.
"""
from __future__ import annotations

import asyncio
from typing import Optional, Tuple

from pyrogram import Client, filters
from pyrogram.types import Message, ChatPermissions
from pyrogram.enums import ChatMemberStatus

from bot.client import app, logger
import config

P = config.COMMAND_PREFIX

try:
    from bot.helpers import access
except Exception:
    class _A:
        SUDO_IDS = set()
    access = _A()


def _owner_ok(uid: int) -> bool:
    if not uid:
        return False
    owner = int(getattr(config, "OWNER_ID", 0) or 0)
    if owner and uid == owner:
        return True
    if uid in getattr(access, "SUDO_IDS", set()):
        return True
    return False


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


def _load_rows():
    try:
        from bot.plugins.login import _load

        return _load()
    except Exception:
        return []


def _running() -> dict:
    try:
        from bot.plugins.login import RUNNING

        return RUNNING
    except Exception:
        return {}


async def _resolve_session(token: str) -> Tuple[Optional[Client], Optional[dict], str]:
    """token = index (1-based) | user_id | @username | username"""
    rows = _load_rows()
    run = _running()
    token = (token or "").strip()
    if not token:
        return None, None, "empty session token"

    row = None
    # numeric: index or user_id
    if token.isdigit() or (token.startswith("-") and token[1:].isdigit()):
        n = int(token)
        if 1 <= n <= len(rows):
            row = rows[n - 1]
        else:
            for r in rows:
                if int(r.get("user_id") or 0) == n:
                    row = r
                    break
            if not row and n in run:
                # live but maybe not in file
                c = run[n]
                try:
                    me = await c.get_me()
                    row = {
                        "user_id": me.id,
                        "name": me.first_name,
                        "username": me.username,
                    }
                except Exception:
                    pass
    else:
        uname = token.lstrip("@").lower()
        for r in rows:
            if (r.get("username") or "").lower() == uname:
                row = r
                break
            if (r.get("name") or "").lower() == uname:
                row = r
                break

    if not row:
        return None, None, f"session not found: {token}"

    uid = int(row.get("user_id") or 0)
    client = run.get(uid)
    if not client or not getattr(client, "is_connected", False):
        # try auto-start
        sstr = row.get("session") or ""
        if sstr:
            try:
                from bot.plugins.login import start_account

                client = await start_account(sstr, uid, row.get("name") or "")
            except Exception as e:
                return None, row, f"session offline + start fail: {e}"
        else:
            return None, row, "session offline (no string to start)"

    if not client or not getattr(client, "is_connected", False):
        return None, row, "session still offline"

    return client, row, "ok"


async def _resolve_chat(client: Client, token: str):
    token = (token or "").strip()
    if not token:
        return None
    try:
        if token.lstrip("-").isdigit():
            return await client.get_chat(int(token))
        return await client.get_chat(token)
    except Exception:
        try:
            return await client.get_chat(token.lstrip("@"))
        except Exception as e:
            logger.error(f"resolve_chat {token}: {e}")
            return None


async def _resolve_user(client: Client, token: str):
    token = (token or "").strip()
    if not token:
        return None
    try:
        if token.lstrip("-").isdigit():
            return await client.get_users(int(token))
        return await client.get_users(token)
    except Exception:
        try:
            return await client.get_users(token.lstrip("@"))
        except Exception as e:
            logger.error(f"resolve_user {token}: {e}")
            return None


def _help_text() -> str:
    return (
        f"╔══ 🎛️ <b>SESSION CONTROL</b> ══╗\n"
        f"Sirf <b>OWNER / SUDO</b>\n\n"
        f"📋 <code>{P}acc list</code>\n"
        f"ℹ️ <code>{P}acc 2 info</code>\n"
        f"👤 <code>{P}acc 2 me</code>\n\n"
        f"🚪 <code>{P}acc 2 join @group</code>\n"
        f"🚶 <code>{P}acc 2 leave -100xxx</code>\n\n"
        f"🔨 <code>{P}acc 2 ban GROUP USER [reason]</code>\n"
        f"♻️ <code>{P}acc 2 unban GROUP USER</code>\n"
        f"👢 <code>{P}acc 2 kick GROUP USER</code>\n"
        f"🔇 <code>{P}acc 2 mute GROUP USER</code>\n"
        f"🔊 <code>{P}acc 2 unmute GROUP USER</code>\n"
        f"📈 <code>{P}acc 2 promote GROUP USER</code>\n"
        f"📉 <code>{P}acc 2 demote GROUP USER</code>\n\n"
        f"💬 <code>{P}acc 2 send GROUP text...</code>\n\n"
        f"GROUP / USER = id ya @username\n"
        f"Session = index (1,2..) / user_id / @user\n\n"
        f"⚠️ Mass banall / raid is router me nahi.\n"
        f"╚════════════════════╝"
    )


@app.on_message(filters.command(["acc", "as", "sessionctl"], prefixes=P), group=-12)
async def acc_router(client: Client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    # also allow when outgoing on main account (userbot)
    if message.outgoing:
        pass
    elif not _owner_ok(uid):
        await _out(message, "🚫 OWNER / SUDO only")
        return

    args = message.command[1:] if message.command else []
    if not args:
        await _out(message, _help_text())
        return

    # list
    if args[0].lower() in ("list", "ls", "sessions"):
        rows = _load_rows()
        run = _running()
        if not rows and not run:
            await _out(message, f"📭 No sessions. Use <code>{P}login</code> / <code>{P}addsession</code>")
            return
        lines = [f"╔══ 📋 <b>SESSIONS</b> ══╗"]
        for i, r in enumerate(rows, 1):
            sid = int(r.get("user_id") or 0)
            live = sid in run and getattr(run[sid], "is_connected", False)
            flag = "🟢" if live else "🔴"
            lines.append(
                f"{i}. {flag} {r.get('name') or 'User'}\n"
                f"   🆔 <code>{sid}</code> · @{r.get('username') or '—'}"
            )
        for sid, c in run.items():
            if any(int(r.get("user_id") or 0) == sid for r in rows):
                continue
            try:
                me = await c.get_me()
                lines.append(f"• 🟢 {me.first_name} 🆔 <code>{me.id}</code> (live only)")
            except Exception:
                lines.append(f"• 🟢 <code>{sid}</code> (live)")
        lines.append(f"\nUse: <code>{P}acc INDEX action ...</code>")
        lines.append("╚══════════════╝")
        await _out(message, "\n".join(lines))
        return

    if len(args) < 2:
        await _out(message, _help_text())
        return

    sess_token, action = args[0], args[1].lower()
    rest = args[2:]

    sc, row, err = await _resolve_session(sess_token)
    if not sc:
        await _out(message, f"❌ Session: {err}")
        return

    try:
        me = await sc.get_me()
        s_label = f"{me.first_name} [<code>{me.id}</code>]"
    except Exception:
        s_label = row.get("name") if row else sess_token

    # ── actions without group ──
    if action in ("info", "me", "who"):
        try:
            me = await sc.get_me()
            text = (
                f"╔══ 👤 <b>SESSION</b> ══╗\n"
                f"Name: <b>{me.first_name}</b>\n"
                f"ID: <code>{me.id}</code>\n"
                f"User: @{me.username or '—'}\n"
                f"Premium: {getattr(me, 'is_premium', False)}\n"
                f"DC: {getattr(me, 'dc_id', '—')}\n"
                f"Status: 🟢 LIVE\n"
                f"╚══════════════╝"
            )
            await _out(message, text)
        except Exception as e:
            await _out(message, f"❌ {e}")
        return

    if action == "join":
        if not rest:
            await _out(message, f"Usage: <code>{P}acc {sess_token} join @group</code>")
            return
        try:
            chat = await sc.join_chat(rest[0])
            await _out(
                message,
                f"✅ <b>JOIN</b>\nSession: {s_label}\nChat: {getattr(chat, 'title', rest[0])}\n"
                f"ID: <code>{chat.id}</code>",
            )
        except Exception as e:
            await _out(message, f"❌ Join fail: <code>{e}</code>")
        return

    if action == "leave":
        if not rest:
            await _out(message, f"Usage: <code>{P}acc {sess_token} leave @group|-100id</code>")
            return
        chat = await _resolve_chat(sc, rest[0])
        if not chat:
            await _out(message, f"❌ Group not found: {rest[0]}")
            return
        try:
            await sc.leave_chat(chat.id)
            await _out(
                message,
                f"✅ <b>LEAVE</b>\nSession: {s_label}\nChat: {getattr(chat, 'title', chat.id)}\n"
                f"ID: <code>{chat.id}</code>",
            )
        except Exception as e:
            await _out(message, f"❌ Leave fail: <code>{e}</code>")
        return

    if action == "send":
        if len(rest) < 2:
            await _out(message, f"Usage: <code>{P}acc {sess_token} send GROUP text</code>")
            return
        chat = await _resolve_chat(sc, rest[0])
        if not chat:
            await _out(message, f"❌ Group not found: {rest[0]}")
            return
        text = message.text.split(None, 4)
        # .acc TOKEN send GROUP text...  → command parts vary
        raw = message.text or ""
        # split after group token
        try:
            # find group token position in original
            parts = raw.split(None, 4)
            body = parts[4] if len(parts) > 4 else " ".join(rest[1:])
        except Exception:
            body = " ".join(rest[1:])
        try:
            await sc.send_message(chat.id, body)
            await _out(
                message,
                f"✅ <b>SENT</b>\nSession: {s_label}\nChat: <code>{chat.id}</code>\n"
                f"Text: {body[:80]}",
            )
        except Exception as e:
            await _out(message, f"❌ Send fail: <code>{e}</code>")
        return

    # ── actions needing GROUP + USER ──
    admin_actions = {
        "ban",
        "unban",
        "kick",
        "mute",
        "unmute",
        "promote",
        "demote",
    }
    if action in admin_actions:
        if len(rest) < 2:
            await _out(
                message,
                f"Usage: <code>{P}acc {sess_token} {action} GROUP USER [reason]</code>\n"
                f"GROUP / USER = id ya @username",
            )
            return
        chat = await _resolve_chat(sc, rest[0])
        if not chat:
            await _out(message, f"❌ Group not found: <code>{rest[0]}</code>")
            return
        user = await _resolve_user(sc, rest[1])
        if not user:
            await _out(message, f"❌ User not found: <code>{rest[1]}</code>")
            return
        reason = " ".join(rest[2:]) if len(rest) > 2 else "No reason"

        # permission check (best-effort)
        try:
            m = await sc.get_chat_member(chat.id, "me")
            if m.status not in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
                await _out(
                    message,
                    f"⚠️ Session is not admin in that group.\n"
                    f"Session: {s_label}\nChat: <code>{chat.id}</code>",
                )
                # still try — might work in some cases
        except Exception:
            pass

        try:
            if action == "ban":
                await sc.ban_chat_member(chat.id, user.id)
                verb = "🔨 BANNED"
            elif action == "unban":
                await sc.unban_chat_member(chat.id, user.id)
                verb = "♻️ UNBANNED"
            elif action == "kick":
                await sc.ban_chat_member(chat.id, user.id)
                await sc.unban_chat_member(chat.id, user.id)
                verb = "👢 KICKED"
            elif action == "mute":
                await sc.restrict_chat_member(chat.id, user.id, ChatPermissions())
                verb = "🔇 MUTED"
            elif action == "unmute":
                await sc.restrict_chat_member(
                    chat.id,
                    user.id,
                    ChatPermissions(
                        can_send_messages=True,
                        can_send_media_messages=True,
                        can_send_other_messages=True,
                    ),
                )
                verb = "🔊 UNMUTED"
            elif action == "promote":
                await sc.promote_chat_member(
                    chat.id,
                    user.id,
                    can_manage_chat=True,
                    can_delete_messages=True,
                    can_restrict_members=True,
                    can_invite_users=True,
                    can_pin_messages=True,
                )
                verb = "📈 PROMOTED"
            elif action == "demote":
                await sc.promote_chat_member(
                    chat.id,
                    user.id,
                    can_manage_chat=False,
                    can_delete_messages=False,
                    can_restrict_members=False,
                    can_invite_users=False,
                    can_pin_messages=False,
                )
                verb = "📉 DEMOTED"
            else:
                verb = action.upper()

            await _out(
                message,
                f"✅ <b>{verb}</b>\n"
                f"🎛️ Session: {s_label}\n"
                f"👥 Group: {getattr(chat, 'title', chat.id)} (<code>{chat.id}</code>)\n"
                f"👤 User: {user.mention} (<code>{user.id}</code>)\n"
                f"📝 {reason}",
            )
        except Exception as e:
            await _out(
                message,
                f"❌ Action fail\nSession: {s_label}\n"
                f"Group: <code>{chat.id}</code>\nUser: <code>{user.id}</code>\n"
                f"Error: <code>{e}</code>",
            )
        return

    if action in ("banall", "gban", "raid"):
        await _out(
            message,
            "🚫 <b>Blocked in session router</b>\n\n"
            "Mass banall / raid tools is control panel se nahi chalenge.\n"
            "Single user actions only: ban kick mute promote leave join send.",
        )
        return

    await _out(
        message,
        f"❓ Unknown action: <code>{action}</code>\n\n" + _help_text(),
    )
