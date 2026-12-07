"""
Anti-Spam / Raid Protection — K.K.K (Pyrogram)

.antispam on|off [threshold]
.antispam status
.antimention on|off

Kicks flooders when bot/user has ban rights in the group.
"""
from __future__ import annotations

import time
from collections import defaultdict

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatMemberStatus, ChatType

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."

# chat_id -> {enabled, threshold, window}
SPAM_PROTECTION: dict[int, dict] = {}
# (chat_id, user_id) -> list of timestamps
USER_HITS: dict[tuple, list] = defaultdict(list)

# mention flood
MENTION_PROTECTION: set[int] = set()
MENTION_HITS: dict[tuple, list] = defaultdict(list)

DEFAULT_THRESHOLD = int(getattr(config, "ANTISPAM_MAX_MESSAGES", 5) or 5)
DEFAULT_WINDOW = int(getattr(config, "ANTISPAM_TIME_WINDOW", 10) or 10)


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


@app.on_message(_cmd("antispam"), group=-5)
async def antispam_cmd(client, message: Message):
    """
    .antispam on [threshold]
    .antispam off
    .antispam status
    """
    chat_id = message.chat.id
    parts = message.command or ["antispam"]
    arg = parts[1].lower() if len(parts) > 1 else "toggle"
    threshold = DEFAULT_THRESHOLD
    if len(parts) > 2 and parts[2].isdigit():
        threshold = max(3, min(int(parts[2]), 50))
    elif len(parts) > 1 and parts[1].isdigit():
        arg = "on"
        threshold = max(3, min(int(parts[1]), 50))

    conf = SPAM_PROTECTION.get(chat_id, {"enabled": False, "threshold": DEFAULT_THRESHOLD, "window": DEFAULT_WINDOW})

    if arg in ("status", "info"):
        await _out(
            message,
            f"🛡 <b>Anti-Spam</b>\n"
            f"Status: <b>{'ON ✅' if conf.get('enabled') else 'OFF ❌'}</b>\n"
            f"Threshold: <code>{conf.get('threshold', DEFAULT_THRESHOLD)}</code> msgs / "
            f"<code>{conf.get('window', DEFAULT_WINDOW)}s</code>",
        )
        return

    if arg in ("on", "1", "true", "yes"):
        enabled = True
    elif arg in ("off", "0", "false", "no"):
        enabled = False
    else:
        enabled = not conf.get("enabled", False)

    SPAM_PROTECTION[chat_id] = {
        "enabled": enabled,
        "threshold": threshold if enabled else conf.get("threshold", DEFAULT_THRESHOLD),
        "window": DEFAULT_WINDOW,
    }
    c = SPAM_PROTECTION[chat_id]
    if enabled:
        await _out(
            message,
            f"🛡 <b>Anti-Spam: Enabled ✅</b>\n"
            f"Threshold: <code>{c['threshold']}</code> messages / <code>{c['window']}</code>s\n"
            f"Action: delete + kick (needs ban rights)",
        )
    else:
        await _out(message, "🛡 <b>Anti-Spam: Disabled ❌</b>")


@app.on_message(_cmd("antimention"), group=-5)
async def antimention_cmd(client, message: Message):
    chat_id = message.chat.id
    arg = (message.command[1].lower() if len(message.command) > 1 else "").strip()
    if arg in ("on", "1", "true", "yes"):
        MENTION_PROTECTION.add(chat_id)
        on = True
    elif arg in ("off", "0", "false", "no"):
        MENTION_PROTECTION.discard(chat_id)
        on = False
    else:
        if chat_id in MENTION_PROTECTION:
            MENTION_PROTECTION.discard(chat_id)
            on = False
        else:
            MENTION_PROTECTION.add(chat_id)
            on = True
    await _out(
        message,
        f"🛡 <b>Anti-Mention: {'Enabled ✅' if on else 'Disabled ❌'}</b>\n"
        "Flags users who mass-mention many members quickly.",
    )


@app.on_message(filters.group & filters.incoming & ~filters.me & ~filters.service, group=31)
async def antispam_watcher(client, message: Message):
    chat_id = message.chat.id
    conf = SPAM_PROTECTION.get(chat_id)
    if not conf or not conf.get("enabled"):
        return
    if not message.from_user or message.from_user.is_bot:
        return

    user_id = message.from_user.id
    key = (chat_id, user_id)
    now = time.time()
    window = float(conf.get("window", DEFAULT_WINDOW))
    threshold = int(conf.get("threshold", DEFAULT_THRESHOLD))

    USER_HITS[key] = [t for t in USER_HITS[key] if now - t < window]
    USER_HITS[key].append(now)
    count = len(USER_HITS[key])
    if count <= threshold:
        return

    try:
        member = await client.get_chat_member(chat_id, user_id)
        if member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return
    except Exception:
        pass

    name = message.from_user.first_name or "User"
    try:
        await message.delete()
    except Exception:
        pass

    kicked = False
    try:
        await client.ban_chat_member(chat_id, user_id)
        await client.unban_chat_member(chat_id, user_id)  # kick = ban+unban
        kicked = True
    except Exception:
        try:
            await client.ban_chat_member(chat_id, user_id)
            kicked = True
        except Exception as e:
            print(f"[antispam] kick fail: {e}")

    USER_HITS[key] = []
    try:
        await client.send_message(
            chat_id,
            f"⚠️ <b>Spam Detected!</b>\n"
            f"User <a href=\"tg://user?id={user_id}\">{name}</a> "
            f"{'removed' if kicked else 'flagged'}.\n"
            f"Reason: <code>{count}</code> messages in <code>{int(window)}s</code>",
        )
    except Exception:
        pass


@app.on_message(filters.group & filters.incoming & ~filters.me & filters.text, group=32)
async def antimention_watcher(client, message: Message):
    chat_id = message.chat.id
    if chat_id not in MENTION_PROTECTION:
        return
    if not message.from_user or message.from_user.is_bot:
        return
    entities = message.entities or []
    mention_count = sum(
        1
        for e in entities
        if e.type.name in ("MENTION", "TEXT_MENTION")
    )
    # also count @words roughly
    text = message.text or ""
    at_count = text.count("@")
    total = max(mention_count, at_count)
    if total < 5:
        return

    user_id = message.from_user.id
    key = (chat_id, user_id)
    now = time.time()
    MENTION_HITS[key] = [t for t in MENTION_HITS[key] if now - t < 15]
    MENTION_HITS[key].append(now)
    if len(MENTION_HITS[key]) < 2 and total < 8:
        return

    try:
        member = await client.get_chat_member(chat_id, user_id)
        if member.status in (ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return
    except Exception:
        pass

    try:
        await message.delete()
    except Exception:
        pass
    try:
        await client.send_message(
            chat_id,
            f"⚠️ <b>Mass-mention flood</b> from "
            f"<a href=\"tg://user?id={user_id}\">{message.from_user.first_name or 'User'}</a> "
            f"({total} mentions)",
        )
    except Exception:
        pass
