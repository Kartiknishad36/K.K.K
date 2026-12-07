"""
Auto Bio + Auto Name — K.K.K (Pyrogram)

.autobio on|off
.autoname on|off
.biostatus

Updates profile about / first_name on a timer with time + system info.
Battery uses psutil when available (phones/desktops); VPS shows N/A.
"""
from __future__ import annotations

import asyncio
import datetime

from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."

BIO_UPDATE_ENABLED = False
NAME_UPDATE_ENABLED = False
_BIO_TASK: asyncio.Task | None = None
_NAME_TASK: asyncio.Task | None = None
_ORIGINAL_FIRST_NAME: str | None = None

try:
    import psutil
except Exception:
    psutil = None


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


def _battery_str() -> str:
    if not psutil:
        return "N/A"
    try:
        bat = psutil.sensors_battery()
        if not bat:
            return "N/A"
        return f"{int(bat.percent)}%"
    except Exception:
        return "N/A"


def _cpu_str() -> str:
    if not psutil:
        return "N/A"
    try:
        return f"{psutil.cpu_percent(interval=0.3)}%"
    except Exception:
        return "N/A"


async def update_bio_loop():
    global BIO_UPDATE_ENABLED
    while BIO_UPDATE_ENABLED:
        try:
            current_time = datetime.datetime.now().strftime("%H:%M:%S")
            bio = f"⏰ {current_time} | 🔋 {_battery_str()} | 💻 CPU: {_cpu_str()}"
            # Telegram about max ~70 chars
            bio = bio[:70]
            await app.update_profile(bio=bio)
        except Exception as e:
            print(f"[autobio] bio error: {e}")
        await asyncio.sleep(60)


async def update_name_loop():
    global NAME_UPDATE_ENABLED, _ORIGINAL_FIRST_NAME
    if _ORIGINAL_FIRST_NAME is None:
        try:
            me = await app.get_me()
            _ORIGINAL_FIRST_NAME = me.first_name or "User"
        except Exception:
            _ORIGINAL_FIRST_NAME = "User"
    base = _ORIGINAL_FIRST_NAME
    while NAME_UPDATE_ENABLED:
        try:
            current_time = datetime.datetime.now().strftime("%H:%M")
            new_name = f"{base} | {current_time}"
            await app.update_profile(first_name=new_name[:64])
        except Exception as e:
            print(f"[autobio] name error: {e}")
        await asyncio.sleep(60)


def _start_bio_task():
    global _BIO_TASK
    if _BIO_TASK and not _BIO_TASK.done():
        return
    _BIO_TASK = asyncio.create_task(update_bio_loop())


def _start_name_task():
    global _NAME_TASK
    if _NAME_TASK and not _NAME_TASK.done():
        return
    _NAME_TASK = asyncio.create_task(update_name_loop())


@app.on_message(_cmd("autobio"), group=-5)
async def autobio_cmd(client, message: Message):
    global BIO_UPDATE_ENABLED
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()
    if arg in ("on", "1", "true", "yes"):
        BIO_UPDATE_ENABLED = True
    elif arg in ("off", "0", "false", "no"):
        BIO_UPDATE_ENABLED = False
    else:
        BIO_UPDATE_ENABLED = not BIO_UPDATE_ENABLED

    if BIO_UPDATE_ENABLED:
        _start_bio_task()
        await _out(
            message,
            "📝 <b>Auto Bio: Enabled ✅</b>\n"
            "Updates every 60s with time / battery / CPU.\n"
            f"Preview: <code>⏰ {datetime.datetime.now().strftime('%H:%M:%S')} | 🔋 {_battery_str()} | 💻 CPU: {_cpu_str()}</code>",
        )
    else:
        await _out(message, "📝 <b>Auto Bio: Disabled ❌</b>")


@app.on_message(_cmd("autoname"), group=-5)
async def autoname_cmd(client, message: Message):
    global NAME_UPDATE_ENABLED, _ORIGINAL_FIRST_NAME
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()
    if arg in ("on", "1", "true", "yes"):
        NAME_UPDATE_ENABLED = True
    elif arg in ("off", "0", "false", "no"):
        NAME_UPDATE_ENABLED = False
    else:
        NAME_UPDATE_ENABLED = not NAME_UPDATE_ENABLED

    if NAME_UPDATE_ENABLED:
        try:
            me = await client.get_me()
            # keep base name without previous time suffix
            raw = me.first_name or "User"
            if " | " in raw:
                raw = raw.split(" | ")[0].strip() or raw
            _ORIGINAL_FIRST_NAME = raw
        except Exception:
            pass
        _start_name_task()
        await _out(
            message,
            f"📛 <b>Auto Name: Enabled ✅</b>\n"
            f"Base: <code>{_ORIGINAL_FIRST_NAME}</code>\n"
            "Updates every 60s with current time.",
        )
    else:
        # restore original first name
        try:
            if _ORIGINAL_FIRST_NAME:
                await client.update_profile(first_name=_ORIGINAL_FIRST_NAME[:64])
        except Exception:
            pass
        await _out(message, "📛 <b>Auto Name: Disabled ❌</b>")


@app.on_message(_cmd("biostatus", "namestatus"), group=-5)
async def bio_status(client, message: Message):
    await _out(
        message,
        f"📝 Auto Bio: <b>{'ON ✅' if BIO_UPDATE_ENABLED else 'OFF ❌'}</b>\n"
        f"📛 Auto Name: <b>{'ON ✅' if NAME_UPDATE_ENABLED else 'OFF ❌'}</b>",
    )
