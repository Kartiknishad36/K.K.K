"""
Music — API-based VC player (no yt-dlp).

Env:
  MUSIC_API_URL  e.g. https://api.babiesiq.tech  or  https://api.artistbotsapi.bond  or  https://babyapi.pro
  MUSIC_API_KEY  your key
  STREAM_MODE=true  → stream URL direct to VC (fast)

Features:
  - .play command auto-deleted
  - Thumbnail (DP) + title card
  - Inline control buttons
  - VC-only play (no audio file spam in chat)
"""
from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any, Optional

import aiohttp
from pyrogram import filters
from pyrogram.enums import ChatType, ParseMode
from pyrogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
    InputMediaPhoto,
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

# chat_id -> last status message id (for edits)
_STATUS: dict[int, int] = {}


def _api_base() -> str:
    return (getattr(config, "MUSIC_API_URL", "") or "").rstrip("/")


def _api_key() -> str:
    return (getattr(config, "MUSIC_API_KEY", "") or "").strip()


def _stream_mode() -> bool:
    return bool(getattr(config, "STREAM_MODE", True))


async def _del(message: Message, delay: float = 0.15):
    try:
        await asyncio.sleep(delay)
        await message.delete()
    except Exception:
        pass


async def _out(m: Message, text: str):
    try:
        return await m.reply_text(text)
    except Exception:
        try:
            return await m.edit_text(text)
        except Exception:
            return None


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
    """Colored-style control row (emoji labels)."""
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


def _card_caption(title: str, duration: str, requester: str, status: str) -> str:
    return (
        f"🎵 <b>{title}</b>\n"
        f"⏱ <code>{duration or '—'}</code>\n"
        f"👤 {requester}\n"
        f"📡 <b>{status}</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚡ API stream · VC only"
    )


async def api_song(query: str, video: bool = False) -> Optional[dict[str, Any]]:
    """
    Call music API (BabyAPI / ArtistBots / BabiesIQ compatible).

    Tries:
      GET {base}/api/song?query=...&api=KEY
      GET {base}/api/song?query=...&download=true&api=KEY
      GET {base}/song?query=...&api=KEY
    """
    base = _api_base()
    key = _api_key()
    if not base or not key:
        return None

    kind = "video" if video else "song"
    headers = {"User-Agent": "YashiUserbot/1.0"}
    candidates = [
        f"{base}/api/{kind}?query={{q}}&api={{k}}",
        f"{base}/api/{kind}?query={{q}}&download=true&api={{k}}",
        f"{base}/{kind}?query={{q}}&api={{k}}",
        f"{base}/api/search?query={{q}}&api={{k}}",
        f"{base}/search?query={{q}}&api={{k}}",
    ]

    timeout = aiohttp.ClientTimeout(total=25)
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        for tmpl in candidates:
            url = tmpl.format(q=aiohttp.helpers.quote(query, safe=""), k=key)
            # aiohttp.helpers.quote may not exist on all versions
            try:
                from urllib.parse import quote

                url = tmpl.format(q=quote(query, safe=""), k=key)
            except Exception:
                url = tmpl.replace("{q}", query).replace("{k}", key)

            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        continue
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    if "json" not in ctype and "text" not in ctype:
                        # maybe direct audio redirect
                        return {
                            "title": query[:80],
                            "duration": "?",
                            "thumb": None,
                            "stream": str(resp.url),
                            "url": str(resp.url),
                        }
                    data = await resp.json(content_type=None)
            except Exception as e:
                logger.debug("api try fail %s: %s", url, e)
                continue

            if not isinstance(data, dict):
                continue

            # normalize common shapes
            stream = (
                data.get("stream")
                or data.get("link")
                or data.get("url")
                or data.get("download")
                or data.get("audio")
                or data.get("audio_url")
                or (data.get("result") or {}).get("stream")
                or (data.get("data") or {}).get("stream")
            )
            title = (
                data.get("title")
                or data.get("name")
                or (data.get("result") or {}).get("title")
                or (data.get("data") or {}).get("title")
                or query[:80]
            )
            duration = str(
                data.get("duration")
                or data.get("time")
                or (data.get("result") or {}).get("duration")
                or "?"
            )
            thumb = (
                data.get("thumb")
                or data.get("thumbnail")
                or data.get("image")
                or data.get("cover")
                or (data.get("result") or {}).get("thumb")
                or (data.get("data") or {}).get("thumbnail")
            )
            vid = data.get("id") or data.get("video_id") or ""

            # list results → take first
            results = data.get("results") or data.get("items") or []
            if not stream and isinstance(results, list) and results:
                first = results[0] if isinstance(results[0], dict) else {}
                stream = first.get("stream") or first.get("url") or first.get("link")
                title = first.get("title") or title
                duration = str(first.get("duration") or duration)
                thumb = first.get("thumb") or first.get("thumbnail") or thumb
                vid = first.get("id") or vid

            if stream:
                return {
                    "title": str(title)[:120],
                    "duration": duration,
                    "thumb": thumb,
                    "stream": stream,
                    "url": stream,
                    "id": vid,
                }
    return None


async def yt_thumb(video_id: str) -> Optional[str]:
    if not video_id or len(video_id) < 6:
        return None
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


async def resolve_track(q: str, video: bool = False) -> Optional[dict]:
    if not q:
        return None

    # extract yt id for better thumb
    m = YT_ID_RE.search(q)
    vid = m.group(1) if m else None

    track = await api_song(q, video=video)
    if track:
        if not track.get("thumb") and (vid or track.get("id")):
            track["thumb"] = await yt_thumb(vid or track.get("id") or "")
        return track

    # no API / fail
    return None


