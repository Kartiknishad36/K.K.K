# K.K.K — New Power Features (added)

Prefix: `.` (or your `COMMAND_PREFIX`)

## Commands

| Command | Description |
|---------|-------------|
| `.antidel` / `.antidelete` | Toggle anti-delete logger (owner). Deleted msgs → Saved Messages |
| `.ai` / `.ask` / `.gpt` | AI chat with per-user memory (needs `OPENAI_API_KEY`) |
| `.aiclear` | Clear your AI memory |
| `.fsub @channel` | Force subscribe for group commands |
| `.fsub off` | Disable force subscribe |
| `.panic on\|off` | Emergency mode — clear caches, alert |
| `.rank` / `.level` / `.xp` | Show XP level (reply for other user) |
| `.top` / `.leaderboard` | Top 10 XP in chat |
| `.raid on\|off` | Raid / mass-join protect |
| `.raid 10 15` | Custom: 10 joins / 15 seconds |
| `.sessions` | List sessions (owner) |
| `.noweb` | Terminate other sessions if API allows |
| `.tr <lang> text` | Translate (deep-translator) |
| `.ocr` | OCR on replied image (needs tesseract) |
| `.unote text` | Save note on replied user |
| `.getunote` | Read note on replied user |
| `.bookmark` | Save message/link for later |
| `.bookmarks` | List bookmarks |
| `.clearbookmarks` | Clear bookmarks |
| `.health` | Account health snapshot |

## Setup

```env
OPENAI_API_KEY=sk-...   # for .ai
```

Optional:
```bash
pip install deep-translator aiohttp pillow pytesseract
# system: tesseract-ocr
```

## Notes

- Features auto-load from `bot/plugins/features/`
- In-memory state resets on restart (except when you wire DB)
- Owner-only where marked
- Use responsibly — respect Telegram ToS
