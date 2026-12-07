"""
Auto Profile Picture Rotator — K.K.K (Pyrogram)

.autodp on|off [interval_seconds]
.autodp status
.autodp folder

Reads images from profile_pics/ (jpg/png/jpeg/webp).
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

from pyrogram import filters
from pyrogram.types import Message

from bot.client import app
import config

P = (getattr(config, "COMMAND_PREFIX", None) or ".").strip() or "."

DP_ROTATION_ENABLED = False
DP_INTERVAL = 300
DP_FOLDER = Path(getattr(config, "BASE_DIR", Path.cwd())) / "profile_pics"
_DP_TASK: asyncio.Task | None = None


async def _out(message: Message, text: str):
    try:
        return await message.reply_text(text)
    except Exception:
        try:
            return await message.edit_text(text)
        except Exception:
            return None


def _cmd(*names):
    return filters.command(list(names), prefixes=P)


def _list_images() -> list[Path]:
    DP_FOLDER.mkdir(parents=True, exist_ok=True)
    images = []
    for pattern in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        images.extend(DP_FOLDER.glob(pattern))
        images.extend(DP_FOLDER.glob(pattern.upper()))
    # unique by resolved path
    seen = set()
    out = []
    for p in images:
        key = str(p.resolve())
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return sorted(out, key=lambda x: x.name.lower())


async def rotate_dp_loop(interval: int):
    global DP_ROTATION_ENABLED
    images = _list_images()
    if not images:
        print(f"[autodp] No images in {DP_FOLDER}")
        DP_ROTATION_ENABLED = False
        return

    index = 0
    while DP_ROTATION_ENABLED:
        try:
            images = _list_images() or images
            image_path = images[index % len(images)]
            await app.set_profile_photo(photo=str(image_path))
            print(f"[autodp] set {image_path.name}")
            index += 1
        except Exception as e:
            print(f"[autodp] error: {e}")
        await asyncio.sleep(max(30, int(interval)))


def _start_dp_task(interval: int):
    global _DP_TASK, DP_INTERVAL
    DP_INTERVAL = max(30, int(interval))
    if _DP_TASK and not _DP_TASK.done():
        _DP_TASK.cancel()
    _DP_TASK = asyncio.create_task(rotate_dp_loop(DP_INTERVAL))


@app.on_message(_cmd("autodp"), group=-5)
async def autodp_cmd(client, message: Message):
    """
    .autodp on [sec]
    .autodp off
    .autodp status
    .autodp folder
    """
    global DP_ROTATION_ENABLED, DP_INTERVAL

    parts = message.command or ["autodp"]
    arg = parts[1].lower() if len(parts) > 1 else ""
    interval = DP_INTERVAL
    if len(parts) > 2 and parts[2].isdigit():
        interval = max(30, int(parts[2]))
    elif len(parts) > 1 and parts[1].isdigit():
        # .autodp 120 → treat as on with interval
        arg = "on"
        interval = max(30, int(parts[1]))

    if arg in ("status", "info"):
        imgs = _list_images()
        await _out(
            message,
            f"🖼 <b>Auto DP</b>\n"
            f"Status: <b>{'ON ✅' if DP_ROTATION_ENABLED else 'OFF ❌'}</b>\n"
            f"Interval: <code>{DP_INTERVAL}s</code>\n"
            f"Folder: <code>{DP_FOLDER}</code>\n"
            f"Images: <code>{len(imgs)}</code>",
        )
        return

    if arg in ("folder", "path"):
        DP_FOLDER.mkdir(parents=True, exist_ok=True)
        await _out(
            message,
            f"📁 Put images here:\n<code>{DP_FOLDER.resolve()}</code>\n"
            f"Formats: jpg, jpeg, png, webp",
        )
        return

    if arg in ("on", "1", "true", "yes"):
        DP_ROTATION_ENABLED = True
    elif arg in ("off", "0", "false", "no"):
        DP_ROTATION_ENABLED = False
    else:
        DP_ROTATION_ENABLED = not DP_ROTATION_ENABLED

    if DP_ROTATION_ENABLED:
        imgs = _list_images()
        if not imgs:
            DP_ROTATION_ENABLED = False
            DP_FOLDER.mkdir(parents=True, exist_ok=True)
            await _out(
                message,
                f"❌ No images found.\nAdd jpg/png to:\n<code>{DP_FOLDER.resolve()}</code>",
            )
            return
        _start_dp_task(interval)
        await _out(
            message,
            f"🖼 <b>Auto DP Rotator: Enabled ✅</b>\n"
            f"Every <code>{DP_INTERVAL}s</code> · {len(imgs)} image(s)",
        )
    else:
        if _DP_TASK and not _DP_TASK.done():
            _DP_TASK.cancel()
        await _out(message, "🖼 <b>Auto DP Rotator: Disabled ❌</b>")
