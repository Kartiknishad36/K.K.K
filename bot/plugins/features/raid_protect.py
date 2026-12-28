"""Raid / flood join protection for groups."""
import time
from collections import defaultdict
from pyrogram import filters
from pyrogram.types import ChatMemberUpdated
from pyrogram.enums import ChatMemberStatus
from bot.client import app
import config

P = config.COMMAND_PREFIX
_CFG: dict[int, dict] = {}
_JOINS: dict[int, list] = defaultdict(list)


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["raid", "raidprotect"], prefixes=P))
async def raid_cmd(client, message):
    args = (message.text or "").split()
    chat_id = message.chat.id
    if len(args) < 2:
        cfg = _CFG.get(chat_id, {"on": False, "limit": 8, "window": 12})
        await _out(
            message,
            f"🛡 Raid Protect: <b>{'ON' if cfg.get('on') else 'OFF'}</b>\n"
            f"Limit: {cfg.get('limit', 8)} joins / {cfg.get('window', 12)}s\n"
            f"<code>{P}raid on</code> | <code>{P}raid off</code> | <code>{P}raid 10 15</code>",
        )
        return
    if args[1].lower() in ("off", "0"):
        _CFG[chat_id] = {**_CFG.get(chat_id, {}), "on": False}
        await _out(message, "✅ Raid protect OFF")
        return
    if args[1].lower() in ("on", "1"):
        _CFG[chat_id] = {"on": True, "limit": 8, "window": 12}
        await _out(message, "✅ Raid protect ON (8 joins / 12s)")
        return
    try:
        limit = int(args[1])
        window = int(args[2]) if len(args) > 2 else 12
        _CFG[chat_id] = {"on": True, "limit": limit, "window": window}
        await _out(message, f"✅ Raid protect ON ({limit} joins / {window}s)")
    except ValueError:
        await _out(message, "Usage: .raid on|off|limit window")


@app.on_chat_member_updated()
async def on_member(client, update: ChatMemberUpdated):
    chat_id = update.chat.id
    cfg = _CFG.get(chat_id)
    if not cfg or not cfg.get("on"):
        return
    new = update.new_chat_member
    old = update.old_chat_member
    if not new or not new.user:
        return
    if new.status in (ChatMemberStatus.MEMBER, ChatMemberStatus.RESTRICTED):
        if old and old.status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return
        now = time.time()
        window = cfg.get("window", 12)
        limit = cfg.get("limit", 8)
        bucket = _JOINS[chat_id]
        bucket.append(now)
        _JOINS[chat_id] = [t for t in bucket if now - t <= window]
        if len(_JOINS[chat_id]) >= limit:
            try:
                await client.ban_chat_member(chat_id, new.user.id)
                await client.unban_chat_member(chat_id, new.user.id)
            except Exception:
                pass
            try:
                await client.send_message(chat_id, f"🛡 Raid detected — kicked {new.user.mention}")
            except Exception:
                pass
