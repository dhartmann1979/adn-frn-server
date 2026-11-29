"""💬 Writing in the room chat of the FRN server from the dashboard (admins only, 2.37).

The Java FRN server has no interface for text messages – they come only from FRN clients. So the dashboard connects to its own
FRN server like a small PC client (``CL 2``, band „PC Only“) with an FRN account of its own (Settings → 💬 Room chat), logs in to
the room, sends ``TM:<ID></ID><MS>…</MS>`` (to everybody in the room) and stays for a few minutes (``chat.stay_min``) so that
further messages go out at once. It answers the server's keep-alive with ``P`` and throws away everything the server sends
(audio, lists) – what is written in the room still comes into the dashboard from the server log (logwatch, TMRequest).

The account: in SystemManager mode a real FRN account (📧 Request FRN password), in stand-alone mode one of 🔑 FRN accounts.
Each server of Master & Backup needs its own (the settings ``chat.*`` are not synced).
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from typing import Any, Dict, Optional

log = logging.getLogger("frnadn.chat")
OK_AL = ("OK", "ADMIN", "OWNER", "NETOWNER")
MAX_LEN = 400


class ChatError(Exception):
    """Message is shown to the admin."""


def clean_text(text: str) -> str:
    """One line, no control characters, no <> (the FRN protocol is XML-like), at most MAX_LEN characters."""
    t = re.sub(r"[\x00-\x1f\x7f]+", " ", str(text or ""))
    t = t.replace("<", "‹").replace(">", "›")
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAX_LEN]


def _field(v: str) -> str:
    return re.sub(r"[<>\r\n,]", " ", str(v or "")).strip()[:60]


class _Conn:
    def __init__(self, room: str, reader: asyncio.StreamReader, writer: asyncio.StreamWriter, al: str):
        self.room, self.r, self.w, self.al = room, reader, writer, al
        self.since = self.last = time.time()
        self.sent = 0
        self.tasks = []

    @property
    def alive(self) -> bool:
        return not self.w.is_closing() and all(not t.done() for t in self.tasks)

    async def _drain(self) -> None:          # everything the server sends (audio, client lists, messages) – not needed here
        while True:
            d = await self.r.read(65536)
            if not d:
                return

    async def _ping(self) -> None:           # the FRN keep-alive: P about every second, like a real client
        while True:
            self.w.write(b"P\r\n")
            await self.w.drain()
            await asyncio.sleep(1.0)

    def start(self) -> None:
        self.tasks = [asyncio.ensure_future(self._drain()), asyncio.ensure_future(self._ping())]

    async def close(self) -> None:
        for t in self.tasks:
            t.cancel()
        try:
            self.w.write_eof()
        except Exception:      # noqa: BLE001
            pass
        self.w.close()


class ChatSender:
    def __init__(self, settings, host: str = "127.0.0.1"):
        self.settings, self.host = settings, host
        self.conns: Dict[str, _Conn] = {}
        self.lock = asyncio.Lock()
        self.recent: Dict[str, list] = {}

    def configured(self) -> bool:
        s = self.settings.all()
        return bool(s.get("chat.send_enabled") and s.get("chat.email") and s.get("chat.password") and s.get("chat.callsign"))

    async def _connect(self, room: str) -> _Conn:
        s = self.settings.all()
        if not self.configured():
            raise ChatError("Writing in the chat is not set up – Settings → 💬 Room chat: FRN account (e-mail, password) and callsign.")
        port = int(s["frn.port"])
        try:
            r, w = await asyncio.wait_for(asyncio.open_connection(self.host, port), 8)
        except (OSError, asyncio.TimeoutError) as e:
            raise ChatError(f"The FRN server does not answer on port {port} ({e or 'timeout'}).") from None
        on = _field(s["chat.callsign"]).upper() + (", " + _field(s.get("chat.name")) if s.get("chat.name") else "")
        w.write(f"CT:<VX>2014003</VX><EA>{_field(s['chat.email'])}</EA><PW>{s['chat.password']}</PW><ON>{on}</ON><CL>2</CL>"
                f"<BC>PC Only</BC><DS>ADN-FRN Dashboard</DS><NN>{_field(s.get('chat.country') or 'Germany')}</NN>"
                f"<CT>{_field(s.get('chat.city') or 'Dashboard')}</CT><NT>{_field(room)}</NT>\r\n".encode())
        await w.drain()
        try:
            await asyncio.wait_for(r.readline(), 10)                       # protocol version
            line = (await asyncio.wait_for(r.readline(), 15)).decode("utf-8", "replace")
        except (asyncio.TimeoutError, OSError):
            w.close()
            raise ChatError("The FRN server did not answer the login (SystemManager slow?) – try again.") from None
        m = re.search(r"<AL>(.*?)</AL>", line)
        al = m.group(1) if m else ""
        if al not in OK_AL:
            w.close()
            why = {"WRONG": "wrong e-mail or password of the chat account", "BLOCK": "the chat account is blocked on this server",
                   "": "no answer"}.get(al, al)
            raise ChatError(f"Login of the chat account refused: {why}. Settings → 💬 Room chat.")
        w.write(b"RX0\r\n")
        await w.drain()
        c = _Conn(room, r, w, al)
        c.start()
        log.info("chat account in room %s (%s)", room, al)
        return c

    async def send(self, room: str, text: str, author: str) -> Dict[str, Any]:
        s = self.settings.all()
        msg = clean_text(text)
        if not msg:
            raise ChatError("Empty message.")
        now = time.time()
        q = [t for t in self.recent.get(author, []) if t > now - 60]
        if len(q) >= 20:
            raise ChatError("At most 20 messages per minute.")
        if s.get("chat.sign"):
            msg = clean_text(f"[{author}] {msg}")
        async with self.lock:
            c = self.conns.get(room)
            if c and not c.alive:
                await c.close()
                c = None
            if c is None:
                c = self.conns[room] = await self._connect(room)
                await asyncio.sleep(0.4)                                    # let the server put us in the room first
            c.w.write(f"TM:<ID></ID><MS>{msg}</MS>\r\n".encode("utf-8"))
            await c.w.drain()
            c.last, c.sent = time.time(), c.sent + 1
        self.recent[author] = q + [now]
        return {"room": room, "text": msg, "callsign": _field(s["chat.callsign"]).upper()}

    async def tidy(self) -> None:
        """Leave rooms where nothing was written for chat.stay_min minutes (0 = stay connected)."""
        stay = int(self.settings.get("chat.stay_min") or 0)
        for room, c in list(self.conns.items()):
            if not c.alive or (stay and time.time() - c.last > stay * 60) or not self.settings.get("chat.send_enabled"):
                await c.close()
                self.conns.pop(room, None)

    async def close_all(self) -> None:
        for c in list(self.conns.values()):
            await c.close()
        self.conns.clear()

    def state(self) -> Dict[str, Any]:
        return {"configured": self.configured(),
                "rooms_state": [{"room": r, "since": c.since, "last": c.last, "sent": c.sent, "al": c.al, "alive": c.alive}
                          for r, c in self.conns.items()]}
