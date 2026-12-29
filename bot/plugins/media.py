"""
Media download — reply media / URL / batch.
.dl .download .savemedia .mediainfo .batchdl .getthumb
"""
from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path

from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
import config

P = config.COMMAND_PREFIX
DL_DIR = Path(getattr(config, "DATA_DIR", Path("data"))) / "downloads"
DL_DIR.mkdir(parents=True, exist_ok=True)
URL_RE = re.compile(r"https?://\S+", re.I)


async def _out(message, text):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


def _kind(m: Message) -> str:
    for k in ("photo", "video", "animation", "audio", "voice", "document", "sticker", "video_note"):
        if getattr(m, k, None):
            return k
    return "media"


def _has_media(m: Message) -> bool:
    return bool(
        m
        and (
            m.media
            or m.photo
            or m.video
            or m.animation
            or m.audio
            or m.voice
            or m.document
            or m.sticker
            or m.video_note
        )
    )


async def _download_message_media(client, m: Message):
    if not _has_media(m):
        return None
    name = None
    if m.document and m.document.file_name:
        name = m.document.file_name
    elif m.audio and m.audio.file_name:
        name = m.audio.file_name
    elif m.video and m.video.file_name:
        name = m.video.file_name
    dest = str(DL_DIR / (name or f"{m.id}_{_kind(m)}"))
    return await client.download_media(m, file_name=dest)


