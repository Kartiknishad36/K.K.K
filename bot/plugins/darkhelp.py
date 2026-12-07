"""
Dark / Stealth features help — K.K.K

.darkhelp / .dark / .stealth
"""
from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["darkhelp", "dark", "stealth"], prefixes=P), group=-5)
async def darkhelp_cmd(client, message: Message):
    text = f"""🌑 <b>Dark Features — Commands</b>

👻 <b>Ghost Mode</b>
<code>{P}ghost</code> — toggle hide read / typing
<code>{P}ghost on</code> / <code>{P}ghost off</code>
<code>{P}ghoststatus</code>

📝 <b>Auto Bio / Name</b>
<code>{P}autobio on</code> / <code>{P}autobio off</code>
<code>{P}autoname on</code> / <code>{P}autoname off</code>
<code>{P}biostatus</code>

🛡 <b>Spam Protection</b>
<code>{P}antispam on 5</code> — 5 msgs / 10s → kick
<code>{P}antispam off</code>
<code>{P}antispam status</code>
<code>{P}antimention on</code> / <code>{P}antimention off</code>

🖼 <b>Profile Picture Rotator</b>
<code>{P}autodp on 300</code> — every 300s
<code>{P}autodp off</code>
<code>{P}autodp status</code>
<code>{P}autodp folder</code> — image folder path

ℹ️ Add images to <code>profile_pics/</code> (jpg/png/webp)

⚠️ Use responsibly — follow Telegram ToS."""
    await _out(message, text)
