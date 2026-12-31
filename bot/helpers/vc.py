"""Voice Chat helper — PyTgCalls 2.x, VC-only stream (URL or file)."""
from __future__ import annotations

import asyncio
import logging
import random
from pathlib import Path
from typing import Any

log = logging.getLogger("vc")

ACTIVE: dict[int, Any] = {}
QUEUES: dict[int, list[dict]] = {}
_CLIENT_CALLS: dict[int, Any] = {}
JOINED: set[int] = set()
_PLAYING: dict[int, dict] = {}


def _rnd() -> int:
    return random.randint(1, 2**31 - 1)


async def ensure_group_call(client, chat_id: int) -> tuple[bool, str]:
    if chat_id in JOINED:
        return True, "VC ready"
    try:
        from pyrogram.raw import functions

        peer = await client.resolve_peer(chat_id)
        try:
            await client.invoke(
                functions.phone.CreateGroupCall(
                    peer=peer,
                    random_id=_rnd(),
                    title="Music",
                )
            )
            JOINED.add(chat_id)
            return True, "VC started"
        except Exception as e:
            err = f"{type(e).__name__}: {e}".lower()
            if any(x in err for x in ("group_call_already", "already_started", "already")):
                JOINED.add(chat_id)
                return True, "VC already open"
            JOINED.add(chat_id)
            return True, f"VC open try ({type(e).__name__})"
    except Exception as e:
        return False, f"VC fail: {type(e).__name__}: {e}"


async def _get_pytgcalls(client):
    cid = id(client)
    if cid in _CLIENT_CALLS:
        return _CLIENT_CALLS[cid]
    from pytgcalls import PyTgCalls

    call = PyTgCalls(client)
    await call.start()
    _CLIENT_CALLS[cid] = call
    return call


def _media_stream(source: str, video: bool = False):
    """Build MediaStream from local path or HTTP URL."""
    from pytgcalls.types import MediaStream

    flags = None
    try:
        if not video and hasattr(MediaStream, "Flags"):
            flags = MediaStream.Flags.IGNORE
    except Exception:
        flags = None

    kwargs = {}
    # ffmpeg params help remote URLs
    try:
        kwargs["ffmpeg_parameters"] = {
            "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            "options": "-vn",
        }
        if video:
            kwargs["ffmpeg_parameters"]["options"] = ""
    except Exception:
        pass

    if flags is not None:
        try:
            return MediaStream(source, video_flags=flags, **kwargs)
        except TypeError:
            try:
                return MediaStream(source, video_flags=flags)
            except Exception:
                pass
        except Exception:
            pass

    try:
        return MediaStream(source, **kwargs)
    except TypeError:
        return MediaStream(source)


async def play_file(
    client, chat_id: int, file_path: str | Path, title: str = "", video: bool = False
) -> tuple[bool, str]:
    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 500:
        return False, "media file missing / too small"

    ok, msg = await ensure_group_call(client, chat_id)
    if not ok:
        log.warning("ensure_group_call: %s", msg)

    try:
        call = await _get_pytgcalls(client)
        if chat_id in ACTIVE:
            try:
                await call.leave_call(chat_id)
            except Exception:
                pass
            await asyncio.sleep(0.25)

        stream = _media_stream(str(path), video=video)
        await call.play(chat_id, stream)
        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        _PLAYING[chat_id] = {"title": title, "path": str(path), "video": video}
        return True, f"VC playing — {title or path.name}"
    except Exception as e:
        log.exception("pytgcalls play_file failed: %s", e)
        return (
            False,
            f"VC stream fail ({type(e).__name__}: {e}). "
            "ffmpeg + py-tgcalls chahiye, group VC open rakho.",
        )


async def play_url(
    client, chat_id: int, url: str, title: str = "", video: bool = False
) -> tuple[bool, str]:
    if not url or not str(url).startswith("http"):
        return False, "invalid stream url"

    ok, msg = await ensure_group_call(client, chat_id)
    if not ok:
        log.warning("ensure_group_call: %s", msg)

    try:
        call = await _get_pytgcalls(client)
        if chat_id in ACTIVE:
            try:
                await call.leave_call(chat_id)
            except Exception:
                pass
            await asyncio.sleep(0.2)

        stream = _media_stream(str(url), video=video)
        await call.play(chat_id, stream)
        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        _PLAYING[chat_id] = {"title": title, "url": url, "video": video}
        return True, f"VC streaming — {title or 'URL'}"
    except Exception as e:
        log.warning("play_url failed: %s", e)
        return False, f"URL stream fail ({type(e).__name__}: {e})"


async def enqueue(chat_id: int, item: dict) -> int:
    q = QUEUES.setdefault(chat_id, [])
    q.append(item)
    return len(q)


async def stop(chat_id: int) -> str:
    call = ACTIVE.pop(chat_id, None)
    QUEUES.pop(chat_id, None)
    _PLAYING.pop(chat_id, None)
    JOINED.discard(chat_id)
    if not call:
        return "Kuch play nahi ho raha"
    try:
        if hasattr(call, "leave_call"):
            await call.leave_call(chat_id)
        elif hasattr(call, "stop"):
            await call.stop()
    except Exception as e:
        return f"Stop: {e}"
    return "VC stopped"


async def skip(chat_id: int) -> str:
    q = QUEUES.get(chat_id) or []
    if not q:
        await stop(chat_id)
        return "Queue empty — stopped"
    item = q.pop(0)
    return f"Skipped — next: {item.get('title', '?')}"


async def pause(chat_id: int) -> str:
    call = ACTIVE.get(chat_id)
    if not call:
        return "Nothing playing"
    try:
        if hasattr(call, "pause_stream"):
            await call.pause_stream(chat_id)
        elif hasattr(call, "pause"):
            await call.pause(chat_id)
        return "Paused"
    except Exception as e:
        return f"Pause: {e}"


async def resume(chat_id: int) -> str:
    call = ACTIVE.get(chat_id)
    if not call:
        return "Nothing playing"
    try:
        if hasattr(call, "resume_stream"):
            await call.resume_stream(chat_id)
        elif hasattr(call, "resume"):
            await call.resume(chat_id)
        return "Resumed"
    except Exception as e:
        return f"Resume: {e}"
