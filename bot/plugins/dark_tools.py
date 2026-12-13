"""
Dark tools pack — purge, delme, selfdestruct, web sessions, nightmode
"""
from __future__ import annotations

import asyncio
from datetime import datetime, time as dtime

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatType
from pyrogram.raw import functions

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."

NIGHT_MODE: dict[int, dict] = {}
SELF_DESTRUCT: dict[int, int] = {}  # chat_id -> seconds


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


# ─── Purge / delme ───────────────────────────────────────────

@app.on_message(filters.command(["purge"], prefixes=P), group=-4)
async def purge_cmd(client, message: Message):
    """Reply to a message → delete from that msg to current (needs delete rights)."""
    if not message.reply_to_message:
        await _out(message, f"Reply kisi msg pe + <code>{P}purge</code>")
        return
    start_id = message.reply_to_message.id
    end_id = message.id
    status = await _out(message, "🧹 Purging...")
    ok = fail = 0
    for mid in range(start_id, end_id + 1):
        try:
            await client.delete_messages(message.chat.id, mid)
            ok += 1
        except Exception:
            fail += 1
        if ok % 20 == 0:
            await asyncio.sleep(0.3)
    try:
        if status:
            await status.edit_text(f"✅ Purged <code>{ok}</code> · fail <code>{fail}</code>")
            await asyncio.sleep(2)
            await status.delete()
    except Exception:
        pass


@app.on_message(filters.command(["delme", "purgeme"], prefixes=P), group=-4)
async def delme_cmd(client, message: Message):
    """Delete last N of YOUR messages in this chat."""
    n = 10
    if len(message.command) > 1 and message.command[1].isdigit():
        n = max(1, min(int(message.command[1]), 100))
    status = await _out(message, f"🗑 Deleting last {n} of your msgs...")
    me = await client.get_me()
    deleted = 0
    try:
        async for msg in client.get_chat_history(message.chat.id, limit=200):
            if deleted >= n:
                break
            if msg.from_user and msg.from_user.id == me.id:
                try:
                    await msg.delete()
                    deleted += 1
                except Exception:
                    pass
    except Exception as e:
        await _out(message, f"❌ <code>{e}</code>")
        return
    try:
        if status:
            await status.edit_text(f"✅ Deleted <code>{deleted}</code> messages")
            await asyncio.sleep(2)
            await status.delete()
    except Exception:
        pass


@app.on_message(filters.command(["sd", "selfdestruct"], prefixes=P), group=-4)
async def selfdestruct_cmd(client, message: Message):
    """
    .sd 5 hello   → send then auto-delete after 5s
    .sd off
    """
    if len(message.command) < 2:
        await _out(message, f"Usage: <code>{P}sd 5 text</code> ya <code>{P}sd off</code>")
        return
    arg = message.command[1].lower()
    if arg in ("off", "0", "disable"):
        SELF_DESTRUCT.pop(message.chat.id, None)
        await _out(message, "🛑 Self-destruct OFF")
        return
    if not arg.isdigit():
        await _out(message, f"Seconds number do: <code>{P}sd 5 text</code>")
        return
    sec = max(1, min(int(arg), 120))
    text = message.text.split(None, 2)[2] if len(message.command) > 2 else "⏱"
    try:
        await message.delete()
    except Exception:
        pass
    m = await client.send_message(message.chat.id, text)
    await asyncio.sleep(sec)
    try:
        await m.delete()
    except Exception:
        pass


# ─── Web sessions ────────────────────────────────────────────

@app.on_message(filters.command(["websessions", "sessions", "noweb"], prefixes=P), group=-4)
async def websessions_cmd(client, message: Message):
    """List authorizations; .noweb terminate all other sessions."""
    cmd = (message.command[0] or "").lower().lstrip(".!/")
    try:
        result = await client.invoke(functions.account.GetAuthorizations())
        auths = list(getattr(result, "authorizations", []) or [])
    except Exception as e:
        await _out(message, f"❌ <code>{e}</code>")
        return

    if cmd == "noweb":
        killed = 0
        for a in auths:
            if getattr(a, "current", False):
                continue
            try:
                await client.invoke(functions.account.ResetAuthorization(hash=a.hash))
                killed += 1
            except Exception:
                pass
        await _out(message, f"🔐 Terminated <code>{killed}</code> other session(s).")
        return

    lines = [f"🔐 <b>Sessions</b> ({len(auths)})"]
    for i, a in enumerate(auths, 1):
        cur = "🟢 CURRENT" if getattr(a, "current", False) else "⚪"
        device = getattr(a, "device_model", "?") or "?"
        app_name = getattr(a, "app_name", "?") or "?"
        country = getattr(a, "country", "") or ""
        lines.append(f"\n<b>{i}.</b> {cur}\n   {device} · {app_name}\n   {country}")
    lines.append(f"\n⚠️ Kill others: <code>{P}noweb</code>")
    await _out(message, "\n".join(lines))


# ─── Night mode ──────────────────────────────────────────────

@app.on_message(filters.command(["nightmode", "night"], prefixes=P), group=-4)
async def nightmode_cmd(client, message: Message):
    """.nightmode on|off — track flag (use with slowmode manually or locks)."""
    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await _out(message, "❌ Group only")
        return
    arg = (message.command[1].lower() if len(message.command) > 1 else "toggle")
    chat_id = message.chat.id
    if arg in ("on", "1", "true"):
        on = True
    elif arg in ("off", "0", "false"):
        on = False
    else:
        on = not NIGHT_MODE.get(chat_id, {}).get("enabled", False)
    NIGHT_MODE[chat_id] = {"enabled": on, "since": datetime.utcnow().isoformat()}
    if on:
        try:
            await client.set_slow_mode(chat_id, 30)
        except Exception:
            pass
        await _out(message, "🌙 <b>Night mode ON</b>\nSlowmode 30s (if admin rights)")
    else:
        try:
            await client.set_slow_mode(chat_id, 0)
        except Exception:
            pass
        await _out(message, "☀️ <b>Night mode OFF</b>")


# ─── Block keyword simple ────────────────────────────────────

BLOCK_WORDS: dict[int, set[str]] = {}


@app.on_message(filters.command(["blockword", "bw"], prefixes=P), group=-4)
async def blockword_cmd(client, message: Message):
    chat_id = message.chat.id
    if len(message.command) < 2:
        words = BLOCK_WORDS.get(chat_id, set())
        await _out(
            message,
            f"Blocked words: <code>{', '.join(words) or 'none'}</code>\n"
            f"Add: <code>{P}bw spam</code>",
        )
        return
    w = message.command[1].lower()
    BLOCK_WORDS.setdefault(chat_id, set()).add(w)
    await _out(message, f"🚫 Word blocked: <code>{w}</code>")


@app.on_message(filters.command(["unblockword", "ubw"], prefixes=P), group=-4)
async def unblockword_cmd(client, message: Message):
    if len(message.command) < 2:
        return
    w = message.command[1].lower()
    BLOCK_WORDS.get(message.chat.id, set()).discard(w)
    await _out(message, f"✅ Unblocked: <code>{w}</code>")
