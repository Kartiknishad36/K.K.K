"""
Voice chat helpers — unique commands only.
.joinvc / .leavevc / .stop live in music.py (no duplicate).
"""
from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
from bot.helpers import vc as vcmod
import config

P = config.COMMAND_PREFIX


async def _out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["vcstatus", "vcinfo"], prefixes=P))
async def vcstatus_cmd(client, message: Message):
    active = bool(vcmod.ACTIVE.get(message.chat.id))
    q = len(vcmod.QUEUES.get(message.chat.id) or [])
    await _out(
        message,
        f"🎙️ <b>VC Status</b>\n"
        f"Playing: {'Yes' if active else 'No'}\n"
        f"Queue: {q}\n\n"
        f"Use: <code>{P}joinvc</code> <code>{P}leavevc</code> <code>{P}play</code> (music plugin)",
    )


@app.on_message(filters.command(["vchelp"], prefixes=P))
async def vchelp_cmd(client, message: Message):
    await _out(
        message,
        f"🎙️ <b>VC</b>\n"
        f"<code>{P}play</code> song\n"
        f"<code>{P}joinvc</code> <code>{P}leavevc</code>\n"
        f"<code>{P}stop</code> <code>{P}skip</code>\n"
        f"<code>{P}vcstatus</code>",
    )
