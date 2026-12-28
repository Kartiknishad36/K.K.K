from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config
import time
import asyncio

P = config.COMMAND_PREFIX

HELP_TEXT = """
╔════════════════════════════════╗
       👑 𝐘𝐀𝐒𝐇𝐈 𝐔𝐒𝐄𝐑𝐁𝐎𝐓 👑
          ⚡ 𝐂𝐎𝐌𝐌𝐀𝐍𝐃 𝐏𝐀𝐍𝐄𝐋 ⚡
╚════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━
       🔐 𝐀𝐂𝐂𝐎𝐔𝐍𝐓 & 𝐒𝐄𝐒𝐒𝐈𝐎𝐍
━━━━━━━━━━━━━━━━━━━━━━━━
🔒 .2fa
👤 .account
📊 .accstatus
➕ .addsession
🗑️ .delsession
📋 .sessions
📑 .sessionlist
📚 .sessionslist
🖥️ .mysessions
🔑 .login
📲 .logins
👑 .mylogin
🚪 .logoutlogin
❌ .cancellogin
🆕 .newsession
💀 .killsession
🗑️ .rmsession
▶️ .startacc
⏹️ .stopacc
⚙️ .runacc
🔐 .password
📩 .otp
➕ .addsudo
➖ .delsudo
👑 .sudoadd
📋 .sudolist
👥 .sudos
🗑️ .remsudo
❌ .rmsudo
👑 .bosslist

━━━━━━━━━━━━━━━━━━━━━━━━
       🤖 𝐀𝐈 & 𝐌𝐄𝐌𝐎𝐑𝐘
━━━━━━━━━━━━━━━━━━━━━━━━
🧠 .ai
👑 .aiboss
🧹 .aiclear
💬 .aidost
❓ .ask
🤖 .gpt
🧠 .clearmemory
❤️ .health
📢 .echo
↩️ .reply
🗣️ .say
🔕 .noreply
🔔 .unnoreply
🚫 .nr
📊 .nrstatus

━━━━━━━━━━━━━━━━━━━━━━━━
       🛡️ 𝐒𝐄𝐂𝐔𝐑𝐈𝐓𝐘 & 𝐏𝐑𝐎𝐓𝐄𝐂𝐓
━━━━━━━━━━━━━━━━━━━━━━━━
🛡️ .antidel
🗑️ .antidelete
🔗 .antilink
🔛 .antion
🔴 .antioff
🔰 .protect
🚨 .emergency
🆘 .panic
🔒 .chatlock
🔐 .lock
🔓 .unlock
🔏 .locks
🚫 .blockid
✅ .unblockid
⛔ .blockword
🟢 .unblockword
🙈 .ignorepm
👀 .unignorepm
💬 .pmpermit
⚠️ .pmwarns
🚨 .raid
🛡️ .raidprotect
🛑 .raidstop
⏹️ .stopraid
📛 .spam
👻 .ghost
📊 .ghoststatus
🧹 .cleanzombies
🧟 .zombies
🚩 .report
📋 .reports
🧹 .clearreports
💥 .selfdestruct

━━━━━━━━━━━━━━━━━━━━━━━━
       👥 𝐆𝐑𝐎𝐔𝐏 𝐌𝐀𝐍𝐀𝐆𝐄𝐌𝐄𝐍𝐓
━━━━━━━━━━━━━━━━━━━━━━━━
🔨 .ban
♻️ .unban
👢 .kick
📉 .demote
📈 .promote
🔇 .mute
🔊 .unmute
✅ .approve
❌ .unapprove
🚫 .disapprove
🔗 .forcesub
📢 .fsub
🚪 .join
🚶 .leave
📨 .invite
🏷️ .tag
👥 .tagall
👮 .tagadmin
👑 .tagadmins
🛑 .tagstop
⏹️ .tagallstop
💀 .banall
☠️ .banallmembers
🛑 .banallstop
⏹️ .stopbanall
🌍 .gban
♻️ .ungban
🧹 .purge
🗑️ .purgeme
🤫 .silentpurge
⚡ .spurge
📌 .pin
📍 .unpin
🛡️ .replyraid
💬 .firstc
🎚️ .level
🏆 .rank
⭐ .xp
🥇 .leaderboard
🏅 .top

━━━━━━━━━━━━━━━━━━━━━━━━
       📢 𝐁𝐑𝐎𝐀𝐃𝐂𝐀𝐒𝐓 & 𝐂𝐀𝐒𝐓
━━━━━━━━━━━━━━━━━━━━━━━━
📣 .broadcast
📢 .bro
🌐 .broall
📩 .brodm
👥 .brogroup
📋 .brolist
🛑 .brostop
🔄 .unbro
📡 .gcast
📨 .dmcast
📊 .caststatus
🛑 .caststop
⏹️ .stopcast
↪️ .fwd
🔁 .autoforward

━━━━━━━━━━━━━━━━━━━━━━━━
       🎵 𝐌𝐔𝐒𝐈𝐂 & 𝐕𝐎𝐈𝐂𝐄
━━━━━━━━━━━━━━━━━━━━━━━━
🎵 .play
🎧 .cplay
🎤 .vplay
🎶 .cvplay
⏸️ .pause
▶️ .resume
⏭️ .skip
⏹️ .stop
📜 .queue
🎼 .song
🔎 .songsearch
🔍 .csearch
🔊 .joinvc
🔇 .leavevc
🎙️ .voice
🎛️ .voicefx
🗣️ .voicetext
🤖 .vrobot
📝 .vtt
🎵 .musichelp
🎧 .vchelp
ℹ️ .vcinfo
📊 .vcstatus

━━━━━━━━━━━━━━━━━━━━━━━━
       ⚙️ 𝐀𝐔𝐓𝐎 & 𝐅𝐈𝐋𝐓𝐄𝐑
━━━━━━━━━━━━━━━━━━━━━━━━
🤖 .auto
💬 .autoreply
✍️ .autoreplyset
🗑️ .autodel
♻️ .autodelete
ℹ️ .autodelinfo
➕ .addfilter
🔍 .filter
📋 .filters
➖ .delfilter
📝 .listfilters
🛑 .stopfilter
👋 .welcome
📊 .welcomestatus
💝 .vcwel
🌸 .vcwelcome
😴 .af
💤 .afk
⛔ .afkoff
✍️ .afset
🔙 .unafk
⏰ .later
🔔 .remind
📋 .remindlist
📅 .schedule
📚 .schedules
🗓️ .sch
🗑️ .delschedule
🌙 .night
🌃 .nightmode
⌨️ .typing
⚡ .typing24
✍️ .type
📝 .typewriter

━━━━━━━━━━━━━━━━━━━━━━━━
       📥 𝐃𝐎𝐖𝐍𝐋𝐎𝐀𝐃 & 𝐌𝐄𝐃𝐈𝐀
━━━━━━━━━━━━━━━━━━━━━━━━
📥 .download
⬇️ .dl
📦 .batchdl
🔎 .fetch
📩 .get
🔗 .geturl
🖼️ .getthumb
🖼️ .thumb
🎞️ .mediainfo
🖼️ .imginfo
📄 .ocr
💾 .savemedia
💾 .save
🎨 .sticker
🧩 .tosticker
🏴‍☠️ .kang
📸 .steal
📹 .ssaver
📱 .statussaver
💾 .savestatus
📥 .smdl
📦 .mdl
🔍 .ssearch
🌐 .search
🎬 .movie
✂️ .short
🔗 .shorten
🌍 .link
🪟 .openw

━━━━━━━━━━━━━━━━━━━━━━━━
       📝 𝐍𝐎𝐓𝐄𝐒 & 𝐁𝐎𝐎𝐊𝐌𝐀𝐑𝐊
━━━━━━━━━━━━━━━━━━━━━━━━
📝 .notes
📌 .unote
📖 .getunote
🔓 .decnote
🔐 .encnote
🔒 .encnotes
🔖 .bookmark
📚 .bookmarks
📋 .savedlist
🧹 .clearbookmarks
🧽 .clear
💾 .save
🤫 .secret
#️⃣ .hash
🔢 .md5
🔏 .sha
🔐 .sha256
🔒 .encrypt
🔓 .decrypt

━━━━━━━━━━━━━━━━━━━━━━━━
       🎨 𝐀𝐑𝐓 & 𝐏𝐑𝐎𝐅𝐈𝐋𝐄
━━━━━━━━━━━━━━━━━━━━━━━━
🎨 .art
🖌️ .arts
🌈 .allarts
📚 .artlist
🔤 .artnames
🖼️ .arphoto
👥 .clone
⚙️ .clonemode
📸 .cloneprofile
📋 .clones
📋 .copyprofile
🧬 .pclone
↩️ .back
♻️ .restoreprofile
🔍 .photocheck

━━━━━━━━━━━━━━━━━━━━━━━━
       ❤️ 𝐋𝐎𝐕𝐄 & 𝐒𝐇𝐀𝐘𝐀𝐑𝐈
━━━━━━━━━━━━━━━━━━━━━━━━
❤️ .love
💌 .loveshyari
🌹 .mohabbat
✍️ .shayari
🥀 .sad
💔 .sadshayari
😢 .dard
🌙 .tanhai
😔 .udasi
🤔 .truth
🔥 .dare
❓ .quiz
😂 .meme
🎁 .giveaway
🎲 .rand
🎯 .random
🎮 .gam
🎂 .bdayadd
🎉 .bdays

━━━━━━━━━━━━━━━━━━━━━━━━
       🌐 𝐖𝐄𝐁 & 𝐓𝐎𝐎𝐋𝐒
━━━━━━━━━━━━━━━━━━━━━━━━
🪝 .webhook
🖥️ .webpanel
🌐 .websessions
🎛️ .panel
🪝 .hook
⚙️ .sethook
📍 .location
🕒 .time
⏰ .now
🟢 .online
⏳ .uptime
🏓 .ping
💚 .alive
🆔 .id
ℹ️ .info
👤 .userinfo
🔎 .whois
🌍 .translate
🔤 .tr
🗣️ .tts
🎭 .fake
💬 .fakechat
📍 .fakeloc
📝 .fcomment
📹 .cctv
📱 .screentime

━━━━━━━━━━━━━━━━━━━━━━━━
       ⚙️ 𝐒𝐘𝐒𝐓𝐄𝐌 & 𝐌𝐀𝐍𝐀𝐆𝐄𝐑
━━━━━━━━━━━━━━━━━━━━━━━━
🆘 .help
📖 .menu
📚 .mhelp
❓ .fhelp
✨ .feat
🌟 .features
ℹ️ .minfo
📋 .cmds
🗑️ .cmddel
❌ .cmddelete
💾 .backup
📊 .stats
🗑️ .delme
❌ .delmsg
🗑️ .deleted
🧹 .cleardel
🧽 .cleardeleted
📜 .dellog
⚠️ .clearwarns
♻️ .resetwarns
🧹 .wclear
📋 .wlist
📊 .wstatus

╔════════════════════════════════╗
       🌸 𝐌𝐀𝐃𝐄 𝐖𝐈𝐓𝐇 𝐋𝐎𝐕𝐄 🌸
              👑 𝐘𝐀𝐒𝐇𝐈 👑
       💎 𝐏𝐑𝐄𝐌𝐈𝐔𝐌 𝐔𝐒𝐄𝐑𝐁𝐎𝐓 💎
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


async def _send_long(message, text, limit=3500):
    """Split long help into multiple Telegram messages (4096 limit)."""
    if len(text) <= limit:
        await _out(message, text)
        return
    parts = []
    buf = ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > limit and buf:
            parts.append(buf)
            buf = line
        else:
            buf += line
    if buf:
        parts.append(buf)
    total = len(parts)
    for i, part in enumerate(parts):
        header = ("📄 Page %d/%d\n\n" % (i + 1, total)) if total > 1 else ""
        await _out(message, header + part)
        if i < total - 1:
            await asyncio.sleep(0.4)


@app.on_message(filters.command(["help", "menu", "cmds"], prefixes=P), group=-2)
async def help_cmd(client, message: Message):
    await _send_long(message, HELP_TEXT)


@app.on_message(filters.command(["ping"], prefixes=P), group=-2)
async def ping_cmd(client, message: Message):
    t1 = time.time()
    m = await _out(message, "🏓 pong...")
    t2 = time.time()
    if m:
        try:
            ms = (t2 - t1) * 1000
            await m.edit_text("🏓 <b>Pong</b>\n⚡ <code>%.0f ms</code>" % ms)
        except Exception:
            pass


@app.on_message(filters.command(["alive"], prefixes=P), group=-2)
async def alive_cmd(client, message: Message):
    me = await client.get_me()
    text = (
        "╔══ ✅ <b>ALIVE</b> ══╗\n"
        "👤 %s\n"
        "🆔 <code>%s</code>\n"
        "🔹 Prefix: <code>%s</code>\n"
        "💎 Premium: %s\n"
        "╚══════════════╝"
    ) % (me.first_name, me.id, P, getattr(me, "is_premium", False))
    await _out(message, text)


@app.on_message(filters.command(["id"], prefixes=P), group=-2)
async def id_cmd(client, message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        u = message.reply_to_message.from_user
        text = (
            "👤 <b>%s</b>\n"
            "🆔 <code>%s</code>\n"
            "💬 Chat: <code>%s</code>\n"
            "🔗 @%s"
        ) % (u.first_name, u.id, message.chat.id, u.username or "None")
        await _out(message, text)
    else:
        uid = message.from_user.id if message.from_user else "N/A"
        text = (
            "💬 Chat: <code>%s</code>\n"
            "👤 You: <code>%s</code>\n"
            "📂 Type: %s"
        ) % (message.chat.id, uid, message.chat.type)
        await _out(message, text)
