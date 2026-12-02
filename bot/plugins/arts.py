"""
1000+ ASCII art commands — loads from bot.plugins.arts_data

Usage:
  .teddy  .dog  .roti  .pizza  ...
  .arts           — total count + random sample names
  .arts <name>    — show one art by name
  .artlist        — first page of names
  .artlist 2      — page 2
"""
from __future__ import annotations

import asyncio
import random

from pyrogram import filters
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message
from pyrogram.errors import FloodWait

from bot.client import app
import config

try:
    from bot.plugins.arts_data import ARTS, get_art, list_names
except Exception:
    ARTS = {}

    def get_art(name):  # type: ignore
        return None

    def list_names():  # type: ignore
        return []


P = (config.COMMAND_PREFIX or ".").strip() or "."
PAGE = 40


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except FloodWait as e:
        if e.value < 10:
            await asyncio.sleep(e.value)
            try:
                return await message.reply_text(text)
            except Exception:
                return None
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


def _fmt(name: str, art: str) -> str:
    body = art.strip()
    return f"<b>🎨 {name}</b>\n<code>{body}</code>"


@app.on_message(filters.command(["arts", "allarts", "art"], prefixes=P), group=-7)
async def arts_meta(client, message: Message):
    names = list_names()
    total = len(names)
    if len(message.command) >= 2:
        key = message.command[1].lower().strip()
        art = get_art(key)
        if not art:
            await _out(
                message,
                f"❌ Art nahi mili: <code>{key}</code>\nTry <code>{P}artlist</code>",
            )
            return
        await _out(message, _fmt(key, art))
        return
    sample = ", ".join(
        f"<code>{P}{n}</code>" for n in random.sample(names, min(12, total))
    )
    await _out(
        message,
        f"🎨 <b>ASCII Arts</b>\n"
        f"Total: <code>{total}</code>\n\n"
        f"Use: <code>{P}teddy</code> <code>{P}dog</code> <code>{P}roti</code> …\n"
        f"Or: <code>{P}arts name</code>\n"
        f"List: <code>{P}artlist</code>\n\n"
        f"Sample:\n{sample}",
    )


@app.on_message(filters.command(["artlist", "artnames"], prefixes=P), group=-7)
async def artlist_cmd(client, message: Message):
    names = list_names()
    if not names:
        await _out(message, "❌ Art catalog empty")
        return
    page = 1
    if len(message.command) >= 2 and message.command[1].isdigit():
        page = max(1, int(message.command[1]))
    start = (page - 1) * PAGE
    chunk = names[start : start + PAGE]
    if not chunk:
        await _out(
            message,
            f"❌ Page {page} empty. Max ~{(len(names) - 1) // PAGE + 1}",
        )
        return
    lines = " ".join(f"<code>{P}{n}</code>" for n in chunk)
    await _out(
        message,
        f"📜 <b>Art list</b> p{page}/{(len(names) - 1) // PAGE + 1}\n"
        f"Total <code>{len(names)}</code>\n\n{lines}\n\n"
        f"Next: <code>{P}artlist {page + 1}</code>",
    )


_ALL_NAMES = list_names()
_BATCH = 50
for i in range(0, len(_ALL_NAMES), _BATCH):
    batch = _ALL_NAMES[i : i + _BATCH]

    async def _batch_handler(client, message: Message, _batch=batch):
        cmd = (message.command or [""])[0].lower()
        art = get_art(cmd)
        if not art:
            raw = (
                (message.text or "").lstrip(".!/").split()[0].lower()
                if message.text
                else ""
            )
            art = get_art(raw)
            cmd = raw
        if not art:
            return
        await _out(message, _fmt(cmd, art))

    app.add_handler(
        MessageHandler(_batch_handler, filters.command(batch, prefixes=P)),
        group=-7,
    )
