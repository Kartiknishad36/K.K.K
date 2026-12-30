<div align="center">

# ⚡ K.K.K UserBot

### Powerful Pyrogram UserBot · Fixed Handlers · Session String Ready

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3000&pause=800&color=00E5FF&center=true&vCenter=true&multiline=true&repeat=true&width=520&height=80&lines=K.K.K+UserBot+%C2%B7+Pyrogram;Tagall+%C2%B7+Admin+%C2%B7+AI+%C2%B7+Fun;Session+String+%C2%B7+Cloud+Ready" alt="typing" />

<br/>

<!-- K.K.K UserBot Photo / Avatar -->
<img src="https://avatars.githubusercontent.com/u/164469009?v=4" alt="K.K.K UserBot" width="180" style="border-radius: 50%; border: 4px solid #00E5FF;"/>

<br/><br/>

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pyrogram](https://img.shields.io/badge/Pyrogram-2.x-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Optional-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![Railway](https://img.shields.io/badge/Railway-Ready-0B0D0E?style=for-the-badge&logo=railway&logoColor=white)
![License](https://img.shields.io/badge/License-Other-FF2D55?style=for-the-badge)

[![GitHub stars](https://img.shields.io/github/stars/Kartiknishad36/K.K.K?style=social)](https://github.com/Kartiknishad36/K.K.K)
[![GitHub forks](https://img.shields.io/github/forks/Kartiknishad36/K.K.K?style=social)](https://github.com/Kartiknishad36/K.K.K)
[![GitHub issues](https://img.shields.io/github/issues/Kartiknishad36/K.K.K?style=social)](https://github.com/Kartiknishad36/K.K.K/issues)

---

### 🚀 One-Click Deploy (All Buttons)

| Platform | Button / Link |
|:--------:|:-------------|
| **Railway** | [![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new) · [railway.app](https://railway.app) |
| **Render** | [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy) · [dashboard.render.com](https://dashboard.render.com/) |
| **Heroku** | [![Deploy to Heroku](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy?template=https://github.com/Kartiknishad36/K.K.K) · [dashboard.heroku.com](https://dashboard.heroku.com/) |
| **Koyeb** | [![Deploy to Koyeb](https://www.koyeb.com/static/images/deploy/button.svg)](https://app.koyeb.com/deploy) · [app.koyeb.com](https://app.koyeb.com/) |
| **Fly.io** | [fly.io/docs](https://fly.io/docs/hands-on/launch-app/) · [fly.io/dashboard](https://fly.io/dashboard) |
| **Docker** | `docker build -t kkk-userbot . && docker run -d --env-file .env kkk-userbot` |
| **VPS** | Any Python 24/7 host (screen / systemd / tmux) |
| **Replit** | [replit.com](https://replit.com/) · Import this GitHub repo |
| **GitHub Codespaces** | [github.com/codespaces](https://github.com/codespaces) |

> **Best for this UserBot:** **Railway** · **Render (Background Worker)** · **Koyeb** · **VPS**  
> Needs always-on worker (not serverless). Use `SESSION_STRING` for cloud deploys.

</div>

---

## ✨ Features

- **Fixed handlers** — all critical handlers on `@app.on_message`
- **Session String** support for easy cloud deploy
- **Tagall** — full member list + `.tagallstop`
- **Admin tools** — ban, mute, promote, etc.
- **AI Chat** — `.ai` / `.ask` / `.gpt` (OpenAI)
- **AFK**, Anti-spam, Anti-link, Auto-delete
- **Profile clone** — `.pclone`
- **Force Sub**, Raid protect, Panic mode
- **XP / Level system**, Leaderboard
- **OCR + Translate**, Bookmarks, Notes
- Many more fun & utility plugins

Prefix: **`.`** — try `.help` `.ping` `.tagall`

---

## 🔐 Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env → API_ID, API_HASH, OWNER_ID, SESSION_STRING
python main.py
```

### Session String generate karo:

```python
from pyrogram import Client
api_id = int(input("API_ID: "))
api_hash = input("API_HASH: ")
with Client("gen", api_id=api_id, api_hash=api_hash, in_memory=True) as app:
    print(app.export_session_string())
```

### Required Env Vars

| Variable | Required |
|----------|----------|
| `API_ID` | Yes |
| `API_HASH` | Yes |
| `OWNER_ID` | Yes |
| `SESSION_STRING` | Yes (for cloud) |
| `OPENAI_API_KEY` | Optional (for AI) |
| `MONGO_URL` | Optional |

---

## 🛠 Local Run

```bash
git clone https://github.com/Kartiknishad36/K.K.K.git
cd K.K.K
pip install -r requirements.txt
cp .env.example .env
# fill .env
python main.py
```

## 🐳 Docker

```bash
docker build -t kkk-userbot .
docker run -d --env-file .env --name kkk kkk-userbot
```

---

## 📁 Structure

```
bot/
  client.py
  plugins/          # main plugins (admin, afk, ai, tagall…)
  plugins/features/ # extra power features
  helpers/
  database/
Dockerfile
Procfile
requirements.txt
.env.example
```

---

## 🔧 Fixes included

- All critical handlers on `@app.on_message` (not class `@Client`)
- `fun.py` imports fixed (`bot.client`)
- Enums for chat type / admin status
- Tagall: full member list + `.tagallstop`
- Profile clone: `.pclone` (no clash with message `.clone`)
- `SESSION_STRING` for cloud deploys

---

<div align="center">

### ⚡ K.K.K UserBot · Ready to Deploy

<img src="https://img.shields.io/badge/Status-Online%20Ready-00C853?style=for-the-badge" />
<img src="https://img.shields.io/badge/Pyrogram-2.x-26A5E4?style=for-the-badge" />
<img src="https://img.shields.io/badge/Session-String%20Ready-FF6D00?style=for-the-badge" />

**Star ⭐ the repo if it helps you**

</div>
