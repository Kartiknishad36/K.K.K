"""
Music — yt-dlp download → local file → VC play.
Bot never starts/ends group VC.
If VC off → ask user to turn it on first.
"""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any, Optional

from pyrogram import filters
from pyrogram.enums import ChatType, ParseMode
from pyrogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)

from bot.client import app, logger
from bot.helpers import vc as vcmod
import config

P = config.COMMAND_PREFIX
DOWNLOAD_DIR = Path(getattr(config, "DATA_DIR", Path("data"))) / "music"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

YT_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{6,})"
)
URL_RE = re.compile(r"https?://\S+")
ALLOWED = (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL)


async def _del(message: Message, delay: float = 0.12):
    try:
        await asyncio.sleep(delay)
        await message.delete()
    except Exception:
        pass


def _query(message: Message) -> str:
    if message.command and len(message.command) > 1:
        return message.text.split(None, 1)[1].strip()
    r = message.reply_to_message
    if r:
        text = r.text or r.caption or ""
        m = URL_RE.search(text)
        if m:
            return m.group(0)
        return (text or "").strip()
    return ""


def _controls(chat_id: int) -> InlineKeyboardMarkup:
    cid = str(chat_id)
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("⏸ Pause", callback_data=f"m:pause:{cid}"),
                InlineKeyboardButton("▶️ Resume", callback_data=f"m:resume:{cid}"),
                InlineKeyboardButton("⏭ Skip", callback_data=f"m:skip:{cid}"),
            ],
            [
                InlineKeyboardButton("⏹ Stop", callback_data=f"m:stop:{cid}"),
                InlineKeyboardButton("📋 Queue", callback_data=f"m:queue:{cid}"),
            ],
        ]
    )


def _caption(title, duration, requester, status, mode, qpos=None):
    extra = f"\n📥 Queue: <b>#{qpos}</b>" if qpos else ""
    return (
        f"{'🎬' if mode == 'video' else '🎵'} <b>{title}</b>\n"
        f"⏱ <code>{duration or '—'}</code>\n"
        f"👤 {requester}\n"
        f"📡 <b>{status}</b>{extra}\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚡ yt-dlp → local → VC"
    )


async def yt_search(q: str) -> Optional[dict]:
    try:
        from youtube_search import YoutubeSearch

        items = await asyncio.to_thread(
            lambda: YoutubeSearch(q, max_results=1).to_dict()
        )
        if items:
            it = items[0]
            vid = it.get("id") or ""
            return {
                "id": vid,
                "title": it.get("title") or "Track",
                "url": f"https://www.youtube.com/watch?v={vid}",
                "duration": it.get("duration") or "?",
                "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else None,
            }
    except Exception as e:
        logger.warning("yt_search: %s", e)
    return None


async def resolve_track(q: str) -> Optional[dict]:
    if not q:
        return None
    m = YT_ID_RE.search(q)
    if m:
        vid = m.group(1)
        return {
            "id": vid,
            "title": f"YouTube {vid}",
            "url": f"https://www.youtube.com/watch?v={vid}",
            "duration": "?",
            "thumb": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        }
    if q.startswith("http"):
        return {"id": "url", "title": q[:50], "url": q, "duration": "?", "thumb": None}
    return await yt_search(q)


