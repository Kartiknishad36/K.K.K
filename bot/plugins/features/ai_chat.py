"""AI Chat with simple per-user memory (OpenAI compatible)."""
from collections import defaultdict
from pyrogram import filters
from pyrogram.types import Message
from bot.client import app
import config

P = config.COMMAND_PREFIX
HISTORY: dict[int, list] = defaultdict(list)
MAX_TURNS = 12


async def _out(m, t):
    try:
        return await m.reply_text(t)
    except Exception:
        try:
            return await m.edit_text(t)
        except Exception:
            return None


async def _openai_chat(messages: list) -> str:
    key = getattr(config, "OPENAI_API_KEY", "") or ""
    if not key:
        return (
            "⚠️ OPENAI_API_KEY missing in .env\n"
            "Add key then use `.ai your question`"
        )
    try:
        import aiohttp
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": "gpt-4o-mini",
            "messages": messages,
            "max_tokens": 800,
            "temperature": 0.7,
        }
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=60) as r:
                data = await r.json()
                if r.status != 200:
                    return f"❌ API error: {data.get('error', data)}"
                return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"❌ {type(e).__name__}: {e}"


@app.on_message(filters.command(["ai", "ask", "gpt"], prefixes=P))
async def ai_cmd(client, message: Message):
    q = ""
    if message.reply_to_message and (message.reply_to_message.text or message.reply_to_message.caption):
        q = message.reply_to_message.text or message.reply_to_message.caption or ""
    parts = (message.text or "").split(None, 1)
    if len(parts) > 1:
        q = parts[1] if not q else f"{q}\n\n{parts[1]}"
    if not q.strip():
        await _out(message, f"Usage: <code>{P}ai your question</code>\nOr reply to a message.")
        return
    uid = message.from_user.id if message.from_user else message.chat.id
    hist = HISTORY[uid]
    hist.append({"role": "user", "content": q[:2000]})
    hist[:] = hist[-MAX_TURNS:]
    system = {
        "role": "system",
        "content": "You are a helpful assistant inside a Telegram userbot. Be concise and clear.",
    }
    wait = await _out(message, "🤖 Thinking...")
    reply = await _openai_chat([system] + hist)
    hist.append({"role": "assistant", "content": reply[:2000]})
    text = f"🤖 <b>AI</b>\n\n{reply}"
    if wait:
        try:
            await wait.edit_text(text)
            return
        except Exception:
            pass
    await _out(message, text)


@app.on_message(filters.command(["aiclear", "clearmemory"], prefixes=P))
async def aiclear_cmd(client, message: Message):
    uid = message.from_user.id if message.from_user else message.chat.id
    HISTORY.pop(uid, None)
    await _out(message, "✅ AI memory cleared for you.")
