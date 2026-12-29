"""
Sticker kang — reply photo/sticker/gif/video → your sticker pack.
.kang / .steal [emoji]
.sticker / .tosticker
"""
from __future__ import annotations

import os
import random
from pathlib import Path

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.raw import functions, types as raw_types

from bot.client import app
import config

P = config.COMMAND_PREFIX
TMP = Path(getattr(config, "DATA_DIR", Path("data"))) / "stickers"
TMP.mkdir(parents=True, exist_ok=True)


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


def _to_webp(src: str) -> str:
    from PIL import Image

    img = Image.open(src).convert("RGBA")
    img.thumbnail((512, 512), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    x = (512 - img.width) // 2
    y = (512 - img.height) // 2
    canvas.paste(img, (x, y), img)
    out = str(TMP / f"{random.randint(10**8, 10**9 - 1)}.webp")
    canvas.save(out, "WEBP", quality=90)
    return out


async def _prepare_sticker_file(client, message: Message):
    r = message.reply_to_message
    if not r:
        return None
    path = None
    if r.sticker:
        path = await client.download_media(r, file_name=str(TMP) + "/")
        if r.sticker.is_animated or r.sticker.is_video:
            return path, "application/x-tgsticker" if r.sticker.is_animated else "video/webm"
        if path and str(path).endswith(".webp"):
            return path, "image/webp"
        if path:
            return _to_webp(path), "image/webp"
    if r.photo:
        path = await client.download_media(r, file_name=str(TMP) + "/")
        return _to_webp(path), "image/webp"
    if r.animation:
        path = await client.download_media(r, file_name=str(TMP) + "/")
        try:
            return _to_webp(path), "image/webp"
        except Exception:
            return path, "image/gif"
    if r.video or r.video_note:
        path = await client.download_media(r, file_name=str(TMP) + "/")
        try:
            return _to_webp(path), "image/webp"
        except Exception:
            return path, "video/mp4"
    if r.document:
        mime = (r.document.mime_type or "").lower()
        path = await client.download_media(r, file_name=str(TMP) + "/")
        if "webp" in mime:
            return path, "image/webp"
        if mime.startswith("image/"):
            return _to_webp(path), "image/webp"
        return path, mime or "application/octet-stream"
    return None


async def _add_to_pack(client, user_id: int, file_path: str, emoji: str = "🌟") -> str:
    me = await client.get_me()
    short = "".join(c for c in f"yashi{user_id}" if c.isalnum()).lower()[:40] or f"pack{user_id}"

    file = await client.save_file(file_path)
    uploaded_media = await client.invoke(
        functions.messages.UploadMedia(
            peer=await client.resolve_peer("me"),
            media=raw_types.InputMediaUploadedDocument(
                file=file,
                mime_type="image/webp",
                attributes=[raw_types.DocumentAttributeFilename(file_name="sticker.webp")],
            ),
        )
    )
    document = uploaded_media.document
    input_doc = raw_types.InputDocument(
        id=document.id,
        access_hash=document.access_hash,
        file_reference=document.file_reference,
    )
    sticker = raw_types.InputStickerSetItem(document=input_doc, emoji=(emoji or "🌟")[:10])
    title = f"{me.first_name}'s Pack"[:64]

    try:
        await client.invoke(
            functions.stickers.AddStickerToSet(
                stickerset=raw_types.InputStickerSetShortName(short_name=short),
                sticker=sticker,
            )
        )
        return short
    except Exception:
        pass

    try:
        await client.invoke(
            functions.stickers.CreateStickerSet(
                user_id=await client.resolve_peer(user_id),
                title=title,
                short_name=short,
                stickers=[sticker],
            )
        )
        return short
    except Exception as e:
        short2 = short + str(random.randint(10, 99))
        await client.invoke(
            functions.stickers.CreateStickerSet(
                user_id=await client.resolve_peer(user_id),
                title=title,
                short_name=short2,
                stickers=[sticker],
            )
        )
        return short2


@app.on_message(filters.command(["kang", "steal"], prefixes=P))
async def kang_cmd(client, message: Message):
    r = message.reply_to_message
    if not r:
        await _out(message, f"🎨 Reply photo/sticker/gif/video + <code>{P}kang</code> [emoji]")
        return
    emoji = message.command[1] if len(message.command) > 1 else "🌟"
    status = await _out(message, "🎨 Kang…")
    try:
        prep = await _prepare_sticker_file(client, message)
        if not prep:
            await status.edit_text("❌ Reply photo / sticker / gif / video / image")
            return
        path, mime = prep
        me = await client.get_me()
        short = await _add_to_pack(client, me.id, path, emoji=emoji)
        link = f"https://t.me/addstickers/{short}"
        await status.edit_text(
            f"✅ Sticker pack me add ho gaya\n📦 <code>{short}</code>\n🔗 {link}\nEmoji: {emoji}"
        )
        try:
            os.remove(path)
        except Exception:
            pass
    except Exception as e:
        try:
            await status.edit_text(f"❌ Kang fail: <code>{type(e).__name__}: {e}</code>")
        except Exception:
            pass


@app.on_message(filters.command(["sticker", "tosticker"], prefixes=P))
async def sticker_cmd(client, message: Message):
    r = message.reply_to_message
    if not r or not (r.photo or r.document or r.sticker or r.animation or r.video):
        await _out(message, f"Reply media + <code>{P}sticker</code>")
        return
    status = await _out(message, "🧩 Converting…")
    try:
        prep = await _prepare_sticker_file(client, message)
        if not prep:
            await status.edit_text("❌ Convert fail")
            return
        path, mime = prep
        try:
            await message.reply_document(path, caption="🎨 sticker file")
        except Exception:
            pass
        me = await client.get_me()
        try:
            short = await _add_to_pack(client, me.id, path, emoji="✨")
            await status.edit_text(f"✅ Pack: https://t.me/addstickers/{short}")
        except Exception as e:
            await status.edit_text(f"⚠️ File ready, pack add fail: <code>{e}</code>")
        try:
            os.remove(path)
        except Exception:
            pass
    except Exception as e:
        await status.edit_text(f"❌ <code>{e}</code>")
