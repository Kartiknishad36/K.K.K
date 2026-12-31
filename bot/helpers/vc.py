"""VC helper — reliable audio play (local file preferred).

Join + play only. Never discard group VC.
"""
from __future__ import annotations

import asyncio
import logging
import random
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("vc")

ACTIVE: dict[int, Any] = {}
QUEUES: dict[int, list[dict]] = {}
_CLIENT_CALLS: dict[int, Any] = {}
_CLIENT_REF: dict[int, Any] = {}
JOINED: set[int] = set()
_PLAYING: dict[int, dict] = {}
_HANDLERS_BOUND: set[int] = set()
_PLAY_LOCKS: dict[int, asyncio.Lock] = {}


def _rnd() -> int:
    return random.randint(1, 2**31 - 1)


def _lock(chat_id: int) -> asyncio.Lock:
    if chat_id not in _PLAY_LOCKS:
        _PLAY_LOCKS[chat_id] = asyncio.Lock()
    return _PLAY_LOCKS[chat_id]


def is_playing(chat_id: int) -> bool:
    return chat_id in _PLAYING


def queue_len(chat_id: int) -> int:
    return len(QUEUES.get(chat_id) or [])


async def resolve_channel_id(client, chat_id: int) -> int:
    try:
        chat = await client.get_chat(chat_id)
        linked = getattr(chat, "linked_chat", None)
        if linked and getattr(linked, "id", None):
            return int(linked.id)
    except Exception as e:
        log.debug("resolve_channel_id: %s", e)
    return chat_id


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
        except Exception as e:
            err = f"{type(e).__name__}: {e}".lower()
            if not any(
                x in err
                for x in (
                    "group_call_already",
                    "already_started",
                    "already",
                    "groupcall_already",
                )
            ):
                log.debug("CreateGroupCall: %s", e)
        JOINED.add(chat_id)
        return True, "VC ready"
    except Exception as e:
        JOINED.add(chat_id)
        return True, f"VC soft ({type(e).__name__})"


async def _unmute_self(client, chat_id: int):
    """Try unmute bot in group call so audio is heard."""
    try:
        from pyrogram.raw import functions, types

        peer = await client.resolve_peer(chat_id)
        # get call
        try:
            full = await client.invoke(
                functions.channels.GetFullChannel(channel=peer)
                if hasattr(functions, "channels")
                else None
            )
        except Exception:
            full = None
        try:
            call = await _get_pytgcalls(client)
            if hasattr(call, "mute"):
                await call.mute(chat_id, False)
            if hasattr(call, "unmute"):
                await call.unmute(chat_id)
        except Exception as e:
            log.debug("unmute: %s", e)
    except Exception as e:
        log.debug("_unmute_self: %s", e)


async def _on_stream_end(chat_id: int):
    log.info("stream end chat=%s q=%s", chat_id, queue_len(chat_id))
    _PLAYING.pop(chat_id, None)
    q = QUEUES.get(chat_id) or []
    if not q:
        await leave_only(chat_id)
        return
    item = q.pop(0)
    client = _CLIENT_REF.get(chat_id)
    if not client:
        return
    title = item.get("title") or "Next"
    video = bool(item.get("video"))
    source = item.get("path") or item.get("stream") or item.get("url")
    if not source:
        await _on_stream_end(chat_id)
        return
    try:
        if Path(str(source)).exists():
            await play_file(client, chat_id, source, title=title, video=video, force=True)
        elif str(source).startswith("http"):
            await play_url(client, chat_id, source, title=title, video=video, force=True)
        else:
            await _on_stream_end(chat_id)
    except Exception as e:
        log.exception("auto-next: %s", e)
        await _on_stream_end(chat_id)


def _bind_stream_end(call):
    cid = id(call)
    if cid in _HANDLERS_BOUND:
        return
    _HANDLERS_BOUND.add(cid)

    async def _handler(*args, **kwargs):
        chat_id = None
        for a in args:
            if isinstance(a, int) and a != 0:
                chat_id = a
                break
            for attr in ("chat_id", "chat"):
                v = getattr(a, attr, None)
                if v is not None:
                    try:
                        chat_id = int(v)
                        break
                    except Exception:
                        pass
            if chat_id is not None:
                break
        if chat_id is None and len(_PLAYING) == 1:
            chat_id = next(iter(_PLAYING))
        if chat_id is not None:
            try:
                await _on_stream_end(int(chat_id))
            except Exception as e:
                log.exception("stream end: %s", e)

    try:
        from pytgcalls import filters as fl

        try:
            call.on_update(fl.stream_end)(_handler)
            return
        except Exception:
            pass
        try:

            @call.on_update(fl.stream_end)
            async def _h(_c, update):
                await _handler(update)

            return
        except Exception:
            pass
    except Exception:
        pass


async def _get_pytgcalls(client):
    cid = id(client)
    if cid in _CLIENT_CALLS:
        return _CLIENT_CALLS[cid]
    from pytgcalls import PyTgCalls

    call = PyTgCalls(client)
    await call.start()
    _CLIENT_CALLS[cid] = call
    _bind_stream_end(call)
    return call


