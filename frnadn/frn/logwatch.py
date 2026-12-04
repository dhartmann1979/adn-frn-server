"""
Live state of the Java FRN server, read from its two log files:

  logs/server.log           logins (CTRequest with e-mail and type), CONNECT/DISCONNECT,
                            voice start/stop with duration, text messages, errors
  logs/server_clients.log   "Logger2": the complete client list of a room after every change
                            (<net>, <rid>, <on>, <bc>, <cty>, <ctry>, <dscr>, <st>, <mt>, <spk>)

server_clients.log was added by the author of the Java server exactly for this purpose
(own client list displays). server.log brings the details that list does not have.
Both files are written by our own log4j.xml (see javasrv.py) and rotate; the reader
follows the rotation.
"""
from __future__ import annotations

import asyncio
import collections
import html
import logging
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

from .. import clientsw
from .roles import RoleBook, norm_id

log = logging.getLogger("frnadn.frn")

LINE_RE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),(\d{3})\s+(?:(\w+)\s+)?-\s(.*)$")
CLIENT_RE = re.compile(r"^\{(.*?) \[(.*)\]\}: (.*)$")
CT_KEYS = ("version", "email_address", "password", "operator_name", "client_type", "band_channel", "description", "country",
           "city", "network")
CT_RE = re.compile(r"(\w+)=(.*?)(?=, (?:%s)=|$)" % "|".join(CT_KEYS))
RESP_RE = re.compile(r"server response: AL=(\w+), NT=(.*?), ID=(.*?), MT=")
STOP_RE = re.compile(r"Voice transmission stopped\.\s*(?:(\d+)m)?(?:(\d+)s)?(?:(\d+)ms)?")
TM_RE = re.compile(r"TMRequest \[id=(.*?), message=(.*)\]$")
# 2.47: moderation requests of the FRN protocol (AA/DA/MC/UM/BC/UC carry the client <ID>), e.g. "AARequest [id=~bf8d~]"
ACL_RE = re.compile(r"(MC|UM|BC|UC|AA|DA|AT|DT|ETX|RTX|ENA|TXR)Request \[(?:\w+=)?([^,\]]*)")
L2_RE = re.compile(r"<net>(.*?)</net><rid>(\d+)</rid><on>(.*?)</on><bc>(.*?)</bc><cty>(.*?)</cty><ctry>(.*?)</ctry>"
                   r"<dscr>(.*?)</dscr><st>(.*?)</st><mt>(.*?)</mt><spk>(.*?)</spk>")
SYSMAN_ERRORS = {
    "4": "SystemManager: wrong credentials – check the FRN account e-mail and password",
    "5": "SystemManager: this server is not reachable from the internet – check server address, port forwarding and firewall",
    "6": "SystemManager: server version too old – install the update",
    "7": "SystemManager: access denied",
    "8": "SystemManager: this address and port are already used by another FRN server",
    "9": "SystemManager: the same credentials are already online on another server",
}
STATUS = {"qrv": 0, "qrl": 1, "qrt": 2}
# 2.74: every moderation request (MC/UM/BC/UC/AA/DA …) is traced with the server lines of the next seconds – why did a mute
# not work, why was the sender disconnected?
MOD_TRACE_S = 6.0
MOD_TRACE_LINES = 60
MOD_TRACE_KEEP = 30
ROLE_HOLD_S = 20.0          # 2.77: an AA/DA shows at once, but only stays if the FRN server writes it into its admin list
TRACE_BAD_RE = re.compile(r"Exception|ERROR|WARN|not FRN protocol compliant|CLIENT DISCONNECT|terminated", re.I)
CL_CROSSLINK, CL_GATEWAY, CL_PCONLY = 0, 1, 2


def fix_text(s: str) -> str:
    """Clients that send UTF-8 where the server expects Latin-1 show up as "MÃ¼nchen": repair that."""
    if "Ã" in s or "Â" in s:
        try:
            return s.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return s


def parse_ts(date: str, ms: str) -> float:
    try:
        return datetime.strptime(date, "%Y-%m-%d %H:%M:%S").timestamp() + int(ms) / 1000
    except ValueError:
        return time.time()


def split_on(on: str) -> Tuple[str, str]:
    call, _, name = (on or "").partition(",")
    return call.strip().upper(), name.strip()


ROLES = {"OWNER": "owner", "NETOWNER": "netowner", "ADMIN": "admin"}


