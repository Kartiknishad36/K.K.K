"""Voice Chat helper — queue, auto-next, auto-leave on empty.
PyTgCalls 2.x — group + channel, audio + video.
"""
from __future__ import annotations

import asyncio
import logging
import random
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger("vc")

ACTIVE: dict[int, Any] = {}          # chat_id -> PyTgCalls instance
QUEUES: dict[int, list[dict]] = {}   # chat_id -> upcoming tracks
_CLIENT_CALLS: dict[int, Any] = {}   # id(client) -> PyTgCalls
_CLIENT_REF: dict[int, Any] = {}     # chat_id -> pyrogram Client (for next play)
JOINED: set[int] = set()
_PLAYING: dict[int, dict] = {}       # current track meta
_HANDLERS_BOUND: set[int] = set()    # id(call) already has stream-end handler


def _rnd() -> int:
    return random.randint(1, 2**31 - 1)


def is_playing(chat_id: int) -> bool:
    return chat_id in _PLAYING and chat_id in ACTIVE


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
    if chat_id in JOINED and chat_id in ACTIVE:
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
            if any(
                x in err
                for x in ("group_call_already", "already_started", "already", "groupcall_already")
            ):
                JOINED.add(chat_id)
                return True, "VC already open"
            JOINED.add(chat_id)
            return True, f"VC attach ({type(e).__name__})"
    except Exception as e:
        return False, f"VC fail: {type(e).__name__}: {e}"


async def _on_stream_end(chat_id: int):
    """Song finished → play next in queue, else leave VC."""
    log.info("stream end chat=%s queue=%s", chat_id, queue_len(chat_id))
    _PLAYING.pop(chat_id, None)

    q = QUEUES.get(chat_id) or []
    if not q:
        # nothing left → auto leave
        await stop(chat_id)
        log.info("queue empty → left VC %s", chat_id)
        return

    item = q.pop(0)
    client = _CLIENT_REF.get(chat_id)
    if not client:
        log.warning("no client ref for chat %s — cannot auto-next", chat_id)
        return

    title = item.get("title") or "Next"
    video = bool(item.get("video"))
    source = item.get("stream") or item.get("url") or item.get("path")
    if not source:
        # try following item
        await _on_stream_end(chat_id)
        return

    try:
        if str(source).startswith("http"):
            ok, info = await play_url(
                client, chat_id, source, title=title, video=video, force=True
            )
        else:
            ok, info = await play_file(
                client, chat_id, source, title=title, video=video, force=True
            )
        log.info("auto-next ok=%s %s", ok, info)
    except Exception as e:
        log.exception("auto-next failed: %s", e)
        await _on_stream_end(chat_id)


def _bind_stream_end(call, client):
    """Attach stream-ended handler once per PyTgCalls instance."""
    cid = id(call)
    if cid in _HANDLERS_BOUND:
        return
    _HANDLERS_BOUND.add(cid)

    async def _handler(*args, **kwargs):
        # different pytgcalls versions pass different signatures
        chat_id = None
        for a in args:
            if isinstance(a, int) and a < 0:
                chat_id = a
                break
            chat_id = getattr(a, "chat_id", None) or getattr(a, "chat", None)
            if chat_id:
                try:
                    chat_id = int(chat_id)
                    break
                except Exception:
                    chat_id = None
        if chat_id is None:
            # fallback: only one active?
            if len(ACTIVE) == 1:
                chat_id = next(iter(ACTIVE))
        if chat_id is not None:
            try:
                await _on_stream_end(int(chat_id))
            except Exception as e:
                log.exception("stream end handler: %s", e)

    # try several registration APIs
    try:
        from pytgcalls import filters as fl

        try:
            call.on_update(fl.stream_end)(_handler)
            log.info("bound stream_end via on_update(fl.stream_end)")
            return
        except Exception:
            pass
        try:
            @call.on_update(fl.stream_end)
            async def _h(c, update):
                await _handler(update)

            log.info("bound stream_end decorator")
            return
        except Exception:
            pass
    except Exception:
        pass

    for name in ("on_stream_end", "on_closed_voice_chat", "stream_end"):
        try:
            deco = getattr(call, name, None)
            if callable(deco):
                deco(_handler)
                log.info("bound %s", name)
                return
        except Exception:
            pass

    # last resort: poll playing state (weak)
    log.warning("could not bind stream_end — using watchdog")
    asyncio.create_task(_watchdog_loop(call, client))


