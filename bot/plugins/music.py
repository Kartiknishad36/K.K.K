"""
🎵 Music — API first (BabiesIQ / ArtistBots / custom), then yt-dlp

.env:
  MUSIC_API_URL=https://api.babiesiq.tech
  MUSIC_API_KEY=your_key
"""
from __future__ import annotations

import os
import re
import asyncio
from pathlib import Path
from typing import Any
from urllib.parse import quote

import aiohttp
from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import MessageEntityType, ChatType

from bot.client import app
from bot.helpers import vc as vcmod
import config

P = config.COMMAND_PREFIX
API_KEY = (
    getattr(config, "MUSIC_API_KEY", None)
    or getattr(config, "SHRUTI_API_KEY", None)
    or os.getenv("MUSIC_API_KEY")
    or os.getenv("API_KEY")
    or os.getenv("SHRUTI_API_KEY")
    or ""
).strip()
API_BASE = (
    getattr(config, "MUSIC_API_URL", None)
    or getattr(config, "SHRUTI_API_URL", None)
    or os.getenv("MUSIC_API_URL")
    or os.getenv("BASE_URL")
    or os.getenv("SHRUTI_API_URL")
    or "https://api.babiesiq.tech"
).rstrip("/")
if API_BASE.lower().replace("http://", "https://") in (
    "https://babiesiq.tech",
    "https://www.babiesiq.tech",
):
    API_BASE = "https://api.babiesiq.tech"
ENABLE_API = bool(getattr(config, "ENABLE_MUSIC_API", True))
STREAM_MODE = bool(getattr(config, "STREAM_MODE", False))

DOWNLOAD_DIR = Path(getattr(config, "DATA_DIR", Path("data"))) / "music"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

YT_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{6,})"
)
URL_RE = re.compile(r"https?://\S+")


async def _out(m: Message, t: str):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


def _extract_yt_id(text: str) -> str | None:
    if not text:
        return None
    m = YT_ID_RE.search(text)
    if m:
        return m.group(1)
    t = text.strip()
    if re.fullmatch(r"[\w-]{11}", t):
        return t
    return None


def _urls_from_message(message: Message) -> list[str]:
    urls = []
    text = message.text or message.caption or ""
    if text:
        urls.extend(URL_RE.findall(text))
    for e in list(message.entities or []) + list(message.caption_entities or []):
        if e.type == MessageEntityType.URL and text:
            urls.append(text[e.offset : e.offset + e.length])
        elif e.type == MessageEntityType.TEXT_LINK and e.url:
            urls.append(e.url)
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def _query_from_message(message: Message) -> str:
    if message.command and len(message.command) > 1:
        return message.text.split(None, 1)[1].strip()
    r = message.reply_to_message
    if r:
        urls = _urls_from_message(r)
        if urls:
            return urls[0]
        return (r.text or r.caption or "").strip()
    urls = _urls_from_message(message)
    return urls[0] if urls else ""


def thumb_url(vid: str) -> str:
    if not vid or len(str(vid)) < 6 or str(vid).startswith("http"):
        return ""
    return f"https://img.youtube.com/vi/{vid}/hqdefault.jpg"


async def yt_search(query: str, limit: int = 5) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    try:
        from youtube_search import YoutubeSearch

        for item in YoutubeSearch(query, max_results=limit).to_dict():
            vid = item.get("id") or ""
            results.append(
                {
                    "id": vid,
                    "title": item.get("title") or "Unknown",
                    "duration": item.get("duration") or "?",
                    "url": f"https://www.youtube.com/watch?v={vid}" if vid else "",
                    "channel": item.get("channel") or "",
                    "thumb": thumb_url(vid),
                }
            )
        if results:
            return results
    except Exception:
        pass
    try:
        import yt_dlp

        def _s():
            with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "extract_flat": True}) as ydl:
                return ydl.extract_info(f"ytsearch{limit}:{query}", download=False)

        info = await asyncio.wait_for(asyncio.to_thread(_s), timeout=45)
        for e in (info or {}).get("entries") or []:
            if not e:
                continue
            vid = e.get("id") or ""
            results.append(
                {
                    "id": vid,
                    "title": e.get("title") or "Unknown",
                    "duration": str(e.get("duration") or "?"),
                    "url": e.get("webpage_url") or f"https://www.youtube.com/watch?v={vid}",
                    "channel": e.get("channel") or e.get("uploader") or "",
                    "thumb": thumb_url(vid),
                }
            )
    except Exception:
        pass
    return results