async def _send_card(
    client,
    message: Message,
    title: str,
    duration: str,
    thumb: Optional[str],
    status: str,
):
    req = message.from_user.mention if message.from_user else "User"
    cap = _card_caption(title, duration, req, status)
    kb = _controls(message.chat.id)
    try:
        if thumb:
            return await client.send_photo(
                message.chat.id,
                photo=thumb,
                caption=cap,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
    except Exception as e:
        logger.debug("thumb send fail: %s", e)
    return await client.send_message(
        message.chat.id,
        cap,
        reply_markup=kb,
        parse_mode=ParseMode.HTML,
    )


async def _play_flow(client, message: Message, video: bool = False):
    # delete user command ASAP
    asyncio.create_task(_del(message))

    q = _query(message)
    if not q:
        await client.send_message(
            message.chat.id,
            f"🎵 Usage: <code>{P}play song name / link</code>\nVC only · API stream",
            parse_mode=ParseMode.HTML,
        )
        return

    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL):
        await client.send_message(message.chat.id, "❌ Sirf group / channel VC me.")
        return

    if not _api_base() or not _api_key():
        await client.send_message(
            message.chat.id,
            "❌ <b>MUSIC_API_URL</b> / <b>MUSIC_API_KEY</b> set nahi hai.\n"
            "`.env` me add karo — yt-dlp band hai, sirf API.",
            parse_mode=ParseMode.HTML,
        )
        return

    # searching card
    status_msg = await client.send_message(
        message.chat.id,
        f"🔎 Searching…\n<code>{q[:80]}</code>",
        parse_mode=ParseMode.HTML,
    )

    # start VC early (parallel)
    vc_task = asyncio.create_task(vcmod.ensure_group_call(client, message.chat.id))

    track = await resolve_track(q, video=video)
    if not track or not track.get("stream"):
        try:
            await status_msg.edit_text(
                f"❌ Song nahi mila / API fail\n<code>{q[:60]}</code>\n"
                f"Key / URL check karo.",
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
            f"⚡ Streaming…\n<b>{title[:70]}</b>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass

    await vc_task  # ensure VC ready

    # Prefer direct URL stream (fast) — no local download
    ok, info = await vcmod.play_url(
        client, message.chat.id, stream, title=title, video=video
    )

    # if URL stream fails, try download once via API stream save
    if not ok:
        path = await _download_stream(stream, track.get("id") or "track")
        if path:
            ok, info = await vcmod.play_file(
                client, message.chat.id, path, title=title, video=video
            )

    # replace status with nice card
    try:
        await status_msg.delete()
    except Exception:
        pass

    st = "🟢 Playing" if ok else f"🔴 {info}"
    card = await _send_card(client, message, title, duration, thumb, st)
    if card:
        _STATUS[message.chat.id] = card.id

    if ok:
        await vcmod.enqueue(
            message.chat.id,
            {"title": title, "stream": stream, "thumb": thumb},
        )


async def _download_stream(url: str, name: str) -> Optional[Path]:
    """Fallback: save stream URL to disk for MediaStream(path)."""
    safe = re.sub(r"[^\w\-]+", "_", name)[:40] or "track"
    dest = DOWNLOAD_DIR / f"{safe}.mp3"
    try:
        timeout = aiohttp.ClientTimeout(total=90)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                data = await resp.read()
                if len(data) < 1000:
                    return None
                dest.write_bytes(data)
                return dest
    except Exception as e:
        logger.warning("download_stream: %s", e)
        return None


# ── commands ─────────────────────────────────────────────

@app.on_message(filters.command(["play", "song"], prefixes=P))
async def play_cmd(client, message: Message):
    await _play_flow(client, message, video=False)


@app.on_message(filters.command(["vplay"], prefixes=P))
async def vplay_cmd(client, message: Message):
    await _play_flow(client, message, video=True)


@app.on_message(filters.command(["cplay", "cvplay"], prefixes=P))
async def cplay_cmd(client, message: Message):
    await _play_flow(client, message, video=False)


@app.on_message(filters.command(["stop", "end"], prefixes=P))
async def stop_cmd(client, message: Message):
    asyncio.create_task(_del(message))
    txt = await vcmod.stop(message.chat.id)
    await client.send_message(message.chat.id, f"⏹ {txt}")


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
        lines.append(f"{i}. {x.get('title', '?')}")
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
        f"🎵 <b>Music (API)</b>\n"
        f"<code>{P}play name/link</code>\n"
        f"<code>{P}vplay</code> <code>{P}stop</code> <code>{P}skip</code>\n"
        f"<code>{P}pause</code> <code>{P}resume</code> <code>{P}queue</code>\n"
        f"Needs <b>MUSIC_API_URL</b> + <b>MUSIC_API_KEY</b> in .env\n"
        f"yt-dlp disabled · VC stream only",
        parse_mode=ParseMode.HTML,
    )


# ── inline button callbacks ───────────────────────────────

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
        txt = await vcmod.pause(chat_id)
        await cq.answer(txt)
    elif action == "resume":
        txt = await vcmod.resume(chat_id)
        await cq.answer(txt)
    elif action == "skip":
        txt = await vcmod.skip(chat_id)
        await cq.answer(txt)
    elif action == "stop":
        txt = await vcmod.stop(chat_id)
        await cq.answer(txt)
        try:
            await cq.message.edit_caption(
                (cq.message.caption or "") + "\n\n⏹ Stopped",
            )
        except Exception:
            pass
    elif action == "queue":
        q = vcmod.QUEUES.get(chat_id) or []
        if not q:
            await cq.answer("Queue empty", show_alert=True)
        else:
            preview = " | ".join(x.get("title", "?")[:20] for x in q[:5])
            await cq.answer(preview[:180], show_alert=True)
    else:
        await cq.answer("OK")
