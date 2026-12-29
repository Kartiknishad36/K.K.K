"""Music — Group VC only. No audio file to group chat."""
from __future__ import annotations
import asyncio, os, re
from pathlib import Path
from pyrogram import filters
from pyrogram.types import Message
from pyrogram.enums import ChatType
from bot.client import app
from bot.helpers import vc as vcmod
import config

P = config.COMMAND_PREFIX
DOWNLOAD_DIR = Path(getattr(config, "DATA_DIR", Path("data"))) / "music"
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
YT_ID_RE = re.compile(r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([\w-]{6,})")
URL_RE = re.compile(r"https?://\S+")

async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None

def _query(message):
    if message.command and len(message.command) > 1:
        return message.text.split(None, 1)[1].strip()
    r = message.reply_to_message
    if r:
        text = r.text or r.caption or ""
        m = URL_RE.search(text)
        if m:
            return m.group(0)
        return text.strip()
    return ""

async def yt_search(q):
    try:
        from youtube_search import YoutubeSearch
        items = YoutubeSearch(q, max_results=1).to_dict()
        if items:
            it = items[0]
            vid = it.get("id") or ""
            return {"id": vid, "title": it.get("title") or "Track", "url": f"https://www.youtube.com/watch?v={vid}", "duration": it.get("duration") or "?"}
    except Exception:
        pass
    return None

async def resolve_track(q):
    if not q:
        return None
    m = YT_ID_RE.search(q)
    if m:
        vid = m.group(1)
        return {"id": vid, "title": f"YT {vid}", "url": f"https://www.youtube.com/watch?v={vid}", "duration": "?"}
    if q.startswith("http"):
        return {"id": q, "title": q[:50], "url": q, "duration": "?"}
    return await yt_search(q)

async def ytdlp_dl(url):
    try:
        import yt_dlp
    except ImportError:
        return None
    outtmpl = str(DOWNLOAD_DIR / "%(id)s.%(ext)s")
    def _run():
        opts = {"format": "bestaudio[ext=m4a]/bestaudio/best", "outtmpl": outtmpl, "quiet": True, "noplaylist": True, "nocheckcertificate": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            vid = (info or {}).get("id") or "x"
            for ext in ("m4a", "webm", "mp3", "opus"):
                p = DOWNLOAD_DIR / f"{vid}.{ext}"
                if p.exists() and p.stat().st_size > 1000:
                    return p
        return None
    try:
        return await asyncio.wait_for(asyncio.to_thread(_run), timeout=120)
    except Exception:
        return None

async def _play_flow(client, message, video=False):
    q = _query(message)
    if not q:
        await _out(message, f"Music: <code>{P}play song/link</code> — group VC only")
        return
    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        await _out(message, "Only in group VC")
        return
    status = await _out(message, f"Searching... {q[:60]}")
    asyncio.create_task(vcmod.ensure_group_call(client, message.chat.id))
    track = await resolve_track(q)
    if not track:
        await status.edit_text("Not found")
        return
    title = track.get("title") or "Track"
    await status.edit_text(f"Downloading {title[:50]}")
    path = await ytdlp_dl(track["url"])
    if not path:
        await status.edit_text("Download fail (yt-dlp/ffmpeg)")
        return
    await status.edit_text(f"VC join + play {title[:40]}")
    ok, info = await vcmod.play_file(client, message.chat.id, path, title=title, video=video)
    await status.edit_text(f"<b>{title}</b> | VC: {'Playing' if ok else info}")

@app.on_message(filters.command(["play", "song"], prefixes=P))
async def play_cmd(client, message: Message):
    await _play_flow(client, message, video=False)

@app.on_message(filters.command(["vplay"], prefixes=P))
async def vplay_cmd(client, message: Message):
    await _play_flow(client, message, video=True)

@app.on_message(filters.command(["cplay", "cvplay"], prefixes=P))
async def cplay_cmd(client, message: Message):
    await _play_flow(client, message, video=False)

@app.on_message(filters.command(["stop"], prefixes=P))
async def stop_cmd(client, message: Message):
    await _out(message, await vcmod.stop(message.chat.id))

@app.on_message(filters.command(["skip"], prefixes=P))
async def skip_cmd(client, message: Message):
    await _out(message, await vcmod.skip(message.chat.id))

@app.on_message(filters.command(["pause"], prefixes=P))
async def pause_cmd(client, message: Message):
    await _out(message, await vcmod.pause(message.chat.id))

@app.on_message(filters.command(["resume"], prefixes=P))
async def resume_cmd(client, message: Message):
    await _out(message, await vcmod.resume(message.chat.id))

@app.on_message(filters.command(["queue", "q"], prefixes=P))
async def queue_cmd(client, message: Message):
    q = vcmod.QUEUES.get(message.chat.id) or []
    await _out(message, "empty" if not q else " | ".join(f"{i}. {x.get('title')}" for i, x in enumerate(q[:10], 1)))

@app.on_message(filters.command(["joinvc"], prefixes=P))
async def joinvc_cmd(client, message: Message):
    ok, info = await vcmod.ensure_group_call(client, message.chat.id)
    await _out(message, info)

@app.on_message(filters.command(["leavevc"], prefixes=P))
async def leavevc_cmd(client, message: Message):
    await _out(message, await vcmod.stop(message.chat.id))

@app.on_message(filters.command(["musichelp", "mhelp"], prefixes=P))
async def musichelp_cmd(client, message: Message):
    await _out(message, f"VC only: {P}play {P}vplay {P}stop {P}skip {P}joinvc — needs ffmpeg")
