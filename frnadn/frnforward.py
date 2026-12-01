"""🔀 2.61: FRN-Weiterleitung des Backups im Standby.

Solange der Backup im Standby ist (der Master läuft), ist sein FRN-Server aus – Stationen, die trotzdem noch die
Adresse des Backups anwählen (alte Einstellung im Client, DNS-Cache …), bekämen keine Antwort. Diese Klasse lauscht dann
selbst auf dem FRN-Port des Backups und reicht jede Verbindung Byte für Byte an den FRN-Server des Masters weiter
(reiner TCP-Proxy, das FRN-Protokoll wird nicht angefasst). Nur dieser eine Port, sonst nichts.

Sobald der Backup übernimmt (Master weg, Wartung, Standby aus), wird der Port sofort freigegeben und alle
weitergeleiteten Verbindungen werden getrennt – dann startet der eigene FRN-Server auf demselben Port.
"""
import asyncio
import ipaddress
import logging
import socket
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

log = logging.getLogger("frnadn.frnforward")

CONNECT_TIMEOUT = 10        # s bis der Master antworten muss
IDLE_TIMEOUT = 1800         # s ohne ein Byte in beide Richtungen → Verbindung zu (FRN-Clients senden alle paar Sekunden)
MAX_CONN = 400              # gleichzeitige Verbindungen insgesamt
MAX_PER_IP = 12             # gleichzeitige Verbindungen pro Absender-IP
CHUNK = 65536


class ForwardError(Exception):
    pass