async def resolve_track(query: str) -> dict[str, Any] | None:
    if not query:
        return None
    vid = _extract_yt_id(query)
    if vid:
        return {
            "id": vid,
            "title": f"YouTube {vid}",
            "url": f"https://www.youtube.com/watch?v={vid}",
            "duration": "?",
            "channel": "",
            "thumb": thumb_url(vid),
        }
    if query.startswith("http"):
        return {"id": query, "title": query, "url": query, "duration": "?", "channel": "", "thumb": ""}
    hits = await yt_search(query, limit=1)
    return hits[0] if hits else None


async def ytdlp_download_audio(url: str, status: Message | None = None) -> Path | None:
    try:
        import yt_dlp
    except ImportError:
        return None
    outtmpl = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")

    def _run():
        opts = {
            "format": "bestaudio/best",
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "nocheckcertificate": True,
            "geo_bypass": True,
            "socket_timeout": 30,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            vid = (info or {}).get("id")
            if not vid:
                return None
            for ext in ("webm", "m4a", "mp3", "opus", "ogg"):
                cand = DOWNLOAD_DIR / f"{vid}.{ext}"
                if cand.exists() and cand.stat().st_size > 1024:
                    return cand
            for p in DOWNLOAD_DIR.glob(f"{vid}.*"):
                if p.stat().st_size > 1024:
                    return p
            return None

    try:
        return await asyncio.wait_for(asyncio.to_thread(_run), timeout=180)
    except Exception as e:
        if status:
            try:
                await status.edit_text(f"❌ yt-dlp: <code>{type(e).__name__}: {e}</code>")
            except Exception:
                pass
        return None


async def api_download(video_id_or_url: str, media_type: str = "audio") -> Path | None:
    if not ENABLE_API or not API_KEY or not API_BASE:
        return None
    vid = _extract_yt_id(video_id_or_url) or video_id_or_url
    if not vid:
        return None
    safe = re.sub(r"[^\w-]+", "_", str(vid))[:40]
    is_audio = media_type == "audio"
    path = DOWNLOAD_DIR / f"{safe}.{'mp3' if is_audio else 'mp4'}"
    if path.exists() and path.stat().st_size > 50000:
        return path

    timeout = aiohttp.ClientTimeout(total=180)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            kind = "song" if is_audio else "video"
            q = quote(str(vid), safe="")
            k = quote(API_KEY, safe="")
            babies = (
                f"{API_BASE}/api/{kind}?query={q}&api={k}"
                if STREAM_MODE
                else f"{API_BASE}/api/{kind}?query={q}&download=true&api={k}"
            )
            stream_url = None
            try:
                async with session.get(babies) as resp:
                    print(f"[music-api] {API_BASE}/api/{kind} → {resp.status}")
                    if resp.status == 200:
                        ctype = (resp.headers.get("content-type") or "").lower()
                        if "json" in ctype or "text" in ctype:
                            data = await resp.json(content_type=None)
                            stream_url = (
                                (data or {}).get("stream")
                                or (data or {}).get("url")
                                or (data or {}).get("download")
                            )
                        else:
                            body = await resp.read()
                            if len(body) > 50000:
                                path.write_bytes(body)
                                return path
            except Exception as e:
                print(f"[music-api] babies: {e}")

            if stream_url:
                try:
                    async with session.get(stream_url) as fr:
                        if fr.status in (200, 206):
                            with open(path, "wb") as f:
                                async for chunk in fr.content.iter_chunked(131072):
                                    f.write(chunk)
                            if path.exists() and path.stat().st_size > 50000:
                                return path
                            path.unlink(missing_ok=True)
                except Exception as e:
                    print(f"[music-api] stream: {e}")

            pure = _extract_yt_id(str(vid)) or vid
            params = {"url": pure, "type": "audio" if is_audio else "video", "api_key": API_KEY}
            try:
                async with session.get(f"{API_BASE}/download", params=params) as resp:
                    print(f"[music-api] {API_BASE}/download → {resp.status}")
                    if resp.status == 200:
                        ctype = (resp.headers.get("content-type") or "").lower()
                        if any(x in ctype for x in ("json", "html", "text/")):
                            data = await resp.json(content_type=None)
                            su = (data or {}).get("stream") or (data or {}).get("url")
                            if su:
                                async with session.get(su) as fr:
                                    if fr.status in (200, 206):
                                        with open(path, "wb") as f:
                                            async for chunk in fr.content.iter_chunked(131072):
                                                f.write(chunk)
                                        if path.exists() and path.stat().st_size > 50000:
                                            return path
                        else:
                            with open(path, "wb") as f:
                                async for chunk in resp.content.iter_chunked(131072):
                                    f.write(chunk)
                            if path.exists() and path.stat().st_size > 50000:
                                return path
                            path.unlink(missing_ok=True)
            except Exception as e:
                print(f"[music-api] download: {e}")
    except Exception as e:
        print(f"[music-api] fail: {e}")
    return None


async def get_audio_file(track: dict, status: Message | None = None) -> Path | None:
    vid = track.get("id") or ""
    url = track.get("url") or (
        f"https://www.youtube.com/watch?v={vid}"
        if vid and not str(vid).startswith("http")
        else str(vid)
    )

    if API_KEY and ENABLE_API:
        if status:
            try:
                await status.edit_text(
                    f"⬇️ API download…\n🎵 <b>{track.get('title', '')}</b>\n🔗 <code>{API_BASE}</code>"
                )
            except Exception:
                pass
        p = await api_download(vid or url, "audio")
        if p:
            return p

    if url:
        if status:
            try:
                await status.edit_text(f"⬇️ yt-dlp…\n🎵 <b>{track.get('title', '')}</b>")
            except Exception:
                pass
        p = await ytdlp_download_audio(url, status=status)
        if p:
            return p
    return None


async def _download_thumb(url: str) -> Path | None:
    if not url:
        return None
    path = DOWNLOAD_DIR / f"thumb_{abs(hash(url)) % 10**8}.jpg"
    try:
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return None
                path.write_bytes(await resp.read())
                return path if path.stat().st_size > 100 else None
    except Exception:
        return None


async def _play_flow(client, message: Message, mode: str = "play"):
    query = _query_from_message(message)
    if not query:
        await _out(
            message,
            f"🎵 <code>{P}play song name</code>\n"
            f"API: <code>{API_BASE}</code>\n"
            f"Key: <code>{'SET' if API_KEY else 'not set → yt-dlp'}</code>",
        )
        return

    status = await _out(message, f"🔍 Searching…\n<code>{query[:80]}</code>")
    track = await resolve_track(query)
    if not track:
        if status:
            try:
                await status.edit_text("❌ Song nahi mili")
            except Exception:
                pass
        return

    if track.get("title", "").startswith("YouTube ") and track.get("id"):
        extra = await yt_search(track["url"], limit=1)
        if extra:
            track = extra[0]

    title = track.get("title") or "Track"
    vid = track.get("id") or ""

    path = await get_audio_file(track, status=status)
    if not path:
        if status:
            try:
                await status.edit_text(
                    "❌ Download fail\n"
                    f"• API: <code>{API_BASE}</code> key={'yes' if API_KEY else 'no'}\n"
                    "• yt-dlp fallback also failed\n"
                    "Optional: set MUSIC_API_KEY in env"
                )
            except Exception:
                pass
        return

    who = message.from_user
    who_name = who.mention if who else "User"
    chat = message.chat
    is_group = chat and chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)

    vc_line = ""
    if is_group:
        if status:
            try:
                await status.edit_text(f"🎙️ VC join…\n🎵 <b>{title}</b>")
            except Exception:
                pass
        ok, info = await vcmod.play_file(client, chat.id, path, title=title)
        vc_line = f"\n🎙️ <b>VC:</b> {'✅ ' + info if ok else '⚠️ ' + info}"

    thumb = track.get("thumb") or thumb_url(str(vid))
    caption = (
        f"🎵 <b>{title}</b>\n"
        f"👤 {who_name}\n"
        f"📺 {track.get('channel') or 'YouTube'}\n"
        f"⏱ {track.get('duration', '?')} | 📡 <code>{mode}</code>\n"
        f"🔗 {track.get('url', '')}"
        f"{vc_line}"
    )

    try:
        tpath = await _download_thumb(thumb)
        if tpath:
            try:
                await message.reply_photo(str(tpath), caption=caption)
            except Exception:
                await message.reply_text(caption)
            try:
                tpath.unlink(missing_ok=True)
            except Exception:
                pass
        else:
            await message.reply_text(caption)

        if who:
            try:
                async for p in client.get_chat_photos(who.id, limit=1):
                    await message.reply_photo(p.file_id, caption=f"🎧 {who_name}")
                    break
            except Exception:
                pass

        await message.reply_audio(str(path), title=str(title)[:64], caption=f"🎧 {title}")

        if status:
            try:
                await status.delete()
            except Exception:
                pass
    except Exception as e:
        if status:
            try:
                await status.edit_text(f"❌ Send fail: <code>{e}</code>")
            except Exception:
                pass