def tcp_listening(port: int, proc: str = "/proc/net") -> Optional[bool]:
    """2.48: Is a socket in state LISTEN on this TCP port (IPv4 or IPv6)? Read from /proc/net/tcp{,6} – without
    connecting, so the Java server writes no "Client behaviour not FRN protocol compliant (no input)" line.
    None if the kernel tables cannot be read (not Linux, sandbox)."""
    try:
        port = int(port)
    except (TypeError, ValueError):
        return None
    if not 0 < port < 65536:
        return None
    want, seen = f"{port:04X}", False
    for name in ("tcp", "tcp6"):
        try:
            with open(os.path.join(proc, name), encoding="ascii", errors="replace") as f:
                rows = f.read().splitlines()[1:]
        except OSError:
            continue
        seen = True
        for row in rows:
            cols = row.split()
            if len(cols) > 3 and cols[3] == "0A" and cols[1].rsplit(":", 1)[-1].upper() == want:
                return True
    return False if seen else None


# 2.48: harmless lines of the Java server – a station disconnects, a connection without FRN login (keep-alive probe of
# older versions, port scanner, SystemManager check). They are counted, not shown as errors (journal view, crash reports).
NOISE = (
    (re.compile(r"Client behaviour not FRN protocol compliant \(no input\)"), "Verbindung ohne FRN-Anmeldung (Portscanner, Prüfung)"),
    (re.compile(r"main loop, IOException msg='end of stream"), "Station hat die Verbindung beendet (end of stream)"),
    (re.compile(r"IOException msg='Connection reset"), "Verbindung von der Gegenseite zurückgesetzt"),
    (re.compile(r"IOException msg='(?:Broken pipe|Socket closed)"), "Verbindung bereits geschlossen"),
)


def split_noise(text: str) -> Tuple[List[str], Dict[str, int]]:
    """Journal/log text → (lines that matter, {harmless kind: count})."""
    keep: List[str] = []
    noise: Dict[str, int] = {}
    for line in (text or "").splitlines():
        for rx, label in NOISE:
            if rx.search(line):
                noise[label] = noise.get(label, 0) + 1
                break
        else:
            keep.append(line)
    return keep, noise


def quiet_text(text: str) -> str:
    """The text without harmless lines, with a short summary of what was hidden at the top."""
    keep, noise = split_noise(text)
    if not noise:
        return text
    head = "── ausgeblendet (harmlos): " + " · ".join(f"{n}× {k}" for k, n in sorted(noise.items(), key=lambda kv: -kv[1])) + " ──"
    return "\n".join([head] + (keep or ["(nur harmlose Meldungen)"]))


def role_of(access: str) -> str:
    """AL of the server response → owner (server owner), netowner (owner of the room), admin or "" (normal station)."""
    return ROLES.get(str(access or "").upper(), "")


