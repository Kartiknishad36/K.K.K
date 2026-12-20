from pyrogram import Client, filters
from bot.client import app
from pyrogram.types import Message, ChatPermissions
import config

try:
    from bot.helpers.tools import extract_user_and_reason
except Exception:
    async def extract_user_and_reason(client, message):
        if message.reply_to_message and message.reply_to_message.from_user:
            return message.reply_to_message.from_user, " ".join(message.command[1:]) if len(message.command) > 1 else "No reason"
        if len(message.command) > 1:
            try:
                u = await client.get_users(message.command[1])
                return u, " ".join(message.command[2:]) if len(message.command) > 2 else "No reason"
            except Exception:
                return None, None
        return None, None

try:
    from bot.helpers.decorators import admin_only, group_only
except Exception:
    def admin_only(f):
        return f
    def group_only(f):
        return f


async def _out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command("ban", prefixes=config.COMMAND_PREFIX))
async def ban_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.ban_chat_member(message.chat.id, user.id)
        await _out(message, f"🔨 Banned {user.mention}\nReason: {reason}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("unban", prefixes=config.COMMAND_PREFIX))
async def unban_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.unban_chat_member(message.chat.id, user.id)
        await _out(message, f"✅ Unbanned {user.mention}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("kick", prefixes=config.COMMAND_PREFIX))
async def kick_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.ban_chat_member(message.chat.id, user.id)
        await client.unban_chat_member(message.chat.id, user.id)
        await _out(message, f"👢 Kicked {user.mention}\nReason: {reason}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("mute", prefixes=config.COMMAND_PREFIX))
async def mute_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.restrict_chat_member(message.chat.id, user.id, ChatPermissions())
        await _out(message, f"🔇 Muted {user.mention}\nReason: {reason}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("unmute", prefixes=config.COMMAND_PREFIX))
async def unmute_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.restrict_chat_member(
            message.chat.id,
            user.id,
            ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True),
        )
        await _out(message, f"🔊 Unmuted {user.mention}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("promote", prefixes=config.COMMAND_PREFIX))
async def promote_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.promote_chat_member(
            message.chat.id, user.id,
            can_manage_chat=True, can_delete_messages=True,
            can_restrict_members=True, can_invite_users=True, can_pin_messages=True,
        )
        await _out(message, f"⬆️ Promoted {user.mention}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("demote", prefixes=config.COMMAND_PREFIX))
async def demote_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id do.")
        return
    try:
        await client.promote_chat_member(
            message.chat.id, user.id,
            can_manage_chat=False, can_delete_messages=False,
            can_restrict_members=False, can_invite_users=False, can_pin_messages=False,
        )
        await _out(message, f"⬇️ Demoted {user.mention}")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("pin", prefixes=config.COMMAND_PREFIX))
async def pin_message(client: Client, message: Message):
    if not message.reply_to_message:
        await _out(message, "Reply to message to pin.")
        return
    try:
        await message.reply_to_message.pin()
        await _out(message, "📌 Pinned.")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("unpin", prefixes=config.COMMAND_PREFIX))
async def unpin_message(client: Client, message: Message):
    try:
        if message.reply_to_message:
            await message.reply_to_message.unpin()
        else:
            await client.unpin_all_chat_messages(message.chat.id)
        await _out(message, "📍 Unpinned.")
    except Exception as e:
        await _out(message, f"❌ {e}")


@app.on_message(filters.command("purge", prefixes=config.COMMAND_PREFIX))
async def purge_messages(client: Client, message: Message):
    if not message.reply_to_message:
        await _out(message, "Reply from where to purge.")
        return
    start = message.reply_to_message.id
    end = message.id
    ok = 0
    for mid in range(start, end + 1):
        try:
            await client.delete_messages(message.chat.id, mid)
            ok += 1
        except Exception:
            pass
    await _out(message, f"🧹 Purged {ok}")


@app.on_message(filters.command("gban", prefixes=config.COMMAND_PREFIX))
async def gban_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id.")
        return
    await _out(message, f"🌍 Gban mark {user.mention}\nReason: {reason}\n(Local note — implement DB if needed)")


@app.on_message(filters.command("ungban", prefixes=config.COMMAND_PREFIX))
async def ungban_user(client: Client, message: Message):
    user, reason = await extract_user_and_reason(client, message)
    if not user:
        await _out(message, "Reply / user id.")
        return
    await _out(message, f"✅ Ungban {user.mention}")


# ─── BANALL (ultra fast concurrent) ───────────────────────────
import asyncio as _asyncio
from pyrogram.enums import ChatType as _ChatType, ChatMemberStatus as _CMS

BANALL_RUN: dict[int, bool] = {}


@app.on_message(filters.command(["banall", "banallmembers"], prefixes=config.COMMAND_PREFIX))
async def banall_cmd(client: Client, message: Message):
    """Ban almost all members ASAP (skip self, owner, admins)."""
    if not message.chat or message.chat.type not in (_ChatType.GROUP, _ChatType.SUPERGROUP):
        await _out(message, "❌ Sirf group me.")
        return
    chat_id = message.chat.id
    if BANALL_RUN.get(chat_id):
        await _out(message, "⏳ Banall pehle se chal raha hai. Stop: `.banallstop`")
        return

    me = await client.get_me()
    status = await _out(message, "⚡ <b>BANALL START</b> — high speed…\nStop: <code>.banallstop</code>")
    BANALL_RUN[chat_id] = True

    targets: list[int] = []
    try:
        async for m in client.get_chat_members(chat_id):
            if not BANALL_RUN.get(chat_id):
                break
            u = m.user
            if not u or u.is_bot:
                continue
            if u.id == me.id:
                continue
            if m.status in (_CMS.ADMINISTRATOR, _CMS.OWNER):
                continue
            targets.append(u.id)
    except Exception as e:
        BANALL_RUN[chat_id] = False
        await _out(message, f"❌ Members list fail: <code>{e}</code>")
        return

    total = len(targets)
    ok = fail = 0
    sem = _asyncio.Semaphore(40)

    async def _ban(uid: int):
        nonlocal ok, fail
        if not BANALL_RUN.get(chat_id):
            return
        async with sem:
            try:
                await client.ban_chat_member(chat_id, uid)
                ok += 1
            except Exception:
                fail += 1

    batch = 80
    for i in range(0, total, batch):
        if not BANALL_RUN.get(chat_id):
            break
        chunk = targets[i : i + batch]
        await _asyncio.gather(*[_ban(uid) for uid in chunk])
        if status and (i // batch) % 2 == 0:
            try:
                await status.edit_text(
                    f"⚡ BANALL… <code>{ok+fail}/{total}</code>\n"
                    f"✅ {ok} · ❌ {fail}"
                )
            except Exception:
                pass

    BANALL_RUN[chat_id] = False
    try:
        await status.edit_text(
            f"💀 <b>BANALL DONE</b>\n"
            f"Total: <code>{total}</code>\n"
            f"✅ Banned: <code>{ok}</code>\n"
            f"❌ Fail: <code>{fail}</code>"
        )
    except Exception:
        await _out(message, f"DONE ban={ok} fail={fail} total={total}")


@app.on_message(filters.command(["banallstop", "stopbanall"], prefixes=config.COMMAND_PREFIX))
async def banall_stop(client: Client, message: Message):
    BANALL_RUN[message.chat.id] = False
    await _out(message, "🛑 Banall stop signal.")