@app.on_message(filters.command(["play", "song"], prefixes=P))
async def play_cmd(client, message: Message):
    await _play_flow(client, message, mode="play")


@app.on_message(filters.command(["vplay"], prefixes=P))
async def vplay_cmd(client, message: Message):
    await _play_flow(client, message, mode="vplay")


@app.on_message(filters.command(["cplay"], prefixes=P))
async def cplay_cmd(client, message: Message):
    await _play_flow(client, message, mode="cplay")


@app.on_message(filters.command(["songsearch", "ssearch", "ys"], prefixes=P))
async def songsearch_cmd(client, message: Message):
    q = _query_from_message(message)
    if not q:
        await _out(message, f"Usage: <code>{P}songsearch name</code>")
        return
    status = await _out(message, f"🔎 <code>{q[:60]}</code>…")
    hits = await yt_search(q, limit=8)
    if not hits:
        if status:
            try:
                await status.edit_text("❌ No results")
            except Exception:
                pass
        return
    lines = [f"🔎 <b>{q[:40]}</b>", ""]
    for i, h in enumerate(hits, 1):
        lines.append(
            f"<b>{i}.</b> {h.get('title')}\n"
            f"    ⏱ {h.get('duration')} · {h.get('channel')}\n"
            f"    <code>{P}play {h.get('url')}</code>"
        )
    text = "\n".join(lines)
    if status:
        try:
            await status.edit_text(text)
            return
        except Exception:
            pass
    await _out(message, text)


