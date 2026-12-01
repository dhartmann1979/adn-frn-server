"""⚡ 2.59: the widgets of the portal page live – pushed to the browsers (Server-Sent Events) instead of asked every 30 seconds.

One ``Hub`` per server. Whatever may change a widget (somebody talks, joins a room, another N8 system answered, an admin
moved a widget) calls ``poke()``. After a short pause (``DEBOUNCE``, so a burst of events gives one update) the hub builds the
side once (``build`` – the same data as ``/api/portal``), compares it section by section with the last one and sends only the
sections that changed to every open page. Every page gets the whole side once when it connects.

Sections: ``live`` (rooms, who talks, online), ``today`` (numbers of the day), ``graph`` (24 hours per hour), ``widgets``
(order, own boxes, cached data of other N8 systems), ``side`` (left/right). ``live``, ``today`` and ``graph`` only go to
pages that may see them (the same rules as /api/portal: ``portal.show_live`` / ``portal.show_stats`` and a public dashboard
or a login) – the hub keeps that flag per page.

Limits: ``PER_IP`` open streams per address, ``MAX_STREAMS`` in total – above that the page falls back to asking every
15 seconds (``/api/portal/live?once=1``), which gives the same data.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional

DEBOUNCE = 0.35          # seconds: a burst of live events gives one update
HEARTBEAT = 25.0         # seconds: a comment line keeps proxies and the connection open
REFRESH = 60.0           # seconds: numbers of the day and the graph are built again at least this often
PER_IP = 6
MAX_STREAMS = 2000
SECTIONS = ("live", "today", "graph", "widgets", "side")
PRIVATE = {"live": "show_live", "today": "show_stats", "graph": "show_stats"}


def _digest(v: Any) -> str:
    return hashlib.sha1(json.dumps(v, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class Stream:
    """One open portal page."""

    def __init__(self, ip: str, show_live: bool, show_stats: bool) -> None:
        self.ip = ip
        self.show = {"show_live": show_live, "show_stats": show_stats}
        self.queue: "asyncio.Queue[Optional[Dict[str, Any]]]" = asyncio.Queue(maxsize=32)
        self.since = time.time()
        self.resync = False

    def allowed(self, section: str) -> bool:
        flag = PRIVATE.get(section)
        return not flag or bool(self.show.get(flag))

    def filtered(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return {k: v for k, v in data.items() if self.allowed(k)}

    def offer(self, msg: Dict[str, Any]) -> None:
        if self.resync:                     # the whole side comes anyway
            return
        try:
            self.queue.put_nowait(msg)
        except asyncio.QueueFull:           # a page that does not read: it gets the whole side again when it reads again
            while not self.queue.empty():
                self.queue.get_nowait()
            self.queue.put_nowait({"resync": True})
            self.resync = True


class Hub:
    def __init__(self, build: Callable[[], Awaitable[Dict[str, Any]]]) -> None:
        self.build = build                 # -> {section: data} with every section (unfiltered)
        self.streams: List[Stream] = []
        self.last: Dict[str, Any] = {}
        self.hashes: Dict[str, str] = {}
        self.built_at = 0.0
        self.sent = 0
        self._dirty = asyncio.Event()
        self._task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------ streams
    def can_open(self, ip: str) -> bool:
        return len(self.streams) < MAX_STREAMS and sum(1 for s in self.streams if s.ip == ip) < PER_IP

    def open(self, ip: str, show_live: bool, show_stats: bool) -> Stream:
        s = Stream(ip, show_live, show_stats)
        self.streams.append(s)
        self.start()
        return s

    def close(self, s: Stream) -> None:
        if s in self.streams:
            self.streams.remove(s)

    def stats(self) -> Dict[str, Any]:
        return {"streams": len(self.streams), "sent": self.sent, "built_at": self.built_at}

    # ------------------------------------------------------------ changes
    def poke(self) -> None:
        """Something changed – cheap, may be called for every live event."""
        if self.streams:
            self._dirty.set()

    async def snapshot(self, fresh: bool = False) -> Dict[str, Any]:
        async with self._lock:
            if fresh or not self.last or time.time() - self.built_at > REFRESH:
                await self._rebuild()
            return dict(self.last)

    async def _rebuild(self) -> Dict[str, Any]:
        data = await self.build()
        changed = {}
        for k in SECTIONS:
            if k not in data:
                continue
            h = _digest(data[k])
            if self.hashes.get(k) != h:
                self.hashes[k] = h
                changed[k] = data[k]
        self.last = {k: data[k] for k in SECTIONS if k in data}
        self.built_at = time.time()
        return changed

    async def update(self) -> Dict[str, Any]:
        """Build the side again and send the changed sections. Returns them (for the tests)."""
        async with self._lock:
            changed = await self._rebuild()
        if changed:
            for s in list(self.streams):
                part = s.filtered(changed)
                if part:
                    s.offer(part)
                    self.sent += 1
        return changed

    # ------------------------------------------------------------ loop
    def start(self) -> None:
        if self._task is None or self._task.done():
            try:
                self._task = asyncio.get_running_loop().create_task(self._run())
            except RuntimeError:
                self._task = None

    async def _run(self) -> None:
        while self.streams:
            try:
                await asyncio.wait_for(self._dirty.wait(), REFRESH)
                await asyncio.sleep(DEBOUNCE)
            except asyncio.TimeoutError:
                pass
            self._dirty.clear()
            if not self.streams:
                break
            try:
                await self.update()
            except Exception:              # noqa: BLE001 – one failed build must not stop the live page
                await asyncio.sleep(2)
        self._task = None


def sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, separators=(',', ':'), default=str)}\n\n"


async def events(hub: Hub, s: Stream) -> Any:
    """The body of one stream: first the whole side, then the changes; a comment line keeps it open."""
    try:
        yield "retry: 3000\n\n"
        yield sse("side", {**s.filtered(await hub.snapshot()), "full": True})
        while True:
            try:
                msg = await asyncio.wait_for(s.queue.get(), HEARTBEAT)
            except asyncio.TimeoutError:
                yield ": ping\n\n"
                continue
            if msg is None:
                break
            if msg.get("resync"):
                s.resync = False
                msg = {**s.filtered(await hub.snapshot()), "full": True}
            yield sse("side", msg)
    finally:
        hub.close(s)
