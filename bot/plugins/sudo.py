"""
Sudo management — only OWNER_ID can add/remove sudo.
Sudo users can use multi-login + owner tools.
"""
from __future__ import annotations

import json
from pathlib import Path

from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
from bot.helpers import access
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."
DATA = Path(getattr(config, "DATA_DIR", Path("data"))) / "sudo.json"
DATA.parent.mkdir(parents=True, exist_ok=True)


def _load() -> set[int]:
    if not DATA.exists():
        return set()
    try:
        raw = json.loads(DATA.read_text(encoding="utf-8"))
        return {int(x) for x in (raw if isinstance(raw, list) else [])}
    except Exception:
        return set()


def _save(ids: set[int]):
    DATA.write_text(json.dumps(sorted(ids), indent=2), encoding="utf-8")


def bootstrap_sudo():
    """Call on startup — restore SUDO_IDS."""
    for uid in _load():
        access.allow_sudo(uid)


# restore on import
try:
    bootstrap_sudo()
except Exception:
    pass


def is_owner(uid: int) -> bool:
    owner = int(getattr(config, "OWNER_ID", 0) or 0)
    return bool(owner and uid == owner)


def is_owner_or_sudo(uid: int) -> bool:
    if is_owner(uid):
        return True
    return int(uid) in access.SUDO_IDS


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["addsudo", "sudoadd"], prefixes=P), group=-20)
async def addsudo_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not is_owner(uid):
        await _out(message, "❌ Sirf <b>OWNER</b> sudo de sakta hai.")
        return

    target = None
    if message.reply_to_message and message.reply_to_message.from_user:
        target = message.reply_to_message.from_user.id
    elif len(message.command) > 1 and message.command[1].isdigit():
        target = int(message.command[1])
    if not target:
        await _out(message, f"Usage: reply ya <code>{P}addsudo USER_ID</code>")
        return

    access.allow_sudo(target)
    ids = _load()
    ids.add(target)
    _save(ids)
    await _out(message, f"✅ Sudo added: <code>{target}</code>")


@app.on_message(filters.command(["rmsudo", "delsudo", "remsudo"], prefixes=P), group=-20)
async def rmsudo_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not is_owner(uid):
        await _out(message, "❌ Sirf <b>OWNER</b> sudo hata sakta hai.")
        return

    target = None
    if message.reply_to_message and message.reply_to_message.from_user:
        target = message.reply_to_message.from_user.id
    elif len(message.command) > 1 and message.command[1].isdigit():
        target = int(message.command[1])
    if not target:
        await _out(message, f"Usage: reply ya <code>{P}rmsudo USER_ID</code>")
        return

    access.revoke_sudo(target)
    ids = _load()
    ids.discard(target)
    _save(ids)
    await _out(message, f"🗑 Sudo removed: <code>{target}</code>")


@app.on_message(filters.command(["sudolist", "sudos"], prefixes=P), group=-20)
async def sudolist_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not is_owner_or_sudo(uid):
        await _out(message, "❌ Owner/sudo only.")
        return
    owner = int(getattr(config, "OWNER_ID", 0) or 0)
    lines = ["🛡 <b>SUDO LIST</b>", f"👑 Owner: <code>{owner}</code>"]
    if not access.SUDO_IDS:
        lines.append("\n(empty)")
    else:
        for i, s in enumerate(sorted(access.SUDO_IDS), 1):
            lines.append(f"{i}. <code>{s}</code>")
    await _out(message, "\n".join(lines))