async def ytdlp_download(url: str, video: bool = False) -> Optional[Path]:
    """Download with yt-dlp to local file (reliable for VC audio)."""
    try:
        import yt_dlp
    except ImportError:
        logger.error("yt-dlp not installed")
        return None

    outtmpl = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")

    def _run():
        if video:
            fmt = "best[height<=720][ext=mp4]/best[height<=720]/best"
        else:
            fmt = "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best"
        opts = {
            "format": fmt,
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "nocheckcertificate": True,
            "geo_bypass": True,
            "default_search": "ytsearch",
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if not info:
                return None
            # playlist edge
            if "entries" in info and info["entries"]:
                info = info["entries"][0]
            vid = info.get("id") or "x"
            # requested downloads path
            req = info.get("requested_downloads") or []
            if req and req[0].get("filepath"):
                p = Path(req[0]["filepath"])
                if p.exists() and p.stat().st_size > 1000:
                    return p
            for ext in ("m4a", "webm", "mp3", "opus", "ogg", "mp4", "mkv"):
                p = DOWNLOAD_DIR / f"{vid}.{ext}"
                if p.exists() and p.stat().st_size > 1000:
                    return p
            # prepare_filename
            try:
                fn = Path(ydl.prepare_filename(info))
                if fn.exists() and fn.stat().st_size > 1000:
                    return fn
            except Exception:
                pass
        return None

    try:
        return await asyncio.wait_for(asyncio.to_thread(_run), timeout=180)
    except Exception as e:
        logger.warning("ytdlp_download: %s", e)
        return None


async def _target_chat_id(client, message: Message, channel_mode: bool) -> int:
    if not channel_mode:
        return message.chat.id
    if message.chat.type == ChatType.CHANNEL:
        return message.chat.id
    return await vcmod.resolve_channel_id(client, message.chat.id)


async def _send_card(client, chat_id, title, duration, thumb, status, mode, requester, ctrl_id, qpos=None):
    cap = _caption(title, duration, requester, status, mode, qpos=qpos)
    kb = _controls(ctrl_id)
    try:
        if thumb:
            return await client.send_photo(
                chat_id, photo=thumb, caption=cap, reply_markup=kb, parse_mode=ParseMode.HTML
            )
    except Exception:
        pass
    return await client.send_message(chat_id, cap, reply_markup=kb, parse_mode=ParseMode.HTML)


async def _play_flow(client, message: Message, video: bool = False, channel_mode: bool = False):
    asyncio.create_task(_del(message))
    q = _query(message)
    if not q:
        await client.send_message(
            message.chat.id,
            f"🎵 <code>{P}play song</code>\n"
            f"Pehle group me <b>Voice Chat ON</b> karo, phir play.",
            parse_mode=ParseMode.HTML,
        )
        return
    if message.chat.type not in ALLOWED:
        await client.send_message(message.chat.id, "❌ Group / Channel only")
        return

    target_id = await _target_chat_id(client, message, channel_mode)
    mode = "video" if video else "audio"
    req = message.from_user.mention if message.from_user else "User"

    # ── VC must already be ON ──
    open_ = await vcmod.vc_is_open(client, target_id)
    if not open_ and target_id not in vcmod.JOINED:
        await client.send_message(
            message.chat.id,
            "⚠️ <b>Voice Chat band hai</b>\n\n"
            "1. Group me <b>Video Chat / Voice Chat START</b> karo\n"
            "2. Phir <code>.play song name</code> likho\n\n"
            "Bot khud VC on/off nahi karta — sirf join + play.",
            parse_mode=ParseMode.HTML,
        )
        return

    status_msg = await client.send_message(
        message.chat.id,
        f"🔎 Searching…\n<code>{q[:70]}</code>",
        parse_mode=ParseMode.HTML,
    )

    track = await resolve_track(q)
    if not track:
        try:
            await status_msg.edit_text(f"❌ Not found\n<code>{q[:60]}</code>", parse_mode=ParseMode.HTML)
        except Exception:
            pass
        return

    title = track.get("title") or q[:60]
    duration = str(track.get("duration") or "?")
    thumb = track.get("thumb")
    url = track.get("url") or q

    # queue if busy
    if vcmod.is_playing(target_id):
        try:
            await status_msg.edit_text(f"⬇️ Download for queue…\n<b>{title[:50]}</b>", parse_mode=ParseMode.HTML)
        except Exception:
            pass
        path = await ytdlp_download(url, video=video)
        item = {
            "title": title,
            "path": str(path) if path else None,
            "stream": url,
            "url": url,
            "video": video,
            "thumb": thumb,
        }
        pos = await vcmod.enqueue(target_id, item)
        try:
            await status_msg.delete()
        except Exception:
            pass
        await _send_card(
            client, message.chat.id, title, duration, thumb,
            "📥 Added to queue", mode, req, target_id, qpos=pos,
        )
        return

    try:
        await status_msg.edit_text(
            f"⬇️ yt-dlp download…\n<b>{title[:60]}</b>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

    path = await ytdlp_download(url, video=video)
    if not path:
        try:
            await status_msg.edit_text(
                "❌ Download fail (yt-dlp/ffmpeg)\n"
                "Host pe <code>ffmpeg</code> + <code>yt-dlp</code> check karo.",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        return

    try:
        await status_msg.edit_text(
            f"▶️ VC join + play…\n<code>{path.name}</code>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

    ok, info = await vcmod.play_file(
        client, target_id, path, title=title, video=video, force=True
    )

    if not ok and info == "VC_NOT_OPEN":
        try:
            await status_msg.edit_text(
                "⚠️ <b>Voice Chat band hai</b>\n"
                "Pehle group me VC START karo, phir .play", 
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        return

    try:
        await status_msg.delete()
    except Exception:
        pass

    st = "🟢 Playing" if ok else f"🔴 {info}"
    await _send_card(
        client, message.chat.id, title, duration, thumb, st, mode, req, target_id
    )


@app.on_message(filters.command(["play", "song"], prefixes=P))
async def play_cmd(client, message: Message):
    await _play_flow(client, message, video=False, channel_mode=False)


@app.on_message(filters.command(["vplay"], prefixes=P))
async def vplay_cmd(client, message: Message):
    await _play_flow(client, message, video=True, channel_mode=False)


@app.on_message(filters.command(["cplay"], prefixes=P))
async def cplay_cmd(client, message: Message):
    await _play_flow(client, message, video=False, channel_mode=True)


@app.on_message(filters.command(["cvplay"], prefixes=P))
async def cvplay_cmd(client, message: Message):
    await _play_flow(client, message, video=True, channel_mode=True)


@app.on_message(filters.command(["stop", "end"], prefixes=P))
async def stop_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    # only leave stream — does not end group VC
    await client.send_message(message.chat.id, f"⏹ {await vcmod.stop(message.chat.id)}")


@app.on_message(filters.command(["skip"], prefixes=P))
async def skip_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    await client.send_message(message.chat.id, f"⏭ {await vcmod.skip(message.chat.id)}")


@app.on_message(filters.command(["pause"], prefixes=P))
async def pause_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    await client.send_message(message.chat.id, f"⏸ {await vcmod.pause(message.chat.id)}")


@app.on_message(filters.command(["resume"], prefixes=P))
async def resume_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    await client.send_message(message.chat.id, f"▶️ {await vcmod.resume(message.chat.id)}")


@app.on_message(filters.command(["queue", "q"], prefixes=P))
async def queue_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    cur = vcmod._PLAYING.get(message.chat.id)
    q = vcmod.QUEUES.get(message.chat.id) or []
    lines = ["📋 <b>Now + Queue</b>"]
    if cur:
        lines.append(f"▶️ {cur.get('title', '?')}")
    if not q and not cur:
        lines.append("empty")
    for i, x in enumerate(q[:15], 1):
        tag = "🎬" if x.get("video") else "🎵"
        lines.append(f"{i}. {tag} {x.get('title', '?')}")
    await client.send_message(message.chat.id, "\n".join(lines), parse_mode=ParseMode.HTML)


@app.on_message(filters.command(["joinvc"], prefixes=P))
async def joinvc_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    ok, info = await vcmod.ensure_group_call(client, message.chat.id)
    if not ok:
        await client.send_message(
            message.chat.id,
            "⚠️ VC band hai — pehle group me Voice Chat START karo.",
        )
        return
    await client.send_message(message.chat.id, f"🟢 {info}")


@app.on_message(filters.command(["leavevc"], prefixes=P))
async def leavevc_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    await client.send_message(message.chat.id, f"🚪 {await vcmod.leave_only(message.chat.id)}")


@app.on_message(filters.command(["musichelp", "mhelp"], prefixes=P))
async def musichelp_cmd(client, message: Message):
    await client.send_message(
        message.chat.id,
        f"🎵 <b>Music</b>\n"
        f"1. Group me <b>VC ON</b> karo\n"
        f"2. <code>{P}play song</code>\n"
        f"Bot VC start/end nahi karta\n"
        f"Download: yt-dlp + ffmpeg",
        parse_mode=ParseMode.HTML,
    )


@app.on_callback_query(filters.regex(r"^m:(pause|resume|skip|stop|queue):"))
async def music_cb(client, cq: CallbackQuery):
    try:
        parts = (cq.data or "").split(":")
        action, chat_id = parts[1], int(parts[2])
    except Exception:
        await cq.answer("Invalid")
        return
    if action == "pause":
        await cq.answer(await vcmod.pause(chat_id))
    elif action == "resume":
        await cq.answer(await vcmod.resume(chat_id))
    elif action == "skip":
        await cq.answer(await vcmod.skip(chat_id))
    elif action == "stop":
        await cq.answer(await vcmod.stop(chat_id))
    elif action == "queue":
        n = len(vcmod.QUEUES.get(chat_id) or [])
        cur = vcmod._PLAYING.get(chat_id)
        await cq.answer(f"{(cur or {}).get('title', '—')[:40]} | {n} queued", show_alert=True)
