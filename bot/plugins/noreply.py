"""
🚫 PM No-Reply — selected users ignored in DM

.noreply          — reply pe / id pe ignore list me daalo
.noreply list     — list
.noreply clear    — sab hatao
.reply            — ignore hatao (un-noreply)
.nrstatus         — status

Ignored users:
- Auto-reply nahi milega
- PM permit warns nahi denge (silent ignore)
"""
from __future__ import annotations

import json
from pathlib import Path

from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."
DATA = Path(getattr(config, "DATA_DIR", Path("data"))) / "noreply.json"
DATA.parent.mkdir(parents=True, exist_ok=True)

NOREPLY: set[int] = set()


def _load():
    global NOREPLY
    if not DATA.exists():
        NOREPLY = set()
        return
    try:
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        NOREPLY = {int(x) for x in (raw if isinstance(raw, list) else [])}
    except Exception:
        NOREPLY = set()


def _save():
    DATA.write_text(json.dumps(sorted(NOREPLY), indent=2), encoding="utf-8")


_load()


def is_noreply(uid: int) -> bool:
    return int(uid) in NOREPLY


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


async def _resolve_uid(client, message: Message) -> int | None:
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    if len(message.command) > 1:
        arg = message.command[1].strip()
        if arg.isdigit():
            return int(arg)
        try:
            u = await client.get_users(arg)
            return u.id
        except Exception:
            pass
    # DM me command = us chat ko ignore
    if message.chat and str(message.chat.type).endswith("PRIVATE"):
        # private chat id == peer user id for userbots usually
        if message.chat.id > 0:
            return message.chat.id
    return None


@app.on_message(filters.command(["noreply", "nr", "ignorepm"], prefixes=P), group=-8)
async def noreply_cmd(client, message: Message):
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()

    if arg in ("list", "ls", "show"):
        if not NOREPLY:
            await _out(message, "📭 No-reply list empty.")
            return
        lines = [f"🚫 <b>PM No-Reply</b> ({len(NOREPLY)})"]
        for i, uid in enumerate(sorted(NOREPLY), 1):
            lines.append(f"{i}. <code>{uid}</code>")
        lines.append(f"\nHatao: <code>{P}reply USER_ID</code>")
        await _out(message, "\n".join(lines))
        return

    if arg in ("clear", "reset", "all"):
        NOREPLY.clear()
        _save()
        await _out(message, "🗑 No-reply list cleared.")
        return

    if arg in ("status", "info"):
        await _out(
            message,
            f"🚫 <b>No-Reply</b>\nUsers: <code>{len(NOREPLY)}</code>\n"
            f"Add: <code>{P}noreply</code> (reply/id)\n"
            f"Remove: <code>{P}reply</code>",
        )
        return

    uid = await _resolve_uid(client, message)
    # if first arg was id already handled in resolve; if command was `.noreply 123` resolve works
    if uid is None and arg.isdigit():
        uid = int(arg)
    if not uid:
        await _out(
            message,
            f"🚫 <b>No-Reply</b>\n"
            f"• Reply: <code>{P}noreply</code>\n"
            f"• ID: <code>{P}noreply 123456</code>\n"
            f"• DM me: <code>{P}noreply</code>\n"
            f"• List: <code>{P}noreply list</code>",
        )
        return

    owner = int(getattr(config, "OWNER_ID", 0) or 0)
    if uid == owner:
        await _out(message, "❌ Owner ko noreply nahi kar sakte.")
        return

    NOREPLY.add(uid)
    _save()
    await _out(
        message,
        f"🚫 <b>No-Reply ON</b>\n"
        f"🆔 <code>{uid}</code>\n"
        f"Is user ko PM me auto-reply / permit warn nahi jayega.\n"
        f"Hatao: <code>{P}reply {uid}</code>",
    )


@app.on_message(filters.command(["reply", "unnoreply", "unignorepm"], prefixes=P), group=-8)
async def reply_cmd(client, message: Message):
    """Remove from noreply list."""
    uid = await _resolve_uid(client, message)
    if not uid and len(message.command) > 1 and message.command[1].isdigit():
        uid = int(message.command[1])
    if not uid:
        await _out(message, f"Usage: reply pe <code>{P}reply</code> ya <code>{P}reply USER_ID</code>")
        return
    if uid not in NOREPLY:
        await _out(message, f"ℹ️ <code>{uid}</code> list me nahi tha.")
        return
    NOREPLY.discard(uid)
    _save()
    await _out(message, f"✅ <b>Reply enabled</b>\n🆔 <code>{uid}</code> — ab ignore nahi.")


@app.on_message(filters.command(["nrstatus"], prefixes=P), group=-8)
async def nrstatus_cmd(client, message: Message):
    await _out(
        message,
        f"🚫 No-Reply users: <code>{len(NOREPLY)}</code>\n"
        f"<code>{P}noreply list</code>",
    )
