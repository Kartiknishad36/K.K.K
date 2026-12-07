"""
Ghost Mode — K.K.K (Pyrogram)

.ghost / .ghost on|off / .ghoststatus

When ON:
- Incoming private messages are not auto-marked as read (stealth)
- Outgoing chat actions (typing) are suppressed when possible
"""
from __future__ import annotations

import asyncio

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatAction, ChatType

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."

GHOST_MODE = False
_GHOST_LOCK = asyncio.Lock()


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


def _cmd(*names):
    return filters.command(list(names), prefixes=P)


@app.on_message(_cmd("ghost"), group=-5)
async def ghost_toggle(client, message: Message):
    """Toggle or set ghost mode."""
    global GHOST_MODE
    arg = ""
    if message.command and len(message.command) > 1:
        arg = (message.command[1] or "").lower().strip()

    async with _GHOST_LOCK:
        if arg in ("on", "1", "true", "yes"):
            GHOST_MODE = True
        elif arg in ("off", "0", "false", "no"):
            GHOST_MODE = False
        else:
            GHOST_MODE = not GHOST_MODE

    status = "ON 👻" if GHOST_MODE else "OFF 👁"
    m = await _out(
        message,
        f"╔══ 👻 <b>GHOST MODE</b> ══╗\n"
        f"Status: <b>{status}</b>\n\n"
        f"• Private chats: no auto-read\n"
        f"• Typing action: suppressed\n"
        f"╚══════════════════╝",
    )
    await asyncio.sleep(2.5)
    try:
        if m:
            await m.delete()
    except Exception:
        pass
    try:
        await message.delete()
    except Exception:
        pass


@app.on_message(_cmd("ghoststatus"), group=-5)
async def ghost_status(client, message: Message):
    await _out(
        message,
        f"👻 Ghost Mode: <b>{'ON 👻' if GHOST_MODE else 'OFF 👁'}</b>",
    )


@app.on_message(filters.private & filters.incoming & ~filters.me, group=50)
async def ghost_no_read(client, message: Message):
    """
    In ghost mode: do not call read_chat_history for private chats.
    (Default userbot may auto-read; we explicitly skip when ON.)
    """
    if not GHOST_MODE:
        return
    # Intentionally do nothing — no read acknowledge
    return


# Monkey-patch send_chat_action when ghost is on (best-effort)
_orig_send_chat_action = app.send_chat_action


async def _ghost_send_chat_action(chat_id, action, *args, **kwargs):
    if GHOST_MODE and action in (
        ChatAction.TYPING,
        ChatAction.UPLOAD_PHOTO,
        ChatAction.UPLOAD_VIDEO,
        ChatAction.UPLOAD_AUDIO,
        ChatAction.UPLOAD_DOCUMENT,
        ChatAction.RECORD_VIDEO,
        ChatAction.RECORD_AUDIO,
        ChatAction.FIND_LOCATION,
    ):
        return True
    return await _orig_send_chat_action(chat_id, action, *args, **kwargs)


try:
    app.send_chat_action = _ghost_send_chat_action  # type: ignore
except Exception:
    pass
