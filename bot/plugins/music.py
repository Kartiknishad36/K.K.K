"""
Music — API stream to Group/Channel VC (audio + video).

.env:
  MUSIC_API_URL=https://api.babiesiq.tech
  MUSIC_API_KEY=your_key
  STREAM_MODE=true

Commands:
  .play  .vplay  .cplay  .cvplay
  .stop .skip .pause .resume .queue .joinvc .leavevc
"""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

import aiohttp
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

ALLOWED_CHATS = (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL)


def _api_base() -> str:
    return (getattr(config, "MUSIC_API_URL", "") or "").rstrip("/")


def _api_key() -> str:
    return (getattr(config, "MUSIC_API_KEY", "") or "").strip()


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


def _caption(title: str, duration: str, requester: str, status: str, mode: str) -> str:
    return (
        f"{'🎬' if mode == 'video' else '🎵'} <b>{title}</b>\n"
        f"⏱ <code>{duration or '—'}</code>\n"
        f"👤 {requester}\n"
        f"📡 <b>{status}</b>\n"
        f"📺 Mode: <code>{mode}</code>\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚡ API → VC stream"
    )


async def api_media(query: str, video: bool = False) -> Optional[dict[str, Any]]:
    base = _api_base()
    key = _api_key()
    if not base or not key:
        return None

    kind = "video" if video else "song"
    q = quote(query, safe="")
    paths = [
        f"{base}/api/{kind}?query={q}&api={key}",
        f"{base}/api/{kind}?query={q}&download=true&api={key}",
        f"{base}/{kind}?query={q}&api={key}",
        f"{base}/api/search?query={q}&api={key}",
        f"{base}/search?query={q}&api={key}",
    ]
    # also try song endpoint for video fallback metadata
    if video:
        paths.append(f"{base}/api/song?query={q}&api={key}")

    timeout = aiohttp.ClientTimeout(total=30)
    headers = {"User-Agent": "YashiUserbot/2.0"}

    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        for url in paths:
            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    if "json" not in ctype and "text" not in ctype:
                        return {
                            "title": query[:80],
                            "duration": "?",
                            "thumb": None,
                            "stream": str(resp.url),
                        }
                    data = await resp.json(content_type=None)
            except Exception as e:
                logger.debug("api %s: %s", url, e)
                continue

            if not isinstance(data, dict):
                continue

            def pick(d, *keys):
                for k in keys:
                    v = d.get(k)
                    if v:
                        return v
                return None

            stream = pick(
                data, "stream", "link", "url", "download", "audio", "audio_url", "video"
            )
            nested = data.get("result") or data.get("data") or {}
            if not stream and isinstance(nested, dict):
                stream = pick(
                    nested, "stream", "link", "url", "download", "audio", "video"
                )

            title = pick(data, "title", "name") or (
                pick(nested, "title", "name") if isinstance(nested, dict) else None
            ) or query[:80]
            duration = str(
                pick(data, "duration", "time")
                or (pick(nested, "duration") if isinstance(nested, dict) else None)
                or "?"
            )
            thumb = pick(data, "thumb", "thumbnail", "image", "cover") or (
                pick(nested, "thumb", "thumbnail") if isinstance(nested, dict) else None
            )
            vid = pick(data, "id", "video_id") or (
                pick(nested, "id") if isinstance(nested, dict) else None
            )

            results = data.get("results") or data.get("items") or []
            if not stream and isinstance(results, list) and results:
                first = results[0] if isinstance(results[0], dict) else {}
                stream = pick(first, "stream", "url", "link", "download", "video")
                title = pick(first, "title", "name") or title
                duration = str(pick(first, "duration") or duration)
                thumb = pick(first, "thumb", "thumbnail") or thumb
                vid = pick(first, "id") or vid

            if stream:
                return {
                    "title": str(title)[:120],
                    "duration": duration,
                    "thumb": thumb,
                    "stream": stream,
                    "id": vid or "",
                }
    return None


async def yt_thumb(video_id: str) -> Optional[str]:
    if not video_id or len(str(video_id)) < 6:
        return None
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


