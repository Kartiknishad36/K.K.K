"""Session Guardian — list / terminate other sessions (owner)."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["sessions", "websessions"], prefixes=P))
async def sessions_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not message.outgoing and uid != config.OWNER_ID:
        await _out(message, "⛔ Owner only")
        return
    try:
        sessions = []
        async for s in client.get_authorizations():
            sessions.append(s)
        if not sessions:
            await _out(message, "📭 No session info available on this API layer")
            return
        lines = ["🔐 <b>Active Sessions</b>"]
        for i, s in enumerate(sessions[:20], 1):
            device = getattr(s, "device_model", None) or getattr(s, "app_name", "?")
            country = getattr(s, "country", "") or ""
            current = " (current)" if getattr(s, "current", False) else ""
            lines.append(f"{i}. {device} {country}{current}")
        lines.append(f"\n<code>{P}noweb</code> — terminate other web sessions if supported")
        await _out(message, "\n".join(lines))
    except Exception as e:
        await _out(
            message,
            f"⚠️ Session list not fully supported: <code>{e}</code>\n"
            f"Use Telegram Settings → Devices for full control.",
        )


@app.on_message(filters.command(["noweb", "kickweb"], prefixes=P))
async def noweb_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else 0
    if not message.outgoing and uid != config.OWNER_ID:
        await _out(message, "⛔ Owner only")
        return
    killed = 0
    try:
        async for s in client.get_authorizations():
            if getattr(s, "current", False):
                continue
            h = getattr(s, "hash", None)
            if h is not None:
                try:
                    await client.terminate_session(h)
                    killed += 1
                except Exception:
                    pass
        await _out(message, f"✅ Terminated ~{killed} other sessions (if API allowed)")
    except Exception as e:
        await _out(message, f"❌ {e}\nOpen Telegram → Settings → Devices")
