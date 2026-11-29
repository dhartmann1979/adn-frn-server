"""
2.45: N8-Client stations make themselves known – without touching the FRN protocol.

The FRN login (CT:<VX>…</VX>…) stays exactly what every FRN server expects. After the login an N8-Client sends
one small HTTP request to the portal of the same server:

  POST /api/n8/hello   (header X-N8: 1)
  {"callsign": "DL1AAA", "id": "<ID of the login response>", "room": "Test",
   "name": "N8-Client", "version": "1.22.0", "os": "android", "mode": "client"}

The portal believes it only if a station with this callsign is online in this room right now, the ID matches the
one the FRN server gave it and – if both are of the same IP family – the request comes from the address of the
FRN connection. The answer lists the stations of that room with their role (owner, netowner, admin) and the
N8-Client they use, so the client can show the same badges as the dashboard. Nothing is stored for stations
that do not send it.
"""
from __future__ import annotations

import collections
import ipaddress
import re
import time
from typing import Any, Deque, Dict, List, Optional, Tuple

from .frn.logwatch import app_public, role_of

OS = ("windows", "macos", "linux", "android", "ios", "web", "other")
MODES = ("client", "crosslink", "gateway")
VERSION_RE = re.compile(r"[0-9A-Za-z.+_-]{1,24}")
NAME_RE = re.compile(r"N8[- ]Client[0-9A-Za-z .+_-]{0,16}")
PER_MINUTE = 20


class HelloError(Exception):
    def __init__(self, status: int, msg: str):
        super().__init__(msg)
        self.status, self.msg = status, msg


def _ip(s: str) -> Optional[ipaddress._BaseAddress]:
    s = str(s or "").strip().lstrip("/")
    if s.count(":") == 1:                       # "1.2.3.4:5678"
        s = s.split(":")[0]
    try:
        a = ipaddress.ip_address(s)
    except ValueError:
        return None
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        return a.ipv4_mapped
    return a


def same_origin(peer: str, remote: str) -> bool:
    """False only when both addresses are known, of the same family and different. Loopback (a station on the server
    itself, a proxy that hides the client) and IPv4 ↔ IPv6 (dual stack: FRN over IPv4, HTTPS over IPv6) cannot be
    compared."""
    a, b = _ip(peer), _ip(remote)
    if a is None or b is None or a.is_loopback or b.is_loopback or a.version != b.version:
        return True
    return a == b


class Hello:
    def __init__(self, live):
        self.live = live
        self.hits: Dict[str, Deque[float]] = {}

    def _limit(self, ip: str) -> None:
        now = time.time()
        q = self.hits.setdefault(ip, collections.deque())
        while q and q[0] < now - 60:
            q.popleft()
        if len(q) >= PER_MINUTE:
            raise HelloError(429, "Too many requests.")
        q.append(now)
        if len(self.hits) > 2000:
            for k in [k for k, v in self.hits.items() if not v or v[-1] < now - 60]:
                self.hits.pop(k, None)

    @staticmethod
    def check(b: Dict[str, Any]) -> Tuple[str, str, str, Dict[str, str]]:
        call = str(b.get("callsign") or "").strip().upper()
        cid = str(b.get("id") or "").strip()
        room = str(b.get("room") or "").strip()
        if not re.fullmatch(r"[A-Z0-9/._ -]{1,24}", call) or not cid or len(cid) > 40 or not room or len(room) > 64:
            raise HelloError(400, "callsign, id and room are needed.")
        name = str(b.get("name") or "N8-Client").strip()
        version = str(b.get("version") or "").strip()
        os_ = str(b.get("os") or "other").strip().lower()
        mode = str(b.get("mode") or "client").strip().lower()
        if not NAME_RE.fullmatch(name) or not VERSION_RE.fullmatch(version):
            raise HelloError(400, "name or version invalid.")
        return call, cid, room, {"name": name, "version": version, "os": os_ if os_ in OS else "other",
                                 "mode": mode if mode in MODES else "client"}

    def hello(self, b: Dict[str, Any], remote: str) -> Dict[str, Any]:
        self._limit(remote or "?")
        call, cid, room_name, app = self.check(b)
        srv = self.live.server
        room = srv.rooms.get(room_name) if srv else None
        c = None
        for x in (room.clients if room else ()):
            if x.callsign == call and not x.is_parrot and (not x.cid or x.cid == cid):
                c = x
                break
        if c is None:
            raise HelloError(404, "This station is not online in this room (yet).")
        if not same_origin(c.peer, remote):
            raise HelloError(403, "The request does not come from the address of the FRN connection.")
        first = c.app.get("version") != app["version"]
        c.app = {**app, "ts": time.time()}
        self.live.n8_hello(room.name, c, first)
        return {"ok": True, "room": room.name, "role": role_of(c.access), "stations": self.stations(room)}

    @staticmethod
    def stations(room) -> List[Dict[str, Any]]:
        return [{"id": x.cid, "callsign": x.callsign, "role": role_of(x.access), "app": app_public(x.app)}
                for x in room.clients if not x.is_parrot]
