from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config
import time

P = config.COMMAND_PREFIX

HELP_TEXT = f"""
╔════════════════════════════════╗
║     🤖  <b>K.K.K USERBOT</b>      ║
║        ✨ Premium Menu ✨         ║
╚════════════════════════════════╝

🔹 Prefix: <code>{P}</code>

────────────────────
📌 <b>BASIC</b>
────────────────────
<code>{P}help</code> <code>{P}menu</code> <code>{P}cmds</code>
<code>{P}ping</code> <code>{P}alive</code> <code>{P}id</code> <code>{P}stats</code>

────────────────────
🔐 <b>MULTI LOGIN</b> <i>(OWNER + SUDO only)</i>
────────────────────
<code>{P}login +91…</code> <code>{P}otp</code> <code>{P}2fa</code>
<code>{P}addsession</code> <code>{P}logins</code>
<code>{P}startacc</code> <code>{P}stopacc</code> <code>{P}delsession</code>
<code>{P}mylogin</code> <code>{P}cancellogin</code>

────────────────────
🛡 <b>SUDO</b> <i>(OWNER only add/remove)</i>
────────────────────
<code>{P}addsudo</code> <code>{P}rmsudo</code> <code>{P}sudolist</code>

────────────────────
🌑 <b>DARK / STEALTH</b>
────────────────────
<code>{P}ghost</code> <code>{P}ghoststatus</code>
<code>{P}autobio</code> <code>{P}autoname</code> <code>{P}biostatus</code>
<code>{P}autodp</code> <code>{P}darkhelp</code>
<code>{P}purge</code> <code>{P}delme</code> <code>{P}sd</code>
<code>{P}websessions</code> <code>{P}noweb</code>
<code>{P}nightmode</code> <code>{P}blockword</code>

────────────────────
🛡 <b>ANTI-SPAM</b>
────────────────────
<code>{P}antispam on 5</code> <code>{P}antispam off</code>
<code>{P}antimention</code> <code>{P}zombies</code>

────────────────────
📢 <b>BROADCAST</b>
────────────────────
<code>{P}broadcast</code> <code>{P}gcast</code> <code>{P}dmcast</code>
<code>{P}stopcast</code> <code>{P}caststatus</code>

────────────────────
📥 <b>MEDIA</b>
────────────────────
<code>{P}dl</code> <code>{P}savemedia</code> <code>{P}mediainfo</code>
<code>{P}batchdl</code> <code>{P}getthumb</code>

────────────────────
🎵 <b>MUSIC</b> <i>(public in groups)</i>
────────────────────
<code>{P}play</code> <code>{P}vplay</code> <code>{P}cplay</code>
<code>{P}skip</code> <code>{P}pause</code> <code>{P}resume</code> <code>{P}stop</code>
<code>{P}queue</code> <code>{P}joinvc</code> <code>{P}leavevc</code>

────────────────────
😴 <b>AFK / NOTES / FILTERS</b>
────────────────────
<code>{P}afk</code> <code>{P}unafk</code>
<code>{P}save</code> <code>{P}get</code> <code>{P}notes</code>
<code>{P}filter</code> <code>{P}filters</code>

────────────────────
👋 <b>WELCOME / AUTODEL</b>
────────────────────
<code>{P}setwelcome</code> <code>{P}welcome</code>
<code>{P}autodel</code> <code>{P}cmddel</code>

────────────────────
🛡 <b>ADMIN</b>
────────────────────
ban unban kick mute unmute
promote demote pin locks

────────────────────
👥 <b>TAGALL</b>
────────────────────
<code>{P}tagall</code> <code>{P}tag</code> <code>{P}tagadmins</code>
<code>{P}tagallstop</code>

────────────────────
🔥 <b>BRO / FUN / ARTS</b>
────────────────────
<code>{P}bro</code> <code>{P}broall</code> <code>{P}unbro</code>
<code>{P}cat</code> <code>{P}rose</code> <code>{P}moon</code> <code>{P}heart</code>
<code>{P}funhelp</code>

────────────────────
❤️ <b>SHAYARI</b>
────────────────────
<code>{P}shayari</code> <code>{P}love</code> <code>{P}mohabbat</code>
<code>{P}sad</code> <code>{P}dard</code> <code>{P}gam</code>

────────────────────
🤫 <b>WHISPER</b>
────────────────────
<code>{P}whisper</code> · reveal buttons

────────────────────
🛠 <b>TOOLS</b>
────────────────────
<code>{P}info</code> <code>{P}whois</code>
<code>{P}join</code> <code>{P}leave</code> <code>{P}invite</code>
<code>{P}pclone</code> <code>{P}back</code>
<code>{P}sha</code> <code>{P}time</code> <code>{P}echo</code>
<code>{P}voice</code> <code>{P}tts</code>

╚════════════════════════════════╝
"""


async def _out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


@app.on_message(filters.command(["help", "menu", "cmds"], prefixes=P))
async def help_cmd(client, message: Message):
    await _out(message, HELP_TEXT)


@app.on_message(filters.command(["ping"], prefixes=P))
async def ping_cmd(client, message: Message):
    t1 = time.time()
    m = await _out(message, "🏓 pong...")
    t2 = time.time()
    if m:
        try:
            await m.edit_text(f"🏓 <b>Pong</b>\n⚡ <code>{(t2 - t1) * 1000:.0f} ms</code>")
        except Exception:
            pass


@app.on_message(filters.command(["alive"], prefixes=P))
async def alive_cmd(client, message: Message):
    me = await client.get_me()
    await _out(
        message,
        f"╔══ ✅ <b>ALIVE</b> ══╗\n"
        f"👤 {me.first_name}\n"
        f"🆔 <code>{me.id}</code>\n"
        f"🔹 Prefix: <code>{P}</code>\n"
        f"💎 Premium: {getattr(me, 'is_premium', False)}\n"
        f"╚══════════════╝",
    )


@app.on_message(filters.command(["id"], prefixes=P))
async def id_cmd(client, message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        u = message.reply_to_message.from_user
        await _out(
            message,
            f"👤 <b>{u.first_name}</b>\n"
            f"🆔 <code>{u.id}</code>\n"
            f"💬 Chat: <code>{message.chat.id}</code>\n"
            f"🔗 @{u.username or 'None'}",
        )
    else:
        await _out(
            message,
            f"💬 Chat: <code>{message.chat.id}</code>\n"
            f"👤 You: <code>{message.from_user.id if message.from_user else 'N/A'}</code>\n"
            f"📂 Type: {message.chat.type}",
        )