def _addrs(host: str, port: int) -> Set[str]:
    try:
        return {str(ipaddress.ip_address(i[4][0].split("%", 1)[0])) for i in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
    except (OSError, ValueError, UnicodeError):
        return set()


def check_target(host: str, port: int, listen_port: int, own_hosts: List[str] = ()) -> Tuple[Set[str], str]:
    """Löst das Ziel auf und verhindert eine Schleife (Ziel = dieser Server). Gibt (Adressen, Fehler) zurück."""
    if not host:
        return set(), "no target – set the master (Dashboard of the partner) or a target address"
    if not 1 <= int(port or 0) <= 65535:
        return set(), f"target port {port} is not valid"
    ips = _addrs(host, port)
    if not ips:
        return set(), f"target {host} cannot be resolved"
    if int(port) == int(listen_port):
        if any(ipaddress.ip_address(i).is_loopback or ipaddress.ip_address(i).is_unspecified for i in ips):
            return ips, "the target is this server itself (loop)"
        own: Set[str] = set()
        for h in own_hosts:
            if h:
                own |= _addrs(h, port)
        if ips & own:
            return ips, f"the target {host} is this server itself (loop) – after the switch of IP / DNS set the target IP of the master"
    return ips, ""


class Forwarder:
    """Ein TCP-Listener, der an genau ein Ziel weiterleitet. start()/stop() sind idempotent."""

    def __init__(self) -> None:
        self.server: Optional[asyncio.AbstractServer] = None
        self.listen: Tuple[str, int] = ("", 0)
        self.target: Tuple[str, int] = ("", 0)
        self.since: Optional[float] = None
        self.error = ""
        self.total = 0
        self.failed = 0
        self.bytes_in = 0            # Station → Master
        self.bytes_out = 0           # Master → Station
        self.conns: Dict[int, Dict[str, Any]] = {}
        self.recent: Deque[Dict[str, Any]] = deque(maxlen=20)
        self._writers: Dict[int, List[asyncio.StreamWriter]] = {}
        self._tasks: Set[asyncio.Task] = set()
        self._seq = 0
        self._lock = asyncio.Lock()

    @property
    def running(self) -> bool:
        return self.server is not None

    async def start(self, port: int, host: str, target_port: int, bind: str = "") -> Dict[str, Any]:
        """Lauscht auf ``bind:port`` und leitet an ``host:target_port`` weiter. Läuft er schon mit anderem Ziel: neu."""
        async with self._lock:
            if self.server is not None and self.listen == (bind, int(port)):
                self.target = (host, int(target_port))      # neues Ziel gilt für neue Verbindungen
                self.error = ""
                return self.status()
            await self._close()
            try:
                self.server = await asyncio.start_server(self._handle, host=bind or None, port=int(port),
                                                         reuse_address=True, backlog=128)
            except OSError as e:
                self.server = None
                self.error = f"port {port} is busy ({e.strerror or e})"
                return self.status()
            self.listen, self.target, self.since, self.error = (bind, int(port)), (host, int(target_port)), time.time(), ""
            log.info("FRN-Weiterleitung an: Port %s → %s:%s", port, host, target_port)
            return self.status()

    async def stop(self, why: str = "") -> int:
        """Gibt den Port frei und trennt alle weitergeleiteten Verbindungen. Gibt deren Anzahl zurück."""
        async with self._lock:
            n = len(self.conns)
            was = self.server is not None
            await self._close()
            if was:
                log.info("FRN-Weiterleitung aus (%s), %d Verbindung(en) getrennt", why or "stop", n)
            return n

    async def _close(self) -> None:
        srv, self.server, self.since = self.server, None, None
        if srv is not None:
            srv.close()
        for ws in list(self._writers.values()):
            for w in ws:
                try:
                    w.close()
                except Exception:  # noqa: BLE001
                    pass
        for t in list(self._tasks):
            t.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        self._writers.clear()
        self.conns.clear()
        if srv is not None:
            try:
                await asyncio.wait_for(srv.wait_closed(), 3)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001 – Port ist trotzdem frei
                pass

    def status(self) -> Dict[str, Any]:
        return {"running": self.running, "port": self.listen[1] or None, "target": f"{self.target[0]}:{self.target[1]}" if self.target[0] else "",
                "since": self.since, "error": self.error, "active": len(self.conns), "total": self.total, "failed": self.failed,
                "bytes_in": self.bytes_in, "bytes_out": self.bytes_out,
                "connections": [{"ip": c["ip"], "since": c["since"]} for c in self.conns.values()][:50],
                "recent": list(self.recent)[::-1]}

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        task = asyncio.current_task()
        if task:
            self._tasks.add(task)
        peer = writer.get_extra_info("peername") or ("?", 0)
        ip = str(peer[0])
        self._seq += 1
        cid = self._seq
        try:
            if len(self.conns) >= MAX_CONN or sum(1 for c in self.conns.values() if c["ip"] == ip) >= MAX_PER_IP:
                self.failed += 1
                self.recent.append({"ip": ip, "time": time.time(), "ok": False, "detail": "too many connections"})
                return
            host, port = self.target
            try:
                ur, uw = await asyncio.wait_for(asyncio.open_connection(host, port), CONNECT_TIMEOUT)
            except (OSError, asyncio.TimeoutError) as e:
                self.failed += 1
                self.error = f"master {host}:{port} not reachable ({type(e).__name__})"
                self.recent.append({"ip": ip, "time": time.time(), "ok": False, "detail": self.error})
                return
            self.error = ""
            self.total += 1
            self.conns[cid] = {"ip": ip, "since": time.time()}
            self._writers[cid] = [writer, uw]
            self.recent.append({"ip": ip, "time": time.time(), "ok": True, "detail": f"→ {host}:{port}"})
            last = [time.monotonic()]
            a = asyncio.ensure_future(self._pipe(reader, uw, "in", last))
            b = asyncio.ensure_future(self._pipe(ur, writer, "out", last))
            idle = asyncio.ensure_future(self._idle(last))
            try:
                await asyncio.wait({a, b, idle}, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for t in (a, b, idle):
                    t.cancel()
                await asyncio.gather(a, b, idle, return_exceptions=True)
                try:
                    uw.close()
                except Exception:  # noqa: BLE001
                    pass
        except asyncio.CancelledError:
            pass
        finally:
            self.conns.pop(cid, None)
            for w in self._writers.pop(cid, []) + [writer]:
                try:
                    w.close()
                except Exception:  # noqa: BLE001
                    pass
            if task:
                self._tasks.discard(task)

    async def _pipe(self, r: asyncio.StreamReader, w: asyncio.StreamWriter, way: str, last: List[float]) -> None:
        try:
            while True:
                data = await r.read(CHUNK)
                if not data:
                    break
                last[0] = time.monotonic()
                if way == "in":
                    self.bytes_in += len(data)
                else:
                    self.bytes_out += len(data)
                w.write(data)
                await w.drain()
        except (OSError, ConnectionError):
            pass
        finally:
            try:
                if w.can_write_eof():
                    w.write_eof()
            except (OSError, RuntimeError):
                pass

    @staticmethod
    async def _idle(last: List[float]) -> None:
        while True:
            await asyncio.sleep(min(60, IDLE_TIMEOUT))
            if time.monotonic() - last[0] > IDLE_TIMEOUT:
                return
