"""Voice Chat helper — fast auto-join + play."""
from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import Any

log = logging.getLogger("vc")

ACTIVE: dict[int, Any] = {}
QUEUES: dict[int, list[dict]] = {}
_CLIENT_CALLS: dict[int, Any] = {}
JOINED: set[int] = set()  # chats where we already joined


def _rnd() -> int:
    return random.randint(1, 2**31 - 1)


async def ensure_group_call(client, chat_id: int) -> tuple[bool, str]:
    """Create/open group voice chat quickly."""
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
                    title="🎵 Music",
                )
            )
            JOINED.add(chat_id)
            return True, "VC created"
        except Exception as e:
            err = f"{type(e).__name__}: {e}".lower()
            if "group_call_already" in err or "already" in err:
                JOINED.add(chat_id)
                return True, "VC already open"
            JOINED.add(chat_id)
            return True, f"VC try ({type(e).__name__})"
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


async def play_file(client, chat_id: int, file_path: str | Path, title: str = "") -> tuple[bool, str]:
    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 1000:
        return False, "audio file missing"

    ok, msg = await ensure_group_call(client, chat_id)
    if not ok:
        log.warning("ensure_group_call: %s", msg)

    try:
        from pytgcalls.types import MediaStream

        call = await _get_pytgcalls(client)
        if chat_id in ACTIVE:
            try:
                await call.leave_call(chat_id)
            except Exception:
                pass
        try:
            await call.play(
                chat_id,
                MediaStream(str(path), video_flags=MediaStream.Flags.IGNORE),
            )
        except TypeError:
            await call.play(chat_id, MediaStream(str(path)))
        except Exception:
            await call.play(chat_id, MediaStream(str(path)))
        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        return True, f"VC playing — {title or path.name}"
    except Exception as e:
        log.warning("pytgcalls: %s", e)

    try:
        from pytgcalls import GroupCallFactory

        if chat_id in ACTIVE:
            try:
                old = ACTIVE[chat_id]
                if hasattr(old, "stop"):
                    await old.stop()
            except Exception:
                pass
        gc = GroupCallFactory(client).get_file_group_call(str(path))
        await gc.start(chat_id)
        ACTIVE[chat_id] = gc
        JOINED.add(chat_id)
        return True, f"VC legacy — {title or path.name}"
    except Exception as e:
        return False, f"VC stream fail ({type(e).__name__}) — audio chat me"


async def stop(chat_id: int) -> str:
    call = ACTIVE.pop(chat_id, None)
    QUEUES.pop(chat_id, None)
    JOINED.discard(chat_id)
    if not call:
        return "Kuch play nahi"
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
        return "Queue empty"
    q.pop(0)
    return f"Skip — left {len(q)}"


async def pause(chat_id: int) -> str:
    call = ACTIVE.get(chat_id)
    if not call:
        return "Nothing playing"
    try:
        if hasattr(call, "pause_stream"):
            await call.pause_stream(chat_id)
        elif hasattr(call, "pause"):
            await call.pause()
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
            await call.resume()
        return "Resumed"
    except Exception as e:
        return f"Resume: {e}"