@app.on_message(filters.command(["stop"], prefixes=P))
async def stop_cmd(client, message: Message):
    await _out(message, f"⏹ {await vcmod.stop(message.chat.id)}")


@app.on_message(filters.command(["skip"], prefixes=P))
async def skip_cmd(client, message: Message):
    await _out(message, f"⏭ {await vcmod.skip(message.chat.id)}")


@app.on_message(filters.command(["pause"], prefixes=P))
async def pause_cmd(client, message: Message):
    try:
        msg = await vcmod.pause(message.chat.id)
    except Exception:
        msg = "pause N/A"
    await _out(message, f"⏸ {msg}")


@app.on_message(filters.command(["resume"], prefixes=P))
async def resume_cmd(client, message: Message):
    try:
        msg = await vcmod.resume(message.chat.id)
    except Exception:
        msg = "resume N/A"
    await _out(message, f"▶️ {msg}")


@app.on_message(filters.command(["queue", "q"], prefixes=P))
async def queue_cmd(client, message: Message):
    try:
        q = vcmod.QUEUES.get(message.chat.id) or []
        if not q:
            await _out(message, "📭 Queue empty")
            return
        lines = ["📜 <b>Queue</b>", ""]
        for i, item in enumerate(q[:15], 1):
            lines.append(f"{i}. {item.get('title', '?')}")
        await _out(message, "\n".join(lines))
    except Exception as e:
        await _out(message, f"Queue: {e}")


@app.on_message(filters.command(["joinvc"], prefixes=P))
async def joinvc_cmd(client, message: Message):
    ok, info = await vcmod.ensure_group_call(client, message.chat.id)
    await _out(message, f"{'✅' if ok else '❌'} {info}")


@app.on_message(filters.command(["leavevc"], prefixes=P))
async def leavevc_cmd(client, message: Message):
    await _out(message, f"🚪 {await vcmod.stop(message.chat.id)}")


@app.on_message(filters.command(["musichelp", "mhelp"], prefixes=P))
async def musichelp_cmd(client, message: Message):
    key_state = "✅ set" if API_KEY else "not set → yt-dlp"
    await _out(
        message,
        "🎵 <b>Music</b>\n"
        f"<code>{P}play</code> name / yt link\n"
        f"<code>{P}vplay</code> <code>{P}cplay</code>\n"
        f"<code>{P}songsearch</code> <code>{P}stop</code> <code>{P}skip</code>\n"
        f"<code>{P}joinvc</code> <code>{P}leavevc</code> <code>{P}queue</code>\n\n"
        f"API URL: <code>{API_BASE}</code>\n"
        f"API Key: <code>{key_state}</code>",
    )