async def resolve_track(q: str, video: bool = False) -> Optional[dict]:
    if not q:
        return None
    m = YT_ID_RE.search(q)
    vid = m.group(1) if m else None
    track = await api_media(q, video=video)
    if track:
        if not track.get("thumb"):
            track["thumb"] = await yt_thumb(vid or track.get("id") or "")
        return track
    return None


async def _target_chat_id(client, message: Message, channel_mode: bool) -> int:
    """
    channel_mode (.cplay/.cvplay):
      - if in group with linked channel → play on linked channel VC
      - if already in channel → that channel
      - else current chat
    """
    chat_id = message.chat.id
    if not channel_mode:
        return chat_id
    if message.chat.type == ChatType.CHANNEL:
        return chat_id
    # group → linked channel
    linked = await vcmod.resolve_channel_id(client, chat_id)
    return linked


async def _send_card(client, chat_id, title, duration, thumb, status, mode, requester, ctrl_chat_id):
    cap = _caption(title, duration, requester, status, mode)
    kb = _controls(ctrl_chat_id)
    try:
        if thumb:
            return await client.send_photo(
                chat_id,
                photo=thumb,
                caption=cap,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
    except Exception as e:
        logger.debug("thumb: %s", e)
    return await client.send_message(
        chat_id, cap, reply_markup=kb, parse_mode=ParseMode.HTML
    )


async def _download_stream(url: str, name: str, video: bool) -> Optional[Path]:
    safe = re.sub(r"[^\w\-]+", "_", name)[:40] or "track"
    ext = "mp4" if video else "mp3"
    dest = DOWNLOAD_DIR / f"{safe}.{ext}"
    try:
        timeout = aiohttp.ClientTimeout(total=120)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                data = await resp.read()
                if len(data) < 2000:
                    return None
                dest.write_bytes(data)
                return dest
    except Exception as e:
        logger.warning("dl stream: %s", e)
        return None


async def _play_flow(
    client,
    message: Message,
    video: bool = False,
    channel_mode: bool = False,
):
    asyncio.create_task(_del(message))

    q = _query(message)
    if not q:
        await client.send_message(
            message.chat.id,
            f"🎵 <code>{P}play name</code> · <code>{P}vplay</code> video\n"
            f"📢 <code>{P}cplay</code> / <code>{P}cvplay</code> channel VC",
            parse_mode=ParseMode.HTML,
        )
        return

    if message.chat.type not in ALLOWED_CHATS:
        await client.send_message(message.chat.id, "❌ Group / Channel me use karo.")
        return

    if not _api_base() or not _api_key():
        await client.send_message(
            message.chat.id,
            "❌ <b>MUSIC_API_URL</b> + <b>MUSIC_API_KEY</b> set karo (.env)\n"
            "yt-dlp band — sirf API stream.",
            parse_mode=ParseMode.HTML,
        )
        return

    target_id = await _target_chat_id(client, message, channel_mode)
    mode = "video" if video else "audio"
    where = "channel" if channel_mode or message.chat.type == ChatType.CHANNEL else "group"

    status_msg = await client.send_message(
        message.chat.id,
        f"🔎 Searching ({mode}/{where})…\n<code>{q[:70]}</code>",
        parse_mode=ParseMode.HTML,
    )

    vc_task = asyncio.create_task(vcmod.ensure_group_call(client, target_id))
    track = await resolve_track(q, video=video)

    if not track or not track.get("stream"):
        try:
            await status_msg.edit_text(
                f"❌ Not found / API fail\n<code>{q[:60]}</code>",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        return

    title = track.get("title") or q[:60]
    duration = str(track.get("duration") or "?")
    thumb = track.get("thumb")
    stream = track["stream"]

    try:
        await status_msg.edit_text(
            f"⚡ Joining VC + stream…\n<b>{title[:70]}</b>\nTarget: <code>{target_id}</code>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

    await vc_task

    ok, info = await vcmod.play_url(
        client, target_id, stream, title=title, video=video
    )

    if not ok:
        path = await _download_stream(stream, track.get("id") or title, video=video)
        if path:
            ok, info = await vcmod.play_file(
                client, target_id, path, title=title, video=video
            )

    try:
        await status_msg.delete()
    except Exception:
        pass

    req = message.from_user.mention if message.from_user else "User"
    st = "🟢 Playing" if ok else f"🔴 {info}"
    await _send_card(
        client,
        message.chat.id,
        title,
        duration,
        thumb,
        st,
        mode,
        req,
        target_id,
    )

    if ok:
        await vcmod.enqueue(
            target_id,
            {"title": title, "stream": stream, "thumb": thumb, "video": video},
        )


# ── commands ─────────────────────────────────────────────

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
    # stop both current chat and linked channel if any
    tid = await vcmod.resolve_channel_id(client, message.chat.id)
    t1 = await vcmod.stop(message.chat.id)
    t2 = ""
    if tid != message.chat.id:
        t2 = await vcmod.stop(tid)
    await client.send_message(message.chat.id, f"⏹ {t1}" + (f"\n📢 {t2}" if t2 else ""))


@app.on_message(filters.command(["skip"], prefixes=P))
async def skip_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    txt = await vcmod.skip(message.chat.id)
    await client.send_message(message.chat.id, f"⏭ {txt}")


@app.on_message(filters.command(["pause"], prefixes=P))
async def pause_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    txt = await vcmod.pause(message.chat.id)
    await client.send_message(message.chat.id, f"⏸ {txt}")


@app.on_message(filters.command(["resume"], prefixes=P))
async def resume_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    txt = await vcmod.resume(message.chat.id)
    await client.send_message(message.chat.id, f"▶️ {txt}")


@app.on_message(filters.command(["queue", "q"], prefixes=P))
async def queue_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    q = vcmod.QUEUES.get(message.chat.id) or []
    if not q:
        await client.send_message(message.chat.id, "📋 Queue empty")
        return
    lines = [f"📋 <b>Queue</b> ({len(q)})"]
    for i, x in enumerate(q[:12], 1):
        tag = "🎬" if x.get("video") else "🎵"
        lines.append(f"{i}. {tag} {x.get('title', '?')}")
    await client.send_message(
        message.chat.id, "\n".join(lines), parse_mode=ParseMode.HTML
    )


@app.on_message(filters.command(["joinvc"], prefixes=P))
async def joinvc_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    ok, info = await vcmod.ensure_group_call(client, message.chat.id)
    await client.send_message(message.chat.id, f"{'🟢' if ok else '🔴'} {info}")


@app.on_message(filters.command(["leavevc"], prefixes=P))
async def leavevc_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    txt = await vcmod.stop(message.chat.id)
    await client.send_message(message.chat.id, f"🚪 {txt}")


@app.on_message(filters.command(["musichelp", "mhelp"], prefixes=P))
async def musichelp_cmd(client, message: Message):
    await client.send_message(
        message.chat.id,
        f"🎵 <b>Music help</b>\n"
        f"<code>{P}play</code> audio · group VC\n"
        f"<code>{P}vplay</code> <b>video</b> · group VC\n"
        f"<code>{P}cplay</code> audio · <b>channel</b> VC\n"
        f"<code>{P}cvplay</code> video · channel VC\n"
        f"<code>{P}stop</code> <code>{P}skip</code> <code>{P}pause</code> <code>{P}resume</code>\n"
        f"Needs MUSIC_API_URL + MUSIC_API_KEY",
        parse_mode=ParseMode.HTML,
    )


@app.on_callback_query(filters.regex(r"^m:(pause|resume|skip|stop|queue):"))
async def music_cb(client, cq: CallbackQuery):
    try:
        parts = (cq.data or "").split(":")
        action, cid_s = parts[1], parts[2]
        chat_id = int(cid_s)
    except Exception:
        await cq.answer("Invalid", show_alert=False)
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
        q = vcmod.QUEUES.get(chat_id) or []
        if not q:
            await cq.answer("Queue empty", show_alert=True)
        else:
            preview = " | ".join(x.get("title", "?")[:20] for x in q[:5])
            await cq.answer(preview[:180], show_alert=True)
