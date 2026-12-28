"""Panic mode — stop sensitive features / wipe local caches / alert owner."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
PANIC = {"on": False}


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["panic", "emergency"], prefixes=P))
async def panic_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not message.outgoing and uid != config.OWNER_ID:
        await _out(message, "⛔ Owner only")
        return
    args = (message.text or "").split()
    action = args[1].lower() if len(args) > 1 else "on"
    if action in ("on", "1", "true"):
        PANIC["on"] = True
        for modname in (
            "bot.plugins.features.anti_delete",
            "bot.plugins.features.ai_chat",
            "bot.plugins.features.xp_level",
        ):
            try:
                import importlib
                mod = importlib.import_module(modname)
                for attr in ("_CACHE", "HISTORY", "XP", "_STATE"):
                    if hasattr(mod, attr):
                        getattr(mod, attr).clear()
            except Exception:
                pass
        await _out(
            message,
            "🚨 <b>PANIC ON</b>\n"
            "• In-memory caches cleared\n"
            "• Flag set — other plugins can check panic.PANIC\n"
            f"Use <code>{P}panic off</code> to restore",
        )
        try:
            await client.send_message("me", "🚨 Panic mode activated from userbot")
        except Exception:
            pass
    elif action in ("off", "0", "false"):
        PANIC["on"] = False
        await _out(message, "✅ Panic OFF")
    else:
        await _out(message, f"Status: <b>{'ON' if PANIC['on'] else 'OFF'}</b>\n<code>{P}panic on|off</code>")
