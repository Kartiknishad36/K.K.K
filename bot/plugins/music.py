"""
Music — download via API then play LOCAL file in VC (reliable audio).

.env:
  MUSIC_API_URL=...
  MUSIC_API_KEY=...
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
ALLOWED = (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL)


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


def _caption(title, duration, requester, status, mode, qpos=None):
    extra = f"\n📥 Queue: <b>#{qpos}</b>" if qpos else ""
    return (
        f"{'🎬' if mode == 'video' else '🎵'} <b>{title}</b>\n"
        f"⏱ <code>{duration or '—'}</code>\n"
        f"👤 {requester}\n"
        f"📡 <b>{status}</b>{extra}\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚡ Local file → VC"
    )


async def api_media(query: str, video: bool = False) -> Optional[dict[str, Any]]:
    base, key = _api_base(), _api_key()
    if not base or not key:
        return None
    kind = "video" if video else "song"
    q = quote(query, safe="")
    paths = [
        f"{base}/api/{kind}?query={q}&download=true&api={key}",
        f"{base}/api/{kind}?query={q}&api={key}",
        f"{base}/{kind}?query={q}&api={key}",
        f"{base}/api/search?query={q}&api={key}",
    ]
    timeout = aiohttp.ClientTimeout(total=45)
    headers = {"User-Agent": "Mozilla/5.0 YashiUserbot/2.1"}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        for url in paths:
            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    if "json" not in ctype and "text" not in ctype:
                        # direct media body
                        return {
                            "title": query[:80],
                            "duration": "?",
                            "thumb": None,
                            "stream": str(resp.url),
                            "direct_bytes": True,
                        }
                    data = await resp.json(content_type=None)
            except Exception as e:
                logger.debug("api %s: %s", url, e)
                continue
            if not isinstance(data, dict):
                continue

            def pick(d, *keys):
                if not isinstance(d, dict):
                    return None
                for k in keys:
                    v = d.get(k)
                    if v:
                        return v
                return None

            nested = data.get("result") or data.get("data") or {}
            stream = pick(
                data, "stream", "link", "url", "download", "audio", "audio_url", "video"
            ) or pick(nested, "stream", "link", "url", "download", "audio", "video")
            title = (
                pick(data, "title", "name")
                or pick(nested, "title", "name")
                or query[:80]
            )
            duration = str(
                pick(data, "duration", "time") or pick(nested, "duration") or "?"
            )
            thumb = pick(data, "thumb", "thumbnail", "image", "cover") or pick(
                nested, "thumb", "thumbnail"
            )
            vid = pick(data, "id", "video_id") or pick(nested, "id") or ""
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
                    "id": str(vid),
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
    if not channel_mode:
        return message.chat.id
    if message.chat.type == ChatType.CHANNEL:
        return message.chat.id
    return await vcmod.resolve_channel_id(client, message.chat.id)


async def download_to_file(url: str, name: str, video: bool = False) -> Optional[Path]:
    """Download stream URL to disk — required for reliable VC audio."""
    safe = re.sub(r"[^\w\-]+", "_", name)[:48] or "track"
    ext = "mp4" if video else "m4a"
    dest = DOWNLOAD_DIR / f"{safe}.{ext}"
    # also try mp3 name
    alt = DOWNLOAD_DIR / f"{safe}.mp3"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0",
        "Accept": "*/*",
    }
    try:
        timeout = aiohttp.ClientTimeout(total=180)
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status != 200:
                    logger.warning("download status %s for %s", resp.status, url[:80])
                    return None
                # write streaming
                size = 0
                with open(dest, "wb") as f:
                    async for chunk in resp.content.iter_chunked(64 * 1024):
                        f.write(chunk)
                        size += len(chunk)
                if size < 5000:
                    try:
                        dest.unlink(missing_ok=True)
                    except Exception:
                        pass
                    return None
                logger.info("downloaded %s bytes → %s", size, dest)
                return dest
    except Exception as e:
        logger.warning("download_to_file: %s", e)
        if alt.exists() and alt.stat().st_size > 5000:
            return alt
        return None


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
            f"🎵 <code>{P}play name</code> · <code>{P}vplay</code> · <code>{P}cplay</code>",
            parse_mode=ParseMode.HTML,
        )
        return
    if message.chat.type not in ALLOWED:
        await client.send_message(message.chat.id, "❌ Group / Channel only")
        return
    if not _api_base() or not _api_key():
        await client.send_message(
            message.chat.id,
            "❌ <b>MUSIC_API_URL</b> + <b>MUSIC_API_KEY</b> set karo",
            parse_mode=ParseMode.HTML,
        )
        return

    target_id = await _target_chat_id(client, message, channel_mode)
    mode = "video" if video else "audio"
    req = message.from_user.mention if message.from_user else "User"

    status_msg = await client.send_message(
        message.chat.id,
        f"🔎 Searching…\n<code>{q[:70]}</code>",
        parse_mode=ParseMode.HTML,
    )

    track = await resolve_track(q, video=video)
    if not track or not track.get("stream"):
        try:
            await status_msg.edit_text(f"❌ Not found\n<code>{q[:60]}</code>", parse_mode=ParseMode.HTML)
        except Exception:
            pass
        return

    title = track.get("title") or q[:60]
    duration = str(track.get("duration") or "?")
    thumb = track.get("thumb")
    stream_url = track["stream"]

    # QUEUE if already playing
    if vcmod.is_playing(target_id):
        # still download in background? queue URL/path after download
        try:
            await status_msg.edit_text(f"📥 Queue me add…\n<b>{title[:60]}</b>", parse_mode=ParseMode.HTML)
        except Exception:
            pass
        path = await download_to_file(stream_url, track.get("id") or title, video=video)
        item = {
            "title": title,
            "path": str(path) if path else None,
            "stream": stream_url,
            "url": stream_url,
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

    # Download FIRST (critical for audible play)
    try:
        await status_msg.edit_text(
            f"⬇️ Downloading…\n<b>{title[:60]}</b>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

    path = await download_to_file(stream_url, track.get("id") or title, video=video)

    if not path:
        # last try: direct URL play
        try:
            await status_msg.edit_text("⚡ URL stream try…", parse_mode=ParseMode.HTML)
        except Exception:
            pass
        ok, info = await vcmod.play_url(
            client, target_id, stream_url, title=title, video=video, force=True
        )
    else:
        try:
            await status_msg.edit_text(
                f"▶️ Playing in VC…\n<b>{title[:60]}</b>\n<code>{path.name}</code>",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        ok, info = await vcmod.play_file(
            client, target_id, path, title=title, video=video, force=True
        )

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
    tid = await vcmod.resolve_channel_id(client, message.chat.id)
    t1 = await vcmod.stop(message.chat.id)
    t2 = await vcmod.stop(tid) if tid != message.chat.id else ""
    await client.send_message(message.chat.id, f"⏹ {t1}" + (f"\n📢 {t2}" if t2 else ""))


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
    await client.send_message(message.chat.id, f"{'🟢' if ok else '🔴'} {info}")


@app.on_message(filters.command(["leavevc"], prefixes=P))
async def leavevc_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    await client.send_message(message.chat.id, f"🚪 {await vcmod.stop(message.chat.id)}")


@app.on_message(filters.command(["musichelp", "mhelp"], prefixes=P))
async def musichelp_cmd(client, message: Message):
    await client.send_message(
        message.chat.id,
        f"🎵 <code>{P}play</code> download→VC\n"
        f"Host needs <b>ffmpeg</b> installed",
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
        await cq.answer(
            f"{(cur or {}).get('title', '—')[:40]} | {n} queued", show_alert=True
        )