def app_public(app: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """What everybody may see of a registered N8-Client: name, version, platform, mode."""
    if not app:
        return None
    return {k: app.get(k, "") for k in ("name", "version", "os", "mode")}


def type_of_band(band: str) -> int:
    b = (band or "").strip().lower()
    if b in ("pc only", "pc-only", "pconly", "parrot", ""):
        return CL_PCONLY
    if b.startswith("crosslink"):
        return CL_CROSSLINK
    return CL_GATEWAY


@dataclass(eq=False)
class LClient:
    on: str
    callsign: str = ""
    name: str = ""
    email: str = ""
    cid: str = ""
    client: int = CL_PCONLY
    band: str = ""
    descr: str = ""
    country: str = ""
    city: str = ""
    peer: str = ""
    access: str = "OK"
    muted: bool = False
    status: int = 0
    joined: float = field(default_factory=time.time)
    is_parrot: bool = False
    app: Dict[str, Any] = field(default_factory=dict)    # 2.46: N8-Client registered itself (POST /api/n8/hello)
    acl_role: Optional[str] = None     # 2.77: role from server.properties/AdminList (RoleBook); None = not checked yet
    guess: Optional[str] = None        # 2.77: role expected after an AA/DA until the admin list confirms it
    hold_until: float = 0.0
    hold_sig: Optional[float] = None
    portal_set: Optional[str] = None   # 2.78: admin set/removed in the portal ("admin"/"") – FRN server uses it after a restart

    @property
    def role(self) -> str:
        """owner · netowner · admin · '' – from the server's files (2.77), before the first check from the AL of the login."""
        return self.acl_role if self.acl_role is not None else role_of(self.access)

    @property
    def pending(self) -> bool:
        """Role shown but not yet in effect: AA/DA waiting for the admin list, or set in the portal until the FRN restart."""
        return self.guess is not None or self.portal_set is not None

    def public(self) -> Dict[str, Any]:
        return {"callsign": self.callsign, "name": self.name, "client": self.client, "band": self.band, "descr": self.descr,
                "country": self.country, "city": self.city, "cid": self.cid or self.on, "status": self.status, "muted": self.muted,
                "since": self.joined, "access": self.access, "parrot": self.is_parrot,
                "sw": clientsw.detect(self.band, self.descr, self.name, self.client, self.is_parrot),
                "role": self.role, "role_pending": self.pending, "restart_wait": self.portal_set is not None, "app": app_public(self.app)}


@dataclass(eq=False)
class RoomState:
    name: str
    id: int
    cfg: Dict[str, Any]
    clients: List[LClient] = field(default_factory=list)
    talker: Optional[LClient] = None
    talk_start: float = 0.0
    talk_id: Optional[int] = None

    def find(self, on: str) -> Optional[LClient]:
        return next((c for c in self.clients if c.on == on), None)


class Tail:
    """Follows a log file across rotation (rename + new file) and truncation."""

    def __init__(self, path: Path):
        self.path = path
        self.f = None
        self.ino = None
        self.buf = ""

    def open(self, at_end: bool) -> None:
        try:
            self.f = open(self.path, "r", encoding="utf-8", errors="replace")
            st = os.fstat(self.f.fileno())
            self.ino = st.st_ino
            if at_end:
                self.f.seek(0, os.SEEK_END)
        except FileNotFoundError:
            self.f, self.ino = None, None

    def lines(self) -> List[str]:
        out: List[str] = []
        if self.f is None:
            self.open(False)
            if self.f is None:
                return out
        chunk = self.f.read()
        if chunk:
            self.buf += chunk
        try:
            st = os.stat(self.path)
            if st.st_ino != self.ino or st.st_size < self.f.tell():
                rest = self.f.read()
                if rest:
                    self.buf += rest
                self.f.close()
                self.open(False)
        except FileNotFoundError:
            pass
        if "\n" in self.buf:
            *full, self.buf = self.buf.split("\n")
            out = [x.rstrip("\r") for x in full]
        return out

    def close(self) -> None:
        if self.f:
            self.f.close()
            self.f = None


def port_listening(port: int, proc: Path = Path("/proc/net")) -> bool:
    """True if a TCP socket listens on [port] (any address) – read from the kernel table, without connecting."""
    return bool(tcp_listening(port, str(proc)))


class LogWatch:
    """Feeds the dashboard (sink = Live) from the logs of the Java FRN server."""

    listen_src = ""                            # 2.48: "log" (server.log) or "socket" (LISTEN socket found in /proc/net)

    def __init__(self, store, sink, home: Path, java):
        self.store = store
        self.sink = sink
        self.home = Path(home)
        self.java = java                       # JavaServer (status, version)
        self.rooms: Dict[str, RoomState] = {}
        self.pending: Dict[str, Dict[str, Any]] = {}        # operator name -> CTRequest details
        self.ips: Deque[Tuple[float, str]] = collections.deque(maxlen=50)   # (time, address) of "socket connect from ip …"
        self.listen: List[str] = []
        self.listen_src = ""
        self.started: Optional[float] = None
        self.error = ""
        self.error_ts = 0.0
        self.version = ""
        self.service = "unknown"
        self.restarts = 0
        self._task: Optional[asyncio.Task] = None
        self._tails: List[Tuple[Tail, Any]] = []
        self.modtrace: Deque[Dict[str, Any]] = collections.deque(maxlen=MOD_TRACE_KEEP)   # 2.74: moderation diagnosis
        self._trace: Optional[Dict[str, Any]] = None
        self.roles = RoleBook(self.home)       # 2.77: roles from server.properties and AdminListNN.xml
        self.reload_rooms()

    # ------------------------------------------------------------ rooms
    def reload_rooms(self) -> None:
        rows = {r["name"]: r for r in self.store.rooms() if r["enabled"]}
        for name in list(self.rooms):
            if name not in rows:
                for c in list(self.rooms[name].clients):
                    self.sink.left(name, c, "room closed")
                del self.rooms[name]
        for name, row in rows.items():
            if name in self.rooms:
                self.rooms[name].cfg = row
                self.rooms[name].id = row["idx"] if row["idx"] is not None else 99
            else:
                self.rooms[name] = RoomState(name, row["idx"] if row["idx"] is not None else 99, row)
        self.rooms = dict(sorted(self.rooms.items(), key=lambda kv: (kv[1].cfg.get("position", 0), kv[1].id)))

    def _room(self, name: str) -> RoomState:
        r = self.rooms.get(name)
        if r is None:                          # a room the server knows but the database not (yet)
            r = self.rooms[name] = RoomState(name, 99, {"name": name, "hidden": 0, "tot": 0, "parrot": 0})
        return r

    # ------------------------------------------------------------ state for the dashboard
    def state(self) -> Dict[str, Any]:
        # SystemManager errors are upstream warnings, not proof that the Java process stopped.
        running = self.service == "active" and bool(self.listen)
        return {"running": running, "service": self.service, "started": self.started, "listen": self.listen,
                "listen_src": self.listen_src,
                "error": self.error, "warning": self.error, "version": self.version, "restarts": self.restarts,
                "clients": sum(1 for r in self.rooms.values() for c in r.clients if not c.is_parrot)}

    def _state_changed(self) -> None:
        self.sink.server_state(self.state())

    def _frn_port(self) -> int:
        try:
            return int(self.java.settings.get("frn.port") or 0)
        except Exception:                      # noqa: BLE001
            return 0

    def frn_port(self) -> int:
        return self._frn_port() or 10024

    def check_listen(self) -> bool:
        """2.47.2/2.48: Server active but no "server listening on port" line known (server.log rolls every hour – after a
        restart of the dashboard the line can be in an older file or gone): ask the kernel whether the FRN port is in LISTEN
        state – without connecting (a connection without login is logged by the Java server as "no input"). True if found."""
        if self.service != "active" or self.listen:
            return bool(self.listen)
        port = self.frn_port()
        if port_listening(port):
            self.listen, self.listen_src = [str(port)], "socket"
            return True
        return False

    async def poll_service(self) -> None:
        try:
            st = await self.java.status()
        except Exception:                      # pragma: no cover
            return
        old = (self.service, self.restarts, list(self.listen))
        self.service, self.restarts = st.get("active", "unknown"), st.get("restarts", 0)
        if self.service != "active" and old[0] == "active":
            self._server_gone("server stopped")
        self.check_listen()
        if (self.service, self.restarts, self.listen) != old:
            self._state_changed()

    def _server_gone(self, reason: str) -> None:
        for r in self.rooms.values():
            if r.talker:
                self._talk_end(r, time.time(), None)
            for c in list(r.clients):
                self.sink.left(r.name, c, reason)
            r.clients.clear()
        self.listen = []

    # ------------------------------------------------------------ start / stop
    async def start(self) -> None:
        logs = self.home / "logs"
        self._seed(logs)
        main, clients = Tail(logs / "server.log"), Tail(logs / "server_clients.log")
        main.open(True)
        clients.open(True)
        self._tails = [(main, self.feed_main), (clients, self.feed_clients)]
        self._task = asyncio.ensure_future(self._loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        for t, _ in self._tails:
            t.close()

    async def _loop(self) -> None:
        n = 0
        while True:
            try:
                if n % 33 == 0:
                    await self.poll_service()
                if n % 10 == 0:
                    self.apply_roles()
                for t, fn in self._tails:
                    lines = t.lines()
                    if lines:
                        fn(lines)
            except Exception:
                log.exception("log watch")
            n += 1
            await asyncio.sleep(0.3)

    def _seed(self, logs: Path) -> None:
        """After a start of the dashboard: the last client list of every room, unless the server restarted since."""
        start_ts = 0.0
        try:
            for line in (logs / "server.log").read_text(encoding="utf-8", errors="replace").splitlines():
                m = LINE_RE.match(line)
                if not m:
                    continue
                msg = m.group(4)
                if msg.startswith("server started at"):
                    start_ts = parse_ts(m.group(1), m.group(2))
                    self.started = start_ts
                    self.error = ""
                    self.listen = []
                self._meta(msg, m.group(3) or "", parse_ts(m.group(1), m.group(2)))
        except FileNotFoundError:
            pass
        if not start_ts and not self.listen:
            self._seed_rotated(logs)
        last: Dict[str, Tuple[int, float, List[Tuple]]] = {}
        try:
            for line in (logs / "server_clients.log").read_text(encoding="utf-8", errors="replace").splitlines():
                m = LINE_RE.match(line)
                e = L2_RE.search(fix_text(line)) if m else None
                if not e:
                    continue
                ts, rid = parse_ts(m.group(1), m.group(2)), int(e.group(2))
                net = html.unescape(e.group(1))
                cur = last.get(net)
                if cur is None or cur[0] != rid:
                    last[net] = (rid, ts, [])
                last[net][2].append(e.groups())
        except FileNotFoundError:
            pass
        for net, (rid, ts, rows) in last.items():
            if ts + 1 < start_ts:
                continue
            room = self._room(net)
            for g in rows:
                if g[2] == "null":
                    continue
                c = self._client_from_l2(g, ts)
                room.clients.append(c)
                self._init_role(room, c)
                self.sink.joined(room.name, c)

    def _seed_rotated(self, logs: Path, max_files: int = 48) -> None:
        """2.48: server.log rotates every hour (server.log_YYYY-MM-DD-HH.log). Was the Java server started before the current
        hour, its start and "server listening on port" lines are in an older file: look there, newest first, up to its start."""
        try:
            files = sorted(logs.glob("server.log_*"), key=lambda p: p.stat().st_mtime, reverse=True)[:max_files]
        except OSError:
            return
        for p in files:
            ports: List[str] = []
            started = 0.0
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if "server started at" not in line and "server listening on port" not in line \
                                and "Java FRN_Server V" not in line:
                            continue
                        m = LINE_RE.match(line.rstrip("\n"))
                        if not m:
                            continue
                        msg = m.group(4)
                        if msg.startswith("server started at"):
                            started, ports = parse_ts(m.group(1), m.group(2)), []
                        elif msg.startswith("server listening on port"):
                            ports.append(msg.rsplit(" ", 1)[-1])
                        else:
                            self._meta(msg, m.group(3) or "", parse_ts(m.group(1), m.group(2)))
            except OSError:
                continue
            if started or ports:
                self.listen = list(dict.fromkeys(ports))
                self.listen_src = "log" if ports else ""
                if started:
                    self.started = self.started or started
                return

    # ------------------------------------------------------------ server_clients.log
    def _client_from_l2(self, g: Tuple, ts: float) -> LClient:
        on = html.unescape(g[2])
        call, name = split_on(on)
        band = html.unescape(g[3])
        p = self.pending.get(on, {})
        if band == "Parrot":
            call, name = "Parrot", on
        return LClient(on=on, callsign=call, name=name, band=band, city=html.unescape(g[4]), country=html.unescape(g[5]),
                       descr=html.unescape(g[6]), status=STATUS.get(g[7], 0), muted=g[8] == "1", joined=ts,
                       client=p.get("client", type_of_band(band)), email=p.get("email", ""), peer=p.get("peer", ""),
                       is_parrot=band == "Parrot")

    def feed_clients(self, lines: List[str]) -> None:
        groups: Dict[str, Tuple[int, float, List[Tuple]]] = {}
        for line in lines:
            m = LINE_RE.match(line)
            e = L2_RE.search(fix_text(line)) if m else None
            if not e:
                continue
            net, rid, ts = html.unescape(e.group(1)), int(e.group(2)), parse_ts(m.group(1), m.group(2))
            cur = groups.get(net)
            if cur is None or cur[0] != rid:
                groups[net] = (rid, ts, [])
            groups[net][2].append(e.groups())
        for net, (rid, ts, rows) in groups.items():
            room = self._room(net)
            seen = set()
            changed = False
            for g in rows:
                if g[2] == "null":
                    continue
                on = html.unescape(g[2])
                seen.add(on)
                c = room.find(on)
                if c is None:
                    c = self._client_from_l2(g, ts)
                    room.clients.append(c)
                    self._init_role(room, c)
                    self.sink.joined(room.name, c)
                    changed = True
                    continue
                muted, status = g[8] == "1", STATUS.get(g[7], c.status)
                if (muted, status) != (c.muted, c.status):
                    c.muted, c.status = muted, status
                    changed = True
            for c in list(room.clients):          # missed a disconnect: gone from the list for a while
                if c.on not in seen and c.joined < ts - 3:
                    self._leave(room, c, "gone")
                    changed = True
            if changed:
                self.sink.updated(room.name)

    # ------------------------------------------------------------ server.log
    def _meta(self, msg: str, level: str, ts: float) -> bool:
        """Server-wide lines. True if the state changed."""
        m = re.match(r"server listening on port (\d+)", msg)
        if m:
            port = m.group(1)
            if self.listen_src != "log":
                self.listen, self.listen_src = [], "log"
            if port not in self.listen:
                self.listen.append(port)
            return True
        if msg.startswith("server started at"):
            self.started, self.error = ts, ""
            return True
        m = re.search(r"Java FRN_Server V ([\d.]+) Build \[([\d.]+)\]", msg)
        if m:
            self.version = f"{m.group(1)} ({m.group(2)})"
            return True
        m = re.search(r"[Ee]rror\s*-(\d)\b", msg)
        if m and m.group(1) in SYSMAN_ERRORS:
            self.error, self.error_ts = SYSMAN_ERRORS[m.group(1)], ts
            return True
        if level == "ERROR" and ("Sysman" in msg or "sysman" in msg) and "DSS" not in msg:
            self.error, self.error_ts = "SystemManager: " + msg[:200], ts
            return True
        if "Operating" in msg or ("SC request" in msg and "AL=0" in msg):
            if self.error.startswith("SystemManager"):
                self.error = ""
                return True
        return False

    def feed_main(self, lines: List[str]) -> None:
        state_changed = False
        for line in lines:
            m = LINE_RE.match(line)
            self._trace_feed(line, parse_ts(m.group(1), m.group(2)) if m else None)
            if not m:
                continue
            ts, level, msg = parse_ts(m.group(1), m.group(2)), m.group(3) or "", fix_text(m.group(4))
            try:
                if msg.startswith("server started at"):
                    self._server_gone("server restart")
                    self.listen = []
                if self._meta(msg, level, ts):
                    state_changed = True
                    continue
                if msg.startswith("socket connect from ip "):
                    self.ips.append((ts, msg.rsplit(" ", 1)[-1]))
                    continue
                if msg.startswith("CTRequest ["):
                    d = dict(CT_RE.findall(msg[len("CTRequest ["):].rstrip("]")))
                    on = d.get("operator_name", "")
                    try:
                        ctype = int(d.get("client_type", "2"))
                    except ValueError:
                        ctype = CL_PCONLY
                    self.pending[on] = {"email": d.get("email_address", "").lower(), "client": ctype,
                                        "band": d.get("band_channel", ""), "descr": d.get("description", ""),
                                        "country": d.get("country", ""), "city": d.get("city", ""), "room": d.get("network", ""),
                                        "peer": self._peer(ts), "ts": ts}
                    if len(self.pending) > 500:
                        for k in list(self.pending)[:100]:
                            self.pending.pop(k, None)
                    continue
                c = CLIENT_RE.match(msg)
                if c:
                    self._client_line(c.group(1), c.group(2), c.group(3), ts)
            except Exception:
                log.exception("log line: %s", line)
        if state_changed:
            self._state_changed()

    def _peer(self, ts: float) -> str:
        """2.47.1: the address of a login = the latest "socket connect" right before its CTRequest. Before, the oldest
        waiting address was taken – connections that never log in (keep-alive check of n8-admin.sh, port scanners,
        the SystemManager) piled up and every later station got an address of someone else."""
        ip = ""
        while self.ips:
            t, a = self.ips.pop()
            if not ip and ts - t <= 30:
                ip = a
        return ip

    def _client_line(self, room_name: str, on: str, rest: str, ts: float) -> None:
        m = RESP_RE.match(rest)
        if m:
            p = self.pending.setdefault(on, {})
            p.update(access=m.group(1), cid=m.group(3).strip(), room=m.group(2) or room_name)
            if m.group(1) in ("WRONG", "BLOCK"):
                call, _ = split_on(on)
                self.sink.denied({"callsign": call, "email": p.get("email", ""), "room": room_name},
                                 "wrong password" if m.group(1) == "WRONG" else "blocked", p.get("peer", ""))
            return
        if rest.startswith(">>> CLIENT CONNECT"):
            room = self._room(room_name)
            p = self.pending.get(on, {})
            c = room.find(on)
            call, name = split_on(on)
            new = c is None
            if new:
                c = LClient(on=on, callsign=call, name=name, joined=ts)
                room.clients.append(c)
            c.email, c.peer, c.cid = p.get("email", c.email), p.get("peer", c.peer), p.get("cid", c.cid)
            c.access, c.client = p.get("access", c.access), p.get("client", c.client)
            c.band = p.get("band") or c.band
            c.descr, c.country, c.city = p.get("descr", c.descr), p.get("country", c.country), p.get("city", c.city)
            c.is_parrot = c.band == "Parrot" or c.email.startswith("parrot@")
            if c.is_parrot:
                c.callsign, c.name = "Parrot", on
            if new:
                self._init_role(room, c)
                self.sink.joined(room.name, c)
            else:
                self._init_role(room, c)
                self.sink.enrich(room.name, c)
            self.sink.updated(room.name)
            if c.email:
                try:
                    self.store.account_seen(c.email)
                except Exception:
                    pass
            return
        if rest.startswith(">>> CLIENT DISCONNECT"):
            room = self.rooms.get(room_name)
            c = room.find(on) if room else None
            if c:
                self._leave(room, c, "disconnected")
            return
        if rest.startswith("Voice transmission started"):
            room = self._room(room_name)
            c = room.find(on)
            if c is None:
                return
            if room.talker:
                self._talk_end(room, ts, None)
            room.talker, room.talk_start = c, ts
            room.talk_id = self.sink.talk_start(room.name, c, ts)
            return
        m = STOP_RE.match(rest)
        if m:
            room = self.rooms.get(room_name)
            if room and room.talker and room.talker.on == on:
                dur = int(m.group(1) or 0) * 60 + int(m.group(2) or 0) + int(m.group(3) or 0) / 1000
                self._talk_end(room, ts, dur)
            return
        m = TM_RE.match(rest)
        if m:
            room = self.rooms.get(room_name)
            c = room.find(on) if room else None
            if c and not m.group(1).strip():
                self.sink.chat(room.name, c, m.group(2), False)
            return
        m = ACL_RE.match(rest)
        if m:
            self.sink.config_changed(f"{room_name}: {on} – {rest[:200]}")
            self._trace_start(room_name, on, m.group(1), m.group(2).strip(), rest, ts)
            self._acl_request(room_name, on, m.group(1), m.group(2).strip())

    # ------------------------------------------------------------ 2.74: moderation diagnosis
    def _trace_start(self, room_name: str, on: str, cmd: str, target: str, request: str, ts: float) -> None:
        self._trace_close()
        room = self.rooms.get(room_name)
        want = target.strip().strip("~").lower()
        hit = None
        for r in ([room] if room else []) + [x for x in self.rooms.values() if x is not room]:
            hit = next((c for c in r.clients if c.cid and c.cid.strip().strip("~").lower() == want), None)
            if hit:
                break
        sender = room.find(on) if room else None
        self._trace = {"ts": ts, "room": room_name, "sender": on, "sender_access": sender.access if sender else "",
                       "cmd": cmd, "target": target, "request": request[:300],
                       "target_station": hit.on if hit else "", "target_id_known": hit is not None,
                       "lines": [], "disconnected": False, "problems": [], "verdict": ""}
        self.modtrace.append(self._trace)

    def _trace_feed(self, line: str, ts: Optional[float]) -> None:
        t = self._trace
        if t is None:
            return
        if ts is not None and ts - t["ts"] > MOD_TRACE_S:
            self._trace_close()
            return
        if len(t["lines"]) < MOD_TRACE_LINES:
            t["lines"].append(fix_text(line)[:400])
        if TRACE_BAD_RE.search(line):
            if len(t["problems"]) < 10:
                t["problems"].append(fix_text(line)[:300])
            if t["sender"] and t["sender"] in line and "DISCONNECT" in line:
                t["disconnected"] = True

    def _trace_close(self) -> None:
        t, self._trace = self._trace, None
        if t is None:
            return
        if t["disconnected"]:
            why = next((p for p in t["problems"] if "DISCONNECT" not in p), "")
            t["verdict"] = f"Der FRN-Server hat {t['sender']} nach {t['cmd']} getrennt" + (f": {why}" if why else "")
        elif not t["target_id_known"]:
            t["verdict"] = f"Keine Station mit der ID {t['target']!r} bekannt"
        elif t["problems"]:
            t["verdict"] = "Server meldet: " + t["problems"][0]
        else:
            t["verdict"] = "Keine Auffälligkeit im Server-Log"
        if t["disconnected"] or t["problems"]:
            self.sink.config_changed(f"⚠ Moderation {t['cmd']} von {t['sender']}: {t['verdict'][:240]}")

    def moderation_trace(self) -> List[Dict[str, Any]]:
        if self._trace and time.time() - self._trace["ts"] > MOD_TRACE_S:
            self._trace_close()
        return list(reversed(self.modtrace))

    def _acl_request(self, room_name: str, on: str, cmd: str, target: str) -> None:
        """2.47: show granted/removed admin rights and mutes at once – the FRN server tells the station its new AL only
        at the next login. 2.75: AA/DA from owners, room owners and admins. 2.77: an AA/DA is only a guess until the FRN
        server writes it into its admin list (AdminListNN.xml); if the list does not change within ROLE_HOLD_S seconds
        the badge goes back to what the list says and the event log tells why."""
        room = self.rooms.get(room_name)
        if room is None or not target:
            return
        sender = room.find(on)
        want_id = target.strip().strip("~").lower()
        c = next((x for x in room.clients if x.cid and x.cid.strip().strip("~").lower() == want_id), None)
        if sender is None or c is None or c is sender:
            return
        changed = False
        if cmd in ("AA", "DA") and sender.role in ("owner", "netowner", "admin"):
            self.roles.refresh()
            c.guess = "admin" if cmd == "AA" else ""
            c.hold_until = time.time() + ROLE_HOLD_S
            c.hold_sig = self.roles.admin_sig.get(room.name)
            changed = self._set_role(room, c, self._role_for(room, c), "AA" if cmd == "AA" else "DA")
        elif cmd in ("MC", "UM") and sender.role in ("owner", "netowner", "admin"):
            want = cmd == "MC"
            if c.muted != want:
                c.muted, changed = want, True
                hook = getattr(self.sink, "acl_changed", None)
                if hook:
                    hook(room.name, c, cmd)
        if changed:
            self.sink.updated(room.name)

    # ------------------------------------------------------------ 2.77: roles from the server's own files
    def _role_for(self, room: RoomState, c: LClient) -> str:
        truth = self.roles.role(room.name, c.access, c.cid, c.email, c.callsign)
        if c.portal_set is not None and truth != c.portal_set:        # the list changed again (FRN client, Lists): no longer ours
            c.portal_set = None
        if c.guess is None:
            return truth
        if self.roles.admin_sig.get(room.name) != c.hold_sig:          # the server wrote its admin list: that is the answer
            c.guess = None
            return truth
        if time.time() < c.hold_until:
            return truth if truth in ("owner", "netowner") else c.guess
        guess, c.guess = c.guess, None                                  # nothing written: the server did not take it
        if truth != guess and truth not in ("owner", "netowner"):
            what = "Admin-Rechte für" if guess == "admin" else "Entzug der Admin-Rechte von"
            self.sink.config_changed(f"⚠ {what} {c.on} in {room.name} nicht bestätigt: die Admin-Liste des FRN-Servers "
                                     f"hat sich in {int(ROLE_HOLD_S)} s nicht geändert – Abzeichen zeigt wieder den Stand der Liste")
        return truth

    def _set_role(self, room: RoomState, c: LClient, new: str, why: str) -> bool:
        old = c.role
        first = c.acl_role is None
        c.acl_role = new
        if new == old:
            return False
        hook = getattr(self.sink, "role_changed", None)
        if hook:
            hook(room.name, c, old, new, why if not first else "list")
        return True

    def _init_role(self, room: RoomState, c: LClient) -> None:
        """Role of a station that just logged in (or whose login details just arrived) – no event, it is not a change."""
        if c.is_parrot:
            return
        try:
            self.roles.refresh()
            c.acl_role = self._role_for(room, c)
        except Exception:                      # noqa: BLE001
            log.exception("roles")

    def portal_admin(self, room_name: str, cid: str, on: bool) -> Optional[LClient]:
        """2.78: the portal wrote the admin list of the room (ACLStore.set_admin) – show the new role at once, marked as
        waiting for the restart of the FRN server (stations get a new LClient after it, the mark goes away by itself)."""
        room = self.rooms.get(room_name)
        want = norm_id(cid)
        c = next((x for x in room.clients if x.cid and norm_id(x.cid) == want), None) if room else None
        if c is None:
            return None
        self.roles.refresh()
        c.guess = None
        c.portal_set = "admin" if on else ""
        if self._set_role(room, c, self._role_for(room, c), "PA" if on else "PD"):
            self.sink.updated(room.name)
        return c

    def find_client(self, room_name: str, cid: str) -> Optional[LClient]:
        room = self.rooms.get(room_name)
        want = norm_id(cid)
        return next((x for x in room.clients if x.cid and norm_id(x.cid) == want and not x.is_parrot), None) if room else None

    def apply_roles(self) -> None:
        """Check the role of every station against server.properties and the admin lists (only re-read when changed)."""
        try:
            self.roles.refresh()
        except Exception:                      # noqa: BLE001 – a broken file must not stop the live view
            log.exception("roles")
            return
        for room in self.rooms.values():
            changed = False
            for c in room.clients:
                if c.is_parrot:
                    continue
                if self._set_role(room, c, self._role_for(room, c), "list"):
                    changed = True
            if changed:
                self.sink.updated(room.name)

    def roles_info(self) -> Dict[str, Any]:
        """For the admins: what the role check is based on (GET /api/admin/moderation)."""
        return {"server_owners": len(self.roles.server_owners),
                "room_owners": {k: len(v) for k, v in self.roles.room_owners.items()},
                "admin_lists": {k: [e.callsign or e.id or "?" for e in v] for k, v in self.roles.admins.items()},
                "errors": self.roles.errors,
                "stations": [{"room": r.name, "callsign": c.callsign, "id": c.cid, "access": c.access, "role": c.role,
                              "pending": c.guess, "portal": c.portal_set} for r in self.rooms.values() for c in r.clients if not c.is_parrot]}

    def _leave(self, room: RoomState, c: LClient, reason: str) -> None:
        if room.talker is c:
            self._talk_end(room, time.time(), None)
        if c in room.clients:
            room.clients.remove(c)
        self.sink.left(room.name, c, reason)

    def _talk_end(self, room: RoomState, ts: float, duration: Optional[float]) -> None:
        c, start, tid = room.talker, room.talk_start, room.talk_id
        room.talker, room.talk_id = None, None
        if c is None:
            return
        if duration is None:
            duration = max(0.0, ts - start)
        self.sink.talk_end(room.name, c, start, start + duration, duration, tid)
