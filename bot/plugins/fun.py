"""Fun animations + DOT ASCII arts (K.K.K)

Classic fun: .cat .rose .moon .heart .hacker ...
Dot arts:   .teddy .dog .roti .dotcat .birdie ...
Help:       .funhelp
"""
from __future__ import annotations

import asyncio

from pyrogram import filters
from pyrogram.types import Message
from pyrogram.errors import FloodWait

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."
PREFIXES = [P, "!"] if P != "!" else [P, "."]


def _cmd(*names):
    return filters.command(list(names), prefixes=PREFIXES)


async def _reply(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


# ---------- animations ----------
CAT_ANIMATION = [
    "🐈",
    "🐈\nWalking...",
    "╱|、\n( .. )\n |、˜〵\nじしˍ,)ノ",
    "╱|、\n( > < )\n |、˜〵\nじしˍ,)ノ",
    "╱|、\n(˚ˎ 。7\n |、˜〵\nじしˍ,)ノ",
    "╱|、\n(˚ˎ 。7  < Meow!\n |、˜〵\nじしˍ,)ノ",
]
FLOWER_BLOOM = ["🌱", "🌿\n🌿\n🌿", "🌷\n🌷\n🌷", "🌹\n🌹\n🌹"]

ROSE_ART = r"""
            @}}
           {@@}
          {@@@@}
         {@@@@@@}
          |||||
          |||||
"""
HACKER_ART = r"""
   .---.
  /     \
 | () () |
  \  ^  /
   |||||
  HACKED
"""
ERROR_ART = r"""
  +---------+
  |  ERROR  |
  |   #404  |
  +---------+
"""
FUCK_ART = r"""
     |
    /\
   |  |
   |  |
  /----\
"""
BUTTERFLY_ART = r"""
  \  /  /  /
   \/  \/
   /\  /\
  /  \/  \
"""
YOURMOM_ART = r"""
   .----.
  / mom  \
 |  ???   |
  \______/
"""
MYSON_ART = r"""
  (\__/)
  (•ㅅ•)
  /  >
 me + son
"""
MOON_PHASES = [
    "🌑  New Moon...",
    "🌒  Waxing Crescent...",
    "🌓  First Quarter...",
    "🌔  Waxing Gibbous...",
    "🌕  Full Moon rising...",
    "✨ Stars appear...",
]
MOON_ART = r"""
      .        *
   *    .---.     .
      .'     '.
     (  moon   )
      '.___.'
    *         .
"""
HEART_BUILD = [
    "❤️",
    "  ❤️\n❤️  ❤️",
    "   ❤️\n ❤️  ❤️\n❤️    ❤️",
    "    **  **\n  ********\n   ******\n    ****\n     **",
]
HEART_ART = r"""
     ******       ******
   **      **   **      **
 **          ***          **
**                          **
 **                        **
  **                      **
    **                  **
      **              **
        **          **
          **      **
            **  **
              **
"""
OK_ART = r"""
  ___  _  __
 / _ \| |/ /
| |_| |   <
 \___/|_|\_\
"""
VIP_ART = r"""
 __     _____ _____
 \ \   / /_ _|  _ \
  \ \ / / | || |_) |
   \ V /  | ||  __/
    \_/  |___|_|
"""
BOSS_ART = r"""
 ____   ___  ____ ____
| __ ) / _ \/ ___/ ___|
|  _ \| | | \___ \___ \
| |_) | |_| |___) |__) |
|____/ \___/|____/____/
"""
PRO_ART = r"""
 ____  ____   ___
|  _ \|  _ \ / _ \
| |_) | |_) | | | |
|  __/|  _ <| |_| |
|_|   |_| \_\___/
"""
KING_ART = r"""
 _  _____ _   _  ____
| |/ /_ _| \ | |/ ___|
| ' / | ||  \| | |  _
| . \ | || |\  | |_| |
|_|\_\___|_| \_|\____|
"""
YASHIKA_ART = r"""
__   __        _     _ _
\ \ / /_ _ ___| |__ (_) | ____ _
 \ V / _` / __| '_ \| | |/ / _` |
  | | (_| \__ \ | | | |   < (_| |
  |_|\__,_|___/_| |_|_|_|\_\__,_|
"""
WIN_ART = r"""
\ \      / (_)_ __
 \ \ /\ / /| | '_ \
  \ V  V / | | | | |
   \_/\_/  |_|_| |_|
"""
GG_ART = r"""
  ____  ____
 / ___/ ___|
| |  _| |  _
| |_| | |_|
 \____|\____|
"""
HI_ART = r"""
 _   _ ___
| | | |_ _|
| |_| || |
|  _  || |
|_| |_|___|
"""
BYE_ART = r"""
 ____  __   __ _____
| __ )/ / /\ \ | ____|
|  _ \\ \/  \/ /|  _|
| |_) \  /\  / | |___
|____/ \/  \/  |_____|
"""

# ---------- DOT ARTS (classic . char style) ----------
TEDDY_ART = r"""
     .--.   .--.
    (    '.'    )
     '--'   '--'
       .-----.
      /  o o  \
     |  \___/  |
      \  ___  /
       '-----'
         | |
        /   \
       TEDDY
"""
DOG_ART = r"""
      /\   /\
     /  \_/  \
    (  o   o  )
     \  \_/  /
      '.   .'
      /|` `'|\
     (_|   |_)
        DOG
"""
ROTI_ART = r"""
      .------.
    .'        '.
   /   *  *  *  \
  |  *   ROTI *  |
   \  *  *  *  /
    '.________.'
"""
DOTCAT_ART = r"""
     /\_/\
    (  .  )
     > ^ <
    /|   |\
   (_|   |_)
     DOT CAT
"""
BIRDIE_ART = r"""
       \\.
      ( o>
   \\_//)
    \_/ )
     _|_
    BIRD
"""
FISHY_ART = r"""
    ><(((('>
     FISHY
"""
RABBIT_ART = r"""
     (\\_/)
     ( . .)
     (  ")")
     RABBIT
"""
PANDA_ART = r"""
     .--.  .--.
    (  o \/ o  )
     \   ..   /
      '.____.'
       PANDA
"""
FROGGY_ART = r"""
      @...@
     (-----)
    ( >___< )
    ^^     ^^
      FROG
"""
PIGGY_ART = r"""
      ^...^
     / o o \
    (   ^   )
     '.___.'
       PIG
"""
COFFEE_ART = r"""
      )  (
     (    )
    ........
    |      |]
    |coffee|
    |______|
"""
PIZZA_ART = r"""
       /\
      /..\
     /....\
    /_PIZZ_\
"""
STAR_ART = r"""
        .
       .*.
      .***.
     .*****.
      .***.
       .*.
        .
"""
SUN_ART = r"""
     \ | /
    -  o  -
     / | \
       SUN
"""
HOUSE_ART = r"""
       /\
      /  \
     /....\
    | .  . |
    |  __  |
    | |  | |
"""
TREE_ART = r"""
       .
      ...
     .....
    .......
       |
       |
      TREE
"""
CAR_ART = r"""
      ______
     /|_||_\`.__
    (  _    _  _\
    =`-(_)--(_)-'
        CAR
"""
ROCKET_ART = r"""
        /\
       /  \
       |  |
       |..|
      /|/\|\
     /_||||_\
      ROCKET
"""


async def smart_edit(message: Message, text: str, sleep_time: float = 0.5):
    try:
        await message.edit_text(text)
        await asyncio.sleep(sleep_time)
    except FloodWait as e:
        if e.value < 8:
            await asyncio.sleep(e.value)
            try:
                await message.edit_text(text)
                await asyncio.sleep(sleep_time)
            except Exception:
                pass
    except Exception:
        pass


async def draw_art(
    message: Message,
    art_var: str,
    header: str = "",
    footer: str = "",
    chunk_size: int = 6,
):
    lines = art_var.strip("\n").split("\n")
    current = ""
    for i, line in enumerate(lines):
        current += line + "\n"
        if (i + 1) % chunk_size == 0 or i == len(lines) - 1:
            if header:
                display = f"<b>{header}</b>\n<code>{current}</code>"
            else:
                display = f"<code>{current}</code>"
            if i == len(lines) - 1 and footer:
                display += f"\n\n<b>{footer}</b>"
            await smart_edit(message, display, 0.4)


async def show_dot(message: Message, art: str, title: str):
    m = await _reply(message, f"🎨 <b>{title}</b>...")
    if not m:
        return
    await draw_art(m, art, footer=f"✨ {title}")


# ---------- classic commands ----------
@app.on_message(_cmd("cat"), group=-8)
async def cat_cmd(client, message: Message):
    m = await _reply(message, "🐈")
    if not m:
        return
    for frame in CAT_ANIMATION:
        await smart_edit(m, f"<code>{frame}</code>", 0.4)


@app.on_message(_cmd("rose"), group=-8)
async def rose_cmd(client, message: Message):
    m = await _reply(message, "🌱")
    if not m:
        return
    for frame in FLOWER_BLOOM:
        await smart_edit(m, f"<code>{frame}</code>", 0.5)
    await draw_art(m, ROSE_ART, footer="🌹 FOR YOU!")


@app.on_message(_cmd("hacker", "hack"), group=-8)
async def hacker_cmd(client, message: Message):
    m = await _reply(message, "💻 Hacking...")
    if m:
        await draw_art(m, HACKER_ART, footer="💻 SYSTEM HACKED!")


@app.on_message(_cmd("error"), group=-8)
async def error_cmd(client, message: Message):
    m = await _reply(message, "⚠️ CRASH...")
    if m:
        await draw_art(m, ERROR_ART, footer="⚠️ FATAL ERROR")


@app.on_message(_cmd("fuck"), group=-8)
async def fuck_cmd(client, message: Message):
    m = await _reply(message, "🖕...")
    if m:
        await draw_art(m, FUCK_ART, footer="🖕")


@app.on_message(_cmd("butterfly"), group=-8)
async def butterfly_cmd(client, message: Message):
    m = await _reply(message, "🦋...")
    if m:
        await draw_art(m, BUTTERFLY_ART, footer="🦋 Fly High!")


@app.on_message(_cmd("love"), group=-8)
async def love_cmd(client, message: Message):
    frames = [
        "❤️🧡💛💚💙💜",
        "🧡💛💚💙💜❤️",
        "💛💚💙💜❤️🧡",
        "💚💙💜❤️🧡💛",
        "💙💜❤️🧡💛💚",
        "💜❤️🧡💛💚💙",
        "<b>I LOVE YOU ❤️</b>",
    ]
    m = await _reply(message, "❤️")
    if not m:
        return
    for frame in frames:
        await smart_edit(m, frame, 0.45)


@app.on_message(_cmd("moon", "chand"), group=-8)
async def moon_cmd(client, message: Message):
    m = await _reply(message, "🌑")
    if not m:
        return
    for frame in MOON_PHASES:
        await smart_edit(m, frame, 0.45)
    await draw_art(m, MOON_ART, header="🌕 NIGHT", footer="✨ Good night")


@app.on_message(_cmd("heart", "heartart"), group=-8)
async def heartart_cmd(client, message: Message):
    m = await _reply(message, "❤️")
    if not m:
        return
    for frame in HEART_BUILD:
        await smart_edit(m, f"<code>{frame}</code>", 0.4)
    await draw_art(m, HEART_ART, footer="❤️ FOR YOU")


@app.on_message(_cmd("yourmom"), group=-8)
async def yourmom_cmd(client, message: Message):
    m = await _reply(message, "...")
    if m:
        await draw_art(m, YOURMOM_ART, footer="...")


@app.on_message(_cmd("myson"), group=-8)
async def myson_cmd(client, message: Message):
    m = await _reply(message, "🐰...")
    if m:
        await draw_art(m, MYSON_ART, footer="🐰 Me & My Son")


@app.on_message(_cmd("ok"), group=-8)
async def ok_cmd(client, message: Message):
    m = await _reply(message, "✅")
    if m:
        await draw_art(m, OK_ART, footer="✅ OK")


@app.on_message(_cmd("vip"), group=-8)
async def vip_cmd(client, message: Message):
    m = await _reply(message, "💎")
    if m:
        await draw_art(m, VIP_ART, footer="💎 VIP")


@app.on_message(_cmd("boss"), group=-8)
async def boss_cmd(client, message: Message):
    m = await _reply(message, "👑")
    if m:
        await draw_art(m, BOSS_ART, footer="👑 BOSS")


@app.on_message(_cmd("pro"), group=-8)
async def pro_cmd(client, message: Message):
    m = await _reply(message, "⚡")
    if m:
        await draw_art(m, PRO_ART, footer="⚡ PRO")


@app.on_message(_cmd("king"), group=-8)
async def king_cmd(client, message: Message):
    m = await _reply(message, "👑")
    if m:
        await draw_art(m, KING_ART, footer="👑 KING")


@app.on_message(_cmd("yashika"), group=-8)
async def yashika_cmd(client, message: Message):
    m = await _reply(message, "✨")
    if m:
        await draw_art(m, YASHIKA_ART, footer="✨ YASHIKA")


@app.on_message(_cmd("win"), group=-8)
async def win_cmd(client, message: Message):
    m = await _reply(message, "🏆")
    if m:
        await draw_art(m, WIN_ART, footer="🏆 WIN")


@app.on_message(_cmd("gg"), group=-8)
async def gg_cmd(client, message: Message):
    m = await _reply(message, "🔥")
    if m:
        await draw_art(m, GG_ART, footer="🔥 GG")


@app.on_message(_cmd("hi"), group=-8)
async def hi_cmd(client, message: Message):
    m = await _reply(message, "👋")
    if m:
        await draw_art(m, HI_ART, footer="👋 HI")


@app.on_message(_cmd("bye"), group=-8)
async def bye_cmd(client, message: Message):
    m = await _reply(message, "👋")
    if m:
        await draw_art(m, BYE_ART, footer="👋 BYE")


# ---------- DOT ART commands ----------
@app.on_message(_cmd("teddy"), group=-8)
async def teddy_cmd(client, message: Message):
    await show_dot(message, TEDDY_ART, "TEDDY")


@app.on_message(_cmd("dog"), group=-8)
async def dog_cmd(client, message: Message):
    await show_dot(message, DOG_ART, "DOG")


@app.on_message(_cmd("roti"), group=-8)
async def roti_cmd(client, message: Message):
    await show_dot(message, ROTI_ART, "ROTI")


@app.on_message(_cmd("dotcat"), group=-8)
async def dotcat_cmd(client, message: Message):
    await show_dot(message, DOTCAT_ART, "DOT CAT")


@app.on_message(_cmd("birdie", "bird"), group=-8)
async def birdie_cmd(client, message: Message):
    await show_dot(message, BIRDIE_ART, "BIRD")


@app.on_message(_cmd("fishy", "fish"), group=-8)
async def fishy_cmd(client, message: Message):
    await show_dot(message, FISHY_ART, "FISH")


@app.on_message(_cmd("rabbit", "bunny"), group=-8)
async def rabbit_cmd(client, message: Message):
    await show_dot(message, RABBIT_ART, "RABBIT")


@app.on_message(_cmd("panda"), group=-8)
async def panda_cmd(client, message: Message):
    await show_dot(message, PANDA_ART, "PANDA")


@app.on_message(_cmd("froggy", "frog"), group=-8)
async def frog_cmd(client, message: Message):
    await show_dot(message, FROGGY_ART, "FROG")


@app.on_message(_cmd("piggy", "pig"), group=-8)
async def pig_cmd(client, message: Message):
    await show_dot(message, PIGGY_ART, "PIG")


@app.on_message(_cmd("coffee"), group=-8)
async def coffee_cmd(client, message: Message):
    await show_dot(message, COFFEE_ART, "COFFEE")


@app.on_message(_cmd("pizza"), group=-8)
async def pizza_cmd(client, message: Message):
    await show_dot(message, PIZZA_ART, "PIZZA")


@app.on_message(_cmd("dotstar"), group=-8)
async def star_cmd(client, message: Message):
    await show_dot(message, STAR_ART, "STAR")


@app.on_message(_cmd("dotsun", "sun"), group=-8)
async def sun_cmd(client, message: Message):
    await show_dot(message, SUN_ART, "SUN")


@app.on_message(_cmd("dothouse", "house"), group=-8)
async def house_cmd(client, message: Message):
    await show_dot(message, HOUSE_ART, "HOUSE")


@app.on_message(_cmd("dottree", "tree"), group=-8)
async def tree_cmd(client, message: Message):
    await show_dot(message, TREE_ART, "TREE")


@app.on_message(_cmd("dotcar"), group=-8)
async def car_cmd(client, message: Message):
    await show_dot(message, CAR_ART, "CAR")


@app.on_message(_cmd("rocket"), group=-8)
async def rocket_cmd(client, message: Message):
    await show_dot(message, ROCKET_ART, "ROCKET")


@app.on_message(_cmd("funhelp", "funmenu"), group=-8)
async def funhelp_cmd(client, message: Message):
    await _reply(
        message,
        f"🎨 <b>FUN + DOT ARTS</b>\n\n"
        f"<b>Animate</b>\n"
        f"<code>{P}cat</code> <code>{P}rose</code> <code>{P}love</code> "
        f"<code>{P}moon</code> <code>{P}heart</code>\n\n"
        f"<b>Big arts</b>\n"
        f"<code>{P}hacker</code> <code>{P}error</code> <code>{P}butterfly</code>\n"
        f"<code>{P}ok</code> <code>{P}vip</code> <code>{P}boss</code> "
        f"<code>{P}pro</code> <code>{P}king</code>\n"
        f"<code>{P}yashika</code> <code>{P}win</code> <code>{P}gg</code> "
        f"<code>{P}hi</code> <code>{P}bye</code>\n\n"
        f"<b>Dot arts</b>\n"
        f"<code>{P}teddy</code> <code>{P}dog</code> <code>{P}roti</code> "
        f"<code>{P}dotcat</code>\n"
        f"<code>{P}bird</code> <code>{P}fish</code> <code>{P}rabbit</code> "
        f"<code>{P}panda</code>\n"
        f"<code>{P}frog</code> <code>{P}pig</code> <code>{P}coffee</code> "
        f"<code>{P}pizza</code>\n"
        f"<code>{P}dotstar</code> <code>{P}sun</code> <code>{P}house</code> "
        f"<code>{P}tree</code>\n"
        f"<code>{P}dotcar</code> <code>{P}rocket</code>\n\n"
        f"1000 pack: <code>{P}arts</code> · <code>{P}artlist</code>",
    )