def _media_stream(source: str, video: bool = False):
    """
    Official style MediaStream.
    ffmpeg_parameters must be str | None (NOT dict) on modern py-tgcalls.
    """
    from pytgcalls.types import MediaStream

    # Prefer simplest constructor — most reliable for audio
    if not video:
        try:
            return MediaStream(
                source,
                video_flags=MediaStream.Flags.IGNORE,
            )
        except Exception:
            pass
        try:
            return MediaStream(source)
        except Exception as e:
            log.error("MediaStream audio fail: %s", e)
            raise

    # video
    try:
        return MediaStream(source)
    except Exception as e:
        log.error("MediaStream video fail: %s", e)
        raise


async def leave_only(chat_id: int) -> str:
    call = ACTIVE.pop(chat_id, None)
    _PLAYING.pop(chat_id, None)
    JOINED.discard(chat_id)
    if not call:
        return "Not in VC"
    try:
        if hasattr(call, "leave_call"):
            await call.leave_call(chat_id)
    except Exception as e:
        log.debug("leave_only: %s", e)
    return "Left stream (group VC stays)"


async def _start_stream(
    client,
    chat_id: int,
    source: str,
    title: str,
    video: bool,
) -> tuple[bool, str]:
    async with _lock(chat_id):
        # local file must exist
        is_local = not str(source).startswith("http")
        if is_local:
            p = Path(source)
            if not p.exists() or p.stat().st_size < 1000:
                return False, f"file missing/small: {source}"

        await ensure_group_call(client, chat_id)
        call = await _get_pytgcalls(client)
        _CLIENT_REF[chat_id] = client

        # If already in call, replace stream without full leave when possible
        try:
            stream = _media_stream(source, video=video)
            await call.play(chat_id, stream)
        except Exception as e1:
            log.warning("play #1 failed: %s — retry after leave", e1)
            try:
                await call.leave_call(chat_id)
            except Exception:
                pass
            await asyncio.sleep(0.8)
            JOINED.discard(chat_id)
            await ensure_group_call(client, chat_id)
            try:
                stream = _media_stream(source, video=video)
                await call.play(chat_id, stream)
            except Exception as e2:
                log.exception("play #2 failed: %s", e2)
                _PLAYING.pop(chat_id, None)
                return False, f"VC play fail: {type(e2).__name__}: {e2}"

        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        _PLAYING[chat_id] = {"title": title, "source": source, "video": video}

        # unmute so others hear
        await asyncio.sleep(0.3)
        await _unmute_self(client, chat_id)
        try:
            if hasattr(call, "mute"):
                await call.mute(chat_id, False)
        except Exception:
            pass

        kind = "VIDEO" if video else "AUDIO"
        log.info("playing %s chat=%s src=%s", kind, chat_id, str(source)[:80])
        return True, f"VC {kind} — {title or Path(source).name}"


async def play_file(
    client,
    chat_id: int,
    file_path: str | Path,
    title: str = "",
    video: bool = False,
    force: bool = False,
) -> tuple[bool, str]:
    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 1000:
        return False, "media file missing / too small"

    if is_playing(chat_id) and not force:
        pos = await enqueue(
            chat_id,
            {"title": title, "path": str(path), "video": video, "stream": str(path)},
        )
        return True, f"Queued #{pos}"

    return await _start_stream(client, chat_id, str(path), title, video)


async def play_url(
    client,
    chat_id: int,
    url: str,
    title: str = "",
    video: bool = False,
    force: bool = False,
) -> tuple[bool, str]:
    """Direct URL play — less reliable; prefer download then play_file."""
    if not url or not str(url).startswith("http"):
        return False, "invalid stream url"

    if is_playing(chat_id) and not force:
        pos = await enqueue(
            chat_id,
            {"title": title, "stream": url, "url": url, "video": video},
        )
        return True, f"Queued #{pos}"

    return await _start_stream(client, chat_id, str(url), title, video)


async def enqueue(chat_id: int, item: dict) -> int:
    q = QUEUES.setdefault(chat_id, [])
    q.append(item)
    return len(q)


async def stop(chat_id: int) -> str:
    QUEUES.pop(chat_id, None)
    msg = await leave_only(chat_id)
    _CLIENT_REF.pop(chat_id, None)
    return f"Stopped · {msg}"


async def skip(chat_id: int) -> str:
    q = QUEUES.get(chat_id) or []
    client = _CLIENT_REF.get(chat_id)
    _PLAYING.pop(chat_id, None)
    if not q:
        await leave_only(chat_id)
        return "Queue empty — bot left stream"
    item = q.pop(0)
    title = item.get("title") or "Next"
    if not client:
        return f"Next: {title}"
    source = item.get("path") or item.get("stream") or item.get("url")
    video = bool(item.get("video"))
    if not source:
        return await skip(chat_id)
    if Path(str(source)).exists():
        ok, info = await play_file(client, chat_id, source, title=title, video=video, force=True)
    else:
        ok, info = await play_url(client, chat_id, source, title=title, video=video, force=True)
    return f"Skipped → {info}" if ok else f"Skip fail: {info}"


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
