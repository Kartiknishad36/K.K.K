"""Voice Chat helper — join + play only, NEVER end/discard group VC.

- Does not call DiscardGroupCall
- leave_call = bot exits stream only (group VC stays open for others)
- Queue + auto-next + auto-leave (bot only) when queue empty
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
    """
    Soft ensure: try create if missing, but NEVER fail if already open.
    We do NOT discard or end existing VC.
    """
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
            # already open / no rights / etc → still OK, play() will join
            err = f"{type(e).__name__}: {e}".lower()
            JOINED.add(chat_id)
            if any(
                x in err
                for x in (
                    "group_call_already",
                    "already_started",
                    "already",
                    "groupcall_already",
                    "groupcall_already_started",
                )
            ):
                return True, "VC already open"
            # other errors: still try play later
            log.debug("CreateGroupCall soft fail: %s", e)
            return True, f"VC present/try ({type(e).__name__})"
    except Exception as e:
        # resolve_peer fail etc — still let play attempt
        log.warning("ensure_group_call: %s", e)
        JOINED.add(chat_id)
        return True, f"VC soft ({type(e).__name__})"


async def _on_stream_end(chat_id: int):
    log.info("stream end chat=%s q=%s", chat_id, queue_len(chat_id))
    _PLAYING.pop(chat_id, None)

    q = QUEUES.get(chat_id) or []
    if not q:
        # bot leaves stream only — does NOT discard group VC for everyone
        await leave_only(chat_id)
        log.info("queue empty → bot left stream %s (VC not discarded)", chat_id)
        return

    item = q.pop(0)
    client = _CLIENT_REF.get(chat_id)
    if not client:
        log.warning("no client for auto-next %s", chat_id)
        return

    title = item.get("title") or "Next"
    video = bool(item.get("video"))
    source = item.get("stream") or item.get("url") or item.get("path")
    if not source:
        await _on_stream_end(chat_id)
        return

    try:
        if str(source).startswith("http"):
            await play_url(client, chat_id, source, title=title, video=video, force=True)
        else:
            await play_file(client, chat_id, source, title=title, video=video, force=True)
    except Exception as e:
        log.exception("auto-next: %s", e)
        await _on_stream_end(chat_id)


def _bind_stream_end(call, client):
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
            log.info("stream_end bound")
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

    for name in ("on_stream_end", "on_closed_voice_chat"):
        try:
            deco = getattr(call, name, None)
            if callable(deco):
                deco(_handler)
                return
        except Exception:
            pass

    asyncio.create_task(_watchdog_loop())


async def _watchdog_loop():
    while True:
        await asyncio.sleep(12)
        for chat_id in list(_PLAYING.keys()):
            call = ACTIVE.get(chat_id)
            if not call:
                continue
            try:
                playing = True
                if hasattr(call, "is_playing"):
                    playing = await call.is_playing(chat_id)
                if playing is False:
                    await _on_stream_end(chat_id)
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
    _bind_stream_end(call, client)
    return call


def _media_stream(source: str, video: bool = False):
    from pytgcalls.types import MediaStream

    ff_before = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
    if video:
        try:
            return MediaStream(
                source,
                ffmpeg_parameters={
                    "before_options": ff_before,
                    "options": "-preset ultrafast",
                },
            )
        except TypeError:
            return MediaStream(source)
    try:
        if hasattr(MediaStream, "Flags"):
            try:
                return MediaStream(
                    source,
                    video_flags=MediaStream.Flags.IGNORE,
                    ffmpeg_parameters={
                        "before_options": ff_before,
                        "options": "-vn",
                    },
                )
            except TypeError:
                return MediaStream(source, video_flags=MediaStream.Flags.IGNORE)
    except Exception:
        pass
    try:
        return MediaStream(
            source,
            ffmpeg_parameters={"before_options": ff_before, "options": "-vn"},
        )
    except TypeError:
        return MediaStream(source)


async def leave_only(chat_id: int) -> str:
    """Bot leaves the call stream. Does NOT discard group voice chat."""
    call = ACTIVE.pop(chat_id, None)
    _PLAYING.pop(chat_id, None)
    JOINED.discard(chat_id)
    # keep _CLIENT_REF for possible re-play
    if not call:
        return "Not in VC"
    try:
        if hasattr(call, "leave_call"):
            await call.leave_call(chat_id)
        # DO NOT call discard / stop group call raw API
    except Exception as e:
        err = str(e).lower()
        # ignore already left / invalid
        if "not in" in err or "groupcall" in err or "400" in err:
            log.debug("leave_only ignore: %s", e)
        else:
            log.warning("leave_only: %s", e)
            return f"Leave: {e}"
    return "Left stream (VC stays open)"


async def _start_stream(
    client,
    chat_id: int,
    source: str,
    title: str,
    video: bool,
) -> tuple[bool, str]:
    async with _lock(chat_id):
        await ensure_group_call(client, chat_id)
        call = await _get_pytgcalls(client)
        _CLIENT_REF[chat_id] = client

        stream = _media_stream(source, video=video)

        # Attempt 1: direct play (join + stream). Do NOT leave first.
        try:
            await call.play(chat_id, stream)
            ACTIVE[chat_id] = call
            JOINED.add(chat_id)
            _PLAYING[chat_id] = {"title": title, "source": source, "video": video}
            kind = "VIDEO" if video else "AUDIO"
            return True, f"VC {kind} — {title or source[:40]}"
        except Exception as e1:
            log.warning("play attempt1: %s", e1)

        # Attempt 2: leave bot stream only, short wait, play again
        try:
            try:
                await call.leave_call(chat_id)
            except Exception:
                pass
            await asyncio.sleep(0.6)
            JOINED.discard(chat_id)
            await ensure_group_call(client, chat_id)
            stream = _media_stream(source, video=video)
            await call.play(chat_id, stream)
            ACTIVE[chat_id] = call
            JOINED.add(chat_id)
            _PLAYING[chat_id] = {"title": title, "source": source, "video": video}
            return True, f"VC — {title}"
        except Exception as e2:
            log.exception("play attempt2: %s", e2)
            _PLAYING.pop(chat_id, None)
            ACTIVE.pop(chat_id, None)
            msg = str(e2)
            if "400" in msg or "BadRequest" in msg:
                return (
                    False,
                    "VC join fail (400). Group me VC ON rakho, bot ko "
                    "VC permission / admin do, thodi der baad .play dubara.",
                )
            return False, f"VC fail ({type(e2).__name__}: {e2})"


async def play_file(
    client,
    chat_id: int,
    file_path: str | Path,
    title: str = "",
    video: bool = False,
    force: bool = False,
) -> tuple[bool, str]:
    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 500:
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
    """Stop playback + clear queue + bot leaves stream. VC for others stays."""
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
        return f"Next: {title} (re-run .play)"

    source = item.get("stream") or item.get("url") or item.get("path")
    video = bool(item.get("video"))
    if not source:
        return await skip(chat_id)

    if str(source).startswith("http"):
        ok, info = await play_url(
            client, chat_id, source, title=title, video=video, force=True
        )
    else:
        ok, info = await play_file(
            client, chat_id, source, title=title, video=video, force=True
        )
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
