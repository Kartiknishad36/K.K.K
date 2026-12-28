"""OCR + Translate helpers (optional deps)."""
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


@app.on_message(filters.command(["tr", "translate"], prefixes=P))
async def tr_cmd(client, message: Message):
    text = ""
    lang = "en"
    args = (message.text or "").split(None, 2)
    if message.reply_to_message:
        text = message.reply_to_message.text or message.reply_to_message.caption or ""
        if len(args) > 1:
            lang = args[1]
    elif len(args) >= 3:
        lang = args[1]
        text = args[2]
    elif len(args) == 2:
        text = args[1]
    if not text:
        await _out(message, f"Usage: <code>{P}tr hi hello</code> or reply + <code>{P}tr hi</code>")
        return
    try:
        from deep_translator import GoogleTranslator
        out = GoogleTranslator(source="auto", target=lang).translate(text[:4000])
        await _out(message, f"🌐 <b>{lang}</b>\n{out}")
    except Exception as e:
        await _out(message, f"❌ Install deep-translator or check lang code: {e}")


@app.on_message(filters.command(["ocr"], prefixes=P))
async def ocr_cmd(client, message: Message):
    target = message.reply_to_message
    if not target or not (target.photo or target.sticker or target.document):
        await _out(message, f"Reply to an image with <code>{P}ocr</code>")
        return
    path = await client.download_media(target)
    if not path:
        await _out(message, "❌ Download failed")
        return
    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(path))
        await _out(message, f"🔍 <b>OCR</b>\n{text.strip() or '(no text found)'}")
    except Exception as e:
        await _out(
            message,
            f"⚠️ OCR needs `pytesseract` + system tesseract.\n<code>{e}</code>",
        )
