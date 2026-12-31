"""Voice Chat helper — PyTgCalls 2.x
Supports group + channel VC, audio + video streams (file or URL).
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
JOINED: set[int] = set()
_PLAYING: dict[int, dict] = {}


def _rnd() -> int:
    return random.randint(1, 2**31 - 1)


async def resolve_channel_id(client, chat_id: int) -> int:
    """If group has linked channel, return channel id for cplay; else chat_id."""
    try:
        chat = await client.get_chat(chat_id)
        linked = getattr(chat, "linked_chat", None)
        if linked and getattr(linked, "id", None):
            return int(linked.id)
    except Exception as e:
        log.debug("resolve_channel_id: %s", e)
    return chat_id


async def ensure_group_call(client, chat_id: int) -> tuple[bool, str]:
    """Create or attach to voice chat in group OR channel."""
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
                for x in (
                    "group_call_already",
                    "already_started",
                    "already",
                    "groupcall_already",
                )
            ):
                JOINED.add(chat_id)
                return True, "VC already open"
            # still mark — play() may join existing
            JOINED.add(chat_id)
            return True, f"VC attach ({type(e).__name__})"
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
    """
    Audio: video_flags=IGNORE (audio-only).
    Video: full A/V stream (no IGNORE).
    """
    from pytgcalls.types import MediaStream

    # remote URL reconnect hints
    ff_before = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
    ff_opts_audio = "-vn"
    ff_opts_video = "-preset ultrafast"

    def _try(**kwargs):
        return MediaStream(source, **kwargs)

    if video:
        # VIDEO — keep video track
        attempts = [
            dict(
                audio_parameters=None,
                video_parameters=None,
            ),
            {},
        ]
        # some versions use video_flags explicitly for ENABLE
        try:
            if hasattr(MediaStream, "Flags"):
                # AUTO = process both if present
                attempts.insert(
                    0,
                    dict(video_flags=getattr(MediaStream.Flags, "AUTO", None)),
                )
        except Exception:
            pass

        for kw in attempts:
            kw = {k: v for k, v in kw.items() if v is not None}
            try:
                try:
                    return _try(
                        ffmpeg_parameters={
                            "before_options": ff_before,
                            "options": ff_opts_video,
                        },
                        **kw,
                    )
                except TypeError:
                    return _try(**kw)
            except Exception:
                continue
        return MediaStream(source)

    # AUDIO only
    try:
        if hasattr(MediaStream, "Flags"):
            try:
                return _try(
                    video_flags=MediaStream.Flags.IGNORE,
                    ffmpeg_parameters={
                        "before_options": ff_before,
                        "options": ff_opts_audio,
                    },
                )
            except TypeError:
                return _try(video_flags=MediaStream.Flags.IGNORE)
    except Exception:
        pass
    try:
        return _try(
            ffmpeg_parameters={
                "before_options": ff_before,
                "options": ff_opts_audio,
            }
        )
    except TypeError:
        return MediaStream(source)


async def _play_source(
    client,
    chat_id: int,
    source: str,
    title: str = "",
    video: bool = False,
    is_url: bool = False,
) -> tuple[bool, str]:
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
            await asyncio.sleep(0.35)

        stream = _media_stream(source, video=video)
        await call.play(chat_id, stream)
        ACTIVE[chat_id] = call
        JOINED.add(chat_id)
        _PLAYING[chat_id] = {
            "title": title,
            "source": source,
            "video": video,
            "url": is_url,
        }
        kind = "VIDEO" if video else "AUDIO"
        return True, f"VC {kind} — {title or source[:40]}"
    except Exception as e:
        log.exception("play failed chat=%s video=%s: %s", chat_id, video, e)
        return False, f"VC fail ({type(e).__name__}: {e})"


async def play_file(
    client, chat_id: int, file_path: str | Path, title: str = "", video: bool = False
) -> tuple[bool, str]:
    path = Path(file_path)
    if not path.exists() or path.stat().st_size < 500:
        return False, "media file missing / too small"
    return await _play_source(
        client, chat_id, str(path), title=title, video=video, is_url=False
    )


async def play_url(
    client, chat_id: int, url: str, title: str = "", video: bool = False
) -> tuple[bool, str]:
    if not url or not str(url).startswith("http"):
        return False, "invalid stream url"
    return await _play_source(
        client, chat_id, str(url), title=title, video=video, is_url=True
    )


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