def _download_url_sync(url: str) -> str:
    out_tmpl = str(DL_DIR / "%(title).80s.%(ext)s")
    try:
        import yt_dlp

        opts = {
            "outtmpl": out_tmpl,
            "quiet": True,
            "noplaylist": True,
            "nocheckcertificate": True,
            "geo_bypass": True,
            "retries": 3,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            path = ydl.prepare_filename(info)
            if path and os.path.exists(path):
                return path
            base = path.rsplit(".", 1)[0] if path else ""
            for ext in ("mp4", "webm", "mkv", "mp3", "m4a", "opus"):
                p2 = f"{base}.{ext}"
                if p2 and os.path.exists(p2):
                    return p2
    except Exception:
        pass
    import urllib.request

    name = url.split("?")[0].rstrip("/").split("/")[-1] or "file.bin"
    if "." not in name:
        name += ".bin"
    path = str(DL_DIR / name[:100])
    urllib.request.urlretrieve(url, path)
    return path


@app.on_message(filters.command(["mediainfo", "minfo"], prefixes=P))
async def mediainfo_cmd(client, message: Message):
    r = message.reply_to_message
    if not r or not _has_media(r):
        await _out(message, f"📎 Reply media + <code>{P}mediainfo</code>")
        return
    lines = [
        "╔══ 🎞 <b>MEDIA INFO</b> ══╗",
        f"• Type: <b>{_kind(r)}</b>",
        f"• Msg: <code>{r.id}</code>",
    ]
    if r.video:
        lines += [
            f"• Duration: {r.video.duration}s",
            f"• Size: {r.video.file_size}",
            f"• Res: {r.video.width}x{r.video.height}",
        ]
    if r.document:
        lines += [f"• File: {r.document.file_name}", f"• Size: {r.document.file_size}"]
    if r.photo:
        lines += [f"• W×H: {r.photo.width}×{r.photo.height}"]
    if r.audio:
        lines += [
            f"• Title: {r.audio.title}",
            f"• Duration: {r.audio.duration}s",
            f"• Size: {r.audio.file_size}",
        ]
    if r.animation:
        lines += [f"• GIF size: {r.animation.file_size}"]
    if r.sticker:
        lines += [f"• Emoji: {r.sticker.emoji}", f"• Animated: {r.sticker.is_animated}"]
    lines.append("└─ END")
    await _out(message, "\n".join(lines))


@app.on_message(filters.command(["dl", "download"], prefixes=P))
async def dl_cmd(client, message: Message):
    url = None
    if message.command and len(message.command) > 1:
        arg = message.text.split(None, 1)[1].strip()
        m = URL_RE.search(arg)
        if m:
            url = m.group(0).rstrip(")>.,]")
    if not url and message.reply_to_message:
        text = message.reply_to_message.text or message.reply_to_message.caption or ""
        m = URL_RE.search(text)
        if m:
            url = m.group(0).rstrip(")>.,]")

    if url:
        status = await _out(message, f"⬇️ URL download…\n<code>{url[:80]}</code>")
        try:
            path = await asyncio.to_thread(_download_url_sync, url)
            size = os.path.getsize(path) if path and os.path.exists(path) else 0
            try:
                await client.send_document(
                    message.chat.id,
                    path,
                    caption=f"✅ Downloaded\n📦 {size} bytes",
                    reply_to_message_id=message.id,
                )
                if status:
                    await status.delete()
            except Exception:
                if status:
                    await status.edit_text(f"✅ <code>{path}</code>\n📦 {size} bytes")
        except Exception as e:
            if status:
                await status.edit_text(f"❌ <code>{type(e).__name__}: {e}</code>")
        return

    r = message.reply_to_message
    if not r or not _has_media(r):
        await _out(
            message,
            f"╔══ 📥 <b>DOWNLOAD</b> ══╗\n"
            f"• Reply media + <code>{P}dl</code>\n"
            f"• <code>{P}dl https://...</code>\n"
            f"• <code>{P}savemedia</code> → Saved Messages\n"
            f"• <code>{P}batchdl 5</code>\n"
            f"╚══════════════════╝",
        )
        return

    status = await _out(message, f"⬇️ Downloading <b>{_kind(r)}</b>…")
    try:
        path = await _download_message_media(client, r)
        size = os.path.getsize(path) if path and os.path.exists(path) else 0
        try:
            if r.photo:
                await message.reply_photo(path, caption=f"✅ {_kind(r)} · {size}b")
            elif r.video or r.animation:
                await message.reply_video(path, caption=f"✅ {_kind(r)} · {size}b")
            elif r.audio or r.voice:
                await message.reply_audio(path, caption=f"✅ {_kind(r)} · {size}b")
            else:
                await message.reply_document(path, caption=f"✅ {_kind(r)} · {size}b")
            if status:
                await status.delete()
        except Exception:
            if status:
                await status.edit_text(f"✅ <code>{path}</code>\n📦 {size} bytes")
    except Exception as e:
        if status:
            await status.edit_text(f"❌ <code>{e}</code>")


@app.on_message(filters.command(["savemedia", "smdl"], prefixes=P))
async def savemedia_cmd(client, message: Message):
    r = message.reply_to_message
    if not r or not _has_media(r):
        await _out(message, f"Reply media + <code>{P}savemedia</code>")
        return
    status = await _out(message, "💾 Saving to Saved Messages…")
    try:
        path = await _download_message_media(client, r)
        await client.send_document("me", path, caption=f"📥 {_kind(r)} from {message.chat.id}")
        if status:
            await status.edit_text("✅ Saved Messages me bhej diya")
    except Exception as e:
        if status:
            await status.edit_text(f"❌ <code>{e}</code>")


@app.on_message(filters.command(["getthumb", "thumb"], prefixes=P))
async def getthumb_cmd(client, message: Message):
    r = message.reply_to_message
    if not r:
        await _out(message, "Reply video / document")
        return
    thumb = None
    if r.video and r.video.thumbs:
        thumb = r.video.thumbs[-1]
    elif r.document and r.document.thumbs:
        thumb = r.document.thumbs[-1]
    elif r.animation and r.animation.thumbs:
        thumb = r.animation.thumbs[-1]
    if not thumb:
        await _out(message, "Is media me thumbnail nahi")
        return
    path = await client.download_media(thumb.file_id, file_name=str(DL_DIR / "thumb.jpg"))
    await message.reply_photo(path, caption="🖼 Thumb")


@app.on_message(filters.command(["batchdl"], prefixes=P))
async def batchdl_cmd(client, message: Message):
    n = 5
    if len(message.command) > 1 and message.command[1].isdigit():
        n = min(int(message.command[1]), 25)
    status = await _out(message, f"📥 Batch download {n}…")
    got = 0
    async for m in client.get_chat_history(message.chat.id, limit=100):
        if got >= n:
            break
        if not _has_media(m):
            continue
        try:
            await _download_message_media(client, m)
            got += 1
        except Exception:
            pass
        await asyncio.sleep(0.25)
    if status:
        await status.edit_text(f"✅ {got} files → <code>{DL_DIR}</code>")