async def _watchdog_loop(call, client):
    """If stream-end event missing, detect idle and advance queue."""
    while True:
        await asyncio.sleep(8)
        for chat_id in list(_PLAYING.keys()):
            if chat_id not in ACTIVE:
                continue
            # if queue has items and we've been "playing" long — can't know duration easily
            # only trigger if pytgcalls exposes is_playing
            try:
                playing = True
                if hasattr(call, "is_playing"):
                    playing = await call.is_playing(chat_id)
                elif hasattr(call, "status"):
                    st = await call.status(chat_id)
                    playing = bool(st)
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
                ffmpeg_parameters={"before_options": ff_before, "options": "-preset ultrafast"},
            )
        except TypeError:
            return MediaStream(source)
    # audio only
    try:
        if hasattr(MediaStream, "Flags"):
            try:
                return MediaStream(
                    source,
                    video_flags=MediaStream.Flags.IGNORE,
                    ffmpeg_parameters={"before_options": ff_before, "options": "-vn"},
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


async def _start_stream(
    client,
    chat_id: int,
    source: str,
    title: str,
    video: bool,
) -> tuple[bool, str]:
    ok, msg = await ensure_group_call(client, chat_id)
    if not ok:
        log.warning("ensure_group_call: %s", msg)

    call = await _get_pytgcalls(client)
    _CLIENT_REF[chat_id] = client

    # only leave+rejoin when forcing new stream on same chat while switching tracks
    if chat_id in ACTIVE:
        try:
            # pytgcalls play() on same chat usually replaces stream — try without leave first
            pass
        except Exception:
            pass

    try:
        stream = _media_stream(source, video=video)
        await call.play(chat_id, stream)
        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        _PLAYING[chat_id] = {"title": title, "source": source, "video": video}
        kind = "VIDEO" if video else "AUDIO"
        return True, f"VC {kind} — {title or source[:40]}"
    except Exception as e:
        log.exception("play failed: %s", e)
        # retry once after leave
        try:
            await call.leave_call(chat_id)
        except Exception:
            pass
        await asyncio.sleep(0.4)
        try:
            stream = _media_stream(source, video=video)
            await call.play(chat_id, stream)
            ACTIVE[chat_id] = call
            JOINED.add(chat_id)
            _PLAYING[chat_id] = {"title": title, "source": source, "video": video}
            return True, f"VC — {title}"
        except Exception as e2:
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

    # if already playing and not force → should be queued by caller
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
    call = ACTIVE.pop(chat_id, None)
    QUEUES.pop(chat_id, None)
    _PLAYING.pop(chat_id, None)
    JOINED.discard(chat_id)
    _CLIENT_REF.pop(chat_id, None)
    if not call:
        return "Kuch play nahi ho raha"
    try:
        if hasattr(call, "leave_call"):
            await call.leave_call(chat_id)
        elif hasattr(call, "stop"):
            await call.stop()
    except Exception as e:
        return f"Stop: {e}"
    return "VC stopped + left"


async def skip(chat_id: int) -> str:
    """Skip current → immediately play next or leave."""
    q = QUEUES.get(chat_id) or []
    client = _CLIENT_REF.get(chat_id)
    _PLAYING.pop(chat_id, None)

    if not q:
        await stop(chat_id)
        return "Queue empty — VC left"

    item = q.pop(0)
    title = item.get("title") or "Next"
    if not client:
        return f"Next queued: {title} (no client to start)"

    source = item.get("stream") or item.get("url") or item.get("path")
    video = bool(item.get("video"))
    if not source:
        return await skip(chat_id)

    if str(source).startswith("http"):
        ok, info = await play_url(client, chat_id, source, title=title, video=video, force=True)
    else:
        ok, info = await play_file(client, chat_id, source, title=title, video=video, force=True)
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
