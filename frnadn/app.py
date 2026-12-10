"""
frn_adn – dashboard and admin portal for the Java FRN server of freeradionetwork.de
(FastAPI + asyncio). Settings live in SQLite; server.properties is written from them.

Environment:
  FRNADN_DATA      data directory (SQLite database); default <repo>/data
  FRNADN_FRN_HOME  working directory of the FRN server (server.properties, acl/, logs/);
                   default <data>/frn
  FRNADN_FRN_JAR   FRN_Server.jar, default /opt/frn-server/FRN_Server.jar
  FRNADN_FRN_DIRECT 1 = run the FRN server as a child process instead of frn-server.service
  FRNADN_BIND      web listen address, default 0.0.0.0
  FRNADN_PORT      web port (HTTP), default 8080
  FRNADN_DEMO      1 = demo mode (simulated system values)
"""
from __future__ import annotations

import asyncio
import random
import contextlib
import hashlib
import ipaddress
import json
from urllib.parse import urlsplit
import logging
import os
import re
import socket
import secrets
import shutil
import sys
import threading
import time
import base64
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from . import n8_security as _sec
from .n8_admin import N8Admin, own_unit
from . import backup as fbackup
from . import sysman as fsysman
from . import portal as fportal
from . import mailcfg, mailrules
from . import webmail as fwebmail
from . import cluster, n8feed, portalpush, widgets as fwidgets
from . import emergency as femergency
from . import frn_errorlog
from . import frnforward
from . import n8_dbcrypt
from . import n8_emergency
from . import n8_dbmaint as fdbmaint
from . import n8hello
from . import htmlsafe
from . import dav as fdav
from . import mailshare
from . import eas as feas
from . import autodiscover as fad
from . import ews as fews
from . import gallery as fgallery
from . import mcp as fmcp
from . import mcpauth as foauth
from . import mfa as fmfa
from . import mailoauth as fmoauth
from . import downloads as fdl
from . import n8software as fsoftware
from . import pstats as fpstats
from .geoip import GeoIP
from . import __version__, branding as brandstore, clientsw, links as linkstore, siteicons, updater
from .auth import ADMIN_ROLES, Auth, AuthError
from .db import DB
from .frn.acl import ACLStore
from .frn.javasrv import JavaServer, with_peer
from .frn.logwatch import LogWatch, quiet_text
from .frn.store import MAX_ROOMS, ROOM_COLUMNS, Store
from .live import Live
from .settings import FIELDS, Settings, SettingsError
from .stats import RANGES, Stats
from .system import System

log = logging.getLogger("frnadn")
ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"
DATA = Path(os.environ.get("FRNADN_DATA", ROOT / "data"))
DEMO = os.environ.get("FRNADN_DEMO", "") not in ("", "0")
COOKIE = "frnadn_session"
FRN_HOME = Path(os.environ.get("FRNADN_FRN_HOME", DATA / "frn"))
FRN_JAR = Path(os.environ.get("FRNADN_FRN_JAR", "/opt/frn-server/FRN_Server.jar"))
NAME_RE = re.compile(r"[^<>\r\n,]{1,40}")
EMAIL_RE = re.compile(r"[^@\s<>,]+@[^@\s<>,]+")


class Ctx:
    def __init__(self):
        DATA.mkdir(parents=True, exist_ok=True)
        # 🔐 N8 DB-Crypt: with a key file (.dbkey) the database is a SQLCipher file (encrypted); new installations start so
        self.db = DB(DATA / "frnadn.db", n8_dbcrypt.load_key(DATA))
        self.auth = Auth(self.db)
        self.auth.resolve = lambda n: mailcfg.login_user(self.db, self.settings.all(), n)   # 2.54.1: login with the mail address
        self.auth.notify = lambda uid, ev, d="": _sec_notify(uid, ev, ip=d)                # 2.58: security mails
        self.settings = Settings(self.db)
        self.store = Store(self.db, self.settings)
        self.acls = ACLStore(self.db, self.store, FRN_HOME)
        self.stats = Stats(self.db)
        self.live = Live(self.db, self.notify, self.stats.bump)
        self.java = JavaServer(self.store, self.settings, FRN_HOME, FRN_JAR, demo=DEMO)
        self.server = LogWatch(self.store, self.live, FRN_HOME, self.java)
        self.live.server = self.server
        self.n8hello = n8hello.Hello(self.live)
        self.live.chat_mode = self.settings.get("dashboard.chat")
        self.system = System(demo=DEMO)
        from .frn.chatclient import ChatSender
        self.chat = ChatSender(self.settings)       # 💬 2.37: admins write in the room chat (as a small FRN client)
        self.n8 = N8Admin(DATA, demo=DEMO)      # Dienste, Berechtigungen, „Update jetzt“ über scripts/n8-admin.sh
        self.forward = frnforward.Forwarder()  # 🔀 2.61: backup in standby passes FRN stations on to the master
        self.java.before_start = lambda: forward_release("own FRN server starts")
        if DEMO and not (DATA / "n8-admin.json").exists():   # Demo: was scripts/n8-admin.sh sudo-setup schreiben würde
            all5 = ["start", "stop", "restart", "enable", "disable"]
            (DATA / "n8-admin.json").write_text(json.dumps({"version": 1, "name": "ADN-FRN-Server", "id": "frnadn", "systemctl": "/usr/bin/systemctl",
                "self": str(ROOT / "scripts" / "n8-admin.sh"), "update_unit": "frnadn-update.service", "request": str(DATA / "update.request"),
                "log": str(DATA / "update.log"), "result": str(DATA / "update.result"), "units": [
                    {"unit": "frnadn.service", "label": "Dashboard (frnadn)", "actions": all5},
                    {"unit": "frn-server.service", "label": "Java-FRN-Server", "actions": all5},
                    {"unit": "frnadn-update.path", "label": "Update-Auslöser („Update jetzt“)", "actions": all5}]}), "utf-8")
        self.sockets: Dict[WebSocket, Dict[str, Any]] = {}
        self.restart_needed = False
        self.dashboard_restart_needed = False
        self.tasks: List[asyncio.Task] = []

    def notify(self, ev: Dict[str, Any]) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return
        asyncio.ensure_future(push(ev))

    def see_hidden(self, user) -> bool:
        return bool(user) or bool(self.settings.get("dashboard.show_hidden"))

    def chat_allowed(self, user) -> bool:
        m = self.settings.get("dashboard.chat")
        return m == "public" or (m == "users" and bool(user)) or (m == "admin" and bool(user) and user["role"] in ADMIN_ROLES)

    def hidden_for(self, user) -> set:
        return set() if self.see_hidden(user) else self.live.hidden_rooms()


# 🛡️ 2.79: scripts only from our own files – no inline <script>, no onclick= (static/act.js hands clicks out instead);
# n8_security.py stays the same in every N8 system, the stricter rule is passed with csp=
CSP = _sec.CSP.replace("script-src 'self' 'unsafe-inline'", "script-src 'self'")

ctx: Optional[Ctx] = None
_RESTORED: Dict[str, Any] = {}
app = FastAPI(title="frn_adn", **{"docs_url": None, "redoc_url": None, "openapi_url": None, **_sec.FASTAPI_KWARGS})
app.add_middleware(GZipMiddleware, minimum_size=800)
# N8 Guard: request budget per IP (flooding), websocket limit, body size – the same in every N8 system
from .n8_guard import Guard, LoginGuard  # noqa: E402
# 🛡️ 2.79: max_body 8 MB für alles – größer nur, wo es nötig ist (Mail mit Anhängen, DAV, ActiveSync/EWS, MCP, Downloads,
# Wiederherstellen; die Präfixe gelten ohne Rücksicht auf Groß-/Kleinschreibung, N8 Guard 1.2.1)
MAX_BODY = 8 * 1024 * 1024
BIG_BODIES = (("/api/mail/", 64 * 1024 * 1024), ("/dav", 64 * 1024 * 1024), ("/microsoft-server-activesync", 64 * 1024 * 1024),
              ("/ews/", 64 * 1024 * 1024), ("/mcp", 16 * 1024 * 1024), ("/api/admin/downloads/", 64 * 1024 * 1024),
              ("/api/admin/restore/upload", 4 * 1024 ** 3))
app.add_middleware(Guard, api_per_min=1200, page_per_min=600, auth_per_min=30, max_body=MAX_BODY, big=BIG_BODIES)
LOGIN_GUARD = LoginGuard()


class HTTPError(Exception):
    def __init__(self, status: int, msg: str):
        self.status, self.msg = status, msg


@app.exception_handler(HTTPError)
async def _http_error(request: Request, exc: HTTPError):
    return JSONResponse({"error": exc.msg}, status_code=exc.status)


@app.exception_handler(AuthError)
async def _auth_error(request: Request, exc: AuthError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(SettingsError)
async def _settings_error(request: Request, exc: SettingsError):
    return JSONResponse({"error": str(exc)}, status_code=400)


# 💤 2.55: backup in standby – what the watchdog (cluster_standby_watch) found; read for every request, so kept in memory
_STANDBY: Dict[str, Any] = {"redirect": "", "mode": ""}
STANDBY_BYPASS = "n8_standby_bypass"
STANDBY_FREE = ("/api/cluster/", "/.well-known/", "/standby-bypass")


def _standby_target(request: Request) -> str:
    """Where a request to the backup in standby goes – or "" (served here)."""
    base = _STANDBY.get("redirect") or ""
    if not base or request.url.path.startswith(STANDBY_FREE) or request.cookies.get(STANDBY_BYPASS) == "1":
        return ""
    if request.client and request.client.host in ("127.0.0.1", "::1", "localhost"):    # own checks (keep-alive, n8-admin)
        return ""
    return base + request.url.path + (f"?{request.url.query}" if request.url.query else "")


@app.middleware("http")
async def _mw(request: Request, call_next):
    target = _standby_target(request)
    if target:
        return RedirectResponse(target, status_code=302 if request.method in ("GET", "HEAD") else 307)
    low = request.url.path.lower()
    if low.startswith("/ews/"):                       # 2.56: EWS – /EWS/Exchange.asmx in any case
        request.scope["path"] = low
    if low == "/microsoft-server-activesync" or low.startswith("/autodiscover/"):   # 2.52: clients write these paths in any case
        request.scope["path"] = low if low.startswith("/microsoft") else "/autodiscover/" + request.url.path[len("/autodiscover/"):].split("/", 1)[0].lower() + \
            ("/" + request.url.path[len("/autodiscover/"):].split("/", 1)[1] if "/" in request.url.path[len("/autodiscover/"):] else "")
    if request.url.path.startswith("/api/") and request.method in ("POST", "PUT", "PATCH", "DELETE") \
            and request.headers.get("x-n8") != "1":
        return JSONResponse({"error": "Missing X-N8 header."}, status_code=403)
    resp = await call_next(request)
    if resp.status_code == 401 and str(resp.headers.get("www-authenticate", "")).startswith('Basic realm="N8 Mail') \
            and ctx is not None and ctx.settings.get("mail.oauth"):
        resp.headers.append("WWW-Authenticate", 'Bearer realm="N8 Mail"')      # 🔐 2.57: OAuth works there too
    if request.method == "GET" and resp.status_code == 200 and str(resp.headers.get("content-type", "")).startswith("text/html") \
            and not request.url.path.startswith(("/api/", "/static/", "/oauth/")):
        _count_page(request)                 # 🌐 2.45: the server counts every page of every domain itself (pstats.py)
    _sec.headers(resp, https=_sec.is_https(request), csp=CSP)
    if request.url.path.startswith("/api/"):
        resp.headers.setdefault("Cache-Control", "no-store")
    elif request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "public, max-age=604800, immutable" if request.url.query else "public, max-age=3600"
    return resp


# ---------------------------------------------------------------- helpers
def ip_of(conn) -> str:
    return conn.client.host if conn.client else ""


def user_of(conn) -> Optional[Dict[str, Any]]:
    u = ctx.auth.session_user(conn.cookies.get(COOKIE))
    if u is None and conn.url.path.startswith("/api/mail/"):      # 🔐 2.57: apps use the webmail API with an OAuth token
        h = conn.headers.get("authorization", "")
        if h[:7].lower() == "bearer " and ctx.settings.get("mail.oauth"):
            a = fmoauth.access_user(ctx.db, h[7:].strip(), "webmail")
            rows = ctx.db.q("SELECT * FROM users WHERE id = ?", (a["uid"],)) if a else []
            if rows and not rows[0]["disabled"]:
                return ctx.auth.public(rows[0])
    return u


def need_human_admin(request: Request) -> Dict[str, Any]:
    return need_admin(request)


def is_admin(u) -> bool:
    return bool(u) and u["role"] in ADMIN_ROLES


def need_view(request: Request):
    u = user_of(request)
    if not u and not ctx.settings.get("dashboard.public"):
        raise HTTPError(401, "Please log in.")
    return u


def need_admin(request: Request) -> Dict[str, Any]:
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    if not is_admin(u):
        raise HTTPError(403, "Admins only.")
    if _mfa_missing(u):                                 # 🛡️ 2.58: two-factor login required for admins
        raise HTTPError(403, "Two-factor login is required for admins – please set it up under 🛡️ Security & login.")
    return u


def _mfa_missing(u) -> bool:
    """2.58: the rule *Two-factor login required* applies to this user and the account has no second factor yet."""
    pol = ctx.settings.get("auth.mfa_required") if ctx is not None else "off"
    if not u or pol not in ("admins", "all") or (pol == "admins" and u.get("role") not in ADMIN_ROLES):
        return False
    if femergency.is_emergency_user(ctx.db, u):         # 🆘 2.69: the emergency access has no second factor – on purpose
        return False
    return not ctx.auth.mfa.active(u["id"])


JSON_MAX = 4 * 1024 * 1024                            # 🛡️ 2.79: JSON wird beim Lesen begrenzt …
JSON_BIG = (("/api/mail/", 64 * 1024 * 1024),)       # … größer nur für Mail (Anhänge als base64)


def json_limit(path: str) -> int:
    for prefix, n in JSON_BIG:
        if path.startswith(prefix):
            return n
    return JSON_MAX


async def body(request: Request) -> Dict[str, Any]:
    """The JSON object of a request – read piece by piece and cut off at ``json_limit`` (413), so a huge body is never
    held in memory as a whole (2.79)."""
    limit, parts, size = json_limit(request.url.path), [], 0
    try:
        async for chunk in request.stream():
            size += len(chunk)
            if size > limit:
                raise HTTPError(413, "Request too large.")
            parts.append(chunk)
    except HTTPError:
        raise
    except Exception:
        raise HTTPError(400, "Invalid request.")
    data = b"".join(parts)
    request._body = data                               # a second read (request.body()) gets the same bytes
    try:
        b = json.loads(data or b"null")
    except Exception:
        raise HTTPError(400, "Invalid request.")
    if not isinstance(b, dict):
        raise HTTPError(400, "Invalid request.")
    return b


async def push(ev: Dict[str, Any]) -> None:
    """Send one event to every browser that may see it."""
    t = ev.get("type")
    if t in ("room", "rooms", "heard", "server", "visit"):
        portal_poke()                                  # ⚡ 2.59: the widgets of the portal page follow at once
    room = ev.get("room") if isinstance(ev.get("room"), str) else (ev.get("entry") or {}).get("room") or (ev.get("entry") or {}).get("net")
    hidden = room in ctx.live.hidden_rooms() if room else False
    public = bool(ctx.settings.get("dashboard.public"))
    cache: Dict[Any, Any] = {}
    texts: Dict[int, str] = {}                         # 🛡️ 2.79: each different message is turned into JSON only once
    keep: List[Any] = []                               # holds the dicts, so their id() stays unique
    dead: List[Any] = []
    sends: List[Any] = []
    for ws, meta in list(ctx.sockets.items()):
        if meta.get("anon") and not public:            # 🛡️ 2.79: public view switched off – anonymous viewers go
            dead.append(ws)
            continue
        if t == "log" and not meta.get("admin"):
            continue
        if hidden and not meta.get("see_hidden"):
            continue
        if t == "chat" and not meta.get("chat"):
            continue
        out = ev
        if t == "room":
            k = ("room", meta.get("admin"))
            if k not in cache:
                cache[k] = ctx.live.room(room, bool(meta.get("admin")))
            if cache[k] is None:
                continue
            out = {"type": "room", "room": cache[k]}
        elif t == "rooms":
            k = ("rooms", meta.get("see_hidden"), meta.get("admin"))
            if k not in cache:
                cache[k] = ctx.live.rooms(bool(meta.get("see_hidden")), bool(meta.get("admin")))
            out = {"type": "rooms", "rooms": cache[k]}
        if id(out) not in texts:
            keep.append(out)
            texts[id(out)] = json.dumps(out, separators=(",", ":"))
        sends.append((ws, texts[id(out)]))
    # 🛡️ 2.79: to all browsers at the same time – one slow socket (bad Wi-Fi, sleeping phone) no longer holds up the others;
    # whoever does not take the message within WS_SEND_TIMEOUT is dropped
    res = await asyncio.gather(*(_ws_send(ws, txt) for ws, txt in sends)) if sends else []
    dead += [ws for (ws, _), ok in zip(sends, res) if not ok]
    for ws in dead:
        ctx.sockets.pop(ws, None)
        if not any(ws is w for w, _ in sends):
            await _ws_close(ws, 4401)


WS_SEND_TIMEOUT = 5.0


async def _ws_send(ws: WebSocket, text: str) -> bool:
    try:
        await asyncio.wait_for(ws.send_text(text), WS_SEND_TIMEOUT)
        return True
    except Exception:                                  # noqa: BLE001 – gone, broken or too slow
        await _ws_close(ws, 1011)
        return False


async def _ws_close(ws: WebSocket, code: int) -> None:
    try:
        await asyncio.wait_for(ws.close(code=code), 2)
    except Exception:                                  # noqa: BLE001
        pass


async def close_anonymous_sockets() -> int:
    """🛡️ 2.79: the public view was switched off – live connections without login are closed at once (4401)."""
    gone = [ws for ws, meta in list(ctx.sockets.items()) if meta.get("anon")]
    for ws in gone:
        ctx.sockets.pop(ws, None)
        await _ws_close(ws, 4401)
    return len(gone)


def ws_origin(ws: WebSocket) -> str:
    """🛡️ 2.79: against cross-site WebSocket hijacking – a browser always sends Origin, it must name this host.
    ``"ok"`` = our own page, ``"none"`` = no Origin (no browser; counts as not logged in), ``"foreign"`` = another site (4403)."""
    o = ws.headers.get("origin")
    if o is None:
        return "none"
    try:                                               # only the host name counts: behind nginx the Host header has no port
        a, b = urlsplit(o).hostname, urlsplit("//" + (ws.headers.get("host") or "")).hostname
    except ValueError:
        return "foreign"
    return "ok" if a and a == b else "foreign"


def _cluster_public(s: Dict[str, Any]) -> Dict[str, Any]:
    role = s["cluster.role"]
    if role not in ("master", "backup"):
        return {"role": "off"}
    pb = pushed_backup()                               # the same address the clients get at login
    me = {"host": s["frn.address"] or "", "port": int(s["frn.port"])}
    peer = {"host": pb["host"], "port": pb["port"]} if pb["host"] else None
    return {"role": role, "master": me if role == "master" else peer, "backup": me if role == "backup" else peer,
            "maintenance": bool(_cluster_get("cluster.maintenance")),
            "peer_url": (s["cluster.peer_url"] or "").rstrip("/") + "/" if s["cluster.peer_url"] else ""}   # also in the link menu


def info_for(u, host: str = "") -> Dict[str, Any]:
    s = ctx.settings.all()
    addr = s["frn.address"]
    if addr:
        addr = f"{addr}:{s['frn.port']}"
    return {"title": s["dashboard.title"], "subtitle": s["dashboard.subtitle"], "address": addr, "public": s["dashboard.public"],
            "version": __version__, "demo": DEMO, "chat": ctx.chat_allowed(u), "owner": s["frn.owner_callsign"],
            "website": s["frn.website"], "setup_needed": not ctx.auth.has_superadmin(),
            "role": s["cluster.role"],          # Master & Backup: im Kopfbereich als [Master] / [Backup] / [Standalone]
            # für FRN-Clients wie N8 Crosslink: wer ist Master, wer Backup (die Adresse geht ohnehin als backup_server_addr an
            # jeden FRN-Client) – damit sie nach einem Ausfall von selbst zum Master zurückkehren
            "cluster": _cluster_public(s),
            # ✉️ N8 Mail: webmail tab for every logged-in user
            "mail": ({"webmail": False, "external": _n8m_ext(s) + "/n8m"} if u and _n8m_ext(s) else
                     {"webmail": True, "address": _mail_address(u)} if u and s["mail.enabled"] and mailcfg.domains(s) and _mail_address(u) else None),
            # 📰 portal page (news) – the tab in the menu leads there
            # 📰 2.36: on an address whose / is the portal (www…, IP) the News tab leads to / of the same address – menu and
            # login stay there; on a live address (frn…) to the first portal domain
            "portal": (_portal_links(host, s) if s["portal.enabled"] else None),
            "start": "portal" if s["portal.enabled"] and s.get("portal.start") != "live" else "live"}


def _portal_links(host: str, s) -> Dict[str, str]:
    """News tab and (2.69) ⬇️ Downloads tab of the dashboard: on the portal's own address relative, otherwise on the first portal domain."""
    if host and host_target(host, s) == "portal":
        return {"url": "/", "downloads_url": "/downloads"}
    base = next((_url_of(d) for d, t in web_hosts(s) if t == "portal"), "")
    return {"url": base or "/portal", "downloads_url": (base.rstrip("/") + "/downloads") if base else "/downloads"}


def refresh_sockets() -> None:
    for ws, meta in list(ctx.sockets.items()):
        u = user_of(ws)
        meta.update(see_hidden=ctx.see_hidden(u), chat=ctx.chat_allowed(u), admin=is_admin(u))


# ---------------------------------------------------------------- pages & public API
def _n8m_ext(s: Optional[Dict[str, Any]] = None) -> str:
    """2.80: address of a separate ✉️ N8M-Groupware server (setting mail.n8m_url) – empty = the built-in N8 Mail."""
    s = s or ctx.settings.all()
    u = str(s.get("mail.n8m_url") or "").strip().rstrip("/")
    return u if re.match(r"^https?://[A-Za-z0-9.\-]+(:[0-9]{1,5})?$", u) else ""


def _n8m_away() -> Optional[Response]:
    ext = _n8m_ext()
    return RedirectResponse(ext + "/n8m", status_code=302) if ext else None


def _page(name: str) -> Response:
    html = (STATIC / name).read_text(encoding="utf-8").replace("{{V}}", __version__)
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


# ---------------------------------------------------------------- domains and what they show (2.26)
HOST_TARGETS = [("live", "🎙️ Live dashboard"), ("portal", "📰 Portal (news)"), ("n8m", "✉️ N8M web client (mail)")]
_HOST_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def web_hosts(s: Optional[Dict[str, Any]] = None) -> List[Tuple[str, str]]:
    """Every domain of the dashboard with its target ("live" or "portal"); the certificate's main name comes first."""
    s = s or ctx.settings.all()
    out: List[Tuple[str, str]] = []
    for line in str(s.get("web.hosts") or "").splitlines():
        d, _, t = line.strip().partition("=")
        d, t = d.strip().lower().rstrip("."), t.strip()
        if _HOST_RE.fullmatch(d) and t in dict(HOST_TARGETS) and d not in dict(out):
            out.append((d, t))
    main = str(s.get("https.domain") or "").strip().lower()
    pd = str(s.get("portal.domain") or "").strip().lower()
    if pd and pd not in dict(out):                      # before 2.26: one portal domain
        out.append((pd, "portal"))
    if main and main not in dict(out):
        out.insert(0, (main, "live"))
    elif main:
        out.sort(key=lambda x: x[0] != main)
    return out


def _hosts_changes(hosts: List[Tuple[str, str]]) -> Dict[str, Any]:
    first_portal = next((d for d, t in hosts if t == "portal"), "")
    return {"web.hosts": "\n".join(f"{d}={t}" for d, t in hosts), "portal.domain": first_portal}


def auto_target(host: str) -> Optional[str]:
    """2.34: what a name shows by its form – www.… and the bare domain (two labels) the portal page, frn….  the live dashboard."""
    h = (host or "").split(":")[0].strip().lower().rstrip(".")
    if not _HOST_RE.fullmatch(h):
        return None                                      # IP address, localhost …
    first = h.split(".")[0]
    if first in ("n8m", "webmail", "owa"):              # 2.68: ✉️ N8M – the web client of N8-Mail on a name of its own
        return "n8m"
    if first == "www" or h.count(".") == 1:
        return "portal"
    if first.startswith("frn"):
        return "live"
    return None


def host_target(host: str, s: Optional[Dict[str, Any]] = None) -> str:
    """What / shows on this host: its own setting (🔒 Domains & HTTPS), else by its form (www/frn), else the start page
    (📰 Portal → ⚙️ Portal page → Start page, default: portal). Without the portal page always the live dashboard."""
    s = s or ctx.settings.all()
    h = (host or "").split(":")[0].strip().lower().rstrip(".")
    if s.get("mail.enabled") and (dict(web_hosts(s)).get(h) or auto_target(h)) == "n8m":
        return "n8m"                                     # 2.68: ✉️ N8M also without the portal page
    if not s.get("portal.enabled"):
        return "live"
    return dict(web_hosts(s)).get(h) or auto_target(h) or ("live" if s.get("portal.start") == "live" else "portal")


def _url_of(d: str) -> str:
    s = ctx.settings.all()
    if s.get("https.enabled"):
        port = "" if int(s.get("https.port") or 443) == 443 else f":{s['https.port']}"
        return f"https://{d}{port}/"
    return f"http://{d}/"


@app.get("/")
async def index(request: Request):
    # every domain shows what it is set to under 🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS (Live dashboard or 📰 portal);
    # 2.34: otherwise www.… the portal, frn…. the live dashboard, everything else the start page (default: 📰 portal)
    t = host_target(request.headers.get("host", ""))
    if t == "portal":
        return _page("portal.html")
    if t == "n8m":
        return _n8m_away() or _page("n8m.html")
    return _page("index.html")


@app.get("/dashboard")
async def dashboard_page():
    return _page("index.html")


# ✉️ 2.49: N8 Mail as an app of its own – the dashboard opened on the webmail, with the N8 Mail logo, icon set and manifest
MAIL_ICONS = "/static/n8logos/icons/mail/"


@app.get("/mail")
@app.get("/webmail")
async def mail_app_page():
    if (away := _n8m_away()):
        return away                                      # 2.80: ✉️ the groupware runs on a server of its own
    html = (STATIC / "index.html").read_text(encoding="utf-8").replace("{{V}}", __version__)
    for old, new in (("/branding/site-icon?v=", f"{MAIL_ICONS}favicon.ico?v="), ("/branding/icon-32.png?v=", f"{MAIL_ICONS}favicon-32.png?v="),
                     ("/branding/icon-16.png?v=", f"{MAIL_ICONS}favicon-16.png?v="), ("/branding/icon-180.png?v=", f"{MAIL_ICONS}apple-touch-icon.png?v="),
                     ('href="/site.webmanifest"', 'href="/mail.webmanifest"'), ("<title>Auf der NachtSchicht</title>", "<title>N8 Mail</title>"),
                     ('<img src="/branding/logo?v=', '<img src="/static/n8logos/mail.svg?v='), ("<body>", '<body data-app="mail">')):
        html = html.replace(old, new, 1)
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/mail.webmanifest")
async def mail_webmanifest():
    return JSONResponse({"name": "N8 Mail", "short_name": "N8 Mail", "start_url": "/mail", "scope": "/", "display": "standalone",
                         "theme_color": "#0b1020", "background_color": "#0b1020", "description": "Mail · Kalender · Kontakte",
                         "icons": [{"src": f"{MAIL_ICONS}icon-192.png", "sizes": "192x192", "type": "image/png"},
                                   {"src": f"{MAIL_ICONS}icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                        media_type="application/manifest+json")


# ✉️ 2.68: N8M – N8-Mail as a web client of its own, like Outlook on the web: /n8m (and /owa out of habit), or a domain of
# its own (🔒 Domains & HTTPS → „N8M web client“; n8m.…, webmail.… and owa.… show it by their name)
@app.get("/n8m")
async def n8m_page():
    return _n8m_away() or _page("n8m.html")


@app.get("/owa")
@app.get("/owa/")
async def owa_redirect():
    return _n8m_away() or RedirectResponse("/n8m", status_code=302)


@app.get("/n8m.webmanifest")
async def n8m_webmanifest():
    return JSONResponse({"name": "N8M – N8-Mail", "short_name": "N8M", "start_url": "/n8m", "scope": "/", "display": "standalone",
                         "theme_color": "#0b3a6e", "background_color": "#f3f5f9", "description": "Mail · Kalender · Kontakte",
                         "icons": [{"src": f"{MAIL_ICONS}icon-192.png", "sizes": "192x192", "type": "image/png"},
                                   {"src": f"{MAIL_ICONS}icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                        media_type="application/manifest+json")


@app.get("/portal")
async def portal_page():
    if not ctx.settings.get("portal.enabled"):
        return RedirectResponse("/", status_code=302)
    return _page("portal.html")


@app.get("/downloads")
@app.get("/downloads/{project}")
async def portal_downloads_page(project: str = ""):
    if not ctx.settings.get("portal.enabled"):
        return RedirectResponse("/", status_code=302)
    return _page("portal.html")


# 📦 2.73: N8-Software – Installationsanleitungen je Produkt und Distribution (n8software.py)
@app.get("/software")
@app.get("/software/{pid}")
async def portal_software_page(pid: str = ""):
    if not ctx.settings.get("portal.enabled") or not ctx.settings.get("software.enabled"):
        return RedirectResponse("/portal" if ctx.settings.get("portal.enabled") else "/", status_code=302)
    return _page("portal.html")


# ⚖️ 2.53: Impressum und Datenschutzerklärung (N8 Legal, gleich in allen N8-Systemen) – gepflegt unter 🎨 Darstellung
from . import n8_legal as _n8legal  # noqa: E402

LEGAL = _n8legal.N8Legal(lambda: json.loads(ctx.db.kv_get("n8.legal") or "null"),
                         lambda d: ctx.db.kv_set("n8.legal", json.dumps(d, ensure_ascii=False)),
                         system="ADN FRN Server · N8-Portal", features={"accounts", "radio", "news", "mail", "stats"},
                         # 2.65: Angaben standardmäßig vom N8-Portal übernehmen (abschaltbar), Zustand mit Master→Backup gespiegelt
                         sync_load=lambda: json.loads(ctx.db.kv_get("n8.legal.sync") or "null"),
                         sync_save=lambda d: ctx.db.kv_set("n8.legal.sync", json.dumps(d, ensure_ascii=False)))
LEGAL_CSS = [f"/static/{x}?v={__version__}" for x in ("app.css", "n8-theme.css", "n8-light.css", "n8-kit.css")]


def _legal_page(kind: str) -> Response:
    html = LEGAL.page(kind, css=LEGAL_CSS, js=[f"/static/n8-theme.js?v={__version__}"],
                      title=ctx.settings.get("dashboard.title") or "Auf der NachtSchicht", icon=f"/branding/site-icon?v={__version__}")
    return Response(html, media_type="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/impressum")
async def impressum_page():
    return _legal_page("impressum")


@app.get("/datenschutz")
async def datenschutz_page():
    return _legal_page("datenschutz")


@app.get("/api/legal")
async def legal_public():
    return LEGAL.public()


@app.get("/api/legal/export")
async def legal_export(request: Request):
    """🔗 2.65: Angaben für andere N8-Systeme – mit ETag; unverändert → 304 ohne Inhalt (nichts wird übertragen)."""
    exp = LEGAL.export()
    tag = LEGAL.etag(exp)
    hdr = {"ETag": tag, "Cache-Control": "no-cache"}
    if tag in [x.strip() for x in (request.headers.get("if-none-match") or "").split(",")]:
        return Response(status_code=304, headers=hdr)
    return Response(json.dumps(exp, ensure_ascii=False), media_type="application/json", headers=hdr)


@app.post("/api/admin/legal/source")
async def admin_legal_source(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        r = LEGAL.sync_set(b.get("mode"), b.get("url"))
    except _n8legal.LegalError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz: " + (
        "vom Portal übernehmen" if r["sync"]["mode"] == "portal" else "eigene Angaben") + f" ({r['sync']['url']})", ip_of(request))
    if r["sync"]["mode"] == "portal":
        res = await asyncio.to_thread(LEGAL.sync)
        r = dict(LEGAL.admin_get(), last=res)
    return r


@app.post("/api/admin/legal/sync")
async def admin_legal_sync(request: Request):
    need_admin(request)
    res = await asyncio.to_thread(LEGAL.sync)
    return dict(LEGAL.admin_get(), last=res)


async def legal_sync_loop() -> None:
    """🔗 2.65: stündlich beim Portal nachsehen – bedingter Abruf, ohne Änderung wird nichts übertragen."""
    await asyncio.sleep(90 + random.randint(0, 240))
    while True:
        try:
            res = await asyncio.to_thread(LEGAL.sync)
            if res.get("result") in ("updated", "kept_local"):
                log.info("Impressum & Datenschutz vom Portal: %s", res["result"])
            elif res.get("result") == "error":
                log.warning("Impressum & Datenschutz: %s", res.get("error"))
        except Exception as e:  # noqa: BLE001
            log.warning("Impressum & Datenschutz: Abgleich fehlgeschlagen: %s", e)
        await asyncio.sleep(3600 + random.randint(0, 300))


@app.get("/api/admin/legal")
async def admin_legal_get(request: Request):
    need_admin(request)
    return LEGAL.admin_get()


@app.post("/api/admin/legal")
async def admin_legal_set(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        r = LEGAL.admin_set(b.get("data") or {})
    except _n8legal.LegalError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz gespeichert", ip_of(request))
    return r


@app.post("/api/admin/legal/reset")
async def admin_legal_reset(request: Request):
    u = need_admin(request)
    r = LEGAL.admin_reset()
    ctx.auth.audit("legal_changed", u["username"], "Impressum & Datenschutz auf Vorgaben zurückgesetzt", ip_of(request))
    return r


@app.get("/news/{nid}")
async def portal_news_page(nid: int):
    if not ctx.settings.get("portal.enabled"):
        return RedirectResponse("/", status_code=302)
    return _page("portal.html")


def _portal_info(request: Request) -> Dict[str, Any]:
    s = ctx.settings.all()
    u = user_of(request)
    host = (request.headers.get("host", "") or "").split(":")[0].strip().lower().rstrip(".")
    # 2.36: menu and login stay on the address of the portal (www.example.org/dashboard) – no jump to another domain, so the
    # login (cookie of this address) holds for the portal and the dashboard alike
    dash = "/" if host_target(host, s) == "live" else "/dashboard"
    return {"title": s["portal.title"] or s["dashboard.title"], "subtitle": s["portal.subtitle"] or s["dashboard.subtitle"],
            "intro": s["portal.intro"], "dashboard_url": dash, "address": f"{s['frn.address']}:{s['frn.port']}" if s["frn.address"] else "",
            "website": s["frn.website"], "owner": s["frn.owner_callsign"], "role": s["cluster.role"], "version": __version__,
            "categories": [{"id": c, "label": l} for c, l in fportal.CATEGORIES], "per_page": s["portal.per_page"],
            "user": ({"username": u["username"], "display_name": u.get("display_name") or "", "role": u["role"], "admin": is_admin(u)} if u else None),
            "chat": ctx.chat_allowed(u), "mail": bool(u and s["mail.enabled"] and mailcfg.domains(s) and _mail_address(u)),
            "news_url": "/" if host_target(host, s) == "portal" else "/portal", "downloads_url": "/downloads",
            "software": bool(s["software.enabled"]),                        # 2.73: 📦 menu entry N8-Software
            "image_layouts": fportal.IMAGE_LAYOUTS,
            "show_live": bool(s["portal.show_live"]) and (bool(u) or bool(s["dashboard.public"])),
            "show_stats": bool(s["portal.show_stats"]) and (bool(u) or bool(s["dashboard.public"]))}


# ---------------------------------------------------------------- ✉️ N8 Mail (mailcfg.py, mailctl.py, webmail.py)
_mail_task: Optional[asyncio.Task] = None


def _mail_address(u) -> str:
    s = ctx.settings.all()
    doms = mailcfg.domains(s)
    lp = mailcfg.local_part(u["username"]) if u else None
    return f"{lp}@{doms[0]}" if lp and doms and lp not in mailcfg.ROLE_ALIASES else ""


def _web_base() -> str:
    s = ctx.settings.all()
    if s.get("https.domain") and s.get("https.enabled"):
        port = "" if int(s.get("https.port") or 443) == 443 else f":{s['https.port']}"
        return f"https://{s['https.domain']}{port}"
    return f"http://{s.get('frn.address') or '127.0.0.1'}:{_web_port()}"


def _mail_cert() -> Optional[tuple]:
    if _tls_manager is not None and _tls_manager.have_cert():
        return _tls_manager.cert_file, _tls_manager.key_file
    return None


async def _mailctl(action: str) -> Dict[str, Any]:
    if DEMO and action != "status":
        return {"ok": True, "message": f"Demo: mailctl {action} not run."}
    if os.geteuid() == 0:                       # tests/containers as root: no sudo needed
        cmd = [sys.executable, "-I", str(ROOT / "frnadn" / "mailctl.py"), action]
        p = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        out, _ = await asyncio.wait_for(p.communicate(), mailcfg.MAILCTL_TIMEOUT)
        text = out.decode("utf-8", "replace")
        try:
            last = json.loads(text.strip().splitlines()[-1])
        except (ValueError, IndexError):
            last = {"ok": p.returncode == 0, "message": text[-300:]}
        return {**last, "log": text[-6000:]}
    return await mailcfg.run_mailctl(ROOT, action)


async def _mail_apply(who: str = "") -> Dict[str, Any]:
    s = ctx.settings.all()
    try:
        spec = await asyncio.to_thread(mailcfg.build_spec, ctx.db, s, _mail_cert(), DATA)
    except mailcfg.MailError as e:
        return {"ok": False, "message": str(e)}
    await asyncio.to_thread(mailcfg.write_spec, DATA, spec)
    r = await _mailctl("apply")
    if who:
        ctx.auth.audit("mail_applied" if r.get("ok") else "mail_apply_failed", who, (r.get("message") or "")[:300])
    return r


async def _mail_after_cert(action: str) -> None:
    s = ctx.settings.all()
    if s.get("mail.enabled") and (mailcfg.read_state(DATA).get("configured")):
        r = await (_mail_apply("certificate") if action == "apply" else _mailctl("certs"))
        log.info("N8 Mail nach Zertifikat: %s", r.get("message"))


def _mail_users_changed() -> None:
    """Users or passwords changed → rewrite the mailbox list (debounced, in the background)."""
    global _mail_task
    _DAV_AUTH.clear()                                   # 2.58: no cached login of a mail program outlives a change
    s = ctx.settings.all()
    if not s.get("mail.enabled") or not mailcfg.read_state(DATA).get("configured"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return

    async def later():
        await asyncio.sleep(3)
        r = await _mail_apply()
        log.info("N8 Mail: Postfächer aktualisiert: %s", r.get("message"))
    if _mail_task and not _mail_task.done():
        _mail_task.cancel()
    _mail_task = loop.create_task(later())


# ---------------------------------------------------------------- ✉️ automatic mail domains and certificates (2.27)
_tls_main = None                       # the running HTTPS server – its certificate is swapped in place
_mail_kick: Optional[asyncio.Event] = None


def _my_ips() -> set:
    """Addresses that mean "this server": its public addresses and what the dashboard's own domain resolves to."""
    ips = set(sum(mailcfg._ips().values(), []))
    main = str(ctx.settings.get("https.domain") or "")
    if main:
        ips |= mailcfg.resolve(main)
    return ips


def _cert_plan() -> Dict[str, Any]:
    """Names for the certificate: all web domains, and every mail name whose DNS already points here."""
    s = ctx.settings.all()
    web = [d for d, _ in web_hosts(s)][1:]
    mine = _my_ips()
    ready, waiting = [], []
    for n in mailcfg.cert_names(s):
        (ready if mailcfg.dns_ready(n, mine) else waiting).append(n)
    return {"extra": web + ready, "waiting": waiting}


async def tls_refresh(reason: str = "") -> bool:
    """Extend (or shrink) the Let's Encrypt certificate to the wanted names – in place, without a restart."""
    cm, main = _tls_manager, _tls_main
    if cm is None:
        return False
    plan = await asyncio.to_thread(_cert_plan)
    ctx.db.kv_set("mail.dns_waiting", json.dumps(plan["waiting"]))
    from .tls import _DOMAIN_RE as _TLS_RE
    want = [d for d in plan["extra"] if _TLS_RE.fullmatch(d) and d != cm.domain]
    if set(want) == set(cm.extra) and not cm.needs_expand():
        return False
    old = list(cm.extra)
    cm.extra = want
    log.info("Zertifikat wird angepasst (%s): %s", reason or "Domains", ", ".join(cm.names()))
    if await cm.obtain():
        if main is not None and main.config.ssl is not None:
            main.config.ssl.load_cert_chain(cm.cert_file, cm.key_file)
        ctx.auth.audit("certificate_extended", "system", ", ".join(cm.names())[:480])
        return True
    cm.extra = old
    log.error("Zertifikat für %s nicht erweitert – DNS und Port 80 prüfen", ", ".join(want))
    return False


async def mail_auto(reason: str = "") -> Dict[str, Any]:
    """Add the base domains of all web domains as mail domains, extend the certificate, give the mail server the result."""
    s = ctx.settings.all()
    out: Dict[str, Any] = {"added": [], "certificate": False, "applied": None}
    if not s.get("mail.enabled"):
        return out
    if s.get("mail.auto_domains"):
        cur = mailcfg.domains(s)
        try:
            skip = json.loads(ctx.db.kv_get("mail.auto_skip") or "[]")
        except ValueError:
            skip = []
        new = mailcfg.auto_domains([d for d, _ in web_hosts(s)], cur, skip)
        if new != cur:
            ctx.settings.update({"mail.domains": ", ".join(new)}, "auto")
            out["added"] = [d for d in new if d not in cur]
            ctx.auth.audit("mail_domains_auto", "system", ", ".join(out["added"]))
            log.info("N8 Mail: Mail-Domains automatisch ergänzt: %s", ", ".join(out["added"]))
    out["certificate"] = await tls_refresh(reason or "Mail-Domains")
    if (out["added"] or out["certificate"]) and mailcfg.read_state(DATA).get("configured"):
        r = await _mail_apply("auto")
        out["applied"] = r.get("message")
    return out


def mail_kick() -> None:
    if _mail_kick is not None:
        _mail_kick.set()


async def mail_auto_loop() -> None:
    """Every 30 minutes (and right after a change): new mail domains, certificate, mail server."""
    global _mail_kick
    _mail_kick = asyncio.Event()
    await asyncio.sleep(20)
    while True:
        try:
            await mail_auto("automatisch")
        except Exception as e:  # noqa: BLE001
            log.warning("N8 Mail automatisch: %s", e)
        try:
            await asyncio.wait_for(_mail_kick.wait(), 1800)
        except asyncio.TimeoutError:
            pass
        _mail_kick.clear()
        await asyncio.sleep(2)


@app.get("/.well-known/bimi/{name}")
async def bimi_logo(name: str):
    s = ctx.settings.all()
    dom = name[:-4] if name.endswith(".svg") else ""
    if not s.get("mail.bimi") or dom not in mailcfg.domains(s):
        raise HTTPError(404, "not found")
    svg = ctx.db.kv_get("mail.bimi_svg") or mailcfg.bimi_default(s.get("dashboard.title") or "N8")
    return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=86400",
                                                              "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})


@app.get("/.well-known/mta-sts.txt")
async def mta_sts(request: Request):
    s = ctx.settings.all()
    host = request.headers.get("host", "").split(":")[0].lower()
    dom = host[len("mta-sts."):] if host.startswith("mta-sts.") else ""
    if s.get("mail.mta_sts", "off") == "off" or dom not in mailcfg.domains(s):
        raise HTTPError(404, "not found")
    return Response(mailcfg.mta_sts_policy(s, dom), media_type="text/plain")


_PTR_CACHE: Dict[str, Any] = {"t": 0.0, "v": []}


def _ptr_check() -> List[Tuple[str, List[str]]]:
    """Reverse DNS of the public addresses of this server (cached 10 minutes)."""
    if time.time() - _PTR_CACHE["t"] > 600:
        out = []
        for ip in mailcfg._ips().get("v4", []):
            try:
                out.append((ip, mailcfg.dns_query(ip, "PTR")))
            except Exception:  # noqa: BLE001
                out.append((ip, []))
        _PTR_CACHE.update(t=time.time(), v=out)
    return _PTR_CACHE["v"]


def _mail_view(s: Dict[str, Any]) -> Dict[str, Any]:
    st = mailcfg.read_state(DATA)
    mb = mailcfg.mailboxes(ctx.db, s)
    names = mailcfg.cert_names(s)
    have = set((st.get("cert") or {}).get("names") or []) or set(_tls_manager.names() if _tls_manager else [])
    warn = []
    if s.get("mail.enabled"):
        if not mailcfg.domains(s):
            warn.append("Noch keine Mail-Domain – unter 🌐 Netz, Ports & Domains → ✉️ Mail-Domains eintragen.")
        if not (s.get("https.enabled") and s.get("https.domain")):
            warn.append("HTTPS mit Let's Encrypt ist aus – der Mailserver braucht das Zertifikat (🔒 Domains & HTTPS).")
        missing = [n for n in names if n not in have]
        if missing and s.get("https.enabled"):
            warn.append("Noch nicht im Zertifikat: " + ", ".join(missing) + " – sobald der DNS-Eintrag auf diesen Server zeigt, "
                        "holt das Dashboard das Zertifikat automatisch (Prüfung alle 30 Minuten oder „🔄 Jetzt prüfen“).")
        if s.get("mail.outbound") == "relay" and not str(s.get("mail.relay_host") or "").strip():
            warn.append("Versand „über den Upstream“ gewählt, aber kein Upstream eingetragen – Mails gehen bis dahin direkt raus.")
        if mailcfg.outbound(s) == "direct":
            try:
                dc = json.loads(ctx.db.kv_get("mail.direct_check") or "null")
            except ValueError:
                dc = None
            if not dc:
                warn.append("Direktversand: noch nicht geprüft – „🩺 Direktversand prüfen“ zeigt, ob Gmail & Co. deine Mails annehmen "
                            "(Port 25 ausgehend, PTR, SPF, DKIM, DMARC).")
            elif dc.get("bad"):
                warn.append(f"Direktversand: {dc['bad']} Punkt(e) fehlen noch – siehe „🩺 Direktversand prüfen“.")
        if mb["waiting"]:
            warn.append(f"{len(mb['waiting'])} Benutzer haben noch kein Mail-Passwort – es entsteht bei der nächsten Anmeldung im Dashboard.")
        if mailcfg.domains(s):
            for ip, ptr in _ptr_check():
                want = mailcfg.host_of(mailcfg.domains(s)[0])
                if want not in [p.rstrip(".") for p in ptr]:
                    warn.append(f"Reverse-DNS (PTR) von {ip} ist {', '.join(p.rstrip('.') for p in ptr) or 'nicht gesetzt'} – beim Hoster auf "
                                f"{want} ändern. Sonst meldet die Gegenstelle „Reverse DNS does not match SMTP Banner“ und Mails landen eher im Spam.")
        if s.get("mail.inbound_tls"):
            warn.append("Port 25 verlangt TLS: Server und Prüftools ohne STARTTLS werden mit „530 Must issue a STARTTLS command first“ "
                        "abgewiesen (RFC 3207 rät bei öffentlichen MX davon ab) – für den Empfang meist besser aus.")
        if s.get("mail.bimi") and s.get("mail.dmarc_policy") == "none":
            warn.append("BIMI braucht DMARC „quarantine“ oder „reject“.")
    boxes = [{k: v for k, v in b.items() if k != "hash"} for b in mb["boxes"]]
    return {"state": st, "boxes": boxes, "skipped": mb["skipped"], "warnings": warn, "domains": mailcfg.domains(s),
            "cert_names": names, "fields": ctx.settings.describe_section("mail"),
            "dns_waiting": json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]"),
            "auto_skip": json.loads(ctx.db.kv_get("mail.auto_skip") or "[]"), "web_base": _web_base(), "demo": DEMO,
            "postmaster": (mailcfg.postmaster_box(ctx.db, s, [b for b in mb["boxes"] if b["hash"]]) or {}).get("address", "")}


@app.get("/api/admin/mail")
async def admin_mail(request: Request):
    need_admin(request)
    return await asyncio.to_thread(_mail_view, ctx.settings.all())


@app.post("/api/admin/mail/settings")
async def admin_mail_settings(request: Request):
    b = await body(request)
    changes = b.get("changes") or {}
    if not isinstance(changes, dict) or any(not str(k).startswith("mail.") for k in changes):
        raise HTTPError(400, "Invalid request.")
    before = mailcfg.domains(ctx.settings.all())
    keys = await _save(request, changes)
    after = mailcfg.domains(ctx.settings.all())
    if before != after:                         # removed by hand → not added again automatically; added again → allowed
        try:
            skip = set(json.loads(ctx.db.kv_get("mail.auto_skip") or "[]"))
        except ValueError:
            skip = set()
        skip = (skip | (set(before) - set(after))) - set(after)
        ctx.db.kv_set("mail.auto_skip", json.dumps(sorted(skip)))
    mail_kick()
    return {"ok": True, "changed": keys, "restart": False,
            "message": "Gespeichert. Mail-Domains, Let's-Encrypt-Zertifikat und Mailserver werden jetzt automatisch angepasst – "
                       "mail.<domain> kommt aufs Zertifikat, sobald sein DNS auf diesen Server zeigt."}


@app.post("/api/admin/mail/auto")
async def admin_mail_auto(request: Request):
    """Run the automatic step now (button „Jetzt prüfen“)."""
    u = need_admin(request)
    r = await mail_auto("von Hand")
    ctx.auth.audit("mail_auto", u["username"], json.dumps(r)[:400], ip_of(request))
    msg = []
    if r["added"]:
        msg.append("Neue Mail-Domains: " + ", ".join(r["added"]))
    msg.append("Zertifikat erweitert." if r["certificate"] else "Zertifikat unverändert.")
    if r["applied"]:
        msg.append(r["applied"])
    waiting = json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]")
    if waiting:
        msg.append("Wartet auf DNS: " + ", ".join(waiting))
    return {"ok": True, "message": " ".join(msg), **r, "view": await asyncio.to_thread(_mail_view, ctx.settings.all())}


@app.post("/api/admin/mail/action")
async def admin_mail_action(request: Request):
    u = need_admin(request)
    b = await body(request)
    act = str(b.get("action") or "")
    if act not in ("status", "apply", "install", "disable"):
        raise HTTPError(400, "Unknown action.")
    if act in ("install", "disable") and u["role"] != "superadmin":
        raise HTTPError(403, "Only the superadmin installs or switches off the mail server.")
    if act == "apply":
        r = await _mail_apply(u["username"])
    elif act == "install":
        if not ctx.settings.get("mail.enabled"):
            ctx.settings.update({"mail.enabled": True}, u["username"])
        try:
            spec = await asyncio.to_thread(mailcfg.build_spec, ctx.db, ctx.settings.all(), _mail_cert(), DATA)
            await asyncio.to_thread(mailcfg.write_spec, DATA, spec)
        except mailcfg.MailError:
            pass
        r = await _mailctl("install")
        ctx.auth.audit("mail_install", u["username"], (r.get("message") or "")[:300], ip_of(request))
    elif act == "disable":
        r = await _mailctl("disable")
        ctx.settings.update({"mail.enabled": False}, u["username"])
        ctx.auth.audit("mail_disabled", u["username"], (r.get("message") or "")[:300], ip_of(request))
    else:
        r = await _mailctl("status")
    return {**r, "view": await asyncio.to_thread(_mail_view, ctx.settings.all())}


@app.post("/api/admin/mail/aliases")
async def admin_mail_alias_add(request: Request):
    """2.38: own mail aliases per user – freely editable by admins."""
    u = need_admin(request)
    b = await body(request)
    try:
        a = await asyncio.to_thread(mailcfg.alias_add, ctx.db, ctx.settings.all(), int(b.get("user_id") or 0), str(b.get("address") or ""),
                                    u["username"])
    except (mailcfg.MailError, ValueError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_alias_added", u["username"], f"{a} → #{b.get('user_id')}", ip_of(request))
    _mail_users_changed()                       # the mail server gets the new alias list (debounced apply)
    return {"ok": True, "address": a, "view": await asyncio.to_thread(_mail_view, ctx.settings.all())}


@app.delete("/api/admin/mail/aliases/{address}")
async def admin_mail_alias_delete(address: str, request: Request):
    u = need_admin(request)
    if not await asyncio.to_thread(mailcfg.alias_delete, ctx.db, address):
        raise HTTPError(404, "No such alias.")
    ctx.auth.audit("mail_alias_deleted", u["username"], address, ip_of(request))
    _mail_users_changed()
    return {"ok": True, "view": await asyncio.to_thread(_mail_view, ctx.settings.all())}


@app.get("/api/admin/mail/direct-check")
async def admin_mail_direct_last(request: Request):
    need_admin(request)
    try:
        last = json.loads(ctx.db.kv_get("mail.direct_check") or "null")
    except ValueError:
        last = None
    return {"last": last, "outbound": mailcfg.outbound(ctx.settings.all()), "mx_default": mailcfg.MX_TEST_DOMAINS,
            "mx_extra": ctx.db.kv_get("mail.mx_test_extra")}


@app.post("/api/admin/mail/direct-check")
async def admin_mail_direct_check(request: Request):
    """🩺 2.35: can this server send directly (Gmail …)? Port 25 outgoing, PTR, HELO, SPF, DKIM, DMARC, blocklist."""
    u = need_admin(request)
    b = await body(request)
    if "domains" in b:                                   # 2.36.1: own domains for the MX test – remembered
        ctx.db.kv_set("mail.mx_test_extra", ", ".join(d for d in mailcfg.mx_test_domains(b.get("domains")) if d not in mailcfg.MX_TEST_DOMAINS))
    doms = mailcfg.mx_test_domains(ctx.db.kv_get("mail.mx_test_extra"))
    r = await asyncio.to_thread(mailcfg.direct_check, ctx.settings.all(), mailcfg.read_state(DATA), None, doms)
    ctx.db.kv_set("mail.direct_check", json.dumps(r))
    ctx.auth.audit("mail_direct_check", u["username"], f"{r['bad']} Fehler, {r['warn']} Hinweise", ip_of(request))
    return r


@app.get("/api/admin/mail/dns")
async def admin_mail_dns(request: Request, check: bool = False):
    need_admin(request)
    s = ctx.settings.all()
    tpl = await asyncio.to_thread(mailcfg.dns_templates, s, mailcfg.read_state(DATA), _web_base())
    if check:
        async def one(r):
            r["check"] = await asyncio.to_thread(mailcfg.check_record, r)
        await asyncio.gather(*[one(r) for t in tpl for r in t["records"]])
    return {"templates": tpl, "zones": {t["domain"]: mailcfg.zone_text(t) for t in tpl}, "checked": check}


@app.get("/api/admin/mail/bimi")
async def admin_mail_bimi(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    own = ctx.db.kv_get("mail.bimi_svg")
    svg = own or mailcfg.bimi_default(s.get("dashboard.title") or "N8")
    return {"svg": svg, "own": bool(own), "problems": mailcfg.bimi_check(svg),
            "urls": {d: mailcfg.bimi_url(_web_base(), d) for d in mailcfg.domains(s)}}


@app.post("/api/admin/mail/bimi")
async def admin_mail_bimi_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    if b.get("reset"):
        ctx.db.x("DELETE FROM kv WHERE key = 'mail.bimi_svg'")
        return {"ok": True, "message": "Standard-Logo"}
    if b.get("generate"):
        svg = mailcfg.bimi_default(str(b.get("title") or ctx.settings.get("dashboard.title") or "N8"), str(b.get("accent") or ""),
                                   str(b.get("text") or ""))
    else:
        svg = str(b.get("svg") or "")
    problems = mailcfg.bimi_check(svg)
    if problems:
        raise HTTPError(400, "Not usable for BIMI: " + "; ".join(problems))
    ctx.db.kv_set("mail.bimi_svg", svg)
    ctx.auth.audit("mail_bimi", u["username"], "logo saved", ip_of(request))
    return {"ok": True, "message": "BIMI-Logo gespeichert"}


# ---------------------------------------------------------------- ✉️ webmail (every logged-in user)
def _need_mail(request: Request):
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    s = ctx.settings.all()
    addr = _mail_address(u)
    if not s.get("mail.enabled") or not addr:
        raise HTTPError(404, "No mailbox.")
    if _mfa_missing(u):                                 # 🛡️ 2.58: rule "everybody" – first the second factor
        raise HTTPError(403, "Two-factor login is required – please set it up under 🛡️ Security & login.")
    return u, addr


def _box_access(request: Request, box: str = "", need: str = "read"):
    """🔑 2.49: the own mailbox or a shared one – (user, own address, mailbox address, rights). 403 without the right."""
    u, addr = _need_mail(request)
    box = str(box or "").strip().lower()
    if not box or box == addr.lower():
        return u, addr, addr, set(mailshare.BOX_RIGHTS)
    s = ctx.settings.all()
    o = mailshare.owner_by_address(ctx.db, s, box)
    r = mailshare.box_rights(ctx.db, s, u, box) if o else set()
    if not o or need not in r:
        raise HTTPError(403, "You have no permission for this mailbox.")
    return u, addr, o["address"], r


async def _box(addr: str, fn, *a):
    def work():
        with fwebmail.Box(addr, mailcfg.webmail_secret(ctx.db)) as b:
            return fn(b, *a)
    try:
        return await asyncio.to_thread(work)
    except fwebmail.MailboxError as e:
        raise HTTPError(400, str(e))


@app.get("/api/mail/me")
async def mail_me(request: Request):
    u, addr = _need_mail(request)
    s = ctx.settings.all()
    out = await _box(addr, lambda b: {"folders": b.folders(), "quota": b.quota()})
    return {"address": addr, "name": u.get("display_name") or u["username"], "ref": f"u:{u['id']}",
            "aliases": mailcfg.sender_addresses(ctx.db, s, u["username"])[1:],      # 2.38: also the own aliases – selectable as sender
            "server": {"host": mailcfg.host_of(mailcfg.domains(s)[0]), "imap": 993, "smtps": 465, "submission": 587},
            "dav": bool(s.get("mail.dav", True)) and fdav.available(),
            # 🔑 2.49: shared mailboxes and mailboxes of others, every From the user may choose (own, „Send as“, „on behalf of“)
            "boxes": await asyncio.to_thread(mailshare.boxes_for, ctx.db, s, u),
            "send": await asyncio.to_thread(mailshare.send_options, ctx.db, s, u), "admin": is_admin(u), **out}


@app.get("/api/mail/folders")
async def mail_folders(request: Request, box: str = ""):
    """🔑 2.49: folders of a shared mailbox (or the own one)."""
    _, _, baddr, r = _box_access(request, box, "read")
    out = await _box(baddr, lambda b: {"folders": b.folders(), "quota": b.quota()})
    return {"address": baddr, "rights": [x for x in mailshare.BOX_RIGHTS if x in r], **out}


def _sig_values(u, addr: str) -> Dict[str, str]:
    return {"name": u.get("display_name") or u["username"], "username": u["username"], "address": addr,
            "domain": addr.split("@")[-1], "title": ctx.settings.get("dashboard.title") or ""}


@app.get("/api/mail/signatures")
async def mail_sigs(request: Request):
    """✍️ 2.38: the user's signatures (kept on the server) and the server signature of the admins."""
    u, addr = _need_mail(request)
    s = ctx.settings.all()
    srv = fwebmail.sig_render(s.get("mail.signature") or "", _sig_values(u, addr)) if s.get("mail.signature") else ""
    return {"items": await asyncio.to_thread(fwebmail.sig_list, ctx.db, u["id"]), "server": srv, "force": bool(s.get("mail.signature_force") and srv)}


@app.post("/api/mail/signatures")
async def mail_sig_save(request: Request):
    u, _ = _need_mail(request)
    b = await body(request)
    try:
        r = await asyncio.to_thread(fwebmail.sig_save, ctx.db, u["id"], b)
    except fwebmail.MailboxError as e:
        raise HTTPError(400, str(e))
    return {"ok": True, "item": r}


@app.delete("/api/mail/signatures/{sid}")
async def mail_sig_delete(sid: int, request: Request):
    u, _ = _need_mail(request)
    if not await asyncio.to_thread(fwebmail.sig_delete, ctx.db, u["id"], sid):
        raise HTTPError(404, "No such signature.")
    return {"ok": True}


# 🏖️ 📋 2.55: automatic replies and rules – stored here, run by the mail server (Sieve, mailrules.py → mailctl.py)
def _filters_live() -> bool:
    return bool(ctx.settings.get("mail.enabled")) and bool(mailcfg.read_state(DATA).get("configured"))


@app.get("/api/mail/oof")
async def mail_oof_get(request: Request):
    u, _ = _need_mail(request)
    o = await asyncio.to_thread(mailrules.oof_get, ctx.db, u["id"])
    return {**o, "active": mailrules.oof_active(o), "live": _filters_live()}


@app.post("/api/mail/oof")
async def mail_oof_set(request: Request):
    u, _ = _need_mail(request)
    b = await body(request)
    try:
        o = await asyncio.to_thread(mailrules.oof_set, ctx.db, u["id"], b)
    except mailrules.RuleError as e:
        raise HTTPError(400, str(e))
    _mail_users_changed()                       # the mail server gets the new Sieve script (debounced apply)
    return {"ok": True, **o, "active": mailrules.oof_active(o), "live": _filters_live()}


@app.get("/api/mail/rules")
async def mail_rules_get(request: Request):
    u, _ = _need_mail(request)
    return {"items": await asyncio.to_thread(mailrules.rules_get, ctx.db, u["id"]), "live": _filters_live(),
            "fields": list(mailrules.FIELDS), "ops": list(mailrules.OPS), "actions": list(mailrules.ACTIONS)}


@app.put("/api/mail/rules")
async def mail_rules_set(request: Request):
    u, _ = _need_mail(request)
    b = await body(request)
    try:
        items = await asyncio.to_thread(mailrules.rules_set, ctx.db, u["id"], list(b.get("items") or []))
    except (mailrules.RuleError, AttributeError, TypeError) as e:
        raise HTTPError(400, str(e) if isinstance(e, mailrules.RuleError) else "Invalid rule")
    _mail_users_changed()
    return {"ok": True, "items": items, "live": _filters_live()}


@app.get("/api/mail/list")
async def mail_list(request: Request, folder: str = "INBOX", page: int = 0, q: str = "", box: str = ""):
    _, _, baddr, _ = _box_access(request, box, "read")
    return await _box(baddr, lambda b: b.list(folder, max(0, page), 40, q))


@app.get("/api/mail/msg")
async def mail_msg(request: Request, folder: str, uid: int, box: str = ""):
    _, _, baddr, r = _box_access(request, box, "read")
    return await _box(baddr, lambda b: b.message(folder, uid, mark="write" in r))     # read-only access leaves it unread


@app.get("/api/mail/html")
async def mail_html(request: Request, folder: str, uid: int, images: int = 0, box: str = ""):
    _, _, baddr, _ = _box_access(request, box, "read")
    doc = await _box(baddr, lambda b: b.html(folder, uid, bool(images)))
    img = "data: https:" if images else "data:"
    return Response(doc, media_type="text/html; charset=utf-8", headers={
        "Content-Security-Policy": f"default-src 'none'; style-src 'unsafe-inline'; img-src {img}; font-src data:; "
                                   "frame-ancestors 'self'; base-uri 'none'; form-action 'none'; sandbox allow-popups allow-popups-to-escape-sandbox",
        "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


@app.get("/api/mail/att")
async def mail_att(request: Request, folder: str, uid: int, part: int, box: str = ""):
    _, _, baddr, _ = _box_access(request, box, "read")
    name, data = await _box(baddr, lambda b: b.attachment(folder, uid, part))
    from urllib.parse import quote
    return Response(data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}", "Cache-Control": "no-store"})


_WEBMAIL_SENT: Dict[str, List[float]] = {}


async def _deliver(addr: str, frm: str, name: str, b: Dict[str, Any], store: str = "", sender: Optional[Tuple[str, str]] = None) -> List[str]:
    """Compose, send (limit 200 recipients/hour) and keep a copy in „Sent“ – webmail mails and 📅 invitations.
    2.49: store = mailbox for the copy and the ↩ mark (a shared mailbox), sender = (name, address) for „on behalf of“."""
    store = store or addr
    try:
        msg, rcpts = fwebmail.compose(frm, name, b, on_behalf=sender)
    except (fwebmail.MailboxError, ValueError) as e:
        raise HTTPError(400, str(e))
    # against spam from a taken-over account: at most 200 recipients per user and hour from the webmail
    now = time.time()
    sent = [t for t in _WEBMAIL_SENT.get(addr, []) if now - t < 3600]
    if len(sent) + len(rcpts) > 200:
        raise HTTPError(429, "Sending limit reached (200 recipients per hour) – please try again later.")
    _WEBMAIL_SENT[addr] = sent + [now] * len(rcpts)
    try:
        await asyncio.to_thread(fwebmail.send, sender[1] if sender else frm, msg, rcpts)
    except fwebmail.MailboxError as e:
        raise HTTPError(400, str(e))

    def after(box):
        box.append(box.role_folder("sent"), msg.as_bytes())
        if b.get("reply_folder") and b.get("reply_uid"):
            try:
                box.imap.select(fwebmail._q(str(b["reply_folder"])))
                box.imap.uid("STORE", str(int(b["reply_uid"])), "+FLAGS", "(\\Answered)")
            except Exception:  # noqa: BLE001
                pass
    try:
        await _box(store, after)
    except HTTPError:
        pass
    return rcpts




@app.post("/api/mail/send")
async def mail_send(request: Request):
    u, addr = _need_mail(request)
    b = await body(request)
    s = ctx.settings.all()
    frm = str(b.get("from") or addr).strip().lower()           # 2.38: send from an alias
    # 🔑 2.49: „Send as“ (From: the shared mailbox) and „Send on behalf of“ (From: the mailbox, Sender: the user)
    opt = next((o for o in await asyncio.to_thread(mailshare.send_options, ctx.db, s, u) if o["address"] == frm), None)
    if frm != addr and not opt:
        raise HTTPError(400, "You cannot send from this address.")
    mode = opt["mode"] if opt else "own"
    me = u.get("display_name") or u["username"]
    store, sender, name = addr, None, u.get("display_name") or ""
    if mode in ("as", "behalf"):
        owner = mailshare.owners(ctx.db, s).get(opt["ref"])
        name = owner["name"] if owner else ""
        if mode == "behalf":
            sender = (me, addr)
        if owner and "write" in mailshare.box_rights(ctx.db, s, u, owner["address"]) and s.get("mail.shared_sent_copy", True):
            store = owner["address"]                         # like Exchange: the copy goes to „Sent“ of the shared mailbox
    rb = str(b.get("reply_box") or "").strip().lower()
    if b.get("reply_uid") and rb and rb != store:
        b = {**b, "reply_uid": 0}                            # the ↩ mark only in the mailbox the copy goes to
    if s.get("mail.signature_force") and s.get("mail.signature"):     # 2.38: the server signature below every webmail mail
        srv = fwebmail.sig_render(s["mail.signature"], _sig_values(u, frm))
        if b.get("html"):
            b["html"] = str(b["html"]) + f'<div><br>{srv}</div>'
            b["text"] = ""
        else:
            b["text"] = str(b.get("text") or "") + "\n\n" + htmlsafe.to_text(srv)
    rcpts = await _deliver(addr, frm, name, b, store=store, sender=sender)
    if mode in ("as", "behalf"):
        ctx.auth.audit("mail_send_as" if mode == "as" else "mail_send_behalf", u["username"], f"{frm} → {len(rcpts)}", ip_of(request))
    word = {"as": f" als {frm}", "behalf": f" im Auftrag von {frm}"}.get(mode, "")
    return {"ok": True, "message": f"Gesendet{word} an {len(rcpts)} Empfänger"}


# ---------------------------------------------------------------- 📅 calendar & 👤 contacts (2.38, CalDAV/CardDAV via Radicale)

_DAV_AUTH: Dict[str, Tuple[float, str]] = {}
_DAV_FAILS: Dict[str, List[float]] = {}
DAV_METHODS = ["GET", "HEAD", "PUT", "POST", "DELETE", "OPTIONS", "PROPFIND", "PROPPATCH", "MKCOL", "MKCALENDAR", "REPORT", "MOVE", "COPY",
               "LOCK", "UNLOCK"]


def _dav() -> "fdav.Dav":
    if not getattr(ctx, "dav", None):
        ctx.dav = fdav.Dav(DATA)
        try:                                     # 🔑 2.49: CalDAV clients see the calendars shared with them, too
            from . import davrights
            davrights.HOOK = lambda user, path: mailshare.dav_permission(ctx.db, ctx.settings.all(), user, path)
        except Exception:  # noqa: BLE001 – without radicale nothing to hook
            pass
    return ctx.dav


def _dav_on() -> bool:
    s = ctx.settings.all()
    return bool(s.get("mail.enabled") and s.get("mail.dav", True))


def _need_dav(request: Request):
    u, addr = _need_mail(request)
    if not _dav_on():
        raise HTTPError(404, "Calendar and contacts are switched off.")
    if not fdav.available():
        raise HTTPError(503, "Calendar and contacts need the Python package radicale – please run the update.")
    return u, addr


def _cal_access(request: Request, cal: str = "", need: str = "read"):
    """🔑 2.49: own calendar or a shared one – (user, own address, DAV user, (organizer address, name), rights)."""
    u, addr = _need_dav(request)
    cal = str(cal or "").strip()
    if not cal or cal in (f"u:{u['id']}", u["username"]) or cal.lower() == addr.lower():
        return u, addr, u["username"], (addr, u.get("display_name") or u["username"]), set(mailshare.CAL_RIGHTS)
    s = ctx.settings.all()
    own = mailshare.owners(ctx.db, s)
    o = own.get(cal) or next((x for x in own.values() if x["dav"].lower() == cal.lower() or x["address"] == cal.lower()), None)
    r = mailshare.cal_rights(ctx.db, s, u, o["ref"]) if o else set()
    if not o or need not in r:
        raise HTTPError(403, "You have no permission for this calendar.")
    return u, addr, o["dav"], (o["address"], o["name"]), r


async def _davcall(fn, *a):
    try:
        return await asyncio.to_thread(fn, *a)
    except fdav.DavError as e:
        raise HTTPError(400, str(e))


def _dav_login(header: str, ip: str, proto: str = "dav") -> Optional[str]:
    """Login of a mail program (CalDAV/CardDAV, ActiveSync, EWS, Autodiscover): dashboard user name or mail address + password
    → user name. 2.57: also an app password, or an OAuth token (``Authorization: Bearer`` – or as the password)."""
    hl = header[:7].lower()
    now = time.time()
    fails = [t for t in _DAV_FAILS.get(ip, []) if now - t < 900]
    if len(fails) >= 10:
        return None
    if hl == "bearer ":
        a = fmoauth.access_user(ctx.db, header[7:].strip(), proto) if ctx.settings.get("mail.oauth") else None
        if not a:
            _DAV_FAILS[ip] = fails + [now]
            return None
        return a["username"]
    if not header.lower().startswith("basic "):
        return None
    try:
        name, _, pw = base64.b64decode(header[6:].strip()).decode("utf-8").partition(":")
    except Exception:  # noqa: BLE001
        return None
    key = hashlib.sha256(header.encode()).hexdigest()
    hit = _DAV_AUTH.get(key)
    if hit and now - hit[0] < 300:
        return hit[1]
    from .auth import verify_password
    name = name.strip()
    who = mailcfg.login_user(ctx.db, ctx.settings.all(), name)     # 2.54.1: user name, any own mail address, DOMAIN\name
    rows = ctx.db.q("SELECT * FROM users WHERE disabled = 0 AND username = ?", (who,)) if who else []
    row = rows[0] if rows else None
    ok = False
    if row:
        if pw.startswith(fmoauth.ACCESS_PREFIX):                   # token as password (some programs do that)
            a = fmoauth.access_user(ctx.db, pw, proto) if ctx.settings.get("mail.oauth") else None
            ok = bool(a and a["uid"] == row["id"])
        elif fmfa.looks_like_app_password(pw) and ctx.auth.mfa.app_password_user(pw, proto) == row["id"]:
            ok = True
        elif not ctx.auth.mfa.mail_pw_off(row["id"]):               # 🛡️ password locked for mail programs → only the above
            ok = verify_password(pw, row["password_hash"])
    if not ok:
        _DAV_FAILS[ip] = fails + [now]
        ctx.auth.audit("dav_login_failed", name[:64], proto, ip)
        return None
    _DAV_FAILS.pop(ip, None)
    if len(_DAV_AUTH) > 500:
        _DAV_AUTH.clear()
    _DAV_AUTH[key] = (now, row["username"])
    return row["username"]


@app.get("/.well-known/caldav")
@app.get("/.well-known/carddav")
async def dav_wellknown():
    return RedirectResponse("/dav/", status_code=301)


@app.api_route("/.well-known/caldav", methods=["PROPFIND", "OPTIONS"])
@app.api_route("/.well-known/carddav", methods=["PROPFIND", "OPTIONS"])
async def dav_wellknown_pf():
    return RedirectResponse("/dav/", status_code=301)


@app.api_route("/dav", methods=DAV_METHODS)
@app.api_route("/dav/{path:path}", methods=DAV_METHODS)
async def dav_gate(request: Request, path: str = ""):
    if not _dav_on() or not fdav.available():
        return Response("Calendar and contacts are not available on this server.", status_code=404)
    user = await asyncio.to_thread(_dav_login, request.headers.get("authorization", ""), ip_of(request))
    if not user:
        return Response("Login with the dashboard user name (or mail address) and password.", status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="N8 Mail Kalender & Kontakte", charset="UTF-8"'})
    data = await request.body()
    if len(data) > 20 * 1024 * 1024:
        return Response("Too large.", status_code=413)
    hdrs = {k: v for k, v in request.headers.items() if k.lower() in (
        "content-type", "depth", "destination", "overwrite", "if-match", "if-none-match", "prefer", "brief", "accept", "if")}
    try:
        await asyncio.to_thread(_dav().ensure, user)
        first = path.strip("/").split("/")[0] if path.strip("/") else ""
        if first and first.lower() != user.lower() and fdav.USER_RE.fullmatch(first) and \
                await asyncio.to_thread(mailshare.dav_permission, ctx.db, ctx.settings.all(), user, first):
            await asyncio.to_thread(_dav().ensure, first)      # 2.49: a shared calendar that was never opened yet
        st, rh, out = await asyncio.to_thread(_dav().call, request.method, "/" + path, user, data, hdrs, "/dav",
                                              request.url.query, request.url.scheme, request.headers.get("host", "localhost"))
    except fdav.DavError as e:
        return Response(str(e), status_code=500)
    keep = {k: v for k, v in rh if k.lower() not in ("content-length", "connection", "transfer-encoding", "server")}
    return Response(out, status_code=st, headers=keep)


# ---------------------------------------------------------------- 🔎 Autodiscover & 📱 Exchange ActiveSync (2.52)
_EAS_PING: Dict[int, int] = {}
EAS_HEADERS = {"MS-Server-ActiveSync": "14.1", "Cache-Control": "private"}


def _ad_on() -> bool:
    s = ctx.settings.all()
    return bool(s.get("mail.enabled") and s.get("mail.autodiscover", True) and mailcfg.domains(s))


def _eas_on() -> bool:
    s = ctx.settings.all()
    return bool(s.get("mail.enabled") and s.get("mail.activesync", True) and mailcfg.domains(s))


def _https_port_suffix() -> str:
    s = ctx.settings.all()
    port = int(s.get("https.port") or 443) if s.get("https.enabled") else 443
    return "" if port == 443 else f":{port}"


def _mail_host_for(addr: str) -> str:
    """mail.<domain of the address> – or the main mail host while that name still waits for DNS (not on the certificate)."""
    s = ctx.settings.all()
    doms = mailcfg.domains(s)
    d = addr.split("@")[-1].lower() if "@" in addr else (doms[0] if doms else "")
    if d not in doms:
        d = doms[0] if doms else d
    try:
        waiting = set(json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]"))
    except ValueError:
        waiting = set()
    host = mailcfg.host_of(d)
    if host in waiting and doms and mailcfg.host_of(doms[0]) not in waiting:
        host = mailcfg.host_of(doms[0])
    if host in waiting and s.get("https.domain"):
        host = s["https.domain"]
    return host


def _exchange_host_for(addr: str) -> str:
    """2.54: host for ActiveSync and Autodiscover – the own Exchange name (e.g. exchange.<domain>) once it is on the
    certificate, else mail.<domain> (_mail_host_for)."""
    s = ctx.settings.all()
    doms = mailcfg.domains(s)
    d = addr.split("@")[-1].lower() if "@" in addr else (doms[0] if doms else "")
    if d not in doms:
        d = doms[0] if doms else d
    ex = mailcfg.exchange_host(s, d) if d else ""
    try:
        waiting = set(json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]"))
    except ValueError:
        waiting = set()
    return ex if ex and ex not in waiting else _mail_host_for(addr)


def _eas_url(addr: str) -> str:
    return f"https://{_exchange_host_for(addr)}{_https_port_suffix()}/Microsoft-Server-ActiveSync"


def _eas_mailbox(addr: str):
    """IMAP of a mailbox for ActiveSync (master login of the webmail) – tests put a fake here."""
    @contextlib.contextmanager
    def cm():
        with fwebmail.Box(addr, mailcfg.webmail_secret(ctx.db)) as b:
            yield feas.ImapMail(b.imap)
    return cm()


def _eas_send(sender: str, msg, rcpts: List[str]) -> None:
    fwebmail.send(sender, msg, rcpts)


def _eas_deliver_for(addr: str):
    def deliver(msg, rcpts: List[str], save: bool, sender: str) -> None:
        now = time.time()
        sent = [t for t in _WEBMAIL_SENT.get(addr, []) if now - t < 3600]
        if len(sent) + len(rcpts) > 200:                  # the same limit as the webmail: 200 recipients per hour
            raise feas.SendFailed(115, "sending limit reached")
        _WEBMAIL_SENT[addr] = sent + [now] * len(rcpts)
        try:
            _eas_send(sender, msg, rcpts)
        except fwebmail.MailboxError as e:
            raise feas.SendFailed(110, str(e))
        if save:
            try:
                with _eas_mailbox(addr) as m:
                    m.append(m.role("sent"), msg.as_bytes())
            except Exception as e:  # noqa: BLE001
                log.info("ActiveSync: Kopie in „Gesendet“ fehlgeschlagen: %s", e)
    return deliver


def _gal(query: str) -> List[Dict[str, str]]:
    """Global address list for ActiveSync (Search GAL, ResolveRecipients): the mailboxes of this server."""
    q = str(query or "").strip().lower()
    if not q:
        return []
    out = []
    for r in ctx.db.q("SELECT username, display_name FROM users WHERE disabled = 0 ORDER BY username COLLATE NOCASE"):
        u = dict(r)
        addr = _mail_address(u)
        if not addr:
            continue
        name = u.get("display_name") or u["username"]
        if q in name.lower() or q in addr.lower() or q in u["username"].lower():
            first, _, last = name.partition(" ")
            out.append({"name": name, "email": addr, "alias": u["username"], "first": first, "last": last})
        if len(out) >= 100:
            break
    return out


def _eas_account(username: str) -> Optional["feas.Account"]:
    rows = ctx.db.q("SELECT * FROM users WHERE username = ? AND disabled = 0", (username,))
    if not rows:
        return None
    u = dict(rows[0])
    addr = _mail_address(u)
    if not addr:
        return None
    s = ctx.settings.all()
    pim = feas.DavPim(_dav(), u["username"]) if _dav_on() and fdav.available() else None
    try:                                     # 2.49 mailshare: shared mailboxes with „send as“ may be the From, too
        send_as = [o["address"] for o in mailshare.send_options(ctx.db, s, u) if o["mode"] == "as"]
    except Exception:  # noqa: BLE001
        send_as = []
    return feas.Account(username=u["username"], address=addr, name=u.get("display_name") or u["username"],
                        addresses=mailcfg.sender_addresses(ctx.db, s, u["username"]) or [addr],
                        mail=lambda: _eas_mailbox(addr), pim=pim, deliver=_eas_deliver_for(addr), gal=_gal,
                        zone=s.get("mail.timezone") or "Europe/Berlin", extra={"send_as": send_as})


def _eas_engine(acct, dev_id: int, version: str, params: Dict[str, str], pk: str) -> "feas.Engine":
    rows = ctx.db.q("SELECT * FROM eas_devices WHERE id = ?", (dev_id,))
    return feas.Engine(ctx.db, acct, dict(rows[0]) if rows else {"id": dev_id}, version, params, pk)


async def _eas_ping(request: Request, acct, dev: Dict[str, Any], version: str, params: Dict[str, str], pk: str, data: bytes) -> Response:
    eng = _eas_engine(acct, dev["id"], version, params, pk)
    block = eng.policy_block("Ping")
    if block:
        return Response(block[2], status_code=block[0], headers={**EAS_HEADERS, **block[1]})
    try:
        req = feas.decode(data) if data else None
    except feas.WBXMLError:
        return Response(status_code=400)
    hb, folders = feas.parse_ping(req)
    try:
        saved = json.loads(dev.get("ping") or "{}")
    except ValueError:
        saved = {}
    hb = hb or saved.get("hb")
    folders = folders or saved.get("folders") or []
    ans = lambda *a, **k: Response(feas.ping_answer(*a, **k), headers={**EAS_HEADERS, "Content-Type": feas.CT})  # noqa: E731
    if hb and hb < feas.HEARTBEAT_MIN:
        return ans(5, heartbeat=feas.HEARTBEAT_MIN)
    if hb and hb > feas.HEARTBEAT_MAX:
        return ans(5, heartbeat=feas.HEARTBEAT_MAX)
    if not hb or not folders:
        return ans(3)
    if len(folders) > feas.MAX_PING_FOLDERS:
        return ans(6, max_folders=feas.MAX_PING_FOLDERS)
    ctx.db.x("UPDATE eas_devices SET ping = ? WHERE id = ?", (json.dumps({"hb": hb, "folders": folders}), dev["id"]))
    gen = _EAS_PING[dev["id"]] = _EAS_PING.get(dev["id"], 0) + 1
    deadline = time.monotonic() + hb - 10

    def check():
        e = _eas_engine(acct, dev["id"], version, params, pk)
        try:
            return e.ping_check(folders)
        finally:
            e.close()
    while True:
        try:
            status, changed = await asyncio.to_thread(check)
        except (fwebmail.MailboxError, feas.EASError, imaplib_error()) as e:
            log.info("ActiveSync Ping %s: %s", acct.username, e)
            return Response(status_code=503, headers={"Retry-After": "60"})
        if status != 1:
            return ans(status, changed)
        if _EAS_PING.get(dev["id"]) != gen or time.monotonic() >= deadline or await request.is_disconnected():
            return ans(1)
        await asyncio.sleep(max(1.0, min(20.0, deadline - time.monotonic())))


def imaplib_error():
    import imaplib
    return imaplib.IMAP4.error


@app.api_route("/microsoft-server-activesync", methods=["OPTIONS", "POST", "GET"])
async def eas_gate(request: Request):
    """📱 Exchange ActiveSync – mail, calendar and contacts for phones and Outlook (eas.py)."""
    if not _eas_on():
        return Response("ActiveSync is not switched on on this server.", status_code=404)
    ip = ip_of(request)
    user = await asyncio.to_thread(_dav_login, request.headers.get("authorization", ""), ip, "activesync")
    if not user:
        return Response("Login with the dashboard user name (or mail address) and password.", status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="N8 Mail ActiveSync", charset="UTF-8"'})
    if request.method in ("OPTIONS", "GET"):
        return Response(status_code=200, headers={**EAS_HEADERS, "MS-ASProtocolVersions": feas.VERSIONS,
                        "MS-ASProtocolCommands": feas.COMMANDS, "Allow": "OPTIONS,POST", "Public": "OPTIONS,POST"})
    acct = await asyncio.to_thread(_eas_account, user)
    if acct is None:
        return Response("No mailbox for this user.", status_code=403)
    loop = asyncio.get_running_loop()               # 2.55: Oof set on the phone → the mail server gets the new Sieve script
    acct.extra["filters_changed"] = lambda: loop.call_soon_threadsafe(_mail_users_changed)
    params = feas.parse_query(request.url.query)
    cmd, dev_id = params.get("Cmd", ""), params.get("DeviceId", "")
    if cmd not in feas.COMMANDS.split(",") or not feas.DEVICE_RE.fullmatch(dev_id):
        return Response("Bad request.", status_code=400)
    version = request.headers.get("ms-asprotocolversion") or params.get("ProtocolVersion") or "14.1"
    data = await request.body()
    if len(data) > 40 * 1024 * 1024:
        return Response(status_code=413)
    dev = await asyncio.to_thread(feas.touch_device, ctx.db, user, dev_id, params.get("DeviceType", ""),
                                  request.headers.get("user-agent", ""), ip, cmd, version)
    if dev.get("blocked"):
        return Response("This device is blocked by the administrator.", status_code=403)
    if dev["first_seen"] == dev["last_seen"]:
        ctx.auth.audit("activesync_device", user, f"{params.get('DeviceType', '')} {dev_id}"[:200], ip)
    pk = request.headers.get("x-ms-policykey") or params.get("PolicyKey", "")
    if cmd == "Ping":
        return await _eas_ping(request, acct, dev, version, params, pk, data)
    deadline = None
    while True:
        eng = _eas_engine(acct, dev["id"], version, params, pk)
        try:
            st, hdrs, out = await asyncio.to_thread(eng.run, cmd, data)
        except (fwebmail.MailboxError, imaplib_error()) as e:
            log.info("ActiveSync %s %s: Postfach nicht erreichbar: %s", user, cmd, e)
            return Response(status_code=503, headers={"Retry-After": "60"})
        except Exception:  # noqa: BLE001
            log.exception("ActiveSync %s %s", user, cmd)
            return Response(status_code=500)
        # Sync with Wait / HeartbeatInterval: hold the answer until something changes (like Ping)
        if cmd == "Sync" and eng.idle and eng.wait and st == 200:
            if deadline is None:
                deadline = time.monotonic() + max(60, min(eng.wait, feas.HEARTBEAT_MAX)) - 10
            if time.monotonic() < deadline and not await request.is_disconnected():
                await asyncio.sleep(max(1.0, min(20.0, deadline - time.monotonic())))
                data = b""                  # the device's last Sync request (stored) – the same sync keys
                continue
        return Response(out, status_code=st, headers={**EAS_HEADERS, **hdrs})


# ---------------------------------------------------------------- 🧭 Exchange Web Services (2.56)
def _ews_on() -> bool:
    s = ctx.settings.all()
    return bool(s.get("mail.enabled") and s.get("mail.ews", True) and mailcfg.domains(s))


def _ews_url(addr: str) -> str:
    return f"https://{_exchange_host_for(addr)}{_https_port_suffix()}/EWS/Exchange.asmx"


EWS_AUTH = {"WWW-Authenticate": 'Basic realm="N8 Mail EWS", charset="UTF-8"'}


@app.api_route("/ews/exchange.asmx", methods=["GET", "POST", "OPTIONS"])
async def ews_gate(request: Request):
    """🧭 Exchange Web Services – mail programs with an Exchange (EWS) account (ews.py)."""
    if not _ews_on():
        return Response("EWS is not switched on on this server.", status_code=404)
    ip = ip_of(request)
    user = await asyncio.to_thread(_dav_login, request.headers.get("authorization", ""), ip, "ews")
    if not user:
        return Response("Login with the mail address (or dashboard user name) and the password.", status_code=401, headers=EWS_AUTH)
    if request.method != "POST":
        return Response("N8 Mail – Exchange Web Services", status_code=200, media_type="text/plain; charset=utf-8",
                        headers={"Allow": "GET,POST,OPTIONS"})
    acct = await asyncio.to_thread(_eas_account, user)
    if acct is None:
        return Response("No mailbox for this user.", status_code=403)
    data = await request.body()
    if len(data) > fews.MAX_BODY:
        return Response(status_code=413)
    rows = ctx.db.q("SELECT id FROM users WHERE username = ?", (user,))
    loop = asyncio.get_running_loop()
    svc = fews.Service(ctx.db, acct, rows[0]["id"] if rows else None,
                       filters_changed=lambda: loop.call_soon_threadsafe(_mail_users_changed))
    try:
        st, out = await asyncio.to_thread(svc.handle, data)
    except (fwebmail.MailboxError, imaplib_error()) as e:
        log.info("EWS %s: Postfach nicht erreichbar: %s", user, e)
        return Response(fews.fault("ErrorMailboxStoreUnavailable", "The mailbox is not reachable right now."), status_code=503,
                        media_type="text/xml; charset=utf-8", headers={"Retry-After": "60"})
    except Exception:  # noqa: BLE001
        log.exception("EWS %s", user)
        return Response(fews.fault("ErrorInternalServerError", "Internal error."), status_code=500, media_type="text/xml; charset=utf-8")
    return Response(out, status_code=st, media_type="text/xml; charset=utf-8")


@app.post("/autodiscover/autodiscover.svc")
@app.post("/autodiscover/autodiscover.svc/{rest:path}")
async def autodiscover_soap(request: Request, rest: str = ""):
    """🔎 SOAP Autodiscover (GetUserSettings) – EWS programs get the EWS address."""
    if not _ad_on() or not _ews_on():
        return Response("Not found.", status_code=404)
    user = await asyncio.to_thread(_dav_login, request.headers.get("authorization", ""), ip_of(request), "autodiscover")
    if not user:
        return Response("Login with your mail address and password.", status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="N8 Mail Autodiscover", charset="UTF-8"'})
    data = await request.body()
    if len(data) > 64 * 1024:
        return Response(status_code=413)
    s = ctx.settings.all()
    rows = ctx.db.q("SELECT * FROM users WHERE username = ?", (user,))
    u = dict(rows[0]) if rows else {}
    mine = {a.lower() for a in mailcfg.sender_addresses(ctx.db, s, user)} | ({_mail_address(u).lower()} if u and _mail_address(u) else set())

    def resolve(addr: str):
        if addr.lower() not in mine:
            return None
        return {"name": u.get("display_name") or user, "ews": _ews_url(addr), "eas": _eas_url(addr) if _eas_on() else "",
                "host": _mail_host_for(addr), "id": hashlib.sha1(addr.lower().encode()).hexdigest()}
    return Response(fews.autodiscover_soap(data, resolve), media_type="text/xml; charset=utf-8")


@app.api_route("/autodiscover/autodiscover.xml", methods=["GET", "POST"])
async def autodiscover_pox(request: Request):
    """🔎 Exchange Autodiscover (POX): Outlook gets IMAP/SMTP, phones the ActiveSync address."""
    xml = lambda t, code=200: Response(t, status_code=code, media_type="text/xml; charset=utf-8")  # noqa: E731
    if not _ad_on():
        return xml(fad.error(600, "Autodiscover is not switched on"), 404)
    data = await request.body() if request.method == "POST" else b""
    mail, schema = fad.parse_request(data)
    user = await asyncio.to_thread(_dav_login, request.headers.get("authorization", ""), ip_of(request), "autodiscover")
    if not user:
        return Response("Login with your mail address and password.", status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="N8 Mail Autodiscover", charset="UTF-8"'})
    rows = ctx.db.q("SELECT * FROM users WHERE username = ?", (user,))
    u = dict(rows[0]) if rows else None
    addr = _mail_address(u) if u else ""
    if not addr:
        return xml(fad.error(500, "No mailbox for this user"))
    mine = {a.lower() for a in mailcfg.sender_addresses(ctx.db, ctx.settings.all(), user)} | {addr.lower()}
    if mail and mail.lower() not in mine:
        return xml(fad.error(500, "The address does not belong to this login", schema))
    name = u.get("display_name") or user
    if schema == fad.MOBILE:
        if not _eas_on():
            return xml(fad.error(600, "ActiveSync is not switched on", fad.MOBILE))
        return xml(fad.mobilesync(mail or addr, name, _eas_url(mail or addr)))
    if schema in (fad.OUTLOOK, ""):
        return xml(fad.outlook(mail or addr, name, _mail_host_for(mail or addr)))
    return xml(fad.error(600, "Invalid Request", schema))


@app.get("/autodiscover/autodiscover.json")
@app.get("/autodiscover/autodiscover.json/v1.0/{address}")
async def autodiscover_json(request: Request, address: str = ""):
    """🔎 Autodiscover v2 (JSON) – public addresses only, no login."""
    if not _ad_on():
        return JSONResponse({"ErrorCode": "NotFound", "ErrorMessage": "Autodiscover is not switched on"}, status_code=404)
    q = {k.lower(): v for k, v in request.query_params.items()}
    address = address or q.get("email", "")
    proto = q.get("protocol", "")
    if address and not fad.EMAIL_RE.fullmatch(address):
        return JSONResponse({"ErrorCode": "InvalidUser", "ErrorMessage": "Invalid address"}, status_code=400)
    if proto.lower() == "activesync" and not _eas_on():
        return JSONResponse({"ErrorCode": "InvalidProtocol", "ErrorMessage": "ActiveSync is not switched on"}, status_code=400)
    doms = mailcfg.domains(ctx.settings.all())
    host = _exchange_host_for(address or (f"x@{doms[0]}" if doms else ""))
    if proto.lower() == "ews" and not _ews_on():
        return JSONResponse({"ErrorCode": "InvalidProtocol", "ErrorMessage": "EWS is not switched on"}, status_code=400)
    code, out = fad.json_v2(proto, f"https://{host}{_https_port_suffix()}", f"https://{host}{_https_port_suffix()}/Microsoft-Server-ActiveSync",
                            f"https://{host}{_https_port_suffix()}/EWS/Exchange.asmx")
    return JSONResponse(out, status_code=code)


@app.get("/mail/config-v1.1.xml")
@app.get("/.well-known/autoconfig/mail/config-v1.1.xml")
async def autoconfig_xml(request: Request):
    """🔎 Mozilla Autoconfig – Thunderbird, K-9, Evolution …"""
    if not _ad_on():
        return Response("Not found.", status_code=404)
    s = ctx.settings.all()
    doms = mailcfg.domains(s)
    mail = str(request.query_params.get("emailaddress") or "")
    host = (request.headers.get("host") or "").split(":")[0].lower()
    d = mail.split("@")[-1].lower() if "@" in mail else (host[len("autoconfig."):] if host.startswith("autoconfig.") else doms[0])
    if d not in doms:
        return Response("Unknown mail domain.", status_code=404)
    return Response(fad.autoconfig(d, _mail_host_for(f"x@{d}"), s.get("dashboard.title") or d), media_type="text/xml; charset=utf-8")


@app.get("/api/mail/devices")
async def mail_devices(request: Request):
    """📱 The own ActiveSync devices and the addresses for setting up phones and Outlook."""
    u, addr = _need_mail(request)
    return {"activesync": _eas_on(), "autodiscover": _ad_on(), "url": _eas_url(addr), "server": _mail_host_for(addr),
            "ews": _ews_url(addr) if _ews_on() else "",
            "address": addr, "user": u["username"], "dav": _dav_on() and fdav.available(),
            "items": await asyncio.to_thread(feas.devices, ctx.db, u["username"])}


@app.delete("/api/mail/devices/{dev_id}")
async def mail_device_remove(dev_id: int, request: Request):
    u, _ = _need_mail(request)
    if not await asyncio.to_thread(feas.device_remove, ctx.db, dev_id, u["username"]):
        raise HTTPError(404, "No such device.")
    ctx.auth.audit("activesync_device_removed", u["username"], f"#{dev_id}", ip_of(request))
    return {"ok": True}


@app.get("/api/mail/mobileconfig")
async def mail_mobileconfig(request: Request):
    """📱 Apple profile (.mobileconfig) for iPhone, iPad and Mac – ActiveSync, or IMAP/SMTP with CalDAV/CardDAV."""
    u, addr = _need_mail(request)
    s = ctx.settings.all()
    eas = request.query_params.get("type", "eas") == "eas" and _eas_on()
    host = _exchange_host_for(addr) + _https_port_suffix()
    dav = (s.get("https.domain") or _mail_host_for(addr)) if _dav_on() and fdav.available() else None
    text = fad.mobileconfig(addr, u.get("display_name") or u["username"], host, eas, _mail_host_for(addr),
                            s.get("dashboard.title") or "N8 Mail", dav)
    return Response(text, media_type="application/x-apple-aspen-config",
                    headers={"Content-Disposition": f'attachment; filename="{addr.split("@")[0]}-{"activesync" if eas else "imap"}.mobileconfig"'})


@app.get("/api/admin/mail/devices")
async def admin_mail_devices(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    try:
        waiting = set(json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]"))
    except ValueError:
        waiting = set()
    doms = [{"domain": d, "eas": _eas_url(f"x@{d}"), "ews": _ews_url(f"x@{d}") if _ews_on() else "", "autodiscover": f"https://autodiscover.{d}/autodiscover/autodiscover.xml",
             "autoconfig": f"https://autoconfig.{d}/mail/config-v1.1.xml", "exchange": mailcfg.exchange_host(s, d),
             "exchange_autodiscover": (f"https://{mailcfg.exchange_host(s, d)}{_https_port_suffix()}/autodiscover/autodiscover.xml"
                                       if mailcfg.exchange_host(s, d) else ""),
             "waiting": sorted(n for n in waiting if n in (f"autodiscover.{d}", f"autoconfig.{d}", mailcfg.host_of(d), mailcfg.exchange_host(s, d)))}
            for d in mailcfg.domains(s)]
    return {"activesync": _eas_on(), "autodiscover": _ad_on(), "domains": doms, "fields": [f for f in ctx.settings.describe_section("mail")
            if f["key"] in ("mail.activesync", "mail.ews", "mail.autodiscover", "mail.exchange_host", "mail.timezone")],
            "n8m_url": _n8m_ext(s),
            "items": await asyncio.to_thread(feas.devices, ctx.db)}


@app.post("/api/admin/mail/devices/{dev_id}")
async def admin_mail_device(dev_id: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    act = str(b.get("action") or "")
    if act in ("block", "unblock"):
        ok = await asyncio.to_thread(feas.device_block, ctx.db, dev_id, act == "block")
    elif act == "remove":
        ok = await asyncio.to_thread(feas.device_remove, ctx.db, dev_id)
    else:
        raise HTTPError(400, "Unknown action.")
    if not ok:
        raise HTTPError(404, "No such device.")
    ctx.auth.audit(f"activesync_device_{act}", u["username"], f"#{dev_id}", ip_of(request))
    return {"ok": True, "items": await asyncio.to_thread(feas.devices, ctx.db)}


@app.get("/dav-feed/{token}.ics")
async def dav_feed(token: str):
    """Read-only ICS subscription (e.g. Outlook „Add calendar → From internet“) – secret link per user."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,64}", token) or not _dav_on():
        raise HTTPError(404, "Not found.")
    user = ctx.db.kv_get(f"dav.feed.{token}", "")
    if not user:
        raise HTTPError(404, "Not found.")
    text = await _davcall(_dav().raw_calendar, user)
    if not text.strip():
        text = f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:{fdav.PRODID}\r\nEND:VCALENDAR\r\n"
    return Response(text, media_type="text/calendar; charset=utf-8", headers={"Cache-Control": "no-store",
                    "Content-Disposition": 'inline; filename="kalender.ics"'})


@app.get("/api/mail/dav")
async def mail_dav_info(request: Request):
    u, addr = _need_dav(request)
    base = _web_base().rstrip("/")
    tok = ctx.db.kv_get(f"dav.feedof.{u['username']}", "")
    return {"base": f"{base}/dav/", "caldav": f"{base}/dav/{u['username']}/{fdav.CAL}/", "carddav": f"{base}/dav/{u['username']}/{fdav.BOOK}/",
            "user": u["username"], "address": addr, "feed": f"{base}/dav-feed/{tok}.ics" if tok else ""}


@app.post("/api/mail/dav/feed")
async def mail_dav_feed(request: Request):
    u, _ = _need_dav(request)
    b = await body(request)
    old = ctx.db.kv_get(f"dav.feedof.{u['username']}", "")
    if old:
        ctx.db.x("DELETE FROM kv WHERE key = ?", (f"dav.feed.{old}",))
        ctx.db.kv_set(f"dav.feedof.{u['username']}", "")
    if b.get("action") == "off":
        return {"ok": True, "feed": ""}
    tok = fdav.new_feed_token()
    ctx.db.kv_set(f"dav.feed.{tok}", u["username"])
    ctx.db.kv_set(f"dav.feedof.{u['username']}", tok)
    ctx.auth.audit("dav_feed", u["username"], "new ICS link", ip_of(request))
    return {"ok": True, "feed": f"{_web_base().rstrip('/')}/dav-feed/{tok}.ics"}


@app.get("/api/mail/contacts")
async def mail_contacts(request: Request):
    u, _ = _need_dav(request)
    return {"items": await _davcall(_dav().contacts, u["username"])}


@app.post("/api/mail/contacts")
async def mail_contact_save(request: Request):
    u, _ = _need_dav(request)
    b = await body(request)
    return {"ok": True, "item": await _davcall(_dav().contact_save, u["username"], b)}


@app.delete("/api/mail/contacts/{uid}")
async def mail_contact_delete(uid: str, request: Request):
    u, _ = _need_dav(request)
    if not await _davcall(_dav().contact_delete, u["username"], uid):
        raise HTTPError(404, "No such contact.")
    return {"ok": True}


@app.post("/api/mail/contacts/import")
async def mail_contacts_import(request: Request):
    u, _ = _need_dav(request)
    b = await body(request)
    text = str(b.get("text") or "")
    if len(text) > 5 * 1024 * 1024 or "BEGIN:VCARD" not in text.upper():
        raise HTTPError(400, "Please choose a vCard file (.vcf).")
    n = await _davcall(_dav().contacts_import, u["username"], text)
    return {"ok": True, "message": f"{n} Kontakte importiert", "count": n}


@app.get("/api/mail/contacts/export")
async def mail_contacts_export(request: Request):
    u, _ = _need_dav(request)
    text = await _davcall(_dav()._get, u["username"], fdav.BOOK)
    return Response(text, media_type="text/vcard; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="kontakte.vcf"'})


@app.get("/api/mail/calendar")
async def mail_calendar(request: Request, start: str, end: str, cal: str = ""):
    _, _, dav_user, _, _ = _cal_access(request, cal, "read")
    try:
        a = datetime.fromisoformat(start.replace("Z", "+00:00"))
        z = datetime.fromisoformat(end.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPError(400, "Invalid time range.")
    a, z = (a if a.tzinfo else a.astimezone()), (z if z.tzinfo else z.astimezone())
    if (z - a).days > 400:
        raise HTTPError(400, "At most one year at a time.")
    return {"items": await _davcall(_dav().events, dav_user, a, z)}


@app.get("/api/mail/calendars")
async def mail_calendars(request: Request):
    """🔑 2.49: the own calendar and every calendar shared with the user (with the rights)."""
    u, _ = _need_dav(request)
    base = _web_base().rstrip("/")
    items = await asyncio.to_thread(mailshare.calendars_for, ctx.db, ctx.settings.all(), u)
    return {"items": [{**c, "caldav": f"{base}/dav/{c['dav']}/{fdav.CAL}/"} for c in items]}


@app.get("/api/mail/calendar/export")
async def mail_calendar_export(request: Request, cal: str = ""):
    _, _, dav_user, _, _ = _cal_access(request, cal, "read")
    text = await _davcall(_dav().raw_calendar, dav_user)
    return Response(text, media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="kalender.ics"'})


async def _invite(u, addr: str, ev: Dict[str, Any], method: str, rcpts: List[Dict[str, Any]], note: str = "",
                  org: Optional[Tuple[str, str]] = None) -> int:
    """📅 iMIP: one mail with text/calendar;method=… to the attendees (Outlook, Gmail, Apple, Thunderbird show the buttons).
    2.49: org = organizer of a shared calendar – the mail goes out „on behalf of“ it."""
    me = (u.get("display_name") or u["username"], addr)
    if org and org[0].lower() != addr.lower():
        addr, name, sender = org[0], org[1], me
    else:
        name, sender = me[0], None
    to = [a["email"] for a in rcpts if fdav.EMAIL_RE.match(str(a.get("email") or "")) and a["email"].lower() != addr.lower()]
    if not to:
        return 0
    cal = fdav.ical(ev, (addr, name), method)
    when = str(ev.get("start") or "")[:16].replace("T", " ")
    word = {"REQUEST": "Einladung" if not ev.get("sequence") else "Geänderte Einladung", "CANCEL": "Abgesagt"}[method]
    text = f"{word}: {ev.get('summary')}\nWann: {when}\n" + (f"Wo: {ev['location']}\n" if ev.get("location") else "") + \
           (f"\n{ev['description']}\n" if ev.get("description") else "") + (f"\n{note}\n" if note else "") + \
           f"\nOrganisator: {name} <{addr}>\n"
    await _deliver(me[1], addr, name, {"to": ", ".join(to), "subject": f"{word}: {ev.get('summary')} ({when})", "text": text,
                                       "ics": {"method": method, "text": cal}}, store=me[1], sender=sender)
    return len(to)


@app.post("/api/mail/calendar")
async def mail_event_save(request: Request):
    b = await body(request)
    u, addr, dav_user, org, _ = _cal_access(request, str(b.get("cal") or ""), "write")
    ev = b.get("event") if isinstance(b.get("event"), dict) else b
    ev = {k: v for k, v in ev.items() if k != "cal"}
    old = await _davcall(_dav().event, dav_user, str(ev.get("uid") or "")) if ev.get("uid") else None
    saved, _ = await _davcall(_dav().event_save, dav_user, ev, org)
    n = 0
    if b.get("notify", True) and saved.get("attendees"):
        n = await _invite(u, addr, saved, "REQUEST", saved["attendees"], org=org)
        gone = [a for a in (old or {}).get("attendees", []) if a["email"].lower() not in {x["email"].lower() for x in saved["attendees"]}]
        if gone:
            await _invite(u, addr, {**saved, "attendees": gone}, "CANCEL", gone, org=org)
    return {"ok": True, "item": saved, "message": f"Gespeichert – Einladung an {n} Teilnehmer gesendet" if n else "Gespeichert"}


@app.delete("/api/mail/calendar/{uid}")
async def mail_event_delete(uid: str, request: Request, notify: int = 1, cal: str = ""):
    u, addr, dav_user, org, _ = _cal_access(request, cal, "delete")
    ev = await _davcall(_dav().event, dav_user, uid)
    if not ev:
        raise HTTPError(404, "No such event.")
    own = {a.lower() for a in mailcfg.sender_addresses(ctx.db, ctx.settings.all(), u["username"])} | {org[0].lower()}
    mine = not ev.get("organizer") or ev["organizer"]["email"].lower() in own
    if notify and mine and ev.get("attendees"):
        await _invite(u, addr, {**ev, "sequence": ev["sequence"] + 1}, "CANCEL", ev["attendees"], org=org)
    await _davcall(_dav().event_delete, dav_user, uid)
    return {"ok": True}


@app.post("/api/mail/invite")
async def mail_invite_respond(request: Request):
    """Answer an invitation from a mail: ACCEPTED / TENTATIVE / DECLINED (→ REPLY to the organizer), or take over a REPLY/CANCEL."""
    u, addr = _need_dav(request)
    b = await body(request)
    folder, uid = str(b.get("folder") or "INBOX"), int(b.get("uid") or 0)
    msg = await _box(addr, lambda x: x.message(folder, uid))
    inv = msg.get("invite")
    if not inv:
        raise HTTPError(400, "This mail has no invitation.")
    ev, method, user = inv["event"], inv["method"], u["username"]
    if method == "REPLY":
        r = await _davcall(fdav.apply_reply, _dav(), user, inv)
        return {"ok": True, "message": "Antwort im Kalender eingetragen" if r else "Der Termin ist nicht (mehr) in deinem Kalender"}
    if method == "CANCEL":
        await _davcall(_dav().event_delete, user, ev["uid"])
        return {"ok": True, "message": "Termin aus dem Kalender entfernt"}
    ps = str(b.get("partstat") or "").upper()
    if ps not in ("ACCEPTED", "TENTATIVE", "DECLINED"):
        raise HTTPError(400, "Please choose accept, tentative or decline.")
    org = ev.get("organizer") or {}
    if not org.get("email"):
        raise HTTPError(400, "The invitation has no organizer.")
    mine = {a.lower() for a in mailcfg.sender_addresses(ctx.db, ctx.settings.all(), user)}
    me = next((a for a in ev["attendees"] if a["email"].lower() in mine), None) or {"email": addr, "name": u.get("display_name") or user}
    for a in ev["attendees"]:
        if a is me:
            a["partstat"] = ps
    if ps == "DECLINED":
        await _davcall(_dav().event_delete, user, ev["uid"])
    else:
        await _davcall(_dav().event_store_raw, user, ev["uid"], fdav.ical(ev, (org["email"], org.get("name") or "")))
    reply = fdav.ical({**ev, "attendees": [{**me, "partstat": ps}]}, (org["email"], org.get("name") or ""), "REPLY", me["email"], ps)
    word = {"ACCEPTED": "Zugesagt", "TENTATIVE": "Vorläufig", "DECLINED": "Abgelehnt"}[ps]
    name = u.get("display_name") or user
    comment = str(b.get("comment") or "")[:2000]
    await _deliver(addr, me["email"].lower() if me["email"].lower() in mine else addr, name, {
        "to": org["email"], "subject": f"{word}: {ev.get('summary')}",
        "text": f"{name} hat die Einladung „{ev.get('summary')}“ beantwortet: {word}.\n" + (f"\n{comment}\n" if comment else ""),
        "ics": {"method": "REPLY", "text": reply}})
    return {"ok": True, "message": f"{word} – Antwort an {org['email']} gesendet", "partstat": ps}


@app.post("/api/mail/act")
async def mail_act(request: Request):
    b = await body(request)
    folder, uids, act = str(b.get("folder") or "INBOX"), [int(x) for x in (b.get("uids") or [])][:500], str(b.get("action") or "")
    _, _, addr, rights = _box_access(request, str(b.get("box") or ""), "read")
    need = {"delete": {"delete"}, "move": {"write", "delete"}, "spam": {"write", "delete"}, "inbox": {"write", "delete"}}.get(act, {"write"})
    if not need <= rights:
        raise HTTPError(403, "You have no permission for this in this mailbox.")
    if not uids:
        raise HTTPError(400, "Nothing selected.")
    if act in ("seen", "unseen", "flag", "unflag"):
        add = {"seen": ["seen"], "flag": ["flagged"]}.get(act, [])
        rem = {"unseen": ["seen"], "unflag": ["flagged"]}.get(act, [])
        await _box(addr, lambda x: x.flags(folder, uids, add, rem))
        return {"ok": True}
    if act == "delete":
        r = await _box(addr, lambda x: x.delete(folder, uids))
        return {"ok": True, "result": r}
    if act in ("move", "spam", "inbox"):
        def mv(x):
            to = str(b.get("to") or "") if act == "move" else (x.role_folder("junk") if act == "spam" else "INBOX")
            x.move(folder, uids, to)
        await _box(addr, mv)
        return {"ok": True}
    raise HTTPError(400, "Unknown action.")


# ---------------------------------------------------------------- 📂 2.68: folders like Exchange – top level and anywhere below
FOLDER_ACTS = {"create": {"write"}, "rename": {"write", "delete"}, "move": {"write", "delete"}, "delete": {"delete"},
               "empty": {"delete"}, "read_all": {"write"}}


@app.post("/api/mail/folder")
async def mail_folder(request: Request):
    """Create (on the top level or below any folder), rename, move, delete (into „Deleted items“, there for good), empty
    a folder, mark all as read. The same rights as for the messages: own mailbox, or a shared one with „Change“/„Delete“."""
    b = await body(request)
    act = str(b.get("action") or "")
    if act not in FOLDER_ACTS:
        raise HTTPError(400, "Unknown action.")
    u, own, addr, rights = _box_access(request, str(b.get("box") or ""), "read")
    if not FOLDER_ACTS[act] <= rights:
        raise HTTPError(403, "You have no permission for this in this mailbox.")
    folder, parent = str(b.get("folder") or ""), str(b.get("parent") or "")
    for n in (folder, parent):
        if n and not fwebmail.FOLDER_RE.fullmatch(n):
            raise HTTPError(400, "Folder not found")
    if act != "create" and not folder:
        raise HTTPError(400, "Choose a folder")

    def work(x):
        before = x._list_raw() if act in ("rename", "move", "delete") else []
        if act == "create":
            r = x.create_folder(parent, str(b.get("name") or ""))
        elif act in ("rename", "move"):
            r = x.rename_folder(folder, str(b.get("name")) if act == "rename" else None, parent if act == "move" else None)
        elif act == "delete":
            r = x.delete_folder(folder)
        elif act == "empty":
            r = x.empty_folder(folder)
        else:
            r = {"count": x.read_all(folder)}
        sep = next((f["sep"] for f in before if f["sep"]), ".")
        old, new = r.get("old"), (r.get("name") if r.get("result") != "deleted" else "")
        pairs = [(n, new + n[len(old):]) for n in (f["name"] for f in before) if new and old and old != new and (n == old or n.startswith(old + sep))]
        return r, pairs, old, new, sep
    r, pairs, old, new, sep = await _box(addr, work)
    if pairs and addr.lower() == own.lower():
        # the own mailbox: rules follow the folder, phones keep the folder ids (ActiveSync)
        if await asyncio.to_thread(mailrules.folder_renamed, ctx.db, u["id"], old, new, sep):
            _mail_users_changed()
        await asyncio.to_thread(feas.fmap_renamed, ctx.db, u["username"], pairs)
    folders = await _box(addr, lambda x: x.folders())
    return {"ok": True, **{k: v for k, v in r.items() if k in ("name", "old", "result", "count", "label", "parent")}, "folders": folders}


# ---------------------------------------------------------------- 🔑 permissions, shared mailboxes and groups (2.49, mailshare.py)
def _share_target(request: Request, kind: str, ref: str):
    u, addr = _need_mail(request)
    if kind not in mailshare.RIGHTS or not mailshare.REF_RE.fullmatch(str(ref or "")):
        raise HTTPError(400, "Invalid mailbox or calendar.")
    s = ctx.settings.all()
    o = mailshare.owners(ctx.db, s).get(ref)
    if not o:
        raise HTTPError(404, "No such mailbox.")
    if not mailshare.can_manage(ctx.db, s, u, kind, ref, is_admin(u)):
        raise HTTPError(403, "Only the owner (or someone with „manage“) gives permissions here.")
    return u, s, o


@app.get("/api/mail/shares")
async def mail_shares(request: Request, kind: str = "box", ref: str = ""):
    """Who may do what in a mailbox or calendar – plus the people and groups that can be chosen."""
    u, s, o = _share_target(request, kind, ref)
    people = [{"grantee": f"u:{b['id']}", "label": (b["display_name"] + f" ({b['username']})") if b["display_name"] else b["username"],
               "address": b["address"]} for b in mailcfg.mailboxes(ctx.db, s)["boxes"] if b["address"] and not b["disabled"]
              and f"u:{b['id']}" != ref]
    gr = [{"grantee": f"g:{g['id']}", "label": "👥 " + g["name"], "members": len(g["members"])} for g in mailshare.groups(ctx.db)]
    return {"kind": kind, "ref": ref, "owner": {"address": o["address"], "name": o["name"], "kind": o["kind"]},
            "grants": mailshare.grants(ctx.db, s, kind, ref), "rights": list(mailshare.RIGHTS[kind]),
            "presets": [{"id": i, "label": l, "rights": r} for i, l, r in mailshare.PRESETS[kind]],
            "people": people, "groups": gr}


@app.post("/api/mail/shares")
async def mail_share_set(request: Request):
    b = await body(request)
    kind, ref, grantee = str(b.get("kind") or ""), str(b.get("ref") or ""), str(b.get("grantee") or "")
    u, s, o = _share_target(request, kind, ref)
    before = {g["grantee"]: g["rights"] for g in mailshare.grants(ctx.db, s, kind, ref)}.get(grantee, [])
    try:
        r = mailshare.set_grant(ctx.db, kind, ref, grantee, b.get("rights") or [], u["username"])
    except mailshare.ShareError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_share", u["username"], f"{kind} {o['address']} → {grantee}: {','.join(r) or '–'}", ip_of(request))
    if kind == "box" and ("send_as" in r) != ("send_as" in before):
        _mail_users_changed()                       # mail programs: Postfix learns who may send as this mailbox
    return {"ok": True, "rights": r, "grants": mailshare.grants(ctx.db, s, kind, ref),
            "message": "Berechtigung gespeichert" if r else "Berechtigung entfernt"}


@app.get("/api/admin/mail/shared")
async def admin_mail_shared(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    return {"items": await asyncio.to_thread(mailshare.shared_list, ctx.db, s), "groups": await asyncio.to_thread(mailshare.groups, ctx.db),
            "users": [{"id": b["id"], "username": b["username"], "display_name": b["display_name"], "address": b["address"]}
                      for b in mailcfg.mailboxes(ctx.db, s)["boxes"] if b["address"]],
            "domain": (mailcfg.domains(s) or [""])[0]}


@app.post("/api/admin/mail/shared")
async def admin_mail_shared_add(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        item = await asyncio.to_thread(mailshare.shared_create, ctx.db, ctx.settings.all(), str(b.get("local") or ""),
                                       str(b.get("name") or ""), u["username"])
    except mailshare.ShareError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_shared_added", u["username"], item["address"], ip_of(request))
    _mail_users_changed()
    return {"ok": True, "item": item, "message": f"Freigegebenes Postfach {item['address']} angelegt"}


@app.post("/api/admin/mail/shared/{sid}")
async def admin_mail_shared_edit(sid: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        mailshare.shared_update(ctx.db, sid, b)
    except mailshare.ShareError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_shared_changed", u["username"], f"#{sid}", ip_of(request))
    if "disabled" in b:
        _mail_users_changed()
    return {"ok": True}


@app.delete("/api/admin/mail/shared/{sid}")
async def admin_mail_shared_delete(sid: int, request: Request):
    u = need_admin(request)
    if not mailshare.shared_delete(ctx.db, sid):
        raise HTTPError(404, "No such shared mailbox.")
    ctx.auth.audit("mail_shared_deleted", u["username"], f"#{sid}", ip_of(request))
    _mail_users_changed()
    return {"ok": True, "message": "Postfach entfernt – die Mails bleiben auf dem Server, bis das Verzeichnis gelöscht wird"}


@app.post("/api/admin/mail/groups")
async def admin_mail_group_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        g = mailshare.group_save(ctx.db, b)
    except mailshare.ShareError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_group_saved", u["username"], f"{g['name']} ({len(g['members'])})", ip_of(request))
    _mail_users_changed()
    return {"ok": True, "item": g}


@app.delete("/api/admin/mail/groups/{gid}")
async def admin_mail_group_delete(gid: int, request: Request):
    u = need_admin(request)
    if not mailshare.group_delete(ctx.db, gid):
        raise HTTPError(404, "No such group.")
    ctx.auth.audit("mail_group_deleted", u["username"], f"#{gid}", ip_of(request))
    _mail_users_changed()
    return {"ok": True}


@app.get("/portal/rss.xml")
async def portal_rss(request: Request):
    """RSS 2.0 feed of the published news."""
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    from email.utils import formatdate
    from xml.sax.saxutils import escape as xesc
    info = _portal_info(request)
    host = re.sub(r"[^A-Za-z0-9.\-:\[\]]", "", request.headers.get("host", "")) or "localhost"
    base = f"{'https' if _sec.is_https(request) else 'http'}://{host}"
    items = (await asyncio.to_thread(fportal.list_public, ctx.db, 0, 30))["news"]
    body_xml = "".join(
        f"<item><title>{xesc(n['title'])}</title><link>{base}/news/{n['id']}</link><guid isPermaLink=\"true\">{base}/news/{n['id']}</guid>"
        f"<pubDate>{formatdate(n['published_at'] or 0, usegmt=True)}</pubDate><category>{xesc(n['category'])}</category>"
        + (f"<enclosure url=\"{base}{xesc(n['image_url'])}\" type=\"image/jpeg\" length=\"0\"/>" if n.get("image_url") else "")
        + f"<description>{xesc(n['teaser'] or (htmlsafe.to_text(n['body']) if n.get('body_format') == 'html' else n['body'])[:500])}</description></item>" for n in items)
    xml = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{xesc(info["title"])}</title>'
           f"<link>{base}/portal</link><description>{xesc(info['subtitle'] or 'News')}</description>{body_xml}</channel></rss>")
    return Response(xml, media_type="application/rss+xml; charset=utf-8")


@app.get("/api/portal")
async def api_portal(request: Request, offset: int = 0, category: str = ""):
    """Public: portal page – title, welcome text, published news and (if the dashboard is public) a live summary."""
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    info = _portal_info(request)
    news = await asyncio.to_thread(fportal.list_public, ctx.db, offset, info["per_page"], category)
    out: Dict[str, Any] = {**info, **news}
    side = await _portal_side()
    if info["show_live"]:
        out["live"] = side["live"]
    if info["show_stats"]:
        out["today"], out["graph"] = side["today"], side["graph"]
    # 🧩 widgets at the side: order and choice of the admins, live data of other N8 systems from the SQLite cache
    out["widgets"], out["widgets_side"] = side["widgets"], side["side"]
    return out


@app.get("/api/portal/ticker")
async def api_portal_ticker(request: Request):
    """Public (2.63): headlines for the 📰 news ticker under the header – here in the dashboard and in the other N8 systems
    (N8Kit.ticker loads it from the portal, so the answer may be read by any origin; it holds only published titles)."""
    s = ctx.settings.all()
    on = bool(s.get("portal.enabled")) and bool(s.get("portal.ticker"))
    items = await asyncio.to_thread(fportal.ticker, ctx.db, s.get("portal.ticker_count") or 6) if on else []
    portal = next((d for d, t in web_hosts(s) if t == "portal"), "")
    base = _url_of(portal).rstrip("/") if portal else ""
    cats = dict(fportal.CATEGORIES)
    return JSONResponse({"enabled": on, "title": s["portal.title"] or s["dashboard.title"], "portal": base or "/portal",
                         "items": [{**n, "category_label": cats.get(n["category"], n["category"]), "url": f"{base}/news/{n['id']}"}
                                   for n in items]},
                        headers={"Cache-Control": "public, max-age=60", "Access-Control-Allow-Origin": "*"})


# ---------------------------------------------------------------- ⚡ 2.59: widgets of the portal page live (portalpush.py)
def _portal_live() -> Dict[str, Any]:
    rooms = ctx.live.rooms(False, False)
    hidden = ctx.live.hidden_rooms()
    return {"online": sum(len([c for c in r["clients"] if not c.get("parrot")]) for r in rooms),
            "rooms": [{"name": r["name"], "parrot": r["parrot"], "stations": len([c for c in r["clients"] if not c.get("parrot")]),
                       "talking": ({"callsign": r["talking"].get("callsign"), "name": r["talking"].get("name"),
                                   "start": r["talking"].get("start"), "city": r["talking"].get("city") or ""} if r["talking"] else None)}
                      for r in rooms],
            "running": bool((ctx.server.state() or {}).get("running")),
            # 📻 2.59: who spoke last – for the display of the FRN widget
            "last_heard": [{"call": x.get("callsign") or "", "name": x.get("name") or "", "where": x.get("room") or "", "ts": x.get("ts"),
                            "duration": round(float(x.get("duration") or 0), 1)}
                           for x in list(ctx.live.last_heard) if (x.get("room") or "") not in hidden][:LH_PORTAL]}


LH_PORTAL = 6


def _portal_graph(hidden: set) -> Dict[str, Any]:
    """📻 the FRN widget: the last 24 hours per hour – talks, airtime (minutes) and the most stations online."""
    d = ctx.stats.summary("24h", hidden)
    n = len(d.get("buckets") or [])
    ser = d.get("series") or []
    t = d.get("totals") or {}
    return {"buckets": d.get("buckets") or [], "talks": [sum(s["talks"][i] for s in ser) for i in range(n)],
            "minutes": [round(sum(s["duration"][i] for s in ser) / 60, 1) for i in range(n)], "online": d.get("online") or [0] * n,
            "talks_24h": t.get("talks", 0), "stations_24h": t.get("stations", 0), "peak_24h": t.get("peak_online", 0)}


def _portal_side_sync() -> Dict[str, Any]:
    hidden = ctx.live.hidden_rooms()
    t = ctx.stats.summary("today", hidden).get("totals", {})
    return {"today": {k: t.get(k) for k in ("talks", "duration", "stations", "peak_online")}, "graph": _portal_graph(hidden),
            "widgets": fwidgets.public(ctx.db, int(ctx.settings.get("portal.widget_interval") or 30)),
            "side": ctx.settings.get("portal.widgets_side")}


async def _portal_side() -> Dict[str, Any]:
    """Every section of the side of the portal page, not yet filtered for the viewer."""
    return {"live": _portal_live(), **await asyncio.to_thread(_portal_side_sync)}


_HUB: Optional[portalpush.Hub] = None


def portal_hub() -> portalpush.Hub:
    global _HUB
    if _HUB is None:
        _HUB = portalpush.Hub(_portal_side)
    return _HUB


def portal_poke() -> None:
    if _HUB is not None:
        _HUB.poke()


@app.get("/api/portal/live")
async def api_portal_live(request: Request, once: int = 0):
    """⚡ Public: the side of the portal page as a stream (Server-Sent Events) – first everything, then only what changed.
    ``?once=1`` answers once with JSON (fallback for browsers or proxies without streams)."""
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    info = _portal_info(request)
    hub, ip = portal_hub(), ip_of(request)
    if once or not hub.can_open(ip):
        s = portalpush.Stream(ip, info["show_live"], info["show_stats"])
        snap = s.filtered(await hub.snapshot(fresh=not hub.streams))
        return JSONResponse({**snap, "full": True, "poll": 15}, headers={"Cache-Control": "no-store"})
    s = hub.open(ip, info["show_live"], info["show_stats"])
    return StreamingResponse(portalpush.events(hub, s), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no", "Connection": "keep-alive"})


FEED_MAX = 256 * 1024
_FEED_LOCK = asyncio.Lock()


@app.post("/api/n8/feed/push")
async def api_n8_feed_push(request: Request):
    """⚡ 2.66: an N8 system (HBlink4, Crosslink, Hotspot, Gateway) sends its summary by itself when something changed –
    sealed with the key of its widget (``n8feed.Pusher``). The portal page shows it at once; the widget is then asked only
    every 15 minutes instead of every few seconds."""
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    try:
        wid = int(request.headers.get("x-n8-feed-widget") or 0)
    except ValueError:
        wid = 0
    blob = await request.body()
    if len(blob) > FEED_MAX:                           # 🛡️ 2.79: a summary is a few KB
        raise HTTPError(413, "Request too large.")
    try:
        async with _FEED_LOCK:                         # 🛡️ 2.79: scrypt (64 MB, ~0.1 s) only one at a time – no CPU flood
            await asyncio.to_thread(fwidgets.store_push, ctx.db, wid, blob, ip_of(request))
    except fwidgets.PushError as e:
        raise HTTPError(e.status, str(e)) from None
    portal_poke()
    return {"ok": True}


@app.get("/api/portal/news/{nid}/image")
async def api_portal_news_image(nid: int, request: Request):
    """Topic image of a news item – published ones for everybody, drafts only for admins."""
    img = await asyncio.to_thread(fportal.get_image, ctx.db, nid, not is_admin(user_of(request)))
    if not img:
        raise HTTPError(404, "No image.")
    return Response(img[1], media_type=img[0], headers={"Cache-Control": "public, max-age=604800",
                                                        "Content-Security-Policy": "default-src 'none'"})


@app.get("/api/portal/images/{iid}")
async def api_portal_body_image(iid: int, request: Request):
    """🖼️ A picture in the text of a news item – visitors only of published news, admins also of drafts."""
    admin = is_admin(user_of(request))
    img = await asyncio.to_thread(fportal.get_body_image, ctx.db, iid, not admin)
    if not img:
        raise HTTPError(404, "No such picture.")
    return Response(img[1], media_type=img[0], headers={"Cache-Control": "private, no-cache" if admin else "public, max-age=86400",
                                                        "X-Content-Type-Options": "nosniff"})


# ---------------------------------------------------------------- ✍️ authoring system: 📈 visitors, ⬇️ downloads (2.41)
_tracker = fpstats.Tracker()
_geo: Optional[GeoIP] = None


def _geoip() -> GeoIP:
    global _geo
    if _geo is None:
        _geo = GeoIP(DATA)
    return _geo


_PREFETCH = re.compile(r"prefetch|prerender", re.I)
_known: Dict[str, Any] = {"t": 0.0, "hosts": set(), "bases": set()}


def stats_host(host: str, s: Optional[Dict[str, Any]] = None) -> str:
    """🌐 2.45: the name a page was asked for, as the statistics shows it: own domains and their subdomains (www…, frn…,
    mail…) as they are, an IP address as "IP", any other name as "*" – a made-up Host header cannot fill the table."""
    h = (host or "").strip().lower()
    h = h[1:h.index("]")] if h.startswith("[") and "]" in h else h.split(":")[0]
    h = h.rstrip(".")
    if not h:
        return "*"
    try:
        ipaddress.ip_address(h)
        return "IP"
    except ValueError:
        pass
    if time.time() - _known["t"] > 60 or s is not None:
        s = s or ctx.settings.all()
        hosts = {d for d, _ in web_hosts(s)} | set(mailcfg.cert_names(s))
        addr = str(s.get("frn.address") or "").strip().lower()
        if _HOST_RE.fullmatch(addr):
            hosts.add(addr)
        _known.update(t=time.time(), hosts=hosts, bases={".".join(d.split(".")[-2:]) for d in hosts})
    if h in _known["hosts"]:
        return h
    if _HOST_RE.fullmatch(h) and any(h == b or h.endswith("." + b) for b in _known["bases"]):
        return h
    return "*"


def _count_page(request: Request) -> None:
    """🌐 2.45: one page delivered – counted in the background, the answer does not wait for it."""
    try:
        s = ctx.settings.all()
        if not s.get("stats.portal", True):
            return
        h = request.headers
        if any(_PREFETCH.search(h.get(k, "")) for k in ("sec-purpose", "purpose", "x-moz")):
            return                                       # the browser only fetched it in advance – nobody looks at it
        host_hdr = h.get("host", "")
        target = host_target(host_hdr, s)
        area, nid = fpstats.area_of(request.url.path, target)
        args = (ip_of(request), h.get("user-agent", ""), stats_host(host_hdr), area, nid, h.get("referer", ""),
                bool(s.get("portal.enabled")), s.get("stats.geoip") or "country", request.cookies.get(COOKIE),
                bool(s.get("stats.count_admins")))
        asyncio.get_running_loop().run_in_executor(None, _count_page_now, *args)
    except Exception as e:  # noqa: BLE001
        log.debug("page statistics: %s", e)


def _count_page_now(ip, ua, host, area, nid, ref, portal, level, cookie, count_admins) -> None:
    try:
        if not count_admins and cookie and is_admin(ctx.auth.session_user(cookie)):
            return
        if ref and stats_host(ref.split("://", 1)[-1].split("/", 1)[0]) not in ("*", "IP"):
            ref = ""                                     # from one of the own pages: not a "came from"
        _tracker.hit(ctx.db, _geoip(), ip, ua, host, area, nid, ref, portal, level)
    except Exception as e:  # noqa: BLE001
        log.warning("page statistics: %s", e)


@app.post("/portal/beacon")
async def portal_beacon(request: Request):
    """📈 Time on the page and tabs of the live dashboard (navigator.sendBeacon) – no cookie, the IP is never stored.
    Since 2.45 the page views themselves are counted by the server (_count_page), for every domain."""
    s = ctx.settings.all()
    if not s.get("stats.portal", True):
        return Response(status_code=204)
    raw = await request.body()
    if len(raw) > 2048:
        return Response(status_code=204)
    if not s.get("stats.count_admins") and is_admin(user_of(request)):
        return Response(status_code=204)
    try:
        ev = json.loads(raw or b"{}")
    except ValueError:
        return Response(status_code=204)
    if isinstance(ev, dict):
        level = s.get("stats.geoip") or "country"
        await asyncio.to_thread(_tracker.event, ctx.db, _geoip(), ip_of(request), request.headers.get("user-agent", ""), ev, level,
                                stats_host(request.headers.get("host", "")), None if s.get("portal.enabled") else False)
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@app.get("/api/admin/author/stats")
async def author_stats(request: Request, days: int = 30):
    need_admin(request)
    r = await asyncio.to_thread(fpstats.report, ctx.db, days)
    s = ctx.settings.all()
    level = s.get("stats.geoip") or "country"
    r["geoip"] = {**_geoip().status(level), "level": level}
    r["enabled"] = bool(s.get("stats.portal", True))
    r["news"] = {"published": ctx.db.q("SELECT COUNT(*) n FROM news WHERE published=1")[0]["n"],
                 "drafts": ctx.db.q("SELECT COUNT(*) n FROM news WHERE published=0")[0]["n"]}
    r["gallery"] = await asyncio.to_thread(fgallery.counts, ctx.db)
    r["downloads"] = {"count": ctx.db.q("SELECT COUNT(*) n FROM downloads")[0]["n"],
                      "hits": ctx.db.q("SELECT COALESCE(SUM(hits),0) n FROM downloads")[0]["n"]}
    r["mcp"] = {"enabled": bool(s.get("mcp.enabled")), "tokens": ctx.db.q("SELECT COUNT(*) n FROM mcp_tokens WHERE revoked=0")[0]["n"]}
    r["sites"] = await _sites_with_peer(days, s)
    return r


async def _sites_with_peer(days: int, s: Dict[str, Any]) -> Dict[str, Any]:
    """🌐 2.45: every domain of this server – with Master & Backup also the domains of the partner (over the encrypted sync)."""
    sites = await asyncio.to_thread(fpstats.sites_report, ctx.db, days)
    role = s.get("cluster.role")
    for h in sites["hosts"]:
        h["server"] = "here"
    sites["role"] = role if role in ("master", "backup") else "off"
    sites["peer"] = None
    if role in ("master", "backup") and s.get("cluster.peer_url") and s.get("cluster.key"):
        other = "backup" if role == "master" else "master"
        try:
            p = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/visits", s["cluster.key"], "POST",
                                        {"days": days, **_me()}, 8)
            if isinstance(p, dict) and isinstance(p.get("hosts"), list):
                sites = fpstats.merge_peer(sites, p, other)
                sites["peer"] = {"role": other, "ok": True}
        except cluster.ClusterError as e:
            sites["peer"] = {"role": other, "ok": False, "error": str(e)}
    return sites


@app.post("/api/cluster/visits")
async def cluster_visits(request: Request):
    """🌐 2.45: the partner asks for the visitors of this server's domains (only figures – no visitor numbers, no IP)."""
    msg = await _cluster_peer(request, ("master", "backup"))
    try:
        days = int((msg.get("data") or {}).get("days") or 30)
    except (TypeError, ValueError):
        days = 30
    rep = await asyncio.to_thread(fpstats.sites_report, ctx.db, days)
    return _cluster_answer(msg, rep)


@app.post("/api/admin/author/geoip")
async def author_geoip_update(request: Request):
    u = need_admin(request)
    level = ctx.settings.get("stats.geoip") or "country"
    if level == "off":
        raise HTTPError(400, "Where visitors come from is switched off.")
    res = await asyncio.to_thread(_geoip().update, level, True)
    ctx.auth.audit("geoip_update", u["username"], f"{level}: {res}", ip_of(request))
    if res == "error":
        raise HTTPError(502, _geoip().error)
    return {"ok": True, "result": res, "status": _geoip().status(level)}


async def author_daily() -> None:
    """Once a day: delete old visitor statistics; once a month: fetch the GeoIP database."""
    await asyncio.sleep(60)
    while True:
        try:
            s = ctx.settings.all()
            await asyncio.to_thread(fpstats.cleanup, ctx.db, s.get("stats.portal_days") or 400)
            level = s.get("stats.geoip") or "country"
            if s.get("stats.portal", True) and level != "off" and not DEMO:
                await asyncio.to_thread(_geoip().update, level, False)
        except Exception as e:  # noqa: BLE001
            log.warning("author daily: %s", e)
        await asyncio.sleep(86400)


@app.get("/api/portal/downloads")
async def portal_downloads(request: Request, category: str = "", project: Optional[str] = None):
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    p = project if project in fdl.SYSTEMS else None
    items, tree = await asyncio.gather(asyncio.to_thread(fdl.list_all, ctx.db, True, category, "", p), asyncio.to_thread(fdl.tree, ctx.db, True, p))
    # 2.69: guests see everything, files are marked 🔒 (download only with an account)
    locked = _dl_locked(request)
    fdl.lock_files(items, locked)
    for pr in tree:
        for pt in pr["parts"]:
            fdl.lock_files(pt["items"], locked)
    return {"items": items, "categories": fdl.CATEGORIES, "projects": tree, "keep": fdl.keep_versions(ctx.settings),
            "platforms": [[k, v] for k, v, _ in fdl.PLATFORMS], "files_locked": locked, "logged_in": bool(user_of(request))}


SOFTWARE_CACHE = fsoftware.ReleaseCache()
_SOFTWARE_BUSY = threading.Lock()
if DEMO:
    fsoftware.demo_seed(SOFTWARE_CACHE, fsoftware.REPO_URL_DEFAULT)


def _software_repo_url() -> str:
    u = str(ctx.settings.get("software.repo_url") or "").strip().rstrip("/")
    return u if fdl.URL_RE.match(u or "") else fsoftware.REPO_URL_DEFAULT


def _software_refresh(repo_url: str) -> None:
    """GitHub-Releases und Paketquelle holen – nie zweimal gleichzeitig, im Vorführmodus nie (keine Netzzugriffe)."""
    if DEMO or not _SOFTWARE_BUSY.acquire(blocking=False):
        return
    try:
        SOFTWARE_CACHE.refresh_all(repo_url)
    finally:
        _SOFTWARE_BUSY.release()


@app.get("/api/portal/software")
async def portal_software(request: Request):
    """📦 2.73: Produkte, Downloads je System (Download-Center, sonst GitHub-Release), Anleitungen, Paketquelle."""
    if not ctx.settings.get("portal.enabled") or not ctx.settings.get("software.enabled"):
        raise HTTPError(404, "The software page is switched off.")
    repo_url = _software_repo_url()
    if SOFTWARE_CACHE.any_stale(repo_url):
        t = asyncio.create_task(asyncio.to_thread(_software_refresh, repo_url))
        if SOFTWARE_CACHE.get("rel:" + fsoftware.PRODUCTS[0]["repo"]) is None:   # erster Aufruf: kurz warten, sonst sofort antworten
            with contextlib.suppress(Exception):
                await asyncio.wait_for(asyncio.shield(t), 6)
    # die Adresse (url) braucht es für den Dateinamen – nach außen geht nur href (/dl/<id>), nie die url selbst
    items = [d for d in await asyncio.to_thread(fdl.list_all, ctx.db, False) if d.get("published")]
    fdl.lock_files(items, _dl_locked(request))
    return fsoftware.page(SOFTWARE_CACHE, items, repo_url)


def _dl_locked(request: Request) -> bool:
    """2.69: files of the download center only for logged-in users (setting downloads.login_for_files, on by default)."""
    return bool(ctx.settings.get("downloads.login_for_files")) and not user_of(request)


@app.get("/dl/{did}")
async def download_get(did: int, request: Request):
    """⬇️ A download: count, then forward to the link or send the file (as attachment, never shown as a page)."""
    admin = is_admin(user_of(request))
    d = await asyncio.to_thread(fdl.get, ctx.db, did)
    if not d or (not d["published"] and not admin):
        raise HTTPError(404, "No such download.")
    if not admin and (d["kind"] == "link" or not _dl_locked(request)):
        await asyncio.to_thread(fdl.hit, ctx.db, did)
    if d["kind"] == "link":
        return RedirectResponse(d["url"], status_code=302, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
    if _dl_locked(request):                       # 2.69: a file needs an account – to the login, then back to the download
        return RedirectResponse(f"/downloads?login={int(did)}", status_code=303, headers={"Cache-Control": "no-store"})
    f = await asyncio.to_thread(fdl.file_of, ctx.db, did, not admin)
    if not f:
        raise HTTPError(404, "The file is not on this server.")
    from urllib.parse import quote
    return Response(f[1], media_type=f[0]["mime"] or "application/octet-stream", headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(f[0]['filename'])}", "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; sandbox", "Cache-Control": "no-store", "X-SHA256": f[0]["sha256"]})


@app.get("/api/admin/downloads")
async def admin_downloads(request: Request, q: str = ""):
    need_admin(request)
    return {"items": await asyncio.to_thread(fdl.list_all, ctx.db, False, "", q.strip()[:60]), "categories": fdl.CATEGORIES,
            "systems": [x for x in fdl.SYSTEMS if x], "projects": [[k, v] for k, v in fdl.PROJECTS.items()], "max_file": fdl.MAX_FILE,
            "keep": fdl.keep_versions(ctx.settings)}


@app.post("/api/admin/downloads")
async def admin_download_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        d = await asyncio.to_thread(fdl.save, ctx.db, b, u["username"], fdl.keep_versions(ctx.settings))
    except (fdl.DownloadError, ValueError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("download_saved", u["username"], f"#{d['id']} {d['title'][:60]} ({d['kind']}{', published' if d['published'] else ''})", ip_of(request))
    for x in d.get("pruned") or []:
        ctx.auth.audit("download_pruned", u["username"], f"#{x['id']} {x['title'][:60]} {x['version']} (older than the newest versions)", ip_of(request))
    return {"ok": True, "item": d}


@app.post("/api/admin/downloads/{did}/file")
async def admin_download_file(did: int, request: Request):
    u = need_admin(request)
    data = await request.body()
    from urllib.parse import unquote
    name = unquote(request.headers.get("x-filename", "") or "download.bin")
    try:
        d = await asyncio.to_thread(fdl.put_file, ctx.db, did, data, name, request.headers.get("content-type", ""))
    except fdl.DownloadError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("download_file", u["username"], f"#{did} {d['filename']} ({d['size'] // 1024} KB, sha256 {d['sha256'][:12]}…)", ip_of(request))
    return {"ok": True, "item": d}


@app.delete("/api/admin/downloads/{did}")
async def admin_download_delete(did: int, request: Request):
    u = need_admin(request)
    if not await asyncio.to_thread(fdl.delete, ctx.db, did):
        raise HTTPError(404, "No such download.")
    ctx.auth.audit("download_deleted", u["username"], f"#{did}", ip_of(request))
    return {"ok": True}


# ---------------------------------------------------------------- 🤖 Claude & MCP for the authoring system (2.40, mcp.py)
_mcp_gate = fmcp.Gate()


def _mcp_user(tok: Dict[str, Any]) -> Dict[str, Any]:
    """The token acts as the admin who made it – and only as long as that admin exists, is not locked and still is admin."""
    r = ctx.db.q("SELECT * FROM users WHERE username = ?", (tok["created_by"],))
    if not r or r[0]["disabled"] or r[0]["role"] not in ADMIN_ROLES:
        raise fmcp.McpError("The admin of this token has no admin rights any more – the token does not work.")
    return {"id": r[0]["id"], "username": r[0]["username"], "display_name": r[0]["display_name"] or r[0]["username"], "role": r[0]["role"]}


def _mcp_net(request: Request) -> Tuple[str, bool, bool]:
    """(client IP, came over HTTPS, call from this computer itself).
    Forwarding headers are believed only from a reverse proxy on this computer (nginx with FRNADN_BEHIND_PROXY) –
    from anywhere else they could be made up. Behind the proxy the real client is the last X-Forwarded-For entry."""
    direct = request.client.host if request.client else ""
    loop = direct in ("127.0.0.1", "::1")
    proxied = any(h in request.headers for h in ("x-forwarded-for", "x-real-ip", "forwarded", "x-forwarded-proto"))
    if loop and proxied:
        xff = [x.strip() for x in request.headers.get("x-forwarded-for", "").split(",") if x.strip()]
        ip = (xff[-1] if xff else request.headers.get("x-real-ip", "").strip()) or direct
        https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower() == "https"
        return ip, https, False
    return direct, request.url.scheme == "https", loop


def _portal_base(request: Optional[Request] = None) -> str:
    """The address Claude connects to: the portal (2.43). The Host of the request only if it is one of our own domains."""
    s = ctx.settings.all()
    hosts = web_hosts(s)
    own = {d for d, _ in hosts}
    port = "" if not s.get("https.enabled") or int(s.get("https.port") or 443) == 443 else f":{s['https.port']}"
    if request is not None:
        h = request.headers.get("host", "").strip().lower()
        name = h.rsplit(":", 1)[0] if not h.startswith("[") else h
        if name in own:
            return f"https://{h}"
    portal = next((d for d, t in hosts if t == "portal"), "") or next((d for d in own if auto_target(d) == "portal"), "")
    if portal:
        return f"https://{portal}{port}"
    return _web_base().rstrip("/")


def _mcp_unauth(request: Request, error: str = "") -> Dict[str, str]:
    base = _portal_base(request)
    v = f'Bearer resource_metadata="{base}/.well-known/oauth-protected-resource/mcp", scope="{" ".join(fmcp.DEFAULT_SCOPES)}"'
    return {"WWW-Authenticate": v + (f', error="{error}"' if error else "")}


async def _mcp(request: Request):
    s = ctx.settings.all()
    if not s.get("mcp.enabled"):
        return JSONResponse({"error": "MCP is switched off."}, status_code=404)
    ip, https, local = _mcp_net(request)
    if not https and not local:
        return JSONResponse({"error": "MCP only over HTTPS."}, status_code=403)
    origin = request.headers.get("origin", "")
    if origin and not re.match(r"^https://(claude\.ai|[a-z0-9-]+\.claude\.ai|claude\.com|[a-z0-9-]+\.claude\.com|[a-z0-9-]+\.anthropic\.com)$", origin) \
            and origin.rstrip("/") != _portal_base(request):
        return JSONResponse({"error": "Origin not allowed."}, status_code=403)       # against DNS rebinding from a web page
    auth = request.headers.get("authorization", "")
    token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
    if not token:                                       # OAuth starts here: 401 with the pointer to the metadata (also for GET)
        return JSONResponse({"error": "Token missing."}, status_code=401, headers=_mcp_unauth(request))
    if request.method in ("GET", "DELETE"):
        return Response(status_code=405, headers={"Allow": "POST"})                 # no server-sent stream, no sessions
    raw = await request.body()
    if len(raw) > fmcp.MAX_BODY:
        return JSONResponse({"error": "Request too large."}, status_code=413)
    try:
        tok = await asyncio.to_thread(_mcp_gate.check, ctx.db, token, ip)
        user = _mcp_user(tok)
    except fmcp.McpError as e:
        await asyncio.sleep(0.5)
        ctx.auth.audit("mcp_refused", (token[:12] + "…"), str(e)[:120], ip)
        if "unknown" in str(e):                        # also an expired access token – Claude refreshes on 401
            return JSONResponse({"error": str(e)}, status_code=401, headers=_mcp_unauth(request, "invalid_token"))
        return JSONResponse({"error": str(e)}, status_code=403)
    try:
        msg = json.loads(raw or b"null")
    except ValueError:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}, status_code=400)
    changed = {"news": False}
    c = fmcp.Ctx(ctx.db, STATIC, user, lambda what, det: ctx.auth.audit(what, f"{user['username']} via {tok['name']}", det, ip),
                 lambda: changed.__setitem__("news", True), ctx.settings)
    if isinstance(msg, list):                          # JSON-RPC batch (older clients)
        out = [r for r in [await asyncio.to_thread(fmcp.handle, m, c, tok, __version__) for m in msg[:20]] if r is not None]
    else:
        out = await asyncio.to_thread(fmcp.handle, msg, c, tok, __version__)
    if changed["news"]:
        await push({"type": "news"})
    if out is None or out == []:
        return Response(status_code=202)
    return JSONResponse(out, headers={"Cache-Control": "no-store", "MCP-Protocol-Version": fmcp.PROTOCOL})


# ---------------------------------------------------------------- 🔐 OAuth 2.1 for Claude (2.43, mcpauth.py)
_oauth_pending: Dict[str, Dict[str, Any]] = {}          # authorization requests waiting for the superadmin (10 minutes)
_oauth_rate: Dict[str, List[float]] = {}
OAUTH_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
             "form-action 'self' https://claude.ai https://claude.com http://localhost:* http://127.0.0.1:*")


def _oauth_guard(request: Request, what: str, per: int, window: float) -> str:
    """MCP on, HTTPS, and a small rate limit per IP and endpoint."""
    if not ctx.settings.get("mcp.enabled"):
        raise HTTPError(404, "MCP is switched off.")
    ip, https, local = _mcp_net(request)
    if not https and not local:
        raise HTTPError(403, "Only over HTTPS.")
    now, key = time.time(), f"{what}|{ip}"
    hits = [t for t in _oauth_rate.get(key, []) if now - t < window]
    if len(hits) >= per:
        raise HTTPError(429, "Too many requests – please wait a little.")
    _oauth_rate[key] = hits + [now]
    if len(_oauth_rate) > 5000:
        _oauth_rate.clear()
    return ip


def _oauth_json(data: Dict[str, Any], status: int = 200) -> JSONResponse:
    return JSONResponse(data, status_code=status, headers={"Cache-Control": "no-store", "Pragma": "no-cache", "Access-Control-Allow-Origin": "*"})


def _oauth_html(text: str, status: int = 200) -> Response:
    return Response(text, status_code=status, media_type="text/html; charset=utf-8",
                    headers={"Content-Security-Policy": OAUTH_CSP, "X-Frame-Options": "DENY", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


def _oauth_admin_ok(username: str) -> bool:
    r = ctx.db.q("SELECT disabled, role FROM users WHERE username = ?", (username,))
    return bool(r) and not r[0]["disabled"] and r[0]["role"] in ADMIN_ROLES


@app.get("/.well-known/oauth-protected-resource")
@app.get("/.well-known/oauth-protected-resource/mcp")
async def oauth_resource_meta(request: Request):
    _oauth_guard(request, "meta", 120, 60)
    return _oauth_json(foauth.resource_metadata(_portal_base(request)))


@app.get("/.well-known/oauth-authorization-server")
@app.get("/.well-known/oauth-authorization-server/mcp")
async def oauth_server_meta(request: Request):
    _oauth_guard(request, "meta", 120, 60)
    return _oauth_json(foauth.server_metadata(_portal_base(request)))


@app.post("/oauth/register")
async def oauth_register(request: Request):
    ip = _oauth_guard(request, "register", 10, 3600)
    raw = await request.body()
    try:
        b = json.loads(raw[:20000] or b"{}")
        if not isinstance(b, dict):
            raise ValueError
        out = await asyncio.to_thread(foauth.register, ctx.db, b, ip)
    except ValueError:
        return _oauth_json({"error": "invalid_client_metadata", "error_description": "JSON expected"}, 400)
    except foauth.OAuthError as e:
        ctx.auth.audit("mcp_refused", "oauth register", e.desc[:120], ip)
        return _oauth_json(e.body(), e.status)
    ctx.auth.audit("mcp_oauth_client", out["client_name"], out["client_id"][:12], ip)
    return _oauth_json(out, 201)


@app.get("/oauth/authorize")
async def oauth_authorize(request: Request):
    _oauth_guard(request, "authorize", 30, 600)
    base = _portal_base(request)
    q = {k: v for k, v in request.query_params.items()}
    try:
        req = await asyncio.to_thread(foauth.check_request, ctx.db, q, base)
    except foauth.OAuthError as e:
        if e.status == 302:                            # the return address is known and registered: tell the client
            c = foauth.client(ctx.db, q.get("client_id", ""))
            ru = q.get("redirect_uri") or (c["redirect_uris"][0] if c else "")
            return RedirectResponse(foauth.error_redirect({"redirect_uri": ru, "state": q.get("state", "")}, e.error, e.desc, base), 302)
        return _oauth_html(foauth.message("Verbindung nicht möglich", e.desc), 400)
    now = time.time()
    for k in [k for k, v in _oauth_pending.items() if now - v["ts"] > 600]:
        _oauth_pending.pop(k, None)
    if len(_oauth_pending) > 200:
        _oauth_pending.clear()
    rid, csrf = secrets.token_urlsafe(18), secrets.token_urlsafe(24)
    _oauth_pending[rid] = {"req": req, "csrf": csrf, "ts": now}
    u = user_of(request)
    return _oauth_html(foauth.consent(req, rid, csrf, base, u["username"] if u and u.get("role") == "superadmin" else None))


@app.post("/oauth/authorize")
async def oauth_authorize_post(request: Request):
    ip = _oauth_guard(request, "authorize", 30, 600)
    base = _portal_base(request)
    from urllib.parse import parse_qs
    f = parse_qs((await request.body())[:20000].decode("utf-8", "replace"), keep_blank_values=True)
    one = lambda k: (f.get(k) or [""])[0]
    p = _oauth_pending.get(one("rid"))
    if not p or not secrets.compare_digest(p["csrf"], one("csrf")) or time.time() - p["ts"] > 600:
        return _oauth_html(foauth.message("Abgelaufen", "Die Anfrage ist abgelaufen – bitte in Claude noch einmal auf „Verbinden“ klicken."), 400)
    req = p["req"]
    if one("action") not in ("allow", "allow_full"):
        _oauth_pending.pop(one("rid"), None)
        ctx.auth.audit("mcp_oauth_denied", req["client_name"], foauth.urlsplit(req["redirect_uri"]).hostname or "", ip)
        return RedirectResponse(foauth.error_redirect(req, "access_denied", "The admin did not allow it.", base), 302)
    u = user_of(request)
    if not u or u.get("role") != "superadmin":
        try:
            r = await asyncio.to_thread(ctx.auth.login, one("username"), one("password"), ip, request.headers.get("user-agent", ""), 0.05,
                                        one("code").strip() or None)
            if r.get("mfa"):                           # 🛡️ 2.57: two-factor login on – the code goes in the same form
                return _oauth_html(foauth.consent(req, one("rid"), p["csrf"], base, None,
                                                  "Bitte zusätzlich den Code deiner Authenticator-App (oder einen Wiederherstellungscode) eingeben."), 401)
            ctx.auth.logout(r["token"])
            u = r["user"]
        except Exception as e:                         # wrong password (throttled per IP and name in auth.py)
            await asyncio.sleep(0.6)
            return _oauth_html(foauth.consent(req, one("rid"), p["csrf"], base, None, str(e)), 401)
        if u.get("role") != "superadmin":
            return _oauth_html(foauth.consent(req, one("rid"), p["csrf"], base, None, "Nur der Superadmin darf Claude verbinden."), 403)
    try:
        days = int(one("days") or 90)
    except ValueError:
        days = 90
    if one("action") == "allow_full":                  # 2.49: full author access – all rights of the authoring system
        f["scope"] = list(fmcp.FULL_SCOPES)
    try:
        url = await asyncio.to_thread(foauth.issue_code, ctx.db, req, u["username"], f.get("scope") or [], days, base)
    except foauth.OAuthError as e:
        return _oauth_html(foauth.consent(req, one("rid"), p["csrf"], base, u["username"], e.desc), 400)
    _oauth_pending.pop(one("rid"), None)
    ctx.auth.audit("mcp_oauth_allowed", u["username"], f"{req['client_name']} → {foauth.urlsplit(req['redirect_uri']).hostname} · "
                   f"{' '.join(x for x in (f.get('scope') or []) if x in fmcp.SCOPES)} · {days} d", ip)
    return RedirectResponse(url, 302)


@app.post("/oauth/token")
async def oauth_token(request: Request):
    ip = _oauth_guard(request, "token", 60, 60)
    from urllib.parse import parse_qs
    raw = (await request.body())[:20000]
    if "json" in request.headers.get("content-type", ""):
        try:
            f = {k: str(v) for k, v in json.loads(raw or b"{}").items()}
        except (ValueError, AttributeError):
            return _oauth_json({"error": "invalid_request"}, 400)
    else:
        f = {k: v[0] for k, v in parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True).items()}
    try:
        out = await asyncio.to_thread(foauth.token, ctx.db, f, _oauth_admin_ok, _portal_base(request))
    except foauth.OAuthError as e:
        ctx.auth.audit("mcp_refused", f"oauth {f.get('grant_type', '')[:20]}", e.desc[:120], ip)
        return _oauth_json(e.body(), e.status)
    if f.get("grant_type") == "authorization_code":
        ctx.auth.audit("mcp_oauth_connected", "", out["scope"], ip)
    return _oauth_json(out)


@app.post("/oauth/revoke")
async def oauth_revoke(request: Request):
    _oauth_guard(request, "token", 60, 60)
    from urllib.parse import parse_qs
    f = parse_qs((await request.body())[:5000].decode("utf-8", "replace"))
    await asyncio.to_thread(foauth.revoke_token, ctx.db, (f.get("token") or [""])[0])
    return Response(status_code=200)


@app.api_route("/mcp", methods=["GET", "POST", "DELETE"])
async def mcp_endpoint(request: Request):
    return await _mcp(request)


def need_superadmin_mcp(request: Request):
    u = need_admin(request)
    if u["role"] != "superadmin":
        raise HTTPError(403, "Only the superadmin manages Claude & MCP.")
    return u


@app.get("/api/admin/mcp")
async def admin_mcp(request: Request):
    u = need_admin(request)
    s = ctx.settings.all()
    base = _web_base().rstrip("/")
    log = [dict(r) for r in ctx.db.q("SELECT ts, action, username, detail, ip FROM audit WHERE action LIKE 'mcp_%' ORDER BY id DESC LIMIT 40")]
    base = _portal_base()                                  # 2.43: Claude connects to the portal
    return {"enabled": bool(s.get("mcp.enabled")), "url": f"{base}/mcp",
            "https": base.startswith("https://"), "tokens": await asyncio.to_thread(fmcp.tokens, ctx.db), "scopes": fmcp.SCOPES,
            "default_scopes": list(fmcp.DEFAULT_SCOPES), "full_scopes": list(fmcp.FULL_SCOPES), "tools": [{"name": t["name"], "title": t["title"], "scope": t["scope"],
            "description": t["description"]} for t in fmcp.TOOLS], "log": log, "can_manage": u["role"] == "superadmin"}


@app.post("/api/admin/mcp/settings")
async def admin_mcp_settings(request: Request):
    u = need_superadmin_mcp(request)
    b = await body(request)
    ch = {"mcp.enabled": bool(b.get("enabled"))}
    ctx.settings.update(ch, u["username"])
    ctx.auth.audit("mcp_settings", u["username"], ", ".join(f"{k}={v}" for k, v in ch.items()), ip_of(request))
    return {"ok": True}


@app.post("/api/admin/mcp/tokens")
async def admin_mcp_token_new(request: Request):
    u = need_superadmin_mcp(request)
    b = await body(request)
    try:
        tok, row = await asyncio.to_thread(fmcp.create_token, ctx.db, b.get("name"), b["scopes"] if "scopes" in b else fmcp.DEFAULT_SCOPES,
                                           b.get("days") or 0, str(b.get("allow_ips") or ""), u["username"])
    except fmcp.McpError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mcp_token_created", u["username"], f"{row['name']} ({' '.join(row['scopes'])})", ip_of(request))
    return {"ok": True, "token": tok, "item": row}


@app.post("/api/admin/mcp/tokens/{tid}/scopes")
async def admin_mcp_token_scopes(tid: int, request: Request):
    """2.49: change the rights of a token or a Claude connection (OAuth) – at once, without connecting again."""
    u = need_superadmin_mcp(request)
    b = await body(request)
    try:
        row = await asyncio.to_thread(fmcp.set_scopes, ctx.db, tid, fmcp.FULL_SCOPES if b.get("full") else (b.get("scopes") or []))
    except fmcp.McpError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mcp_token_scopes", u["username"], f"{row['name']} ({' '.join(row['scopes'])})", ip_of(request))
    return {"ok": True, "item": row}


@app.post("/api/admin/mcp/tokens/{tid}/revoke")
async def admin_mcp_token_revoke(tid: int, request: Request):
    u = need_superadmin_mcp(request)
    if not await asyncio.to_thread(fmcp.revoke, ctx.db, tid):
        raise HTTPError(404, "No such token.")
    ctx.auth.audit("mcp_token_revoked", u["username"], f"#{tid}", ip_of(request))
    return {"ok": True}


@app.delete("/api/admin/mcp/tokens/{tid}")
async def admin_mcp_token_delete(tid: int, request: Request):
    need_superadmin_mcp(request)
    if not await asyncio.to_thread(fmcp.delete_token, ctx.db, tid):
        raise HTTPError(400, "Only revoked tokens can be deleted.")
    return {"ok": True}


# ---------------------------------------------------------------- 🗂️ gallery of the authoring system (2.39)
@app.get("/api/portal/media/{mid}")
async def api_portal_media(mid: int):
    """A picture, icon or logo of the gallery – public (it is meant for the news); SVG only as image, never as page."""
    m = await asyncio.to_thread(fgallery.get, ctx.db, mid)
    if not m:
        raise HTTPError(404, "No such picture.")
    return Response(m[1], media_type=m[0], headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff",
                                                    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox"})


@app.get("/api/admin/gallery")
async def admin_gallery(request: Request, kind: str = "", q: str = ""):
    need_admin(request)
    items = await asyncio.to_thread(fgallery.list_items, ctx.db, kind, q.strip()[:60])
    return {"items": items, "counts": await asyncio.to_thread(fgallery.counts, ctx.db), "max_bytes": fgallery.MAX_BYTES}


@app.post("/api/admin/gallery")
async def admin_gallery_add(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        item = await asyncio.to_thread(fgallery.add, ctx.db, b.get("data"), str(b.get("name") or ""), str(b.get("kind") or "image"), u["username"])
    except fgallery.GalleryError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("gallery_added", u["username"], f"#{item['id']} {item['name']} ({item['kind']}, {item['bytes'] // 1024} KB)", ip_of(request))
    return {"ok": True, "item": item}


@app.post("/api/admin/gallery/restore")
async def admin_gallery_restore(request: Request):
    u = need_admin(request)
    n = await asyncio.to_thread(fgallery.ensure_set, ctx.db, STATIC, True)
    ctx.auth.audit("gallery_restored", u["username"], f"{n} logos of the N8schicht set back", ip_of(request))
    return {"ok": True, "count": n, "message": f"Logo-Set wiederhergestellt ({n})"}


@app.post("/api/admin/gallery/{mid}")
async def admin_gallery_update(mid: int, request: Request):
    need_admin(request)
    b = await body(request)
    try:
        item = await asyncio.to_thread(fgallery.update, ctx.db, mid, b.get("name"), b.get("kind"))
    except fgallery.GalleryError as e:
        raise HTTPError(400, str(e))
    return {"ok": True, "item": item}


@app.delete("/api/admin/gallery/{mid}")
async def admin_gallery_delete(mid: int, request: Request):
    u = need_admin(request)
    how = await asyncio.to_thread(fgallery.remove, ctx.db, mid)
    if not how:
        raise HTTPError(404, "No such entry.")
    ctx.auth.audit("gallery_removed", u["username"], f"#{mid} ({how})", ip_of(request))
    return {"ok": True, "how": how}


@app.get("/api/admin/news/{nid}/images")
async def admin_news_images(nid: int, request: Request):
    need_admin(request)
    return {"images": await asyncio.to_thread(fportal.list_images, ctx.db, nid), "max": fportal.MAX_IMAGES}


@app.post("/api/admin/news/images")
async def admin_news_image_add(request: Request):
    u = need_admin(request)
    b = await body(request)
    nid = b.get("news_id")
    try:
        img = await asyncio.to_thread(fportal.add_image, ctx.db, b.get("image"), str(b.get("alt") or ""), u,
                                      int(nid) if nid else None, int(b.get("width") or 0), int(b.get("height") or 0))
    except (fportal.PortalError, ValueError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("news_image_added", u["username"], f"#{img['id']} ({img['bytes'] // 1024} KB)" + (f" → news #{nid}" if nid else ""), ip_of(request))
    return {"ok": True, "image": img}


@app.delete("/api/admin/news/images/{iid}")
async def admin_news_image_delete(iid: int, request: Request):
    u = need_admin(request)
    if not await asyncio.to_thread(fportal.delete_image, ctx.db, iid):
        raise HTTPError(404, "No such picture.")
    ctx.auth.audit("news_image_deleted", u["username"], f"#{iid}", ip_of(request))
    return {"ok": True}


@app.get("/api/portal/news/{nid}")
async def api_portal_news(nid: int, request: Request):
    if not ctx.settings.get("portal.enabled"):
        raise HTTPError(404, "The portal page is switched off.")
    n = await asyncio.to_thread(fportal.get, ctx.db, nid, True)
    if not n:
        raise HTTPError(404, "This news item does not exist.")
    return {**_portal_info(request), "item": n}


# ---------------------------------------------------------------- 📰 Portal (admin): only admins are authors
@app.get("/api/admin/portal")
async def admin_portal(request: Request):
    need_admin(request)
    sec = {"id": "portal", "fields": ctx.settings.describe_section("portal")}
    s = ctx.settings.all()
    pd = [d for d, t in web_hosts(s) if t == "portal"]
    url = _url_of(pd[0]) if pd else "/portal"
    return {"settings": sec, "news": await asyncio.to_thread(fportal.list_all, ctx.db), "url": url,
            "domain": ", ".join(pd), "categories": [{"id": c, "label": l} for c, l in fportal.CATEGORIES],
            "image_layouts": fportal.IMAGE_LAYOUTS, "image_sizes": fportal.IMAGE_SIZES, "image_focus": fportal.IMAGE_FOCUS}


@app.post("/api/admin/portal/settings")
async def admin_portal_settings(request: Request):
    b = await body(request)
    changes = b.get("changes") or {}
    # 2.73: every field of the section „portal“ (also downloads.*, stats.*, software.*) – the form sends all of them
    allowed = {f.key for f in FIELDS if f.section == "portal"} - {"portal.domain"}
    if not isinstance(changes, dict) or any(k not in allowed for k in changes):
        raise HTTPError(400, "Invalid request.")
    keys = await _save(request, changes)
    await push({"type": "news"})
    return {"ok": True, "changed": keys}


# ---------------------------------------------------------------- 🧩 Portal widgets (widgets.py, n8feed.py)
@app.get("/api/admin/portal/widgets")
async def admin_widgets(request: Request):
    need_admin(request)
    return {"widgets": await asyncio.to_thread(fwidgets.list_all, ctx.db), "kinds": fwidgets.KINDS, "local_only": list(fwidgets.LOCAL_ONLY),
            "interval": ctx.settings.get("portal.widget_interval"), "side": ctx.settings.get("portal.widgets_side")}


@app.post("/api/admin/portal/widgets")
async def admin_widget_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        w = await asyncio.to_thread(fwidgets.save, ctx.db, b)
    except fwidgets.WidgetError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("widget_saved", u["username"], f"#{w['id']} {w['kind']} {w['title']}".strip(), ip_of(request))
    portal_poke()
    if not w["builtin"] and w["enabled"]:
        w = {**w, "test": await asyncio.to_thread(fwidgets.fetch_one, ctx.db, w["id"], "adn-frn-server", _portal_self())}
    await push({"type": "news"})
    return {"ok": True, "widget": w}


@app.post("/api/admin/portal/widgets/order")
async def admin_widget_order(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        await asyncio.to_thread(fwidgets.order, ctx.db, b.get("ids") or [])
    except fwidgets.WidgetError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("widget_order", u["username"], ",".join(str(i) for i in b.get("ids") or [])[:200], ip_of(request))
    portal_poke()
    await push({"type": "news"})
    return {"ok": True}


@app.post("/api/admin/portal/widgets/key")
async def admin_widget_key(request: Request):
    need_admin(request)
    return {"key": n8feed.new_key()}


@app.post("/api/admin/portal/widgets/{wid}/test")
async def admin_widget_test(wid: int, request: Request):
    need_admin(request)
    try:
        r = await asyncio.to_thread(fwidgets.fetch_one, ctx.db, wid, f"adn-frn-server/{__version__} (portal)", _portal_self())
    except fwidgets.WidgetError as e:
        raise HTTPError(400, str(e))
    await push({"type": "news"})
    return r


@app.delete("/api/admin/portal/widgets/{wid}")
async def admin_widget_delete(wid: int, request: Request):
    u = need_admin(request)
    try:
        await asyncio.to_thread(fwidgets.delete, ctx.db, wid)
    except fwidgets.WidgetError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("widget_deleted", u["username"], f"#{wid}", ip_of(request))
    portal_poke()
    await push({"type": "news"})
    return {"ok": True}


# ---------------------------------------------------------------- 🆘 2.69: Notzugang für alle N8-Systeme (emergency.py, n8_emergency.py)
_EM_TEXTS = {"login": "Jemand hat sich mit dem Notzugang angemeldet", "locked": "Der Notzugang wurde nach 5 falschen Passwörtern gesperrt",
             "revoked": "Der Widerruf des Notzugangs ist angekommen"}


def _emergency_notify(events: List[Dict[str, Any]]) -> None:
    """Jede Nutzung des Notzugangs (hier oder auf einem N8-System): Protokoll und Sicherheits-Mail an alle Admins."""
    for e in events:
        if e.get("kind") == "revoked":
            continue                                   # nur eine Bestätigung – keine Mail
        text = f"{_EM_TEXTS.get(e.get('kind'), e.get('kind'))} – {e.get('system') or 'N8-System'} (Konto {e.get('user') or '?'})"
        log.warning("🆘 %s, Adresse %s", text, e.get("ip") or "–")
        if e.get("system") != "Portal":
            ctx.auth.audit("emergency_" + str(e.get("kind")), str(e.get("user") or "")[:64], str(e.get("system") or "")[:200], str(e.get("ip") or ""))
        for r in ctx.db.q("SELECT id FROM users WHERE role IN ('superadmin', 'admin') AND disabled = 0 AND display_name <> ?",
                          (femergency.DISPLAY,)):
            _sec_notify(r["id"], "emergency", text, str(e.get("ip") or ""))


femergency.NOTIFY = _emergency_notify


def _remote_widgets() -> List[Dict[str, Any]]:
    return [w for w in fwidgets.list_all(ctx.db) if not w["builtin"]]


async def _emergency_deliver() -> None:
    """Festgelegt oder widerrufen: sofort an alle Systeme, nicht erst bei der nächsten Abfrage."""
    agent, me = f"adn-frn-server/{__version__} (portal)", _portal_self()
    ids = [w["id"] for w in _remote_widgets() if w["enabled"] and w.get("url")]
    await asyncio.gather(*(asyncio.to_thread(fwidgets.fetch_one, ctx.db, i, agent, me) for i in ids), return_exceptions=True)


def _emergency_status() -> Dict[str, Any]:
    return femergency.status(ctx.db, _remote_widgets())


@app.get("/api/admin/emergency")
async def admin_emergency(request: Request):
    need_admin(request)
    return await asyncio.to_thread(_emergency_status)


@app.post("/api/admin/emergency")
async def admin_emergency_set(request: Request):
    """Notzugang festlegen oder ändern – nur mit bestätigtem Passwort (Sudo-Modus), nur der Hash wird gespeichert und verteilt."""
    u = need_admin(request)
    b = await body(request)
    _need_recent(request, u, {"password": b.get("confirm")} if b.get("confirm") else {})
    if str(b.get("password") or "") != str(b.get("password2") or ""):
        raise HTTPError(400, "Die beiden Passwörter sind nicht gleich.")
    try:
        await asyncio.to_thread(femergency.set_account, ctx.db, str(b.get("username") or ""), str(b.get("password") or ""), u["username"])
    except (femergency.EmergencyError, n8_emergency.EmergencyError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("emergency_set", u["username"], str(b.get("username") or "")[:32], ip_of(request))
    await _emergency_deliver()
    return {"ok": True, **await asyncio.to_thread(_emergency_status)}


@app.post("/api/admin/emergency/revoke")
async def admin_emergency_revoke(request: Request):
    u = need_admin(request)
    b = await body(request)
    _need_recent(request, u, {"password": b.get("confirm")} if b.get("confirm") else {})
    try:
        await asyncio.to_thread(femergency.revoke, ctx.db, u["username"])
    except femergency.EmergencyError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("emergency_revoked", u["username"], "", ip_of(request))
    await _emergency_deliver()
    return {"ok": True, **await asyncio.to_thread(_emergency_status)}


@app.post("/api/admin/emergency/deliver")
async def admin_emergency_deliver(request: Request):
    need_admin(request)
    await _emergency_deliver()
    return await asyncio.to_thread(_emergency_status)


async def widget_loop() -> None:
    """Every portal.widget_interval seconds: ask the other N8 systems for their live data and cache it in SQLite."""
    await asyncio.sleep(8)
    while True:
        try:
            if ctx.settings.get("portal.enabled"):
                ids = await asyncio.to_thread(fwidgets.due, ctx.db)
                agent, me = f"adn-frn-server/{__version__} (portal)", _portal_self()
                await asyncio.gather(*(asyncio.to_thread(fwidgets.fetch_one, ctx.db, i, agent, me) for i in ids), return_exceptions=True)
                portal_poke()                          # ⚡ 2.59: new data of the other systems goes out at once
        except Exception:  # noqa: BLE001 – never stop the dashboard
            log.exception("portal widgets")
        await asyncio.sleep(max(15, int(ctx.settings.get("portal.widget_interval") or 30)))


@app.post("/api/admin/news")
async def admin_news_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        n = await asyncio.to_thread(fportal.save, ctx.db, b, u)
    except fportal.PortalError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("news_saved", u["username"], f"#{n['id']} {n['title'][:60]}" + (" (published)" if n["published"] else " (draft)"), ip_of(request))
    await push({"type": "news"})
    return {"ok": True, "item": n}


@app.post("/api/admin/news/{nid}/publish")
async def admin_news_publish(nid: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        n = await asyncio.to_thread(fportal.set_published, ctx.db, nid, bool(b.get("published")), u)
    except fportal.PortalError as e:
        raise HTTPError(404, str(e))
    ctx.auth.audit("news_published" if n["published"] else "news_unpublished", u["username"], f"#{nid} {n['title'][:60]}", ip_of(request))
    await push({"type": "news"})
    return {"ok": True, "item": n}


@app.delete("/api/admin/news/{nid}")
async def admin_news_delete(nid: int, request: Request):
    u = need_admin(request)
    old = await asyncio.to_thread(fportal.get, ctx.db, nid)
    if not old or not await asyncio.to_thread(fportal.delete, ctx.db, nid):
        raise HTTPError(404, "This news item does not exist (any more).")
    ctx.auth.audit("news_deleted", u["username"], f"#{nid} {old['title'][:60]}", ip_of(request))
    await push({"type": "news"})
    return {"ok": True}


_BUILD: Dict[str, Any] = {}


def build_info() -> Dict[str, Any]:
    """Version, commit and date of this installation for the footer (read once)."""
    if not _BUILD:
        v = updater.local_version()
        _BUILD.update(version=v["version"], commit=v["short"], date=v["date"])
    return dict(_BUILD)


@app.get("/api/info")
async def api_info(request: Request):
    u = user_of(request)
    i = info_for(u, request.headers.get("host", ""))
    if not u and not i["public"]:
        return {"title": i["title"], "public": False, "user": None, "login_required": True, "setup_needed": i["setup_needed"]}
    if u and _mfa_missing(u):                           # 🛡️ 2.58: the page opens the setup first
        u = {**u, "mfa_setup": True}
    return {**i, "user": u, "build": build_info()}


@app.get("/api/live")
async def api_live(request: Request):
    u = need_view(request)
    return ctx.live.snapshot(ctx.see_hidden(u), is_admin(u))


@app.get("/api/stats")
async def api_stats(request: Request, range: str = "today"):
    u = need_view(request)
    if range not in RANGES:
        raise HTTPError(400, "range must be one of " + ", ".join(RANGES))
    return await asyncio.to_thread(ctx.stats.summary, range, ctx.hidden_for(u))


@app.get("/api/stations")
async def api_stations(request: Request):
    u = need_view(request)
    return {"stations": await asyncio.to_thread(ctx.stats.directory, ctx.hidden_for(u))}


@app.get("/api/station/{call}")
async def api_station(call: str, request: Request):
    u = need_view(request)
    if not re.fullmatch(r"[A-Za-z0-9/._ -]{1,24}", call):
        raise HTTPError(400, "Invalid callsign.")
    d = await asyncio.to_thread(ctx.stats.station, call.upper(), ctx.hidden_for(u))
    if not d:
        raise HTTPError(404, "Not heard on this server yet.")
    d["online"] = [dict(c, room=r["name"]) for r in ctx.live.rooms(ctx.see_hidden(u)) for c in r["clients"] if c["callsign"] == call.upper()]
    return d


# ---------------------------------------------------------------- 🌙 2.46: N8-Client stations make themselves known
@app.post("/api/n8/hello")
async def api_n8_hello(request: Request):
    """No portal login: an N8-Client proves itself by being online on the FRN server (callsign, ID, room, address).
    🔒 2.72: only over HTTPS – the login ID is the proof, it must not travel in clear text (no answer, nothing stored).
    Behind a reverse proxy on this computer its X-Forwarded-Proto counts; from anywhere else it could be made up."""
    _, tls, _ = _mcp_net(request)
    if not tls:
        try:
            b = await body(request)
        except Exception:
            b = {}
        ctx.n8hello.refused_plain(b if isinstance(b, dict) else {}, ip_of(request))
        raise HTTPError(426, "HTTPS required: N8-Client hellos are accepted only encrypted (https://).")
    try:
        return ctx.n8hello.hello(await body(request), ip_of(request))
    except n8hello.HelloError as e:
        raise HTTPError(e.status, e.msg)


@app.get("/api/n8/hello")
async def api_n8_hello_probe(request: Request):
    """2.47.1: an N8-Client finds out that this address is the portal of the FRN server (and which version it runs)."""
    return {"ok": True, "n8hello": 1, "version": __version__, "https": _mcp_net(request)[1]}


@app.get("/api/admin/n8hello")
async def api_admin_n8hello(request: Request):
    """2.47.1: the last N8-Client hellos with their result – why is a station not shown as N8-Client?"""
    need_admin(request)
    return {"entries": ctx.n8hello.recent()}


@app.get("/api/admin/moderation")
async def api_admin_moderation(request: Request):
    """2.74: the last moderation requests (MC/UM/BC/UC/AA/DA/…) of FRN clients with the server log lines of the seconds
    after them – did the Java server find the target, did it disconnect the sender, and why?"""
    need_admin(request)
    return {"entries": ctx.server.moderation_trace(), "roles": ctx.server.roles_info()}


@app.get("/api/chat")
async def api_chat(request: Request, limit: int = 100):
    u = need_view(request)
    if not ctx.chat_allowed(u):
        raise HTTPError(403, "The room chat is not shown here.")
    hid = ctx.hidden_for(u)
    rows = ctx.db.q("SELECT * FROM chat ORDER BY id DESC LIMIT ?", (min(max(limit, 1), 500),))
    return {"entries": [dict(r) for r in rows if r["net"] not in hid]}


# ---------------------------------------------------------------- 💬 2.37: admins write in the room chat, planned clean-up
def chat_schedule(s: Dict[str, Any], now: Optional[float] = None) -> Dict[str, Optional[float]]:
    """Last and next planned clean-up (local time of the server) – None for mode "days"."""
    import datetime as _dt
    mode = s.get("chat.clean_mode") or "days"
    if mode == "days":
        return {"last": None, "next": None}
    now = now or time.time()
    hh, mm = (int(x) for x in str(s.get("chat.clean_time") or "04:00").split(":"))
    t = _dt.datetime.fromtimestamp(now)
    cand = t.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if mode == "daily":
        last = cand if cand <= t else cand - _dt.timedelta(days=1)
        nxt = last + _dt.timedelta(days=1)
    elif mode == "weekly":
        wd = int(s.get("chat.clean_weekday") or 1) % 7                    # 0 = Sunday … 6 = Saturday
        back = (cand.isoweekday() % 7 - wd) % 7
        last = cand - _dt.timedelta(days=back)
        if last > t:
            last -= _dt.timedelta(days=7)
        nxt = last + _dt.timedelta(days=7)
    else:                                                                 # monthly, on the 1st
        first = cand.replace(day=1)
        last = first if first <= t else (first - _dt.timedelta(days=1)).replace(day=1)
        nxt = (last.replace(day=28) + _dt.timedelta(days=4)).replace(day=1)
    return {"last": last.timestamp(), "next": nxt.timestamp()}


def chat_clear(room: str = "", keep_h: float = 0) -> int:
    sql, args = "DELETE FROM chat WHERE ts < ?", [time.time() - keep_h * 3600]
    if room:
        sql += " AND net = ?"
        args.append(room)
    return ctx.db.x(sql, args).rowcount


async def chat_scheduled() -> None:
    """Every minute: a planned clean-up that is due runs once (not at the moment the plan is switched on)."""
    s = ctx.settings.all()
    sch = chat_schedule(s)
    key = "chat.cleaned_at"
    if sch["last"] is None:
        ctx.db.kv_set(key, "")
        return
    done = ctx.db.kv_get(key)
    if not done:
        ctx.db.kv_set(key, str(time.time()))
        return
    if float(done) < sch["last"]:
        n = await asyncio.to_thread(chat_clear, "", float(s.get("chat.clean_keep_h") or 0))
        ctx.db.kv_set(key, str(time.time()))
        ctx.auth.audit("chat_cleaned", "plan", f"{n} Nachrichten ({s.get('chat.clean_mode')})", "")
        await push({"type": "chat_cleared"})


def _chat_rooms() -> List[str]:
    return [r["name"] for r in ctx.store.rooms()]


@app.get("/api/admin/chat")
async def admin_chat_state(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    sch = chat_schedule(s)
    try:
        done = float(ctx.db.kv_get("chat.cleaned_at") or 0) or None
    except ValueError:
        done = None
    return {**ctx.chat.state(), "enabled": bool(s.get("chat.send_enabled")), "rooms": _chat_rooms(), "callsign": s.get("chat.callsign") or "",
            "sign": bool(s.get("chat.sign")), "clean": {"mode": s.get("chat.clean_mode"), "next": sch["next"], "last_run": done,
                                                        "keep_h": s.get("chat.clean_keep_h"), "days": s.get("data.chat_days")},
            "count": ctx.db.q("SELECT COUNT(*) AS n FROM chat")[0]["n"], "record": s.get("dashboard.chat")}


@app.post("/api/admin/chat/send")
async def admin_chat_send(request: Request):
    from .frn.chatclient import ChatError
    u = need_admin(request)
    b = await body(request)
    room = str(b.get("room") or "")
    if room not in _chat_rooms():
        raise HTTPError(400, "Unknown room.")
    if not ctx.settings.get("chat.send_enabled"):
        raise HTTPError(403, "Writing in the chat is switched off (Settings → 💬 Room chat).")
    try:
        if DEMO:                                    # demo without Java: straight into the chat list
            from .frn.chatclient import clean_text
            s = ctx.settings.all()
            txt = clean_text(f"[{u['username']}] {b.get('text')}" if s.get("chat.sign") else str(b.get("text") or ""))
            c = type("C", (), {"cid": "dashboard", "callsign": (s.get("chat.callsign") or "DASHBOARD").upper()})()
            ctx.live.chat(room, c, txt, False)
            r = {"room": room, "text": txt, "callsign": c.callsign}
        else:
            r = await ctx.chat.send(room, str(b.get("text") or ""), u["username"])
    except ChatError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("chat_sent", u["username"], f"{room}: {r['text'][:120]}", ip_of(request))
    return {"ok": True, **r}


@app.delete("/api/admin/chat/{cid}")
async def admin_chat_delete(cid: int, request: Request):
    u = need_admin(request)
    if ctx.db.x("DELETE FROM chat WHERE id = ?", (int(cid),)).rowcount == 0:
        raise HTTPError(404, "No such message.")
    ctx.auth.audit("chat_deleted", u["username"], f"#{cid}", ip_of(request))
    await push({"type": "chat_deleted", "id": int(cid)})
    return {"ok": True}


@app.post("/api/admin/chat/clear")
async def admin_chat_clear(request: Request):
    u = need_admin(request)
    b = await body(request)
    room = str(b.get("room") or "")
    if room and room not in _chat_rooms():
        raise HTTPError(400, "Unknown room.")
    n = await asyncio.to_thread(chat_clear, room, float(b.get("keep_h") or 0))
    ctx.auth.audit("chat_cleared", u["username"], f"{n} Nachrichten" + (f" in {room}" if room else ""), ip_of(request))
    await push({"type": "chat_cleared"})
    return {"ok": True, "deleted": n}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    origin = ws_origin(ws)
    if origin == "foreign":                            # 🛡️ 2.79: another web site may not use the visitor's login
        await ws.close(code=4403)
        return
    u = user_of(ws) if origin == "ok" else None
    if not u and not ctx.settings.get("dashboard.public"):
        await ws.close(code=4401)
        return
    await ws.accept()
    ctx.sockets[ws] = {"admin": is_admin(u), "see_hidden": ctx.see_hidden(u), "chat": ctx.chat_allowed(u), "anon": not u}
    try:
        await asyncio.wait_for(ws.send_json({"type": "hello", "live": ctx.live.snapshot(ctx.see_hidden(u), is_admin(u))}),
                               WS_SEND_TIMEOUT)
        while True:
            await ws.receive_text()
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        ctx.sockets.pop(ws, None)


# ---------------------------------------------------------------- auth
@app.post("/api/auth/login")
async def login(request: Request):
    b = await body(request)
    hours = 24 * 30 if b.get("remember") else float(ctx.settings.get("dashboard.session_hours"))
    ip, name = ip_of(request), str(b.get("username", ""))[:64]
    if not LOGIN_GUARD.allowed(ip, name):              # also blocks guessing with changing user names from one IP
        raise HTTPError(429, "Too many failed attempts. Please wait 15 minutes.")
    try:
        r = ctx.auth.login(name, str(b.get("password", "")), ip, request.headers.get("user-agent", ""), hours)
    except AuthError:
        uid = await asyncio.to_thread(femergency.login, ctx.db, name, str(b.get("password", "")), ip)   # 🆘 2.69: emergency access
        if not uid:
            LOGIN_GUARD.failed(ip, name)
            await asyncio.sleep(0.4)
            raise
        r = ctx.auth.start_session(uid, ip, request.headers.get("user-agent", ""), min(hours, 12), "emergency")
        ctx.auth.audit("emergency_login", name[:64], "Notzugang des Portals", ip)
        _emergency_notify([{"kind": "login", "user": name[:32], "ip": ip, "ts": time.time(), "system": "Portal"}])
        LOGIN_GUARD.ok(ip, name)
        return _session_resp(request, r, False)
    LOGIN_GUARD.ok(ip, name)
    if r.get("mfa"):                                   # 🛡️ 2.57: password ok – now the second factor
        t = ctx.auth.mfa.ticket_get(r["mfa"]["ticket"])
        if t:
            t["remember"] = bool(b.get("remember"))
        return JSONResponse({"mfa": r["mfa"]})
    return _session_resp(request, r, bool(b.get("remember")))


@app.post("/api/auth/logout")
async def logout(request: Request):
    ctx.auth.logout(request.cookies.get(COOKIE))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE, path="/")
    return resp


@app.post("/api/auth/password")
async def own_password(request: Request):
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    b = await body(request)
    return {"user": ctx.auth.change_own(u, str(b.get("old", "")), str(b.get("new", "")), str(b.get("username", "") or ""), ip_of(request))}


# ---------------------------------------------------------------- 🛡️ 2.57: second factor, passkeys, app passwords (mfa.py, webauthn.py)
def _session_resp(request: Request, r: Dict[str, Any], remember: bool) -> JSONResponse:
    _confirmed(r["token"])                             # 2.58: a fresh login counts as confirmed for 10 minutes
    user = r["user"]
    if user and _mfa_missing(user):
        user = {**user, "mfa_setup": True}
    resp = JSONResponse({"user": user})
    resp.set_cookie(COOKIE, r["token"], max_age=r["max_age"] if remember else None, httponly=True,
                    samesite="strict", secure=request.url.scheme == "https", path="/")
    return resp


def _rp(request: Request) -> Tuple[str, List[str]]:
    """WebAuthn relying party: the base domain of the address (www./frn./mail. share their keys) and the page's origin."""
    h = request.headers.get("host", "").strip().lower()
    name = h[1:].split("]")[0] if h.startswith("[") else h.rsplit(":", 1)[0]
    rp = mailcfg.base_domain(name) or name
    scheme = "https" if _sec.is_https(request) else request.url.scheme
    return rp, [f"{scheme}://{h}"]


def _me_row(request: Request):
    u = user_of(request)
    if not u:
        raise HTTPError(401, "Please log in.")
    return u


def _check_pw(request: Request, u: Dict[str, Any], pw: str) -> None:
    """Changes that weaken the login need the password again."""
    from .auth import verify_password
    ip = ip_of(request)
    if not LOGIN_GUARD.allowed(ip, u["username"]):
        raise HTTPError(429, "Too many failed attempts. Please wait 15 minutes.")
    row = ctx.db.q("SELECT password_hash FROM users WHERE id = ?", (u["id"],))
    em = femergency.config(ctx.db) if femergency.is_emergency_user(ctx.db, u) else None    # 🆘 2.69: its password is the one of the portal
    ok = (n8_emergency.verify(str(pw or ""), em.get("hash", "")) if em else
          bool(row) and verify_password(str(pw or ""), row[0]["password_hash"]))
    if not ok:
        LOGIN_GUARD.failed(ip, u["username"])
        raise HTTPError(403, "The current password is wrong.")
    _confirmed(request.cookies.get(COOKIE))


# 2.58: "confirm with the password" – what adds a way into the account (authenticator app, passkey, app password) needs the
# password again, unless the login or the last confirmation of this session is younger than 10 minutes.
_REAUTH: Dict[str, float] = {}
REAUTH_TTL = 600


def _confirmed(token: Optional[str]) -> None:
    if not token:
        return
    now = time.time()
    if len(_REAUTH) > 2000:
        for k in [k for k, t in _REAUTH.items() if now - t > REAUTH_TTL]:
            _REAUTH.pop(k, None)
    _REAUTH[hashlib.sha256(token.encode()).hexdigest()] = now


def _need_recent(request: Request, u: Dict[str, Any], b: Dict[str, Any]) -> None:
    if b.get("password"):
        _check_pw(request, u, b.get("password"))
        return
    tok = request.cookies.get(COOKIE) or ""
    if not tok or time.time() - _REAUTH.get(hashlib.sha256(tok.encode()).hexdigest(), 0) > REAUTH_TTL:
        raise HTTPError(428, "Please confirm with your password.")


def _end_other_sessions(request: Request, uid: int) -> int:
    """2.58: the first second factor ends every other login of the account (a stolen cookie dies with it)."""
    tok = request.cookies.get(COOKIE) or ""
    from .auth import _th
    return ctx.db.x("DELETE FROM sessions WHERE user_id = ? AND token_hash <> ?", (uid, _th(tok))).rowcount


def _sec_notify(uid: int, event: str, detail: str = "", ip: str = "") -> None:
    """2.58: 🔔 security mail into the user's own mailbox (N8 Mail) – in the background, never blocks or fails the request."""
    try:
        s = ctx.settings.all()
        if not s.get("auth.notify", True) or not s.get("mail.enabled") or not mailcfg.read_state(DATA).get("configured"):
            return
        rows = ctx.db.q("SELECT * FROM users WHERE id = ?", (uid,))
        addr = _mail_address(ctx.auth.public(rows[0])) if rows else ""
        if not addr:
            return
    except Exception:  # noqa: BLE001
        return
    texts = {
        "totp_on": "Die Authenticator-App wurde als zweiter Faktor eingeschaltet.",
        "totp_off": "Die Authenticator-App wurde ausgeschaltet.",
        "passkey_added": f"Ein neuer Passkey bzw. Sicherheitsschlüssel wurde hinzugefügt: {detail}",
        "passkey_removed": "Ein Passkey bzw. Sicherheitsschlüssel wurde entfernt.",
        "recovery_new": "Es wurden neue Wiederherstellungscodes erzeugt – die alten gelten nicht mehr.",
        "app_password": f"Ein neues App-Passwort für Mailprogramme wurde erzeugt: {detail}",
        "oauth_granted": f"Ein Mailprogramm hat per OAuth Zugriff auf dein Postfach bekommen: {detail}",
        "mail_pw_locked": "Dein Passwort gilt nicht mehr für Mailprogramme – nur noch App-Passwörter und OAuth.",
        "mail_pw_unlocked": "Dein Passwort gilt wieder für Mailprogramme.",
        "mfa_reset": f"Ein Admin ({detail}) hat deine Zwei-Faktor-Anmeldung zurückgesetzt. Passkeys, App-Passwörter und "
                     "OAuth-Verbindungen wurden entfernt.",
        "admin_changed": f"Ein Admin hat deine Anmeldung geändert ({detail}).",
        "emergency": f"🆘 Notzugang: {detail}",
        "code_lock": "Jemand hat dein Passwort richtig, danach aber 10-mal einen falschen Code eingegeben. Codes sind für "
                     "15 Minuten gesperrt. Wenn du das nicht warst: Ändere sofort dein Passwort!",
    }
    if event not in texts:
        return
    when = time.strftime("%d.%m.%Y %H:%M", time.localtime())
    domain = addr.split("@", 1)[1]
    title = ctx.settings.get("dashboard.title") or "N8 Mail"
    body = (f"Hallo,\n\n{texts[event]}\n\nZeit: {when}" + (f"\nAdresse: {ip}" if ip else "") +
            "\n\nWarst du das? Dann ist alles in Ordnung.\nWenn nicht: Ändere dein Passwort und prüfe im Benutzermenü unter "
            "🛡️ Sicherheit & Anmeldung deine Passkeys, App-Passwörter und OAuth-Verbindungen.\n\n– " + title + "\n")

    def send() -> None:
        from email.message import EmailMessage
        from email.utils import formatdate, make_msgid
        from . import webmail
        m = EmailMessage()
        m["From"] = f"{title} Sicherheit <no-reply@{domain}>"
        m["To"] = addr
        m["Subject"] = "🛡️ Sicherheitsmeldung: " + texts[event].split(":")[0].split(" – ")[0][:90]
        m["Date"] = formatdate(localtime=True)
        m["Message-ID"] = make_msgid(domain=domain)
        m["Auto-Submitted"] = "auto-generated"
        m.set_content(body)
        try:
            webmail.send(f"no-reply@{domain}", m, [addr])
        except Exception as e:  # noqa: BLE001
            log.info("Sicherheitsmail an %s nicht gesendet: %s", addr, e)
    threading.Thread(target=send, daemon=True, name="n8-secmail").start()


@app.post("/api/auth/mfa")
async def login_second_factor(request: Request):
    """Second step of the login: code of the authenticator app or a recovery code."""
    b = await body(request)
    ip = ip_of(request)
    if not LOGIN_GUARD.allowed(ip, "mfa"):
        raise HTTPError(429, "Too many failed attempts. Please wait 15 minutes.")
    t = ctx.auth.mfa.ticket_get(str(b.get("ticket", "")))
    try:
        r = await asyncio.to_thread(ctx.auth.second_factor, str(b.get("ticket", "")), str(b.get("code", "")), ip,
                                    request.headers.get("user-agent", ""))
    except AuthError:
        LOGIN_GUARD.failed(ip, "mfa")
        await asyncio.sleep(0.4)
        raise
    return _session_resp(request, r, bool(t and t.get("remember")))


_PK_RATE: Dict[str, List[float]] = {}


@app.post("/api/auth/passkey/options")
async def login_passkey_options(request: Request):
    """WebAuthn request: with a ticket (second factor after the password) or without (passkey instead of name + password)."""
    b = await body(request)
    rp, _ = _rp(request)
    tk = str(b.get("ticket", ""))
    now, ip = time.time(), ip_of(request)              # 2.58: no flooding of the challenge store
    hits = [t for t in _PK_RATE.get(ip, []) if now - t < 60]
    if len(hits) >= 30:
        raise HTTPError(429, "Too many requests – please wait a little.")
    _PK_RATE[ip] = hits + [now]
    if len(_PK_RATE) > 5000:
        _PK_RATE.clear()
    try:
        if tk:
            t = ctx.auth.mfa.ticket_get(tk)
            if not t:
                raise HTTPError(401, "The login has expired – please enter the password again.")
            return ctx.auth.mfa.login_options(rp, t["uid"], tk)
        return ctx.auth.mfa.login_options(rp)
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))


@app.post("/api/auth/passkey")
async def login_passkey(request: Request):
    b = await body(request)
    ip = ip_of(request)
    if not LOGIN_GUARD.allowed(ip, "passkey"):
        raise HTTPError(429, "Too many failed attempts. Please wait 15 minutes.")
    _, origins = _rp(request)
    cred = b.get("credential") if isinstance(b.get("credential"), dict) else {}
    try:
        res = await asyncio.to_thread(ctx.auth.mfa.login_verify, str(b.get("cid", "")), cred, origins)
    except fmfa.MFAError as e:
        LOGIN_GUARD.failed(ip, "passkey")
        ctx.auth.audit("login_passkey_failed", "", str(e)[:120], ip)
        raise HTTPError(401, str(e))
    t = ctx.auth.mfa.ticket_get(res["ticket"]) if res["ticket"] else None
    if res["ticket"]:
        if not t or t["uid"] != res["uid"]:
            raise HTTPError(401, "The login has expired – please enter the password again.")
        ctx.auth.mfa.ticket_done(res["ticket"])
        hours, remember, how = t.get("hours") or 12, bool(t.get("remember")), "passkey"
    else:
        remember = bool(b.get("remember"))
        hours = 24 * 30 if remember else float(ctx.settings.get("dashboard.session_hours"))
        how = "passkey_only"
    try:
        r = await asyncio.to_thread(ctx.auth.start_session, res["uid"], ip, request.headers.get("user-agent", ""), hours, how)
    except AuthError as e:
        raise HTTPError(403, str(e))
    return _session_resp(request, r, remember)


@app.get("/api/account/security")
async def account_security(request: Request):
    u = _me_row(request)
    st = ctx.auth.mfa.status(u["id"])
    s = ctx.settings.all()
    base = _portal_base(request)
    st.update(grants=fmoauth.grants(ctx.db, u["id"]), mail=bool(s.get("mail.enabled")), address=_mail_address(u),
              oauth={"on": bool(s.get("mail.oauth", True)), "issuer": fmoauth.issuer(base), "client_id": fmoauth.BUILTIN,
                     "authorize": f"{fmoauth.issuer(base)}/authorize", "token": f"{fmoauth.issuer(base)}/token"},
              rp_id=_rp(request)[0])
    return st


@app.post("/api/account/totp")
async def account_totp(request: Request):
    u = _me_row(request)
    b = await body(request)
    act, ip = str(b.get("action", "")), ip_of(request)
    try:
        if act == "begin":
            _need_recent(request, u, b)                # 2.58: a new way into the account needs the password
            return ctx.auth.mfa.totp_begin(u["id"], _mail_address(u) or u["username"])
        if act == "enable":
            _need_recent(request, u, b)
            first = not ctx.auth.mfa.active(u["id"])
            codes = ctx.auth.mfa.totp_enable(u["id"], str(b.get("code", "")))
            ctx.auth.audit("mfa_totp_on", u["username"], "", ip)
            ended = _end_other_sessions(request, u["id"]) if first else 0
            _sec_notify(u["id"], "totp_on", ip=ip)
            return {"ok": True, "recovery": codes, "sessions_ended": ended}
        if act == "disable":
            _check_pw(request, u, b.get("password"))
            ctx.auth.mfa.totp_disable(u["id"])
            ctx.auth.audit("mfa_totp_off", u["username"], "", ip)
            _sec_notify(u["id"], "totp_off", ip=ip)
            _mail_users_changed()
            return {"ok": True}
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))
    raise HTTPError(400, "Unknown action.")


@app.post("/api/account/recovery")
async def account_recovery(request: Request):
    u = _me_row(request)
    b = await body(request)
    _check_pw(request, u, b.get("password"))
    if not ctx.auth.mfa.active(u["id"]):
        raise HTTPError(400, "Switch on two-factor login first.")
    ctx.auth.audit("mfa_recovery_new", u["username"], "", ip_of(request))
    _sec_notify(u["id"], "recovery_new", ip=ip_of(request))
    return {"recovery": ctx.auth.mfa.recovery_new(u["id"])}


@app.post("/api/account/passkeys/options")
async def account_passkey_options(request: Request):
    u = _me_row(request)
    try:
        b = await body(request)
    except HTTPError:
        b = {}
    _need_recent(request, u, b)
    rp, _ = _rp(request)
    try:
        return ctx.auth.mfa.register_options(u["id"], u["username"], u.get("display_name") or "", rp,
                                             ctx.settings.get("dashboard.title") or "N8-Portal")
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))


@app.post("/api/account/passkeys")
async def account_passkey_add(request: Request):
    u = _me_row(request)
    b = await body(request)
    _, origins = _rp(request)
    cred = b.get("credential") if isinstance(b.get("credential"), dict) else {}
    try:
        out = await asyncio.to_thread(ctx.auth.mfa.register, u["id"], str(b.get("cid", "")), cred, str(b.get("name", "")), origins)
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mfa_passkey_added", u["username"], out["name"], ip_of(request))
    if out.get("recovery"):                            # the first second factor: other logins end
        out["sessions_ended"] = _end_other_sessions(request, u["id"])
    _sec_notify(u["id"], "passkey_added", out["name"], ip_of(request))
    return out


@app.post("/api/account/passkeys/{kid}")
async def account_passkey_change(request: Request, kid: str):
    u = _me_row(request)
    b = await body(request)
    try:
        if b.get("delete"):
            _check_pw(request, u, b.get("password"))
            ctx.auth.mfa.passkey_delete(u["id"], kid)
            ctx.auth.audit("mfa_passkey_removed", u["username"], kid[:12], ip_of(request))
            _sec_notify(u["id"], "passkey_removed", ip=ip_of(request))
            _mail_users_changed()
        else:
            ctx.auth.mfa.passkey_rename(u["id"], kid, str(b.get("name", "")))
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))
    return {"ok": True}


@app.post("/api/account/app-passwords")
async def account_app_password(request: Request):
    u = _me_row(request)
    b = await body(request)
    _need_recent(request, u, b)                        # 2.58: an app password opens the mailbox – password first
    try:
        out = ctx.auth.mfa.app_password_new(u["id"], str(b.get("name", "")))
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("mail_app_password", u["username"], out["name"], ip_of(request))
    _sec_notify(u["id"], "app_password", out["name"], ip_of(request))
    _mail_users_changed()
    return out


@app.delete("/api/account/app-passwords/{pid}")
async def account_app_password_delete(request: Request, pid: int):
    u = _me_row(request)
    try:
        ctx.auth.mfa.app_password_delete(u["id"], pid)
    except fmfa.MFAError as e:
        raise HTTPError(404, str(e))
    _DAV_AUTH.clear()
    _mail_users_changed()
    return {"ok": True}


@app.delete("/api/account/oauth/{gid}")
async def account_oauth_revoke(request: Request, gid: int):
    u = _me_row(request)
    if not fmoauth.revoke_user_grant(ctx.db, u["id"], gid):
        raise HTTPError(404, "Unknown connection.")
    _DAV_AUTH.clear()                                  # 2.58: also a token cached as password ends now
    ctx.auth.audit("mail_oauth_revoked", u["username"], str(gid), ip_of(request))
    return {"ok": True}


@app.post("/api/account/mail-password")
async def account_mail_password(request: Request):
    """Lock (or unlock) the normal password for mail programs – then only app passwords and OAuth work there."""
    u = _me_row(request)
    b = await body(request)
    off = bool(b.get("off"))
    if not off:
        _check_pw(request, u, b.get("password"))
    try:
        ctx.auth.mfa.set_mail_pw_off(u["id"], off)
    except fmfa.MFAError as e:
        raise HTTPError(400, str(e))
    _DAV_AUTH.clear()
    ctx.auth.audit("mail_password_locked" if off else "mail_password_unlocked", u["username"], "", ip_of(request))
    _sec_notify(u["id"], "mail_pw_locked" if off else "mail_pw_unlocked", ip=ip_of(request))
    _mail_users_changed()
    return {"ok": True}


def _mfa_target(request: Request, uid: int):
    """2.60: admin action on the login of a user – admins only touch plain users (and themselves), the superadmin everybody."""
    a = need_admin(request)
    row = ctx.db.q("SELECT * FROM users WHERE id = ?", (uid,))
    if not row:
        raise HTTPError(404, "Unknown user.")
    if row[0]["role"] == "superadmin" and a["role"] != "superadmin" or row[0]["role"] == "admin" and a["role"] != "superadmin" and uid != a["id"]:
        raise HTTPError(403, "Only the superadmin resets admins.")
    return a, row


@app.post("/api/admin/users/{uid}/mfa-reset")
async def admin_mfa_reset(request: Request, uid: int):
    """The user lost phone and keys: two-factor login off, the password alone works again."""
    a, row = _mfa_target(request, uid)
    ctx.auth.mfa.reset(uid)                            # factors, recovery codes, passkeys, app passwords
    n = fmoauth.revoke_user_all(ctx.db, uid)           # 2.58: and every OAuth connection – the lost phone had them
    ctx.db.x("DELETE FROM sessions WHERE user_id = ?", (uid,))
    _DAV_AUTH.clear()
    ctx.auth.audit("mfa_reset", a["username"], f"{row[0]['username']} ({n} OAuth)", ip_of(request))
    _sec_notify(uid, "mfa_reset", a["username"], ip_of(request))
    _mail_users_changed()
    return {"ok": True}


# ---------------------------------------------------------------- 🛡️ 2.60: Admin → 2FA & Anmeldung
_MFA_EVENTS = ("login_2fa_failed", "login_2fa_locked", "mfa_totp_on", "mfa_totp_off", "mfa_passkey_added", "mfa_passkey_removed",
               "mfa_recovery_new", "mfa_reset", "mail_password_locked", "mail_password_unlocked", "mfa_admin_passkey_removed",
               "mfa_admin_app_password_removed", "mfa_admin_oauth_removed", "mfa_admin_unlocked", "mfa_admin_mail_pw_unlocked",
               "mfa_admin_sessions_ended")


@app.get("/api/admin/mfa")
async def admin_mfa(request: Request):
    """Overview: who uses which second factor, passkeys, app passwords, OAuth connections, logins – and the recent events.
    Two-factor login stays voluntary; the rule *Two-factor login required* is off unless an admin switches it on."""
    a = need_admin(request)
    now = time.time()
    sess: Dict[int, Dict[str, Any]] = {}
    for r in ctx.db.q("SELECT user_id, COUNT(*) AS n, MAX(created_at) AS last FROM sessions WHERE expires_at > ? GROUP BY user_id", (now,)):
        sess[r["user_id"]] = {"n": r["n"], "last": r["last"]}
    users = []
    for u in ctx.auth.users():
        uid = u["id"]
        st = ctx.auth.mfa.status(uid)
        manage = not (u["role"] == "superadmin" and a["role"] != "superadmin" or u["role"] == "admin" and a["role"] != "superadmin" and uid != a["id"])
        users.append({"id": uid, "username": u["username"], "display_name": u.get("display_name") or "", "role": u["role"],
                      "disabled": bool(u.get("disabled")), "last_login": u.get("last_login"),
                      "totp": st["totp"], "active": st["active"], "recovery_left": st["recovery_left"], "mail_pw_off": st["mail_pw_off"],
                      "passkeys": [{k: p[k] for k in ("id", "name", "created_at", "last_used", "passkey", "synced")} for p in st["passkeys"]],
                      "app_passwords": [{k: p[k] for k in ("id", "name", "hint", "created_at", "last_used", "last_proto")} for p in st["app_passwords"]],
                      "oauth": fmoauth.grants(ctx.db, uid), "code_locked": ctx.auth.mfa.code_locked(uid),
                      "sessions": sess.get(uid, {}).get("n", 0), "missing": _mfa_missing(u), "manage": manage})
    n = len(users)
    on = sum(1 for u in users if u["active"])
    admins = [u for u in users if u["role"] in ADMIN_ROLES]
    stats = {"users": n, "active": on, "percent": round(100 * on / n) if n else 0, "totp": sum(1 for u in users if u["totp"]),
             "passkeys": sum(len(u["passkeys"]) for u in users), "app_passwords": sum(len(u["app_passwords"]) for u in users),
             "oauth": sum(len(u["oauth"]) for u in users), "admins": len(admins), "admins_active": sum(1 for u in admins if u["active"]),
             "locked": sum(1 for u in users if u["code_locked"]), "low_recovery": sum(1 for u in users if u["active"] and u["recovery_left"] < 3)}
    marks = ",".join("?" * len(_MFA_EVENTS))
    events = [dict(r) for r in ctx.db.q(f"SELECT * FROM audit WHERE action IN ({marks}) ORDER BY id DESC LIMIT 100", _MFA_EVENTS)]
    return {"policy": ctx.settings.get("auth.mfa_required") or "off", "notify": bool(ctx.settings.get("auth.notify")),
            "stats": stats, "users": users, "events": events}


@app.delete("/api/admin/users/{uid}/passkeys/{kid}")
async def admin_mfa_passkey(request: Request, uid: int, kid: str):
    a, row = _mfa_target(request, uid)
    try:
        ctx.auth.mfa.passkey_delete(uid, kid)
    except fmfa.MFAError as e:
        raise HTTPError(404, str(e))
    _DAV_AUTH.clear()
    ctx.auth.audit("mfa_admin_passkey_removed", a["username"], f"{row[0]['username']}: {kid[:12]}", ip_of(request))
    _sec_notify(uid, "admin_changed", f"{a['username']}: Passkey entfernt", ip_of(request))
    _mail_users_changed()                              # the last key gone → the password works for mail programs again
    return {"ok": True}


@app.delete("/api/admin/users/{uid}/app-passwords/{pid}")
async def admin_mfa_app_password(request: Request, uid: int, pid: int):
    a, row = _mfa_target(request, uid)
    try:
        ctx.auth.mfa.app_password_delete(uid, pid)
    except fmfa.MFAError as e:
        raise HTTPError(404, str(e))
    _DAV_AUTH.clear()
    ctx.auth.audit("mfa_admin_app_password_removed", a["username"], f"{row[0]['username']}: {pid}", ip_of(request))
    _sec_notify(uid, "admin_changed", f"{a['username']}: App-Passwort gelöscht", ip_of(request))
    _mail_users_changed()
    return {"ok": True}


@app.delete("/api/admin/users/{uid}/oauth/{gid}")
async def admin_mfa_oauth(request: Request, uid: int, gid: int):
    a, row = _mfa_target(request, uid)
    if not fmoauth.revoke_user_grant(ctx.db, uid, gid):
        raise HTTPError(404, "Unknown connection.")
    _DAV_AUTH.clear()
    ctx.auth.audit("mfa_admin_oauth_removed", a["username"], f"{row[0]['username']}: {gid}", ip_of(request))
    _sec_notify(uid, "admin_changed", f"{a['username']}: OAuth-Verbindung beendet", ip_of(request))
    return {"ok": True}


@app.post("/api/admin/users/{uid}/mfa-unlock")
async def admin_mfa_unlock(request: Request, uid: int):
    """Codes locked after many wrong ones – the admin knows it was the user: unlock now instead of in 15 minutes."""
    a, row = _mfa_target(request, uid)
    ctx.auth.mfa.code_unlock(uid)
    ctx.auth.audit("mfa_admin_unlocked", a["username"], row[0]["username"], ip_of(request))
    return {"ok": True}


@app.post("/api/admin/users/{uid}/mail-pw-unlock")
async def admin_mfa_mail_pw(request: Request, uid: int):
    """The password works again for mail programs (the user locked it and has no app password at hand)."""
    a, row = _mfa_target(request, uid)
    ctx.auth.mfa.set_mail_pw_off(uid, False)
    _DAV_AUTH.clear()
    ctx.auth.audit("mfa_admin_mail_pw_unlocked", a["username"], row[0]["username"], ip_of(request))
    _sec_notify(uid, "mail_pw_unlocked", ip=ip_of(request))
    _mail_users_changed()
    return {"ok": True}


@app.delete("/api/admin/users/{uid}/sessions")
async def admin_mfa_sessions(request: Request, uid: int):
    """Sign the user out everywhere (not the admin's own current login)."""
    a, row = _mfa_target(request, uid)
    n = _end_other_sessions(request, uid)
    ctx.auth.audit("mfa_admin_sessions_ended", a["username"], f"{row[0]['username']} ({n})", ip_of(request))
    return {"ok": True, "ended": n}


# ---------------------------------------------------------------- 2.58: confirm with the password, own logins
@app.post("/api/account/confirm")
async def account_confirm(request: Request):
    u = _me_row(request)
    b = await body(request)
    _check_pw(request, u, b.get("password"))
    return {"ok": True, "valid": REAUTH_TTL}


@app.get("/api/account/sessions")
async def account_sessions(request: Request):
    """Own logins (browsers) – the current one marked."""
    u = _me_row(request)
    from .auth import _th
    cur = _th(request.cookies.get(COOKIE) or "")
    rows = ctx.db.q("SELECT * FROM sessions WHERE user_id = ? AND expires_at > ? ORDER BY created_at DESC", (u["id"], time.time()))
    return {"sessions": [{"id": r["token_hash"][:12], "created_at": r["created_at"], "expires_at": r["expires_at"], "ip": r["ip"],
                          "user_agent": r["user_agent"], "current": r["token_hash"] == cur} for r in rows]}


@app.delete("/api/account/sessions/{sid}")
async def account_session_end(request: Request, sid: str):
    u = _me_row(request)
    if sid == "others":
        n = _end_other_sessions(request, u["id"])
    else:
        if not re.fullmatch(r"[0-9a-f]{12}", sid):
            raise HTTPError(404, "Unknown login.")
        n = ctx.db.x("DELETE FROM sessions WHERE user_id = ? AND substr(token_hash, 1, 12) = ?", (u["id"], sid)).rowcount
    ctx.auth.audit("sessions_ended", u["username"], str(n), ip_of(request))
    return {"ok": True, "ended": n}


# ---------------------------------------------------------------- 🔐 2.57: OAuth for N8 Mail (mailoauth.py)
_moauth_pending: Dict[str, Dict[str, Any]] = {}
MAIL_OAUTH_CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'self'; connect-src 'self'; img-src 'self'; "
                  "frame-ancestors 'none'; base-uri 'none'; form-action 'self' http://localhost:* http://127.0.0.1:* https: *")


def _moauth_guard(request: Request, what: str, per: int, window: float) -> str:
    s = ctx.settings.all()
    if not s.get("mail.enabled") or not s.get("mail.oauth", True):
        raise HTTPError(404, "OAuth for N8 Mail is switched off.")
    ip, https, local = _mcp_net(request)
    if not https and not local:
        raise HTTPError(403, "Only over HTTPS.")
    now, key = time.time(), f"m{what}|{ip}"
    hits = [t for t in _oauth_rate.get(key, []) if now - t < window]
    if len(hits) >= per:
        raise HTTPError(429, "Too many requests – please wait a little.")
    _oauth_rate[key] = hits + [now]
    return ip


def _moauth_html(text: str, status: int = 200) -> Response:
    return Response(text, status_code=status, media_type="text/html; charset=utf-8",
                    headers={"Content-Security-Policy": MAIL_OAUTH_CSP, "X-Frame-Options": "DENY", "Cache-Control": "no-store",
                             "Referrer-Policy": "no-referrer"})


@app.get("/.well-known/oauth-authorization-server/oauth/mail")
@app.get("/oauth/mail/.well-known/oauth-authorization-server")
@app.get("/oauth/mail/.well-known/openid-configuration")
async def mail_oauth_meta(request: Request):
    _moauth_guard(request, "meta", 120, 60)
    return _oauth_json(fmoauth.server_metadata(_portal_base(request)))


@app.post("/oauth/mail/register")
async def mail_oauth_register(request: Request):
    ip = _moauth_guard(request, "register", 10, 3600)
    try:
        b = json.loads((await request.body())[:20000] or b"{}")
        if not isinstance(b, dict):
            raise ValueError
        out = await asyncio.to_thread(fmoauth.register, ctx.db, b, ip)
    except ValueError:
        return _oauth_json({"error": "invalid_client_metadata", "error_description": "JSON expected"}, 400)
    except foauth.OAuthError as e:
        return _oauth_json(e.body(), e.status)
    ctx.auth.audit("mail_oauth_client", out["client_name"], out["client_id"][:12], ip)
    return _oauth_json(out, 201)


def _moauth_page(request: Request, rid: str, error: str = "", need_code: bool = False, status: int = 200) -> Response:
    p = _moauth_pending[rid]
    u = user_of(request)
    return _moauth_html(fmoauth.consent(p["req"], rid, p["csrf"], fmoauth.issuer(_portal_base(request)), u,
                                        _mail_address(u) if u else "", error, need_code), status)


@app.get("/oauth/mail/authorize")
async def mail_oauth_authorize(request: Request):
    _moauth_guard(request, "authorize", 30, 600)
    iss = fmoauth.issuer(_portal_base(request))
    q = {k: v for k, v in request.query_params.items()}
    try:
        req = await asyncio.to_thread(fmoauth.check_request, ctx.db, q)
    except foauth.OAuthError as e:
        if e.status == 302:
            return RedirectResponse(fmoauth.error_redirect({"redirect_uri": q.get("redirect_uri", ""), "state": q.get("state", "")},
                                                           e.error, e.desc, iss), 302)
        return _moauth_html(fmoauth.message("Anmeldung nicht möglich", e.desc), 400)
    now = time.time()
    for k in [k for k, v in _moauth_pending.items() if now - v["ts"] > 600]:
        _moauth_pending.pop(k, None)
    while len(_moauth_pending) > 300:                  # 2.58: the oldest go – a flood no longer drops every open login
        _moauth_pending.pop(next(iter(_moauth_pending)))
    rid = secrets.token_urlsafe(18)
    _moauth_pending[rid] = {"req": req, "csrf": secrets.token_urlsafe(24), "ts": now}
    return _moauth_page(request, rid)


@app.post("/oauth/mail/authorize")
async def mail_oauth_allow(request: Request):
    ip = _moauth_guard(request, "allow", 30, 600)
    iss = fmoauth.issuer(_portal_base(request))
    from urllib.parse import parse_qs
    f = parse_qs((await request.body())[:20000].decode("utf-8", "replace"), keep_blank_values=True)
    one = lambda k: (f.get(k) or [""])[0]  # noqa: E731
    rid = one("rid")
    p = _moauth_pending.get(rid)
    if not p or not secrets.compare_digest(p["csrf"], one("csrf")) or time.time() - p["ts"] > 600:
        return _moauth_html(fmoauth.message("Abgelaufen", "Die Anfrage ist abgelaufen – bitte im Mailprogramm noch einmal anmelden."), 400)
    req = p["req"]
    if one("action") != "allow":
        _moauth_pending.pop(rid, None)
        return RedirectResponse(fmoauth.error_redirect(req, "access_denied", "The user did not allow it.", iss), 302)
    u = user_of(request)
    if not u:
        name = one("username")[:64]
        if not LOGIN_GUARD.allowed(ip, name):
            return _moauth_page(request, rid, "Zu viele Fehlversuche – bitte 15 Minuten warten.", status=429)
        try:
            r = await asyncio.to_thread(ctx.auth.login, name, one("password"), ip, request.headers.get("user-agent", ""), 0.05,
                                        one("code").strip() or None)
        except AuthError as e:
            LOGIN_GUARD.failed(ip, name)
            await asyncio.sleep(0.6)
            return _moauth_page(request, rid, str(e), need_code="code" in str(e).lower(), status=401)
        if r.get("mfa"):
            return _moauth_page(request, rid, "Bitte zusätzlich den Code deiner Authenticator-App eingeben (oder Passkey nutzen).",
                                need_code=True, status=401)
        LOGIN_GUARD.ok(ip, name)
        ctx.auth.logout(r["token"])                       # only the check – no dashboard session from this page
        u = r["user"]
    try:
        days = int(one("days") or 365)
    except ValueError:
        days = 365
    _moauth_pending.pop(rid, None)
    url = await asyncio.to_thread(fmoauth.issue_code, ctx.db, req, u["id"], days, iss)
    ctx.auth.audit("mail_oauth_granted", u["username"], req["client_name"][:60], ip)
    _sec_notify(u["id"], "oauth_granted", req["client_name"][:60], ip)
    return RedirectResponse(url, 302)


@app.post("/oauth/mail/token")
async def mail_oauth_token(request: Request):
    ip = _moauth_guard(request, "token", 60, 60)
    from urllib.parse import parse_qs
    f = {k: v[0] for k, v in parse_qs((await request.body())[:20000].decode("utf-8", "replace")).items()}
    try:
        out = await asyncio.to_thread(fmoauth.token, ctx.db, f)
    except foauth.OAuthError as e:
        ctx.auth.audit("mail_oauth_refused", f.get("grant_type", "")[:30], e.desc[:120], ip)
        return _oauth_json(e.body(), 400 if e.status == 302 else e.status)
    return _oauth_json(out)


@app.post("/oauth/mail/revoke")
async def mail_oauth_revoke(request: Request):
    _moauth_guard(request, "revoke", 60, 60)
    from urllib.parse import parse_qs
    f = parse_qs((await request.body())[:20000].decode("utf-8", "replace"))
    await asyncio.to_thread(fmoauth.revoke_token, ctx.db, (f.get("token") or [""])[0])
    return _oauth_json({})


def mail_introspect(token: str, user: str = "") -> Dict[str, Any]:
    """RFC 7662 for Dovecot (XOAUTH2 / OAUTHBEARER): token → active + the mailbox address."""
    a = fmoauth.access_user(ctx.db, token, "imap")
    if not a or not ctx.settings.get("mail.oauth"):
        return {"active": False}
    rows = ctx.db.q("SELECT * FROM users WHERE id = ?", (a["uid"],))
    addr = _mail_address(dict(rows[0])) if rows else ""
    if not addr:
        return {"active": False}
    return {"active": True, "username": addr.lower(), "sub": a["username"], "scope": "mail", "client_id": a["client_id"],
            "exp": a["exp"], "token_type": "Bearer"}


def _build_mailauth_app():
    """Only on 127.0.0.1 (FRNADN_MAILAUTH_PORT, default 8024): Dovecot checks OAuth tokens here."""
    from starlette.applications import Starlette
    from starlette.routing import Route

    async def introspect(request: Request):
        tok = ""
        h = request.headers.get("authorization", "")
        if h[:7].lower() == "bearer ":
            tok = h[7:].strip()
        if request.method == "POST":
            from urllib.parse import parse_qs
            f = parse_qs((await request.body())[:8000].decode("utf-8", "replace"))
            tok = (f.get("token") or [tok])[0]
        tok = tok or request.query_params.get("token", "")
        return JSONResponse(await asyncio.to_thread(mail_introspect, tok), headers={"Cache-Control": "no-store"})
    return Starlette(routes=[Route("/introspect", introspect, methods=["GET", "POST"])])


mailauth_app = _build_mailauth_app()


# ---------------------------------------------------------------- admin: settings
@app.get("/api/admin/settings")
async def get_settings(request: Request):
    need_admin(request)
    return {"sections": ctx.settings.describe(), "restart_needed": ctx.restart_needed, "server": ctx.server.state(),
            "jar": ctx.java.jar_version(), "jar_path": str(FRN_JAR), "home": str(FRN_HOME)}


def config_changed(u, request: Request, what: str) -> None:
    """Write the files of the FRN server; it uses them after a restart."""
    if ctx.java.write_config():
        ctx.restart_needed = True
    ctx.live.config_changed(f"{u['username']}: {what}")


@app.post("/api/admin/settings")
async def save_settings(request: Request):
    u = need_admin(request)
    b = await body(request)
    changes = b.get("changes") or {}
    if not isinstance(changes, dict):
        raise HTTPError(400, "Invalid request.")
    if "frn.default_room" in changes and changes["frn.default_room"] and \
            changes["frn.default_room"] not in [r["name"] for r in ctx.store.rooms()]:
        raise HTTPError(400, "Default room: this room does not exist.")
    if "sysman.email" in changes and ctx.settings.get("cluster.role") in ("master", "backup"):
        new = str(changes.get("sysman.email") or "").strip().lower()
        tag = hashlib.sha256(new.encode()).hexdigest()[:16] if new else ""
        sa = changes.get("frn.standalone", ctx.settings.get("frn.standalone"))
        if account_conflict(tag, bool(sa) if not isinstance(sa, str) else sa.lower() in ("1", "true", "on", "yes")):
            other = "backup" if ctx.settings.get("cluster.role") == "master" else "master"
            raise HTTPError(400, f"This FRN account is already used by the {other} – every server needs its own FRN account "
                                 f"(📧 FRN password {other.capitalize()} / Backup).")
    changed = ctx.settings.update(changes, u["username"])
    portal_poke()                                  # ⚡ 2.59: e.g. widgets left/right, live box on/off
    keys = [f.key for f in changed]
    if "dashboard.public" in keys and not ctx.settings.get("dashboard.public"):
        await close_anonymous_sockets()            # 🛡️ 2.79: public view off – anonymous viewers are cut off at once
    if any(k.startswith("https.") for k in keys):
        ctx.dashboard_restart_needed = True
    if keys:
        ctx.auth.audit("settings_changed", u["username"], ", ".join(k for k in keys), ip_of(request))
        ctx.live.chat_mode = ctx.settings.get("dashboard.chat")
        if any(k.startswith(("frn.", "sysman.", "cluster.")) for k in keys):
            config_changed(u, request, "settings " + ", ".join(keys))
        if any(k in keys for k in ("sysman.email", "frn.standalone", "cluster.role")):
            await account_guard("settings")
        if "cluster.peer_url" in keys or "cluster.role" in keys:
            p = partner_link()
            if p:
                ctx.tasks.append(asyncio.create_task(asyncio.to_thread(siteicons.refresh_many, ctx.db, [p["url"]])))
            await push({"type": "links"})
        refresh_sockets()
        await push({"type": "info"})
        await push({"type": "rooms"})
    return {"changed": keys, "restart_needed": ctx.restart_needed, "dashboard_restart_needed": ctx.dashboard_restart_needed}


# Request an FRN password from the SystemManager ("Get Password" of the FRN client) – e.g. for an own account of this server
@app.get("/api/admin/frn-password")
async def frn_password_defaults(request: Request):
    need_admin(request)
    g = ctx.settings.get
    which = request.query_params.get("for", "")        # Master & Backup: an own FRN account for each server
    tag = {"master": " Master", "backup": " Backup"}.get(which, "")
    title = (g("dashboard.title") or "FRN server")
    return {"host": g("sysman.host") or "sysman.freeradionetwork.de", "callsign": g("frn.owner_callsign") or "",
            "name": ((g("frn.owner_name") or "") + tag).strip(), "email": g("sysman.email") or "", "band": "PC Only",
            "description": (title + (" – Backup" if which == "backup" else ""))[:60], "country": "Germany", "city": "",
            "for": which, "own": which in ("", g("cluster.role"))}


@app.post("/api/admin/frn-password")
async def frn_password_request(request: Request):
    u = need_admin(request)
    b = await body(request)
    host = ctx.settings.get("sysman.host") or "sysman.freeradionetwork.de"
    try:
        r = await asyncio.to_thread(fsysman.register, host, b)
    except fsysman.SysmanError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("frn_password_request", u["username"], f"{r['account']} <{r['email']}> → {r['code']}", ip_of(request))
    if r["ok"] and b.get("use_email") and not ctx.settings.get("sysman.email"):
        ctx.settings.update({"sysman.email": r["email"]}, u["username"])
    return r


# ---------------------------------------------------------------- Master & Backup (cluster.py)
def _cluster_set(key: str, value: Dict[str, Any]) -> None:
    ctx.db.kv_set(key, json.dumps(value, ensure_ascii=False))


def _cluster_get(key: str) -> Dict[str, Any]:
    try:
        return json.loads(ctx.db.kv_get(key) or "{}")
    except ValueError:
        return {}


_cluster_replay = cluster.Replay()


async def _cluster_peer(request: Request, roles) -> Dict[str, Any]:
    """Calls between the two servers: encrypted with the shared sync key (cluster.py), only in the right role."""
    raw = await request.body()
    if len(raw) > 1024 * 1024:
        raise HTTPError(413, "too large")
    try:
        msg = cluster.open_request(raw, ctx.settings.get("cluster.key"), request.url.path, _cluster_replay)
    except cluster.ClusterError as e:
        await asyncio.sleep(1.0)                        # slows down guessing
        raise HTTPError(403, str(e))
    if ctx.settings.get("cluster.role") not in roles:
        raise HTTPError(409, f"this server is {ctx.settings.get('cluster.role')}, not {'/'.join(roles)}")
    _remember_peer(msg.get("data") or {})
    return msg


def _cluster_answer(msg: Dict[str, Any], data: Any) -> Response:
    return Response(cluster.answer(msg, data, ctx.settings.get("cluster.key")), media_type=cluster.CTYPE)


def _account_tag() -> str:
    """Kennung des FRN-Kontos beim SystemManager (Hash der E-Mail) – zum Vergleich mit dem Partner, ohne die Adresse zu zeigen."""
    e = (ctx.settings.get("sysman.email") or "").strip().lower()
    return hashlib.sha256(e.encode()).hexdigest()[:16] if e else ""


def _me() -> Dict[str, Any]:
    """Was jeder Server bei jeder Anfrage/Antwort über sich mitschickt: Kennung seines FRN-Kontos."""
    s = ctx.settings.all()
    return {"account": _account_tag(), "standalone": bool(s["frn.standalone"]), "role": s["cluster.role"],
            # zur Anzeige im Kasten Master & Backup (nur über die verschlüsselte Verbindung, nur für Admins sichtbar)
            "email": s["sysman.email"] or "", "password_set": bool(s["sysman.password"]), "host": s["frn.address"] or "",
            "sysman": s["sysman.host"] or "", "frn_port": int(s["frn.port"] or 0)}


def _remember_peer(d: Dict[str, Any]) -> None:
    if isinstance(d, dict) and "account" in d:
        old = _cluster_get("cluster.peer_account")
        try:
            port = int(d.get("frn_port") or (d.get("frn") or {}).get("port") or old.get("frn_port") or 0)
        except (TypeError, ValueError):
            port = 0
        new = {"tag": str(d.get("account") or ""), "standalone": bool(d.get("standalone")),
               "email": str(d.get("email") or "")[:200], "password_set": bool(d.get("password_set")),
               "host": str(d.get("host") or "")[:200], "role": str(d.get("role") or ""), "frn_port": port, "time": time.time()}
        _cluster_set("cluster.peer_account", new)
        if (old.get("host"), old.get("frn_port")) != (new["host"], new["frn_port"]):
            # the FRN address of the partner is what every client gets at login (BN/BP) – write it, restart when it fits
            try:
                if ctx.java.write_config():
                    ctx.restart_needed = True
            except OSError as e:
                log.error("cannot write the FRN server configuration: %s", e)


def pushed_backup() -> Dict[str, Any]:
    """What the FRN server gives every client at login as its backup server (BN/BP in the login answer)."""
    s = with_peer(ctx.settings)
    if s["frn.backup_host"] and s["frn.backup_port"]:
        return {"host": s["frn.backup_host"], "port": int(s["frn.backup_port"]), "source": "manual"}
    if s["cluster.role"] in ("master", "backup"):
        host = s["cluster.peer_frn_host"] or cluster.peer_host(s["cluster.peer_url"])
        if host:
            return {"host": host, "port": int(s["frn.backup_port"] or s["cluster.peer_frn_port"] or s["frn.port"]),
                    "source": "partner" if s["cluster.peer_frn_host"] else "dashboard"}
    return {"host": "", "port": 0, "source": ""}


def account_conflict(tag: Optional[str] = None, standalone: Optional[bool] = None) -> bool:
    """Master und Backup mit demselben FRN-Konto beim SystemManager? (Dann darf nur der Master sein FRN-Server laufen.)"""
    s = ctx.settings.all()
    if s["cluster.role"] not in ("master", "backup"):
        return False
    tag = _account_tag() if tag is None else tag
    standalone = s["frn.standalone"] if standalone is None else standalone
    p = _cluster_get("cluster.peer_account")
    return bool(tag) and not standalone and bool(p.get("tag")) and not p.get("standalone") and p["tag"] == tag


async def account_guard(where: str) -> None:
    """Backup: hat es dasselbe FRN-Konto wie der Master, wird sein FRN-Server gestoppt und bleibt gesperrt (auch für den
    Keep-Alive), bis ein eigenes Konto eingetragen ist – sonst nimmt er dem Master die Anmeldung beim SystemManager weg.
    Ist das Konto wieder verschieden, gibt die Sperre den FRN-Server frei und startet ihn."""
    guard = _cluster_get("cluster.guard")
    if ctx.settings.get("cluster.role") == "backup" and account_conflict():
        if not guard:
            _cluster_set("cluster.guard", {"since": time.time(), "where": where})
            ctx.auth.audit("cluster_guard", where, "same FRN account as the master – FRN server stopped and locked", "")
            log.warning("Master & Backup: dasselbe FRN-Konto wie der Master – FRN-Server gestoppt und gesperrt (%s)", where)
        st = await ctx.java.status()
        if st.get("active") in ("active", "activating", "reloading"):
            ctx.n8._hold("frn-server.service", "stop")
            await ctx.java.control("stop")
            await ctx.server.poll_service()
    elif guard:
        ctx.db.x("DELETE FROM kv WHERE key='cluster.guard'")
        ctx.auth.audit("cluster_guard", where, "own FRN account – lock released, FRN server started", "")
        if ctx.settings.get("cluster.role") == "backup" or not account_conflict():
            ctx.n8._hold("frn-server.service", "start")
            await ctx.java.control("start")


def _frn_running() -> bool:
    st = ctx.server.state()
    return st["running"] or (DEMO and st["service"] == "active")       # demo: no Java process listens


def _frn_state() -> Dict[str, Any]:
    st = ctx.server.state()
    return {"running": _frn_running(), "clients": st["clients"], "address": ctx.settings.get("frn.address"),
            "port": ctx.settings.get("frn.port"), "since": st.get("started"), "on_air": _on_air(),
            "returning": bool(_cluster_get("cluster.return_pending"))}


def _on_air() -> bool:
    """Is somebody transmitting on this server right now?"""
    try:
        return any(r.talker for r in ctx.server.rooms.values())
    except AttributeError:
        return False


@app.post("/api/cluster/hello")
async def cluster_hello(request: Request):
    msg = await _cluster_peer(request, ("master", "backup"))
    return _cluster_answer(msg, {"ok": True, "role": ctx.settings.get("cluster.role"), "version": __version__,
            "title": ctx.settings.get("dashboard.title"), "frn": _frn_state(), "time": time.time(),
            "maintenance": bool(_cluster_get("cluster.maintenance")), "last": _cluster_get("cluster.last"),
            "callsigns": _online_callsigns(), "mail": await asyncio.to_thread(_mail_alive),
            "standby": _cluster_get("cluster.standby_state"), "forward": _forward_brief(), **_me()})


def _online_callsigns() -> List[str]:
    """Callsigns connected here – for the station window of the partner (only over the encrypted connection)."""
    try:
        return sorted({c.callsign.upper() for r in ctx.server.rooms.values() for c in r.clients if c.callsign})
    except AttributeError:
        return []


@app.get("/api/admin/cluster/where")
async def cluster_where(call: str, request: Request):
    """Station window: is this station on the MAIN (master) or on the BACKUP right now?"""
    need_admin(request)
    s = ctx.settings.all()
    call = call.strip().upper()
    role = s["cluster.role"]
    out: Dict[str, Any] = {"role": role, "here": call in _online_callsigns(), "peer": None, "on": None,
                           "maintenance": bool(_cluster_get("cluster.maintenance")), "error": ""}
    if role in ("master", "backup") and s["cluster.peer_url"] and s["cluster.key"]:
        try:
            h = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/hello", s["cluster.key"], "POST", _me(), 6)
            _remember_peer(h)
            out["peer"] = call in (h.get("callsigns") or [])
            out["maintenance"] = out["maintenance"] or bool(h.get("maintenance"))
            out["peer_frn"] = h.get("frn") or {}
        except cluster.ClusterError as e:
            out["error"] = str(e)
    other = "backup" if role == "master" else "master"
    out["on"] = role if out["here"] else other if out["peer"] else None
    return out


@app.post("/api/cluster/export")
async def cluster_export(request: Request):
    msg = await _cluster_peer(request, ("master",))
    errors = ctx.acls.sync_from_files()                 # moderators may have changed lists in the FRN client
    d = msg.get("data") or {}
    have = d.get("have") if isinstance(d.get("have"), dict) else None
    since = float(d["since"]) if isinstance(d.get("since"), (int, float)) else None
    data = await asyncio.to_thread(cluster.export, ctx.db, ctx.settings, FRN_HOME / "acl", ctx.settings.get("dashboard.title"),
                                   ctx.store, DATA, have, since)
    _cluster_set("cluster.last_export", {"time": time.time(), "ip": ip_of(request), "hash": data["hash"][:12]})
    data.update(_me())
    if errors:
        data["warnings"] = errors
    return await asyncio.to_thread(_cluster_answer, msg, data)


@app.post("/api/cluster/item")
async def cluster_item(request: Request):
    """2.54: the backup fetches a file (calendars, logo …) or a download file of the master, in pieces of 8 MB."""
    msg = await _cluster_peer(request, ("master",))
    d = msg.get("data") or {}
    try:
        r = await asyncio.to_thread(cluster.read_item, ctx.db, DATA, str(d.get("kind") or ""), str(d.get("key") or ""),
                                    int(d.get("offset") or 0))
    except (cluster.ClusterError, ValueError) as e:
        raise HTTPError(404, str(e))
    return _cluster_answer(msg, r)


@app.post("/api/cluster/pull")
async def cluster_pull_remote(request: Request):
    msg = await _cluster_peer(request, ("backup",))
    return _cluster_answer(msg, await cluster_pull("master"))


@app.post("/api/cluster/handback")
async def cluster_handback(request: Request):
    """End of the maintenance on the master: restart the own FRN server – the stations go back to the master
    (it is their backup address here)."""
    msg = await _cluster_peer(request, ("backup",))
    r = await send_back("master (handback)", ip_of(request))
    return _cluster_answer(msg, {"ok": r["ok"], "restarted": r["stopped"], "clients": r["clients"], **r})


@app.post("/api/cluster/return")
async def cluster_return_remote(request: Request):
    """The master asks: send the stations that are here back to it (stop – pause – start)."""
    msg = await _cluster_peer(request, ("backup",))
    d = msg.get("data") or {}
    return _cluster_answer(msg, await send_back(f"master: {str(d.get('by') or '')[:40]}".strip(), ip_of(request)))


@app.post("/api/cluster/update")
async def cluster_update_remote(request: Request):
    """The partner checks or installs the updates of this server (dashboard from GitHub and Java FRN server)."""
    msg = await _cluster_peer(request, ("master", "backup"))
    d = msg.get("data") or {}
    action = str(d.get("action") or "status")
    who = f"partner: {str(d.get('by') or '')[:40]}"
    if action == "run":
        res = await update_run(who, ip_of(request))
    else:
        res = await update_summary(action == "check")
    return _cluster_answer(msg, res)


async def cluster_pull(who: str) -> Dict[str, Any]:
    """Backup: fetch and take over the master's configuration. Restarts the FRN server only if it changed and no
    station is connected – otherwise the restart banner says it is pending."""
    s = ctx.settings.all()
    t0 = time.time()
    res: Dict[str, Any] = {"time": t0, "by": who, "ok": False}
    try:
        # 2.54: the backup says what it already has (hash per table) and since when it has the statistics
        have = await asyncio.to_thread(lambda: cluster.parts(cluster.content(ctx.db, ctx.settings, FRN_HOME / "acl", DATA)))
        since = _cluster_get("cluster.merge").get("time")
        ask = {**_me(), "have": have, **({"since": since} if since else {})}
        data = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/export", s["cluster.key"], "POST", ask, 120)
        _remember_peer(data)
        await account_guard("sync")

        def fetch(kind: str, name: str) -> bytes:
            return cluster.fetch_item(s["cluster.peer_url"], s["cluster.key"], kind, name)
        r = await asyncio.to_thread(cluster.apply, ctx.db, ctx.settings, ctx.store, FRN_HOME / "acl", data, "sync:master",
                                    DATA, fetch)
        _cluster_set("cluster.merge", {"time": t0, "rows": r["merged"]})
        res.update(ok=True, changed=r["changed"], counts=r["counts"], skipped=r["skipped"], master=data.get("version"),
                   hash=str(data.get("hash", ""))[:12], warnings=data.get("warnings") or [], parts=r["parts"],
                   merged=r["merged"], files=r["files"], blobs=r["blobs"])
        if any(p in r["parts"] for p in ["settings"] + ["t:" + t for t in cluster.USER_TABLES + ("mail_shared", "mail_groups", "mail_perms")]):
            _mail_users_changed()                       # mailboxes, aliases and shared mailboxes for the mail server here
        restart = "none"
        if r["changed"]:
            ctx.store.invalidate()
            ctx.server.reload_rooms()
            ctx.live.chat_mode = ctx.settings.get("dashboard.chat")
            props = ctx.java.write_config()
            if (props or r["frn_changed"]) and _cluster_get("cluster.guard"):
                restart = "locked (same FRN account as the master)"
            elif props or r["frn_changed"]:
                st = {**ctx.server.state(), "running": _frn_running()}
                if st["running"] and st["clients"] == 0:
                    ctx.n8._hold("frn-server.service", "restart")
                    await ctx.java.control("restart")
                    ctx.restart_needed, restart = False, "done"
                elif st["running"]:
                    ctx.restart_needed, restart = True, f"pending ({st['clients']} stations connected)"
                else:
                    restart = "not running"
            refresh_sockets()
            await push({"type": "info"})
            await push({"type": "rooms"})
        res["restart"] = restart
        what = ", ".join(p[2:] if p.startswith("t:") else p for p in r["parts"])[:200]
        ctx.auth.audit("cluster_sync", who, ("changed: " + what if r["changed"] else "unchanged") + f" · restart {restart}", "")
    except cluster.ClusterError as e:
        res["error"] = str(e)
    except Exception as e:  # noqa: BLE001 – a broken sync must never stop the dashboard
        log.exception("cluster sync")
        res["error"] = f"Sync failed: {e}"
    res["seconds"] = round(time.time() - t0, 1)
    _cluster_set("cluster.last", res)
    if not res["ok"]:
        log.warning("Master & Backup: %s", res.get("error"))
    return res


async def cluster_hourly() -> None:
    """Backup: fetch the configuration at every full hour (a few seconds after it)."""
    while True:
        await asyncio.sleep(max(5.0, cluster.next_full_hour() - time.time() + 7))
        s = ctx.settings.all()
        if s["cluster.role"] == "backup" and s["cluster.hourly"] and s["cluster.peer_url"] and s["cluster.key"]:
            await cluster_pull("hourly")


@app.get("/api/admin/cluster")
async def cluster_status(request: Request):
    need_admin(request)
    s = ctx.settings.all()
    out: Dict[str, Any] = {"role": s["cluster.role"], "peer_url": s["cluster.peer_url"], "key_set": bool(s["cluster.key"]),
                           "hourly": s["cluster.hourly"], "last": _cluster_get("cluster.last"),
                           "last_export": _cluster_get("cluster.last_export"), "maintenance": _cluster_get("cluster.maintenance"),
                           "next": cluster.next_full_hour() if s["cluster.role"] == "backup" and s["cluster.hourly"] else None,
                           "frn": _frn_state(), "backup_addr": s["frn.backup_host"] or cluster.peer_host(s["cluster.peer_url"]), "pushed": pushed_backup(),
                           "peer": None, "last_return": _cluster_get("cluster.last_return"),
                           "return_pending": _cluster_get("cluster.return_pending"), "auto_return": s["cluster.auto_return"],
                           "return_pause": s["cluster.return_pause"], "scope": cluster.scope(),
                           "standby": {"on": bool(s["cluster.standby"]), "redirect": bool(s["cluster.standby_redirect"]),
                                       "forward": {**ctx.forward.status(), "on": bool(s["cluster.standby_frn_forward"]),
                                                   "port": int(s["frn.port"] or 10024),
                                                   "target": ctx.forward.status()["target"] or "%s:%s" % forward_target(s)},
                                       "state": _cluster_get("cluster.standby_state"), "mail": await asyncio.to_thread(_mail_alive)}}
    if s["cluster.role"] != "off" and s["cluster.peer_url"] and s["cluster.key"]:
        try:
            out["peer"] = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/hello", s["cluster.key"], "POST", _me(), 8)
        except cluster.ClusterError as e:
            out["peer"] = {"ok": False, "error": str(e)}
        p = out["peer"] or {}
        _remember_peer(p)
        await account_guard("status")
        out["guard"] = _cluster_get("cluster.guard")
        # beide Server mit demselben FRN-Konto: der SystemManager lässt nur einen online (der andere: „wrong credentials“)
        out["same_account"] = account_conflict()
    # FRN-Konten beider Server beim SystemManager (bleiben beim Abgleich unangetastet)
    me, peer = _me(), _cluster_get("cluster.peer_account")
    own = {"email": me["email"], "password_set": me["password_set"], "standalone": me["standalone"], "host": me["host"], "self": True}
    other = {"email": peer.get("email", ""), "password_set": peer.get("password_set"), "standalone": peer.get("standalone"),
             "host": peer.get("host", ""), "time": peer.get("time")} if peer else None
    if s["cluster.role"] == "master":
        out["accounts"] = {"master": own, "backup": other}
    elif s["cluster.role"] == "backup":
        out["accounts"] = {"master": other, "backup": own}
    return out


@app.post("/api/admin/cluster/sync")
async def cluster_sync_now(request: Request):
    u = need_admin(request)
    s = ctx.settings.all()
    if s["cluster.role"] == "backup":
        return await cluster_pull(u["username"])
    if s["cluster.role"] == "master":         # the backup fetches – the master only asks it to
        try:
            r = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/pull", s["cluster.key"], "POST", _me(), 90)
        except cluster.ClusterError as e:
            r = {"ok": False, "error": str(e), "time": time.time()}
        r["via"] = "backup"
        _cluster_set("cluster.last", r)
        ctx.auth.audit("cluster_sync", u["username"], "asked the backup: " + ("ok" if r.get("ok") else r.get("error", "")), ip_of(request))
        return r
    raise HTTPError(400, "Set the role (Master or Backup) first.")


@app.post("/api/admin/cluster/key")
async def cluster_new_key(request: Request):
    u = need_admin(request)
    key = cluster.new_key()
    ctx.settings.update({"cluster.key": key}, u["username"])
    ctx.auth.audit("cluster_key", u["username"], "new sync key", ip_of(request))
    return {"key": key}


@app.post("/api/admin/cluster/maintenance")
async def cluster_maintenance(request: Request):
    """Master: hand over to the backup for maintenance (sync, then stop the own FRN server – the clients move to their
    backup address by themselves) and take back afterwards (start, then the backup sends its stations back)."""
    u = need_admin(request)
    b = await body(request)
    s = ctx.settings.all()
    if s["cluster.role"] != "master":
        raise HTTPError(400, "Only the master hands over to the backup.")
    steps: List[Dict[str, Any]] = []
    call = lambda path, timeout=30: asyncio.to_thread(cluster.call, s["cluster.peer_url"], path, s["cluster.key"],  # noqa: E731
                                                      "POST", _me(), timeout)
    if b.get("on"):
        try:
            r = await call("/api/cluster/pull", 90)
            steps.append({"step": "Configuration synced to the backup", "ok": bool(r.get("ok")), "detail": r.get("error", "")})
            _cluster_set("cluster.last", {**r, "via": "backup"})
            if not r.get("ok"):
                raise HTTPError(409, f"Sync failed – nothing switched: {r.get('error', '')}")
            try:                                     # 2.55: a backup in standby starts its FRN and mail server first
                w = await call("/api/cluster/standby_wake", 60)
                if w.get("woken"):
                    steps.append({"step": "Backup woken from standby (FRN and mail server started)", "ok": bool(w.get("ok")),
                                  "detail": w.get("detail", "")})
            except cluster.ClusterError:
                pass                                 # older backup without standby
            hello = await call("/api/cluster/hello", 10)
        except cluster.ClusterError as e:
            raise HTTPError(409, f"Backup not reachable – nothing switched: {e}")
        if not (hello.get("frn") or {}).get("running") and not b.get("force"):
            raise HTTPError(409, "The FRN server on the backup is not running – nothing switched.")
        steps.append({"step": "FRN server on the backup is running", "ok": True, "detail": ""})
        clients = ctx.server.state()["clients"]
        ctx.n8._hold("frn-server.service", "stop")      # Keep-Alive: stays stopped
        r = await ctx.java.control("stop")
        if r["rc"] != 0:
            raise HTTPError(500, f"Stopping the FRN server failed: {r['out'].strip()[:200]}")
        steps.append({"step": "FRN server here stopped – the stations switch to the backup", "ok": True, "detail": f"{clients} stations"})
        _cluster_set("cluster.maintenance", {"since": time.time(), "by": u["username"]})
        ctx.auth.audit("cluster_maintenance", u["username"], "handed over to the backup", ip_of(request))
    else:
        ctx.n8._hold("frn-server.service", "start")
        r = await ctx.java.control("start")
        if r["rc"] != 0:
            raise HTTPError(500, f"Starting the FRN server failed: {r['out'].strip()[:200]}")
        for _ in range(30):
            await asyncio.sleep(1)
            await ctx.server.poll_service()
            if _frn_running():
                break
        ok = _frn_running()
        steps.append({"step": "FRN server here started", "ok": ok, "detail": "" if ok else "not running after 30 s"})
        ctx.db.x("DELETE FROM kv WHERE key='cluster.maintenance'")
        if ok and b.get("handback", True):
            try:
                h = await call("/api/cluster/handback", 60)
                steps.append({"step": "Backup sends its stations back", "ok": bool(h.get("ok")),
                              "detail": f"{h.get('clients', 0)} stations" if h.get("restarted") else "no FRN server running there"})
            except cluster.ClusterError as e:
                steps.append({"step": "Backup sends its stations back", "ok": False, "detail": str(e)})
        ctx.auth.audit("cluster_maintenance", u["username"], "taken back from the backup", ip_of(request))
    await ctx.server.poll_service()
    return {"ok": all(x["ok"] for x in steps), "steps": steps, "maintenance": bool(b.get("on"))}


# ---------------------------------------------------------------- 💤 2.55: standby of the backup
STANDBY_FAILS = 3                 # checks (one a minute) without a working master before the backup starts its services
STANDBY_STABLE = 120              # the FRN server of the master runs at least so long before the backup goes to standby again


def _mail_alive() -> Dict[str, Any]:
    """Is the mail server of this machine switched on – and does it answer (SMTP 25, IMAPS 993)?"""
    s = ctx.settings.all()
    st = mailcfg.read_state(DATA)
    on = bool(s.get("mail.enabled") and st.get("configured"))
    if not on:
        return {"enabled": False, "running": False}
    if DEMO:
        return {"enabled": True, "running": not st.get("standby")}
    ok = True
    for port in (25, 993):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                pass
        except OSError:
            ok = False
    return {"enabled": True, "running": ok, "standby": bool(st.get("standby"))}


def _standby_off() -> bool:
    """Backup in standby right now (master fine): FRN and mail server stay off here."""
    s = ctx.settings.all()
    return s.get("cluster.role") == "backup" and bool(s.get("cluster.standby")) and \
        _cluster_get("cluster.standby_state").get("mode") == "standby"


def _standby_cache() -> None:
    s = ctx.settings.all()
    on = _standby_off() and bool(s.get("cluster.standby_redirect")) and bool(s.get("cluster.peer_url"))
    _STANDBY["mode"] = _cluster_get("cluster.standby_state").get("mode", "")
    _STANDBY["redirect"] = cluster.origin(s["cluster.peer_url"]) if on else ""


async def _standby_services(on: bool, why: str) -> List[str]:
    """Start (on) or stop the FRN server and the mail server of the backup. Returns what was done."""
    done: List[str] = []
    if on:
        n = await forward_release(why)                 # 🔀 2.61: free the FRN port first – then the own FRN server starts
        if n >= 0:
            done.append(f"FRN forwarding to the master ended ({n} station(s) disconnected)")
        if not _frn_running() and not _cluster_get("cluster.guard"):
            ctx.n8._hold("frn-server.service", "start")
            r = await ctx.java.control("start")
            done.append("FRN server started" if r["rc"] == 0 else f"FRN server does not start: {r['out'].strip()[:200]}")
        if mailcfg.read_state(DATA).get("standby"):
            r = await _mailctl("wake")
            if DEMO:
                _demo_mail_standby(False)
            done.append("mail server started" if r.get("ok") else f"mail server: {r.get('message', '')[:200]}")
    else:
        if _frn_running() and not _on_air():         # never in the middle of a transmission – the next check does it
            ctx.n8._hold("frn-server.service", "stop")
            r = await ctx.java.control("stop")
            done.append("FRN server stopped" if r["rc"] == 0 else f"FRN server does not stop: {r['out'].strip()[:200]}")
        ms = mailcfg.read_state(DATA)
        if ctx.settings.get("mail.enabled") and ms.get("configured") and not ms.get("standby"):
            r = await _mailctl("standby")
            if DEMO:
                _demo_mail_standby(True)
            done.append("mail server stopped" if r.get("ok") else f"mail server: {r.get('message', '')[:200]}")
    if done:
        log.info("Master & Backup standby (%s): %s", why, "; ".join(done))
        ctx.auth.audit("cluster_standby", "system", f"{why}: " + "; ".join(done))
    await ctx.server.poll_service()
    return done


def _demo_mail_standby(on: bool) -> None:
    st = mailcfg.read_state(DATA)
    st["standby"] = on
    try:
        (DATA / "mail").mkdir(parents=True, exist_ok=True)
        (DATA / "mail" / "state.json").write_text(json.dumps(st))
    except OSError:
        pass


def standby_decide(hello: Dict[str, Any], fails: int, need_since: float = STANDBY_STABLE) -> Tuple[str, int, str]:
    """Pure decision of the watchdog: (mode, fails, reason). mode = standby | active | "" (keep as it is)."""
    why = None
    if hello.get("ok") is False:
        why = f"master not reachable: {hello.get('error', '')}"
    elif hello.get("maintenance"):
        return "active", 0, "the master is in maintenance (handed over to the backup)"
    else:
        f = hello.get("frn") or {}
        m = hello.get("mail") or {}
        if not f.get("running"):
            why = "the FRN server on the master is not running"
        elif m.get("enabled") and not m.get("running"):
            why = "the mail server on the master does not answer"
        elif need_since and f.get("since") and time.time() - float(f["since"]) < need_since:
            return "", 0, "the FRN server on the master runs only for a short time"
    if why is None:
        return "standby", 0, "master runs (FRN server" + (" and mail server" if (hello.get("mail") or {}).get("enabled") else "") + ")"
    fails += 1
    return ("active" if fails >= STANDBY_FAILS else ""), fails, why


async def standby_check(who: str = "watch") -> Dict[str, Any]:
    s = ctx.settings.all()
    old = _cluster_get("cluster.standby_state")
    if not (s["cluster.role"] == "backup" and s["cluster.peer_url"] and s["cluster.key"]):
        if old.get("mode") == "standby":              # no longer a backup: start what standby stopped
            await _standby_services(True, "no longer a backup")
        if old:
            ctx.db.x("DELETE FROM kv WHERE key='cluster.standby_state'")
        _standby_cache()
        await forward_release("no longer a backup")
        return {}
    if not s["cluster.standby"]:
        if old.get("mode") == "standby":
            await _standby_services(True, "standby switched off")
        st = {"mode": "off", "since": old.get("since") if old.get("mode") == "off" else time.time(), "checked": time.time(),
              "reason": "standby switched off – FRN and mail server run here as before", "fails": 0}
        _cluster_set("cluster.standby_state", st)
        _standby_cache()
        await forward_release("standby switched off")
        return st
    try:
        hello = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/hello", s["cluster.key"], "POST", _me(), 10)
        _remember_peer(hello)
    except cluster.ClusterError as e:
        hello = {"ok": False, "error": str(e)}
    mode, fails, why = standby_decide(hello, int(old.get("fails") or 0))
    cur = old.get("mode") or ""
    if not mode:                                       # undecided: stay as it is (first check: services run – the safe side)
        mode = cur if cur in ("standby", "active") else "active"
    done = await _standby_services(mode == "active", why)
    st = {"mode": mode, "since": old.get("since") if cur == mode else time.time(), "checked": time.time(), "reason": why,
          "fails": fails, "done": done or old.get("done", []), "by": who}
    _cluster_set("cluster.standby_state", st)
    _standby_cache()
    if mode == "standby":                              # 🔀 2.61: FRN port free → pass the stations on to the master
        await ctx.server.poll_service()
        fw = await forward_sync(why)
        if fw.get("started"):
            st["done"] = (done or []) + [f"FRN forwarding to the master on ({fw.get('target')})"]
            _cluster_set("cluster.standby_state", st)
            log.info("Master & Backup standby: FRN-Weiterleitung an (%s)", fw.get("target"))
    else:
        await forward_release(why)
    return st


async def cluster_standby_watch() -> None:
    """Backup: every minute – master fine → FRN and mail server off here (standby); master away 3 minutes or in maintenance
    → start them here. The hourly sync is not touched."""
    await asyncio.sleep(20)
    while True:
        try:
            await standby_check()
        except Exception:  # noqa: BLE001 – never stop the dashboard
            log.exception("cluster standby")
        await asyncio.sleep(60)


@app.post("/api/cluster/standby_wake")
async def cluster_standby_wake(request: Request):
    """The master hands over for maintenance: start FRN and mail server here now (before the master stops its own)."""
    msg = await _cluster_peer(request, ("backup",))
    old = _cluster_get("cluster.standby_state")
    if old.get("mode") != "standby":
        return _cluster_answer(msg, {"ok": True, "woken": False})
    done = await _standby_services(True, "maintenance of the master")
    for _ in range(30):
        if _frn_running():
            break
        await asyncio.sleep(1)
        await ctx.server.poll_service()
    _cluster_set("cluster.standby_state", {"mode": "active", "since": time.time(), "checked": time.time(), "fails": 0,
                                           "reason": "the master is in maintenance (handed over to the backup)", "done": done, "by": "master"})
    _standby_cache()
    return _cluster_answer(msg, {"ok": _frn_running(), "woken": True, "detail": "; ".join(done)})


@app.post("/api/admin/cluster/standby")
async def cluster_standby_now(request: Request):
    """Box Master & Backup: check now."""
    need_admin(request)
    return {"ok": True, "state": await standby_check("admin")}


@app.get("/standby-bypass")
async def standby_bypass(request: Request, off: int = 0):
    """Admins of the backup: work here although the backup sends everything to the master (cookie for this browser)."""
    r = RedirectResponse("/dashboard#admin/cluster", status_code=302)
    if off:
        r.delete_cookie(STANDBY_BYPASS, path="/")
    else:
        r.set_cookie(STANDBY_BYPASS, "1", max_age=7 * 86400, path="/", httponly=True, samesite="lax", secure=_sec.is_https(request))
    return r


# ---------------------------------------------------------------- 🔀 2.61: FRN stations of the backup in standby → master
def forward_target(s: Optional[Dict[str, Any]] = None) -> Tuple[str, int]:
    """Where the backup in standby sends the FRN stations: own setting → what the master reports → host of the partner."""
    s = s or ctx.settings.all()
    peer = _cluster_get("cluster.peer_account")
    host = (s.get("cluster.frn_forward_host") or "").strip() or str(peer.get("host") or "").strip() \
        or cluster.peer_host(s.get("cluster.peer_url") or "")
    port = int(s.get("cluster.frn_forward_port") or 0) or int(peer.get("frn_port") or 0) or int(s.get("frn.port") or 10024)
    return host, port


def _forward_wanted() -> bool:
    return _standby_off() and bool(ctx.settings.get("cluster.standby_frn_forward"))


async def forward_release(why: str) -> int:
    """Free the FRN port (before the own FRN server starts). Returns the stations cut off – or -1 if it was not running."""
    fw = ctx.forward
    if not fw.running:
        return -1
    n = await fw.stop(why)
    ctx.auth.audit("cluster_forward", "system", f"FRN forwarding off ({why}) · {n} station(s) disconnected", "")
    return n


async def forward_sync(why: str = "check") -> Dict[str, Any]:
    """Switch the forwarding on or off to fit the standby – called by every check of the watchdog (every minute)."""
    fw, s = ctx.forward, ctx.settings.all()
    if not _forward_wanted():
        await forward_release(why)
        fw.error = ""
        return fw.status()
    if _frn_running():
        fw.error = "the FRN server here still runs (somebody transmitting?) – the forwarding starts when it is stopped"
        return fw.status()
    host, port = forward_target(s)
    listen = int(s.get("frn.port") or 10024)
    _ips, err = await asyncio.to_thread(frnforward.check_target, host, port, listen, [s.get("frn.address") or ""])
    if err:
        await forward_release(err)
        fw.error, fw.target = err, (host, port)
        return fw.status()
    was = fw.running
    st = await fw.start(listen, host, port)
    if st["running"] and not was:
        ctx.auth.audit("cluster_forward", "system", f"FRN forwarding on: port {listen} → {host}:{port} ({why})", "")
    return {**st, "started": st["running"] and not was}


def _forward_brief() -> Dict[str, Any]:
    st = ctx.forward.status()
    return {"on": bool(ctx.settings.get("cluster.standby_frn_forward")), "running": st["running"], "target": st["target"],
            "active": st["active"], "total": st["total"], "error": st["error"]}


@app.get("/api/admin/cluster/forward")
async def cluster_forward_status(request: Request):
    """🔀 Box Master & Backup: forwarding of the FRN port with its connections (IPs only for admins)."""
    need_admin(request)
    host, port = forward_target()
    return {"ok": True, "on": bool(ctx.settings.get("cluster.standby_frn_forward")), "wanted": _forward_wanted(),
            "target_host": host, "target_port": port, "listen_port": int(ctx.settings.get("frn.port") or 10024), **ctx.forward.status()}


# ---------------------------------------------------------------- Master & Backup: stray stations back to the master
_return_task: Optional[asyncio.Task] = None


async def send_back(who: str, ip: str = "") -> Dict[str, Any]:
    """Backup: send the stations connected here back to the master. The FRN server here stops (the stations go to their
    backup address = the master), stays stopped for ``cluster.return_pause`` seconds and starts again in the background.
    While it is stopped, ``cluster.return_pending`` remembers to start it – also over a restart of the dashboard."""
    global _return_task
    st = ctx.server.state()
    clients = st["clients"]
    pause = int(ctx.settings.get("cluster.return_pause") or 20)
    base = {"ok": True, "stopped": False, "clients": clients, "pause": pause, "time": time.time(), "by": who}
    if _cluster_get("cluster.return_pending"):
        return {**base, "detail": "already sending back – the FRN server starts again shortly"}
    if _cluster_get("cluster.guard"):
        return {**base, "detail": "FRN server here locked (same FRN account as the master)"}
    if not _frn_running():
        return {**base, "detail": "FRN server here not running – no stations here"}
    if clients == 0:
        return {**base, "detail": "no stations here – nothing to send back"}
    ctx.n8._hold("frn-server.service", "stop")
    r = await ctx.java.control("stop")
    if r["rc"] != 0:
        return {**base, "ok": False, "detail": f"stopping the FRN server failed: {r['out'].strip()[:200]}"}
    start_at = time.time() + pause
    _cluster_set("cluster.return_pending", {"since": time.time(), "start_at": start_at, "by": who, "clients": clients})
    _cluster_set("cluster.last_return", {**base, "stopped": True})
    ctx.auth.audit("cluster_return", who, f"{clients} stations sent back to the master · pause {pause} s", ip)
    log.info("Master & Backup: %d Stationen zum Master geschickt (%s), FRN-Server startet in %d s", clients, who, pause)
    await ctx.server.poll_service()
    _return_task = asyncio.ensure_future(_return_restart(start_at))
    return {**base, "stopped": True, "detail": f"FRN server here stopped – starts again in {pause} s"}


async def _return_restart(start_at: float) -> None:
    """Start the FRN server of the backup again after the pause (also called at startup if it was interrupted)."""
    await asyncio.sleep(max(0.0, start_at - time.time()))
    try:
        if not _cluster_get("cluster.guard") and not _standby_off():     # 2.55: in standby the FRN server stays off
            ctx.n8._hold("frn-server.service", "start")
            r = await ctx.java.control("start")
            if r["rc"] != 0:
                log.error("Master & Backup: FRN-Server startet nach dem Zurückschicken nicht: %s", r["out"].strip()[:200])
        ctx.restart_needed = False
    finally:
        ctx.db.x("DELETE FROM kv WHERE key='cluster.return_pending'")
        await ctx.server.poll_service()


async def _master_ready(hello: Dict[str, Any], need_since: float = 0) -> Optional[str]:
    """Why the stations should NOT go to the master now – or None."""
    if hello.get("ok") is False:
        return f"master not reachable: {hello.get('error', '')}"
    if hello.get("maintenance"):
        return "the master is in maintenance (handed over to the backup) – take it back there first"
    f = hello.get("frn") or {}
    if not f.get("running"):
        return "the FRN server on the master is not running – the stations would have nowhere to go"
    if need_since and f.get("since") and time.time() - float(f["since"]) < need_since:
        return "the FRN server on the master runs only for a short time"
    return None


@app.post("/api/admin/cluster/return")
async def cluster_return(request: Request):
    """🔁 Force the stations that are on the backup back to the master – from the master or from the backup."""
    u = need_admin(request)
    b = await body(request)
    s = ctx.settings.all()
    call = lambda path, timeout=30: asyncio.to_thread(cluster.call, s["cluster.peer_url"], path, s["cluster.key"],  # noqa: E731
                                                      "POST", {**_me(), "by": u["username"]}, timeout)
    if s["cluster.role"] == "master":
        if _cluster_get("cluster.maintenance"):
            raise HTTPError(409, "Maintenance is on – use “Take back from the backup”, that brings the stations back too.")
        if not _frn_running() and not b.get("force"):
            raise HTTPError(409, "The FRN server here (master) is not running – start it first, otherwise the stations have nowhere to go.")
        try:
            r = await call("/api/cluster/return", 30)
        except cluster.ClusterError as e:
            msg = str(e)
            if "does not know" in msg:
                msg = "The backup does not know this function yet – update it first (⬆️ Updates of both servers)."
            raise HTTPError(409, msg)
    elif s["cluster.role"] == "backup":
        if not b.get("force"):
            try:
                hello = await call("/api/cluster/hello", 10)
            except cluster.ClusterError as e:
                hello = {"ok": False, "error": str(e)}
            why = await _master_ready(hello)
            if why:
                raise HTTPError(409, why[0].upper() + why[1:] + ".")
        r = await send_back(u["username"], ip_of(request))
    else:
        raise HTTPError(400, "Set the role (Master or Backup) first.")
    _cluster_set("cluster.last_return", r)
    return r


async def cluster_auto_return() -> None:
    """Backup with “send stray stations back by themselves”: every 5 minutes, see whether stations are here although the
    master is fine – then send them back. Never while somebody transmits here or the master is in maintenance."""
    while True:
        await asyncio.sleep(300)
        try:
            s = ctx.settings.all()
            if not (s["cluster.role"] == "backup" and s["cluster.auto_return"] and s["cluster.peer_url"] and s["cluster.key"]):
                continue
            st = ctx.server.state()
            if not _frn_running() or st["clients"] == 0 or _on_air() or _cluster_get("cluster.return_pending"):
                continue
            try:
                hello = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/hello", s["cluster.key"], "POST", _me(), 10)
            except cluster.ClusterError:
                continue
            _remember_peer(hello)
            if await _master_ready(hello, need_since=600):
                continue
            _cluster_set("cluster.last_return", await send_back("auto"))
        except Exception:  # noqa: BLE001 – never stop the dashboard
            log.exception("cluster auto return")


# ---------------------------------------------------------------- Master & Backup: updates of both servers
def _commit_list(gh: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"short": c.get("short"), "message": c.get("message"), "date": c.get("date")} for c in (gh.get("commits") or [])[:8]]


async def update_summary(force: bool = False) -> Dict[str, Any]:
    """Short view of check_all_updates() for the box Master & Backup – the same for this server and the partner."""
    d = await check_all_updates(force)
    gh, java = d.get("github") or {}, d.get("java") or {}
    st = ctx.n8.update_state()
    loc, latest = gh.get("local") or {}, gh.get("latest") or {}
    ji, jl = java.get("installed") or {}, java.get("latest") or {}
    return {"ok": True, "role": ctx.settings.get("cluster.role"), "version": __version__, "checked": d.get("checked"),
            "title": ctx.settings.get("dashboard.title"),
            "dashboard": {"installed": loc.get("version") or __version__, "commit": loc.get("short", ""),
                          "latest": gh.get("remote_version") or latest.get("short", ""), "latest_commit": latest.get("short", ""),
                          "update": bool(gh.get("update")), "can": bool(gh.get("can_upgrade")), "behind": gh.get("behind", 0),
                          "commits": _commit_list(gh), "error": gh.get("error", ""), "hint": gh.get("hint", "")},
            "java": {"installed": jv_txt(ji), "latest": jv_txt(jl), "update": bool(java.get("update")), "error": java.get("error", "")},
            "running": bool(st.get("running") or st.get("pending")), "result": st.get("result"), "frn": _frn_state()}


async def update_run(who: str, ip: str = "") -> Dict[str, Any]:
    """Install what is new on this server: the Java FRN server (restarts it) and the dashboard (as root via
    scripts/n8-admin.sh update --auto: fast-forward, packages, permissions, restart, check, otherwise roll back).
    On the master a Java update moves the stations to the backup – they are sent back afterwards."""
    summ = await update_summary(True)
    steps: List[Dict[str, Any]] = []
    if summ["java"]["update"]:
        try:
            r = await ctx.java.install_update()
            steps.append({"step": "Java FRN server updated", "ok": bool(r.get("ok")), "detail": jv_txt(r.get("installed"))})
            ctx.auth.audit("upgrade_java", who, jv_txt(r.get("installed")), ip)
            s = ctx.settings.all()
            if s["cluster.role"] == "master" and s["cluster.peer_url"] and s["cluster.key"] and not _cluster_get("cluster.maintenance"):
                for _ in range(30):
                    await asyncio.sleep(1)
                    await ctx.server.poll_service()
                    if _frn_running():
                        break
                if _frn_running():
                    await asyncio.sleep(5)                 # let the stations land on the backup first
                    try:
                        b = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/return", s["cluster.key"],
                                                    "POST", {**_me(), "by": who}, 30)
                        steps.append({"step": "Backup sends the stations back", "ok": bool(b.get("ok")), "detail": b.get("detail", "")})
                    except cluster.ClusterError as e:
                        steps.append({"step": "Backup sends the stations back", "ok": False, "detail": str(e)})
        except Exception as e:  # noqa: BLE001
            log.exception("java update")
            steps.append({"step": "Java FRN server updated", "ok": False, "detail": str(e)[:200]})
    if summ["dashboard"]["update"]:
        if not summ["dashboard"]["can"]:
            steps.append({"step": "Dashboard update", "ok": False, "detail": summ["dashboard"]["hint"] or summ["dashboard"]["error"]
                          or "cannot be installed from the web interface"})
        else:
            ok, msg = ctx.n8.request_update()
            steps.append({"step": "Dashboard update started – the web interface restarts", "ok": ok, "detail": msg})
            if ok:
                ctx.auth.audit("upgrade_github", who, f"{summ['dashboard']['installed']} → {summ['dashboard']['latest']}", ip)
    if not steps:
        steps.append({"step": "Everything is up to date", "ok": True, "detail": ""})
    return {"ok": all(x["ok"] for x in steps), "steps": steps, "restarting": any("restarts" in x["step"] and x["ok"] for x in steps),
            "version": __version__, "commit": summ["dashboard"]["commit"], "time": time.time()}


def jv_txt(v: Optional[Dict[str, Any]]) -> str:
    return f"{v.get('version', '')} (build {v.get('build')})" if v and v.get("build") else (v or {}).get("version", "")


@app.post("/api/admin/cluster/update")
async def cluster_update(request: Request):
    """⬆️ Updates of both servers from the box Master & Backup: server = master | backup, action = status | check | run."""
    u = need_admin(request)
    b = await body(request)
    s = ctx.settings.all()
    which, action = str(b.get("server") or ""), str(b.get("action") or "status")
    if action not in ("status", "check", "run"):
        raise HTTPError(400, "Unknown action.")
    if s["cluster.role"] not in ("master", "backup"):
        raise HTTPError(400, "Set the role (Master or Backup) first.")
    if which not in ("master", "backup"):
        raise HTTPError(400, "Unknown server.")
    if which == s["cluster.role"]:
        res = await (update_run(u["username"], ip_of(request)) if action == "run" else update_summary(action == "check"))
        res["self"] = True
        return res
    try:
        res = await asyncio.to_thread(cluster.call, s["cluster.peer_url"], "/api/cluster/update", s["cluster.key"], "POST",
                                      {**_me(), "action": action, "by": u["username"]}, 240 if action == "run" else 60)
    except cluster.ClusterError as e:
        msg = str(e)
        if "does not know" in msg:
            msg = ("The partner does not know remote updates yet (older version) – update it once there "
                   "(System → Update) or on its console: sudo ./scripts/update.sh")
        return {"ok": False, "error": msg, "self": False}
    if action == "run":
        ctx.auth.audit("cluster_update", u["username"], f"{which}: " + "; ".join(x.get("step", "") for x in res.get("steps") or []), ip_of(request))
    res["self"] = False
    return res


@app.post("/api/admin/server/{action}")
async def server_control(action: str, request: Request):
    u = need_admin(request)
    if action not in ("start", "stop", "restart"):
        raise HTTPError(404, "Unknown action.")
    if action != "stop" and _cluster_get("cluster.guard"):
        raise HTTPError(409, "Locked: this backup uses the same FRN account as the master. Enter an own FRN account under "
                             "SystemManager first (📧 FRN password Backup).")
    ctx.n8._hold("frn-server.service", action)        # Keep-Alive: von Hand gestoppt bleibt gestoppt
    r = await ctx.java.control(action)
    if r["rc"] != 0:
        raise HTTPError(500, f"systemctl {action} frn-server: {r['out'].strip()[:300] or 'failed'}")
    if action != "stop":
        ctx.restart_needed = False
    ctx.auth.audit("frn_" + action, u["username"], "", ip_of(request))
    await asyncio.sleep(1.5)
    await ctx.server.poll_service()
    return {"ok": True, "server": ctx.server.state()}


@app.get("/api/admin/server/update")
async def server_update_check(request: Request):
    need_admin(request)
    return await ctx.java.check_update()


@app.post("/api/admin/server/update")
async def server_update(request: Request):
    u = need_admin(request)
    try:
        r = await ctx.java.install_update()
    except Exception as e:
        raise HTTPError(500, f"Update failed: {e}")
    ctx.auth.audit("frn_update", u["username"], str((r.get("installed") or {}).get("version")), ip_of(request))
    return r


@app.get("/api/admin/server/properties")
async def server_properties(request: Request):
    need_admin(request)
    ctx.java.write_config()
    return {"text": ctx.java.properties_text(), "path": str(FRN_HOME / "server.properties")}



# ---------------------------------------------------------------- updates and legacy configuration import
GITHUB_REPO = os.environ.get("FRNADN_GITHUB_REPO", updater.DEFAULT_REPO)
GITHUB_BRANCH = os.environ.get("FRNADN_GITHUB_BRANCH", "main")
_update_state: Dict[str, Any] = {"checked": None, "github": None, "java": None}

async def check_all_updates(force: bool = False) -> Dict[str, Any]:
    """Dashboard (GitHub) and Java FRN server. Results are cached for ten minutes unless forced."""
    if not force and _update_state["checked"] and time.time() - _update_state["checked"] < 600:
        return {**_update_state, "result": ctx.n8.update_state()["result"]}
    gh = dict(await asyncio.to_thread(updater.check, GITHUB_REPO, GITHUB_BRANCH, True))
    # installiert wird als root über scripts/n8-admin.sh („Update jetzt“ → update.request → frnadn-update.service)
    ready = ctx.n8.update_state()["ready"]
    gh["can_upgrade"] = bool(gh.get("update") and ready and not str(gh.get("hint", "")).startswith("This dashboard has its own commits"))
    if gh.get("hint", "").startswith("Run once as root") or (gh.get("update") and not ready):
        gh["hint"] = "" if ready else f"Run once as root: sudo {updater.ROOT}/scripts/n8-admin.sh fix-perms (sets up “Update now”, permissions and sudo)."
    java = await ctx.java.check_update()
    _update_state.update(checked=time.time(), github=gh, java=java)
    return {**_update_state, "result": ctx.n8.update_state()["result"]}

def parse_java_properties(raw: str) -> Dict[str, str]:
    values: Dict[str, str] = {}
    logical = ""
    for line in raw.splitlines():
        line = line.rstrip()
        if not logical and (not line.strip() or line.lstrip().startswith(("#", "!"))): continue
        logical += line.lstrip() if logical else line
        if logical.endswith("\\"):
            logical = logical[:-1]; continue
        m = re.match(r"^([^:=\s]+)\s*(?:[:=]|\s)\s*(.*)$", logical)
        if m: values[m.group(1)] = m.group(2).strip()
        logical = ""
    return values


LINKS_FILE = DATA / "branding" / "links.json"


def links_payload(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """`links` stays the plain item list (older clients); enabled, label and style are new."""
    links = []
    for item in cfg["items"]:
        row = dict(item)
        key = siteicons.key_for(row["url"]) if row.get("site_icon", True) else None
        if key:
            row["site_icon_url"] = f"/link-icons/{key}"
        links.append(row)
    return {**cfg, "links": links}


def _portal_self() -> Optional[Dict[str, Any]]:
    """🔗 2.39: how the other N8 systems link back to this portal – the portal domain (www…) if set, else the dashboard address.
    With Master & Backup only the master sends the links (with the backup as second entry); the backup sends none."""
    s = ctx.settings.all()
    if s.get("cluster.role") == "backup":
        return None
    dom = (s.get("portal.domain") or "").strip().lower()
    url = f"https://{dom}" if dom and s.get("https.enabled") else (f"http://{dom}" if dom else _web_base())
    out: Dict[str, Any] = {"title": (s.get("portal.title") or s.get("dashboard.title") or "ADN-FRN-Server")[:60], "url": url.rstrip("/") + "/"}
    peer = (s.get("cluster.peer_url") or "").rstrip("/")
    if s.get("cluster.role") == "master" and peer:
        out["partner"] = {"title": "FRN Backup", "url": peer + "/"}
    return out


def partner_link() -> Optional[Dict[str, Any]]:
    """Master & Backup: der Partner steht über Kreuz automatisch als erster Eintrag im Link-Menü
    (auf dem Master „FRN Backup“, auf dem Backup „FRN Master“)."""
    s = ctx.settings.all()
    url = (s["cluster.peer_url"] or "").rstrip("/")
    if s["cluster.role"] not in ("master", "backup") or not url:
        return None
    label = "FRN Backup" if s["cluster.role"] == "master" else "FRN Master"
    return {"icon": "🔁", "label": label, "url": url + "/", "new_tab": True, "site_icon": True, "auto": "cluster"}


@app.get("/api/links")
async def public_links(request: Request):
    cfg = linkstore.read(LINKS_FILE)
    # over the top, automatically and across: the partner (Master/Backup) and 🔗 2.39 every N8 system with a widget on the portal,
    # each with its N8schicht logo – N8 Hotspot and N8 Gateway (only in the LAN) only for viewers in the LAN
    auto = [p for p in [partner_link()] if p]
    try:
        auto += await asyncio.to_thread(fwidgets.link_items, ctx.db, n8feed.is_local(ip_of(request)))
    except Exception:  # noqa: BLE001
        pass
    if auto:
        have = {a["url"].rstrip("/") for a in auto}
        cfg = {**cfg, "enabled": True, "items": auto + [x for x in cfg["items"] if x.get("url", "").rstrip("/") not in have]}
    return links_payload(cfg)


@app.get("/api/admin/links")
async def admin_get_links(request: Request):
    need_admin(request)
    return links_payload(linkstore.read(LINKS_FILE))


@app.post("/api/admin/links")
async def admin_save_links(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        cfg = linkstore.normalize(b if "items" in b or "style" in b or "enabled" in b else b.get("links"))
    except ValueError as e:
        raise HTTPError(400, str(e))
    linkstore.write(LINKS_FILE, cfg)
    await asyncio.to_thread(siteicons.refresh_many, ctx.db,
                            [x["url"] for x in cfg["items"] if x.get("site_icon", True)],
                            bool(b.get("refresh_icons")))
    ctx.auth.audit("links_changed", u["username"], f"{len(cfg['items'])} dashboard links saved ({cfg['style']})", ip_of(request))
    return {"ok": True, **links_payload(cfg)}


@app.get("/api/branding")
async def public_branding():
    return {"theme": brandstore.read_theme(ctx.db), "palettes": brandstore.PALETTES}


@app.get("/branding/logo")
async def branding_logo():
    p = DATA / "branding" / "logo.png"
    return FileResponse(p, media_type="image/png") if p.exists() else FileResponse(STATIC / "n8logos" / "frn.svg", media_type="image/svg+xml")


@app.get("/branding/site-icon")
async def branding_site_icon():
    folder = DATA / "branding"
    png, ico = folder / "site-icon.png", folder / "site-icon.ico"
    if png.exists():
        return FileResponse(png, media_type="image/png", headers={"Cache-Control": "no-cache"})
    if ico.exists():
        return FileResponse(ico, media_type="image/x-icon", headers={"Cache-Control": "no-cache"})
    return FileResponse(STATIC / "n8logos" / "frn.svg", media_type="image/svg+xml", headers={"Cache-Control": "no-cache"})


# 2.42: the complete site-icon set from the N8schicht logo set (a small badge for 16/32 px, the full icon from 180 px) –
# an own site icon (PNG) from Admin → Appearance still wins
ICONS = STATIC / "n8logos" / "icons" / "frn"


@app.get("/favicon.ico")
async def favicon_ico():
    folder = DATA / "branding"
    for f, mt in (("site-icon.ico", "image/x-icon"), ("site-icon.png", "image/png")):
        if (folder / f).exists():
            return FileResponse(folder / f, media_type=mt, headers={"Cache-Control": "no-cache"})
    return FileResponse(ICONS / "favicon.ico", media_type="image/x-icon", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/branding/icon-{size}.png")
async def branding_icon_png(size: int):
    own = DATA / "branding" / "site-icon.png"
    if own.exists():
        return FileResponse(own, media_type="image/png", headers={"Cache-Control": "no-cache"})
    name = {16: "favicon-16.png", 32: "favicon-32.png", 180: "apple-touch-icon.png", 192: "icon-192.png", 512: "icon-512.png"}.get(size)
    if not name:
        raise HTTPError(404, "no such icon size")
    return FileResponse(ICONS / name, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@app.get("/site.webmanifest")
async def site_webmanifest():
    name = (ctx.settings.get("dashboard.title") or "ADN FRN Server")[:60]
    return JSONResponse({"name": name, "short_name": name[:12], "start_url": "/", "display": "standalone",
                         "theme_color": "#0b1020", "background_color": "#0b1020",
                         "icons": [{"src": "/branding/icon-192.png", "sizes": "192x192", "type": "image/png"},
                                   {"src": "/branding/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]},
                        media_type="application/manifest+json")


@app.post("/api/admin/branding")
async def save_branding(request: Request):
    u = need_admin(request)
    import base64
    b = await body(request)
    folder = DATA / "branding"
    folder.mkdir(parents=True, exist_ok=True)

    def remove(path: Path) -> None:
        try: path.unlink()
        except FileNotFoundError: pass

    def decode_upload(encoded: Any, asset: str) -> Optional[tuple[str, bytes]]:
        if not encoded:
            return None
        try:
            raw = base64.b64decode(str(encoded).split(",", 1)[-1], validate=True)
        except Exception:
            raise HTTPError(400, f"Invalid {asset} upload.")
        if len(raw) > 2_000_000:
            raise HTTPError(400, f"{asset.capitalize()} must be no larger than 2 MB.")
        if asset == "logo" and raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
            name = "logo.png"
        elif asset == "site icon" and raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
            name = "site-icon.png"
        elif asset == "site icon" and raw.startswith((b"\x00\x00\x01\x00", b"\x00\x00\x02\x00")):
            name = "site-icon.ico"
        else:
            allowed = "PNG" if asset == "logo" else "PNG or ICO"
            raise HTTPError(400, f"Please upload a {allowed} {asset} up to 2 MB.")
        return name, raw

    def save_upload(decoded: Optional[tuple[str, bytes]], asset: str) -> Optional[Path]:
        if not decoded:
            return None
        name, raw = decoded
        path = folder / name
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, path)
        if asset == "site icon":
            remove(folder / ("site-icon.ico" if name.endswith(".png") else "site-icon.png"))
        return path

    try:
        theme = brandstore.normalize_theme(b.get("theme", brandstore.read_theme(ctx.db)))
    except ValueError as e:
        raise HTTPError(400, str(e))
    # Validate both uploads before replacing either existing asset.
    logo_data = decode_upload(b.get("logo"), "logo")
    site_icon_data = decode_upload(b.get("site_icon"), "site icon")
    logo = save_upload(logo_data, "logo")
    site_icon = save_upload(site_icon_data, "site icon")
    if b.get("reset_logo"):
        remove(folder / "logo.png")
        logo = folder / "logo.png"
    if b.get("reset_site_icon"):
        remove(folder / "site-icon.png")
        remove(folder / "site-icon.ico")
        site_icon = folder / "site-icon.png"
    ctx.db.kv_set("branding-theme", json.dumps(theme))
    ctx.auth.audit("branding_changed", u["username"], "theme, logo or site icon updated", ip_of(request))
    return {"ok": True, "theme": theme, "logo_updated": logo.stat().st_mtime if logo and logo.exists() else None,
            "site_icon_updated": site_icon.stat().st_mtime if site_icon and site_icon.exists() else None}


# ---------------------------------------------------------------- client software avatars
@app.get("/api/client-logos")
async def client_logos_list():
    """Kinds of client software and which of them have an own image (key -> version)."""
    own = {r["key"]: int(r["updated_at"]) for r in ctx.db.q("SELECT key, updated_at FROM client_logos")}
    return {"kinds": [{"key": k, "label": clientsw.LABELS[k], "own": own.get(k)} for k in clientsw.KEYS]}


@app.get("/client-logos/{key}")
async def client_logo(key: str):
    if key not in clientsw.KEYS:
        raise HTTPError(404, "Unknown client software.")
    rows = ctx.db.q("SELECT content_type, data FROM client_logos WHERE key=?", (key,))
    if not rows:
        raise HTTPError(404, "No own image.")
    return Response(bytes(rows[0]["data"]), media_type=rows[0]["content_type"], headers={
        "Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})


@app.post("/api/admin/client-logos/{key}")
async def client_logo_upload(key: str, request: Request):
    u = need_admin(request)
    if key not in clientsw.KEYS:
        raise HTTPError(404, "Unknown client software.")
    b = await body(request)
    try:
        raw = base64.b64decode(str(b.get("data") or "").split(",", 1)[-1], validate=True)
    except Exception:
        raise HTTPError(400, "Invalid image.")
    if not raw or len(raw) > 512 * 1024:
        raise HTTPError(400, "The image must be smaller than 512 KB.")
    ctype = siteicons._image_type(raw)          # PNG, ICO, GIF, JPEG, WebP or a harmless SVG
    if not ctype:
        raise HTTPError(400, "Please upload PNG, JPEG, WebP, GIF, ICO or a plain SVG.")
    ctx.db.x("INSERT INTO client_logos (key, content_type, data, updated_at, updated_by) VALUES (?,?,?,?,?) "
             "ON CONFLICT(key) DO UPDATE SET content_type=excluded.content_type, data=excluded.data, "
             "updated_at=excluded.updated_at, updated_by=excluded.updated_by", (key, ctype, raw, time.time(), u["username"]))
    ctx.auth.audit("client_logo", u["username"], f"own image for {key}", ip_of(request))
    await push({"type": "client_logos"})
    return {"ok": True}


@app.delete("/api/admin/client-logos/{key}")
async def client_logo_delete(key: str, request: Request):
    u = need_admin(request)
    ctx.db.x("DELETE FROM client_logos WHERE key=?", (key,))
    ctx.auth.audit("client_logo", u["username"], f"image for {key} removed", ip_of(request))
    await push({"type": "client_logos"})
    return {"ok": True}


@app.get("/link-icons/{key}")
async def cached_link_icon(key: str):
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise HTTPError(404, "Site icon not found.")
    icon = siteicons.cached_icon(ctx.db, key)
    if not icon:
        # The public menu can request the image before the startup warm-up finishes.
        # Resolve the key only against configured links, fill the SQLite cache, then serve it.
        cfg = linkstore.read(LINKS_FILE)
        url = next((item["url"] for item in cfg["items"]
                    if item.get("site_icon", True) and siteicons.key_for(item["url"]) == key), None)
        if url:
            await asyncio.to_thread(siteicons.refresh_one, ctx.db, url)
            icon = siteicons.cached_icon(ctx.db, key)
    if not icon:
        raise HTTPError(404, "Site icon not found.")
    return Response(icon["data"], media_type=icon["content_type"], headers={"Cache-Control": "no-cache"})


@app.get("/api/admin/updates")
async def updates_check(request: Request):
    need_admin(request)
    return await check_all_updates()

@app.post("/api/admin/updates/check")
async def updates_force_check(request: Request):
    need_admin(request)
    return await check_all_updates(True)

@app.post("/api/admin/updates/upgrade")
async def updates_upgrade(request: Request):
    u = need_admin(request)
    b = await body(request)
    target = str(b.get("target", "java"))
    if target == "java":
        try:
            result = await ctx.java.install_update()
        except Exception as e:
            log.exception("java update")
            raise HTTPError(500, f"Java-Update fehlgeschlagen: {e}")
    elif target == "github":
        # als root über scripts/n8-admin.sh update --auto: vorspulen, Pakete, Rechte, Neustart, Prüfung, sonst Rückfall
        if not (_update_state.get("github") or {}).get("update"):
            raise HTTPError(400, "Bitte zuerst nach Updates suchen.")
        ok, msg = ctx.n8.request_update()
        if not ok:
            raise HTTPError(400, msg)
        result = {"changed": True, "requested": True, "restarting": True, "message": msg}
    else:
        raise HTTPError(400, "Unknown update target.")
    ctx.auth.audit("upgrade_" + target, u["username"], str({k: v for k, v in result.items() if k not in ("files", "pip")}), ip_of(request))
    return result

@app.post("/api/admin/server/properties/import")
async def import_server_properties(request: Request):
    u = need_admin(request)
    b = await body(request)
    raw = str(b.get("text", ""))
    if not raw.strip() or len(raw) > 1_000_000: raise HTTPError(400, "Please upload a valid server.properties file (max. 1 MB).")
    parsed = parse_java_properties(raw)
    mapping = {"server_addr":"frn.address", "server_port":"frn.port", "sysman_server_addr":"sysman.host",
               "sysman_auth_emailaddr":"sysman.email", "sysman_auth_password":"sysman.password",
               "server_owner":"frn.owner_email", "website":"frn.website", "client_sotimeout":"frn.client_timeout",
               "client_txtimeout":"frn.tx_timeout", "default_net":"frn.default_room",
               "standalone":"frn.standalone", "allowLANAddr":"frn.allow_lan",
               "backup_server_addr":"frn.backup_host", "backup_server_port":"frn.backup_port",
               "voip_skip_muted_crosslink_clients":"frn.skip_muted_crosslink",
               "voip_skip_muted_gateway_clients":"frn.skip_muted_gateway",
               "voip_skip_muted_pconly_clients":"frn.skip_muted_pconly"}
    changes = {}
    known = {field["key"]: field for section in ctx.settings.describe() for field in section["fields"]}
    for prop, key in mapping.items():
        if prop in parsed and key in known:
            val: Any = parsed[prop]
            if known[key].get("kind") == "bool": val = val.lower() in ("yes", "true", "1", "on")
            elif known[key].get("kind") in ("int", "ports"):
                try: val = int(val)
                except ValueError: raise HTTPError(400, f"Invalid number for {prop}.")
            changes[key] = val
    has_room_definitions = any(re.fullmatch(r"net\d{2}", key) and value.strip() for key, value in parsed.items())
    if not changes and not has_room_definitions:
        raise HTTPError(400, "No supported FRN settings or room definitions were found in this file.")
    backup = FRN_HOME / ("server.properties.import-backup-" + time.strftime("%Y%m%d-%H%M%S"))
    FRN_HOME.mkdir(parents=True, exist_ok=True)
    current = FRN_HOME / "server.properties"
    if current.exists(): shutil.copy2(current, backup)
    ctx.settings.update(changes, u["username"])
    imported_rooms = []
    suffixes = {"_enable":"enabled", "_owner":"owners", "_show_infomessage":"show_info", "_tot":"tot",
                "_speechpause":"speechpause", "_speechpause_msg":"speechpause_msg", "_parrot_enable":"parrot",
                "_parrot_startstop_enable":"parrot_startstop", "_unmute":"unmute_min", "_acl_cl":"acl_cl",
                "_acl_gw":"acl_gw", "_acl_info":"acl_info", "_bl_regexp":"bl_regexp", "_bl_info":"bl_info",
                "_tgbot_params":"tg_params"}
    for key, room_name in parsed.items():
        match = re.fullmatch(r"net(\d{2})", key)
        if not match or not room_name.strip(): continue
        idx = int(match.group(1))
        room = ctx.store.room_by_name(room_name.strip())
        if room is None:
            if idx in {r["idx"] for r in ctx.store.rooms() if r["idx"] is not None}:
                continue
            rid = ctx.store.room_create(room_name.strip())
            ctx.db.x("UPDATE rooms SET idx=? WHERE id=?", (idx, rid))
            ctx.store.invalidate()
            room = ctx.store.room_by_name(room_name.strip()) or {"id": rid}
        values = {}
        for suffix, column in suffixes.items():
            prop = key + suffix
            if prop not in parsed: continue
            value = parsed[prop]
            if column in ("enabled", "parrot", "parrot_startstop"): value = 1 if value.lower() in ("yes", "true", "1", "on") else 0
            elif column in ("tot", "speechpause", "unmute_min"):
                try: value = int(value)
                except ValueError: continue
            elif column == "show_info": value = "always" if value.lower() == "always" else "acl"
            values[column] = value
        if values: ctx.store.room_update(room["id"], values)
        imported_rooms.append(room_name.strip())
    ctx.store.invalidate()
    ctx.java.write_config()
    ctx.restart_needed = True
    ctx.auth.audit("properties_import", u["username"], f"{len(changes)} settings; {len(imported_rooms)} rooms; backup={backup if current.exists() else 'none'}", ip_of(request))
    return {"ok": True, "imported": list(changes), "rooms": imported_rooms, "ignored": [k for k in parsed if k not in mapping and not re.fullmatch(r"net\d{2}(?:_[A-Za-z0-9_]+)?", k)], "backup": str(backup) if backup.exists() else None,
            "restart_needed": True}

# ---------------------------------------------------------------- admin: rooms
def _room_values(b: Dict[str, Any]) -> Dict[str, Any]:
    v: Dict[str, Any] = {}
    for k in ROOM_COLUMNS:
        if k not in b:
            continue
        x = b[k]
        if k in ("enabled", "hidden", "parrot", "parrot_startstop"):
            v[k] = 1 if x in (True, 1, "1", "true", "on") else 0
        elif k in ("tot", "speechpause", "unmute_min"):
            try:
                v[k] = max(0, int(x or 0))
            except (TypeError, ValueError):
                raise HTTPError(400, f"{k}: please enter a whole number.")
        elif k == "show_info":
            v[k] = "always" if x == "always" else "acl"
        elif k == "name":
            name = str(x or "").strip()
            if not NAME_RE.fullmatch(name):
                raise HTTPError(400, "Room name: 1–40 characters, no comma and no < >.")
            v[k] = name
        elif k == "bl_regexp":
            try:
                re.compile(str(x or ""))
            except re.error as e:
                raise HTTPError(400, f"Pattern: {e}")
            v[k] = str(x or "")
        elif k == "tg_params":
            t = str(x or "").strip()
            if t and not re.fullmatch(r"\d+;\d+;[^;\s]+;-?\d+", t):
                raise HTTPError(400, "Telegram: min. transmission ms;min. idle ms;bot token;channel ID")
            v[k] = t
        elif k in ("owners", "acl_cl", "acl_gw"):
            items = [e.strip().lower() for e in str(x or "").split(",") if e.strip()]
            for e in items:
                if e != "none" and not EMAIL_RE.fullmatch(e):
                    raise HTTPError(400, f"'{e}' is not an e-mail address.")
            v[k] = ",".join(items)
        else:
            v[k] = str(x or "").replace("\n", " ").replace("\r", " ")[:2000]
    return v


def rooms_payload() -> List[Dict[str, Any]]:
    out = []
    for r in ctx.store.rooms():
        live = ctx.server.rooms.get(r["name"])
        out.append({**r, "online": sum(1 for c in live.clients if not c.is_parrot) if live else 0})
    return out


async def after_rooms(u, request: Request, what: str) -> Dict[str, Any]:
    ctx.store.invalidate()
    ctx.server.reload_rooms()
    ctx.auth.audit("rooms", u["username"], what, ip_of(request))
    config_changed(u, request, what)
    await push({"type": "rooms"})
    return {"ok": True, "rooms": rooms_payload(), "restart_needed": ctx.restart_needed}


@app.get("/api/admin/rooms")
async def rooms_get(request: Request):
    need_admin(request)
    return {"rooms": rooms_payload(), "default_room": ctx.settings.get("frn.default_room"), "restart_needed": ctx.restart_needed}


@app.post("/api/admin/rooms")
async def rooms_create(request: Request):
    u = need_admin(request)
    b = await body(request)
    v = _room_values({"name": b.get("name")})
    if any(r["name"].lower() == v["name"].lower() for r in ctx.store.rooms()):
        raise HTTPError(400, f"Room {v['name']} already exists.")
    if ctx.store.free_index() is None:
        raise HTTPError(400, f"The FRN server has at most {MAX_ROOMS} rooms.")
    extra = {}
    tpl = next((r for r in ctx.store.rooms() if r["id"] == b.get("template")), None)
    if tpl:
        extra = {k: tpl[k] for k in ROOM_COLUMNS if k != "name"}
    rid = ctx.store.room_create(v["name"], None, extra)
    out = await after_rooms(u, request, f"room created: {v['name']}")
    out["id"] = rid
    return out


@app.patch("/api/admin/rooms/{rid}")
async def rooms_update(rid: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    row = next((r for r in ctx.store.rooms() if r["id"] == rid), None)
    if not row:
        raise HTTPError(404, "Unknown room.")
    v = _room_values(b.get("values") or {})
    if "name" in v and v["name"].lower() != row["name"].lower() and any(r["name"].lower() == v["name"].lower() for r in ctx.store.rooms()):
        raise HTTPError(400, f"Room {v['name']} already exists.")
    if row["idx"] == 0:
        v["parrot"] = 1                      # net00 is always the test/parrot room
    ctx.store.room_update(rid, v)
    if "name" in v and ctx.settings.get("frn.default_room") == row["name"]:
        ctx.settings.update({"frn.default_room": v["name"]}, u["username"])
    return await after_rooms(u, request, f"room {row['name']}: " + ", ".join(v))


@app.delete("/api/admin/rooms/{rid}")
async def rooms_delete(rid: int, request: Request):
    u = need_admin(request)
    rows = ctx.store.rooms()
    row = next((r for r in rows if r["id"] == rid), None)
    if not row:
        raise HTTPError(404, "Unknown room.")
    if row["idx"] == 0:
        raise HTTPError(400, "net00 is the test/parrot room of the FRN server; it can be renamed or closed, not deleted.")
    if len(rows) <= 2:
        raise HTTPError(400, "The last room cannot be deleted.")
    ctx.store.room_delete(rid)
    if ctx.settings.get("frn.default_room") == row["name"]:
        ctx.settings.update({"frn.default_room": next(r["name"] for r in rows if r["id"] != rid and r["idx"] != 0)}, u["username"])
    return await after_rooms(u, request, f"room deleted: {row['name']}")


@app.post("/api/admin/rooms/order")
async def rooms_order(request: Request):
    u = need_admin(request)
    b = await body(request)
    ids = [int(x) for x in b.get("ids") or []]
    if sorted(ids) != sorted(r["id"] for r in ctx.store.rooms()):
        raise HTTPError(400, "Invalid order.")
    ctx.store.room_order(ids)
    ctx.auth.audit("rooms", u["username"], "room order", ip_of(request))
    ctx.server.reload_rooms()
    await push({"type": "rooms"})
    return {"ok": True, "rooms": rooms_payload()}


# ---------------------------------------------------------------- admin: lists (kept by the server) and accounts
@app.get("/api/admin/acl")
async def acl_get(request: Request):
    need_admin(request)
    payload = ctx.acls.payload()
    clients = {}
    for room in (ctx.server.rooms or {}).values():
        for client in room.clients:
            if client.is_parrot:
                continue
            key = (client.cid or client.on, client.email)
            clients[key] = {"id": key[0], "email": client.email, "callsign": client.callsign, "name": client.name,
                            "client_type": str(client.client), "band_channel": client.band, "country": client.country, "city": client.city}
    payload["clients"] = sorted(clients.values(), key=lambda c: (c["callsign"].lower(), c["email"].lower()))
    return payload


@app.post("/api/admin/acl")
async def acl_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        result = ctx.acls.save(u["username"], b)
    except (ValueError, KeyError) as e:
        raise HTTPError(400, str(e))
    ctx.restart_needed = True
    ctx.auth.audit("acl", u["username"], f"{b.get('action', '')} {b.get('kind', '')}", ip_of(request))
    return {**result, "restart_needed": ctx.restart_needed}


@app.post("/api/admin/room-admin")
async def room_admin_set(request: Request):
    """2.78: 🛡️ make a connected station admin of its room, or take the right away – right in the portal, without the FRN
    server owner. The Java server takes AA/DA only from the server owner; the portal writes AdminListNN.xml instead and
    the FRN server uses it after its restart (``restart_needed``). Owner and room owner keep their rights anyway."""
    u = need_admin(request)
    b = await body(request)
    room, cid, on = str(b.get("room") or ""), str(b.get("id") or ""), bool(b.get("admin"))
    c = ctx.server.find_client(room, cid)
    if c is None:
        raise HTTPError(404, "The station is not connected to this room (any more).")
    if c.role in ("owner", "netowner"):
        raise HTTPError(400, "Server owner and room owner have every right in the room anyway.")
    try:
        r = ctx.acls.set_admin(u["username"], room, {"id": c.cid, "email": c.email, "callsign": c.callsign, "name": c.name,
                                                     "client_type": str(c.client), "band_channel": c.band,
                                                     "country": c.country, "city": c.city}, on)
    except ValueError as e:
        raise HTTPError(400, str(e))
    if r["changed"]:
        ctx.restart_needed = True
        ctx.auth.audit("acl", u["username"], f"{'admin' if on else 'no admin'} {c.callsign} in {room} (portal)", ip_of(request))
        ctx.server.portal_admin(room, c.cid, on)
        await push({"type": "rooms"})
    return {"ok": True, **r, "role": c.role, "pending": c.pending, "restart_needed": ctx.restart_needed}


@app.get("/api/admin/accounts")
async def accounts_get(request: Request):
    need_admin(request)
    return {"accounts": ctx.store.accounts(), "standalone": ctx.settings.get("frn.standalone"),
            "enabled": ctx.settings.get("frn.passwd_list")}


@app.post("/api/admin/accounts")
async def accounts_save(request: Request):
    u = need_admin(request)
    b = await body(request)
    email = str(b.get("email", "")).strip().lower()
    if not EMAIL_RE.fullmatch(email):
        raise HTTPError(400, "Please enter an e-mail address.")
    pw = str(b.get("password") or "")
    exists = ctx.store.account_get(email)
    if (not exists or pw) and not re.fullmatch(r"[^\s<>&]{4,64}", pw):
        raise HTTPError(400, "FRN password: 4–64 characters, no spaces and no < > &.")
    ctx.store.account_save(email, str(b.get("callsign", ""))[:20], str(b.get("name", ""))[:60], pw or None, bool(b.get("disabled")))
    ctx.auth.audit("frn_account", u["username"], ("changed " if exists else "created ") + email, ip_of(request))
    config_changed(u, request, f"FRN account {email}")
    return {"ok": True, "accounts": ctx.store.accounts(), "restart_needed": ctx.restart_needed}


@app.delete("/api/admin/accounts/{email}")
async def accounts_delete(email: str, request: Request):
    u = need_admin(request)
    ctx.store.account_delete(email)
    ctx.auth.audit("frn_account", u["username"], f"deleted {email}", ip_of(request))
    config_changed(u, request, f"FRN account {email} deleted")
    return {"ok": True, "accounts": ctx.store.accounts(), "restart_needed": ctx.restart_needed}


# ---------------------------------------------------------------- admin: users & sessions
@app.get("/api/admin/users")
async def users(request: Request):
    need_admin(request)
    mfa = ctx.auth.mfa.overview()
    return {"users": [{**u, "mfa": mfa.get(u["id"], {"active": False, "totp": False, "passkeys": 0, "mail_pw_off": False})}
                      for u in ctx.auth.users()]}


@app.post("/api/admin/users")
async def create_user(request: Request):
    u = need_admin(request)
    b = await body(request)
    return {"user": ctx.auth.create(u, str(b.get("username", "")), str(b.get("password", "")), str(b.get("role", "user")),
                                    str(b.get("display_name", "")), ip_of(request))}


@app.patch("/api/admin/users/{uid}")
async def update_user(uid: int, request: Request):
    u = need_admin(request)
    b = await body(request)
    allowed = {k: b[k] for k in ("username", "display_name", "role", "disabled", "password") if k in b}
    return {"user": ctx.auth.update(u, uid, allowed, ip_of(request))}


@app.delete("/api/admin/users/{uid}")
async def delete_user(uid: int, request: Request):
    u = need_admin(request)
    ctx.auth.delete(u, uid, ip_of(request))
    return {"ok": True}


@app.get("/api/admin/sessions")
async def sessions(request: Request):
    need_admin(request)
    return {"sessions": ctx.auth.sessions()}


@app.delete("/api/admin/sessions/{sid}")
async def revoke(sid: str, request: Request):
    u = need_admin(request)
    ctx.auth.revoke(sid)
    ctx.auth.audit("session_revoked", u["username"], sid, ip_of(request))
    return {"ok": True}


@app.get("/api/admin/audit")
async def audit(request: Request):
    need_admin(request)
    return {"entries": ctx.auth.audit_log()}


# ---------------------------------------------------------------- admin: system & logs
@app.get("/api/admin/system")
async def system(request: Request):
    need_admin(request)
    counts = {t: ctx.db.q(f"SELECT COUNT(*) AS n FROM {t}")[0]["n"]
              for t in ("talks", "visits", "stations", "chat", "talk_daily", "rooms", "frn_accounts")}
    first = ctx.db.q("SELECT MIN(ts) AS t FROM talks")[0]["t"]
    db_size = sum(p.stat().st_size for p in DATA.glob("frnadn.db*") if p.exists())
    return {"info": ctx.system.info(), "server": ctx.server.state(), "app_version": __version__, "demo": DEMO,
            "jar": ctx.java.jar_version(), "jar_path": str(FRN_JAR), "frn_home": str(FRN_HOME),
            "counts": counts, "since": first, "db_size": db_size, "data_dir": str(DATA), "online": ctx.live.online(),
            "cache": {"hits": ctx.stats.hits, "misses": ctx.stats.misses}, "sockets": len(ctx.sockets),
            "uptime": time.time() - ctx.system.started, "restart_needed": ctx.restart_needed,
            "dbcrypt": {"encrypted": ctx.db.encrypted, "fingerprint": n8_dbcrypt.key_info(DATA).get("fingerprint") if ctx.db.encrypted else None}}


# ---------------------------------------------------------------- backup & restore (superadmin, never with an API token)
def need_superadmin(request: Request) -> Dict[str, Any]:
    u = need_human_admin(request)
    if u["role"] != "superadmin":
        raise HTTPError(403, "Backups contain all access data – superadmin only.")
    return u


# ---------------------------------------------------------------- 🔐 database encryption (N8 DB-Crypt, assistant)
DBCRYPT_APP = "adn-frn-server"


def _dbcrypt_status() -> Dict[str, Any]:
    st = n8_dbcrypt.status(DATA, "frnadn.db")
    try:
        until = float(ctx.db.kv_get("dbcrypt.banner_until") or 0)
    except ValueError:
        until = 0.0
    st["banner"] = bool(not st["encrypted"] and not st["pending"] and time.time() >= until)
    st["banner_until"] = until
    st["db_size"] = sum(p.stat().st_size for p in DATA.glob("frnadn.db*") if p.exists())
    return st


@app.get("/api/admin/dbcrypt")
async def dbcrypt_status(request: Request):
    need_admin(request)
    return await asyncio.to_thread(_dbcrypt_status)


@app.post("/api/admin/dbcrypt/salt")
async def dbcrypt_salt(request: Request):
    need_superadmin(request)
    return {"salt": n8_dbcrypt.new_salt()}           # shown once in the assistant, stored nowhere


@app.post("/api/admin/dbcrypt/check")
async def dbcrypt_check(request: Request):
    need_superadmin(request)
    b = await body(request)
    try:
        salt = n8_dbcrypt.check_salt(str(b.get("salt") or ""))
    except n8_dbcrypt.CryptError as e:
        raise HTTPError(400, str(e))
    key = await asyncio.to_thread(n8_dbcrypt.derive, salt, DBCRYPT_APP)
    return {"ok": True, "kind": n8_dbcrypt.kind_of(salt), "salt": salt, "fingerprint": n8_dbcrypt.fingerprint(key)}


@app.post("/api/admin/dbcrypt/start")
async def dbcrypt_start(request: Request):
    """Last step of the assistant: the salt typed in again must match – then the service restarts and encrypts the database."""
    u = need_superadmin(request)
    b = await body(request)
    salt, again = str(b.get("salt") or ""), str(b.get("confirm") or "")
    if n8_dbcrypt.normalize(salt) != n8_dbcrypt.normalize(again):
        raise HTTPError(400, "The salt typed in again does not match – please check what you wrote down.")
    try:
        job = await asyncio.to_thread(n8_dbcrypt.prepare, DATA, salt, DBCRYPT_APP, u["username"])
    except n8_dbcrypt.CryptError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("dbcrypt_" + job["mode"], u["username"], f"Fingerprint {job['fingerprint']}", ip_of(request))
    _restart_soon("Datenbank verschlüsseln" if job["mode"] == "encrypt" else "Datenbank-Schlüssel wechseln")
    return {"ok": True, **job}


@app.post("/api/admin/dbcrypt/later")
async def dbcrypt_later(request: Request):
    u = need_admin(request)
    ctx.db.kv_set("dbcrypt.banner_until", str(time.time() + 7 * 86400))
    ctx.auth.audit("dbcrypt_later", u["username"], "Hinweis für 7 Tage ausgeblendet", ip_of(request))
    return {"ok": True}


BACKUPS = DATA / "backups"
UPLOAD = DATA / "restore-upload.frnbak"
_BK_NAME = re.compile(r"^frn-backup-[A-Za-z0-9._-]+-\d{8}-\d{6}\.frnbak$")


@app.get("/api/admin/backups")
async def backups_list(request: Request):
    need_superadmin(request)
    try:
        last = json.loads((DATA / fbackup.DONE).read_text())
    except (OSError, ValueError):
        last = None
    return {"backups": fbackup.listing(BACKUPS), "last_restore": last, "min_password": fbackup.MIN_PASSWORD,
            "uploaded": UPLOAD.is_file(), "keep": fbackup.KEEP}


@app.post("/api/admin/backups")
async def backups_create(request: Request):
    u = need_superadmin(request)
    b = await body(request)
    try:
        p = await asyncio.to_thread(fbackup.create, DATA, FRN_HOME, str(b.get("password") or ""), u["username"])
    except fbackup.BackupError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("backup_created", u["username"], p.name, ip_of(request))
    return {"name": p.name, "size": p.stat().st_size}


@app.get("/api/admin/backups/{name}")
async def backups_download(name: str, request: Request):
    u = need_superadmin(request)
    p = BACKUPS / name
    if not _BK_NAME.match(name) or not p.is_file():
        raise HTTPError(404, "Backup not found.")
    ctx.auth.audit("backup_downloaded", u["username"], name, ip_of(request))
    return FileResponse(p, media_type="application/octet-stream", filename=name, headers={"Cache-Control": "no-store"})


@app.delete("/api/admin/backups/{name}")
async def backups_delete(name: str, request: Request):
    u = need_superadmin(request)
    p = BACKUPS / name
    if not _BK_NAME.match(name) or not p.is_file():
        raise HTTPError(404, "Backup not found.")
    p.unlink()
    ctx.auth.audit("backup_deleted", u["username"], name, ip_of(request))
    return {"ok": True}


@app.post("/api/admin/restore/upload")
async def restore_upload(request: Request):
    need_superadmin(request)
    size = 0
    tmp = UPLOAD.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        os.chmod(tmp, 0o600)
        async for chunk in request.stream():
            size += len(chunk)
            if size > fbackup.MAX_BYTES:
                f.close()
                tmp.unlink(missing_ok=True)
                raise HTTPError(413, "The file is too large.")
            f.write(chunk)
    with open(tmp, "rb") as f:
        if f.read(7) != fbackup.n8mig.MAGIC:
            tmp.unlink(missing_ok=True)
            raise HTTPError(400, "This is not a backup of adn-frn-server (.frnbak).")
    tmp.replace(UPLOAD)
    return {"ok": True, "size": size}


async def _open_upload(password: str, dest) -> Dict[str, Any]:
    if not UPLOAD.is_file():
        raise HTTPError(400, "Please upload the backup file first.")
    try:
        return await asyncio.to_thread(fbackup.open_backup, UPLOAD, password, dest)
    except fbackup.BackupError as e:
        await asyncio.sleep(1)
        raise HTTPError(400, str(e))


@app.post("/api/admin/restore/check")
async def restore_check(request: Request):
    need_superadmin(request)
    b = await body(request)
    tmp = DATA / "restore-check.tar"
    try:
        manifest = await _open_upload(str(b.get("password") or ""), tmp)
    finally:
        tmp.unlink(missing_ok=True)
    return {"manifest": manifest}


@app.post("/api/admin/restore")
async def restore_apply(request: Request):
    u = need_superadmin(request)
    b = await body(request)
    if b.get("confirmation") != "RESTORE":
        raise HTTPError(400, "Please type RESTORE to confirm.")
    manifest = await _open_upload(str(b.get("password") or ""), DATA / fbackup.PENDING)
    UPLOAD.unlink(missing_ok=True)
    ctx.auth.audit("backup_restore", u["username"], f"{manifest.get('host')} · {manifest.get('version')}", ip_of(request))
    asyncio.get_running_loop().call_later(1.0, os._exit, 3)     # systemd starts us again; the start applies the backup
    return {"ok": True, "manifest": manifest, "relogin": True}


@app.post("/api/admin/restart")
async def restart_app(request: Request):
    """Restart the whole program; systemd starts it again (Restart=always)."""
    u = need_admin(request)
    ctx.auth.audit("app_restart", u["username"], "", ip_of(request))
    from .n8_crash import mark_planned
    mark_planned(str(DATA), "frnadn.service", "Neustart aus dem Adminbereich")   # kein „Absturz“ im Absturz-Wächter
    asyncio.get_running_loop().call_later(0.5, os._exit, 3)
    return {"ok": True}


# ---------------------------------------------------------------- 🌐 Netz, Ports & Domains (N8 Kit 1.4, Vorbild N8 Crosslink)
# HTTPS, Domain und die Web-Ports stehen NUR hier (nicht mehr unter Einstellungen).
_PORT_GROUPS = [
    ("🌐 Webinterface", "Dashboard und Live-Daten. HTTP- und HTTPS-Port gelten nur mit HTTPS (Let's Encrypt prüft immer auf Port 80).", [
        ("web.port", "Web-Port", "in", "TCP", "steht im systemd-Dienst (FRNADN_PORT) – mit HTTPS ist das Dashboard unter dem HTTPS-Port erreichbar"),
        ("https.http_port", "HTTP-Port", "in", "TCP", "Let's-Encrypt-Prüfung und Weiterleitung auf HTTPS"),
        ("https.port", "HTTPS-Port", "in", "TCP", "https:// der Domain (Standard 443)")]),
    ("📻 FRN-Server (Java)", "Hier verbinden sich die FRN-Clients; gilt nach einem Neustart des FRN-Servers.", [
        ("frn.port", "FRN-Port", "in", "TCP", "server_port in server.properties (Standard 10024)"),
        ("frn.backup_port", "Port des Ausweichservers", "out", "TCP", "wird den Clients mitgeteilt · 0 = keiner"),
        ("sysman.port", "SystemManager", "out", "TCP", "Anmeldung des Servers beim SystemManager (Standard 10025)")]),
]


def _mail_out_ports(vals: Dict[str, Any]) -> List[Dict[str, Any]]:
    """2.35.1: the outgoing ports of the mail server – depending on direct sending or upstream."""
    r = lambda k, lab, port, h, pr="TCP": {"key": k, "label": lab, "dir": "out", "proto": pr, "help": h, "value": port, "readonly": True}  # noqa: E731
    if mailcfg.outbound(vals) == "relay":
        tls = "TLS von Anfang an" if vals.get("mail.relay_tls") == "tls" else "STARTTLS"
        rows = [r("mail.up", "Upstream", int(vals.get("mail.relay_port") or 587), f"{vals.get('mail.relay_host')} – {tls}, Zertifikat geprüft")]
    else:
        rows = [r("mail.direct", "SMTP direkt (MX)", 25, "Zustellung an Gmail, Outlook & Co. – einziger Port zwischen Mailservern (STARTTLS); "
                                                            "ist er beim Anbieter gesperrt: Versand über einen Upstream (587, 465 oder 2525)")]
    rows += [r("mail.dns", "DNS", 53, "MX, SPF, DKIM, DMARC, DANE/MTA-STS der Empfänger nachschlagen", "UDP/TCP"),
             r("mail.https", "HTTPS", 443, "Let's Encrypt, Sperrlisten- und Adressprüfung (🩺 Direktversand prüfen)")]
    return rows


def _web_port() -> int:
    return int(os.environ.get("FRNADN_PORT", "8080") or 8080)


@app.get("/api/admin/ports")
async def admin_ports(request: Request):
    need_admin(request)
    vals = ctx.settings.all()
    groups = []
    for title, help_, rows in _PORT_GROUPS:
        out = []
        for k, lab, d, pr, h in rows:
            if k == "web.port":
                out.append({"key": k, "label": lab, "dir": d, "proto": pr, "help": h, "value": _web_port(), "readonly": True})
            elif k == "sysman.port":
                out.append({"key": k, "label": lab, "dir": d, "proto": pr, "help": h, "value": 10025, "readonly": True})
            elif k in vals:
                out.append({"key": k, "label": lab, "dir": d, "proto": pr, "help": h, "value": vals[k], "min": 0 if k == "frn.backup_port" else 1})
        groups.append({"title": title, "help": help_, "rows": out})
    if vals.get("mail.enabled"):
        groups.append({"title": "✉️ E-Mail (N8 Mail)", "help": "Nur verschlüsselt: IMAP und SMTP für Mailprogramme nur mit TLS, Port 25 mit STARTTLS.",
                       "rows": [{"key": "mail.25", "label": "SMTP (MX)", "dir": "in", "proto": "TCP", "help": "Mail aus dem Internet (STARTTLS)", "value": 25, "readonly": True},
                                {"key": "mail.465", "label": "SMTPS", "dir": "in", "proto": "TCP", "help": "Senden aus Mailprogrammen, TLS von Anfang an", "value": 465, "readonly": True},
                                {"key": "mail.587", "label": "Submission", "dir": "in", "proto": "TCP", "help": "Senden aus Mailprogrammen, STARTTLS Pflicht", "value": 587, "readonly": True},
                                {"key": "mail.993", "label": "IMAPS", "dir": "in", "proto": "TCP", "help": "Lesen in Mailprogrammen (TLS)", "value": 993, "readonly": True},
                                *_mail_out_ports(vals)]})
    note = "Gespeichert, aber noch nicht aktiv – Dashboard bzw. FRN-Server neu starten." if (ctx.dashboard_restart_needed or ctx.restart_needed) else ""
    return {"intro": "Alle Ports des ADN-FRN-Servers an einer Stelle. Eingehend: in Firewall und Router freigeben, wenn das von außen "
                     "erreichbar sein soll. Ausgehend: die Gegenstelle muss erreichbar sein.",
            "groups": groups, "note": note, "restart": {"button": "Dashboard neu starten", "url": "/api/admin/restart"}}


async def _save(request: Request, changes: Dict[str, Any]) -> List[str]:
    u = need_admin(request)
    try:
        changed = ctx.settings.update(changes, u["username"])
    except Exception as e:  # SettingsError
        raise HTTPError(400, str(e))
    keys = [f.key for f in changed]
    if any(k.startswith("https.") for k in keys):
        ctx.dashboard_restart_needed = True
    if keys:
        ctx.auth.audit("settings_changed", u["username"], ", ".join(keys), ip_of(request))
        if any(k.startswith(("frn.", "sysman.")) for k in keys):
            config_changed(u, request, "settings " + ", ".join(keys))
    return keys


@app.post("/api/admin/ports")
async def admin_ports_save(request: Request):
    b = await body(request)
    vals = b.get("values") or {}
    allowed = {"https.http_port", "https.port", "frn.port", "frn.backup_port"}
    cur = ctx.settings.all()
    keys = await _save(request, {k: v for k, v in vals.items() if k in allowed and v != cur.get(k)})
    msg = "Nichts geändert." if not keys else "Gespeichert: " + ", ".join(keys) + "." + \
        (" Der FRN-Server braucht einen Neustart." if any(k.startswith("frn.") for k in keys) else "") + \
        (" Das Dashboard braucht einen Neustart." if any(k.startswith("https.") for k in keys) else "")
    return {"ok": True, "message": msg, "changed": keys}


def _cert_info() -> Optional[Dict[str, Any]]:
    if _tls_manager is None or not _tls_manager.have_cert():
        return None
    try:
        import ssl as _ssl
        from datetime import datetime as _dt
        c = _ssl._ssl._test_decode_cert(str(_tls_manager.cert_file))
        exp = _dt.strptime(c.get("notAfter", ""), "%b %d %H:%M:%S %Y %Z")
        issuer = " ".join(v for part in c.get("issuer", ()) for k, v in part if k in ("organizationName", "commonName"))
        return {"days": (exp - _dt.utcnow()).days, "expires": exp.strftime("%d.%m.%Y"), "issuer": issuer, "staging": "STAGING" in issuer.upper()}
    except Exception:  # noqa: BLE001
        return {"days": None, "expires": "", "issuer": "", "staging": False}


def _dns(name: str) -> List[str]:
    try:
        return sorted({a[4][0] for a in socket.getaddrinfo(name, None)})
    except OSError:
        return []


@app.get("/api/admin/domains")
async def admin_domains(request: Request):
    need_admin(request)
    v = ctx.settings.all()
    on, dom = bool(v.get("https.enabled")), str(v.get("https.domain") or "").strip().lower()
    cert = _cert_info()
    targets = [{"id": i, "label": l} for i, l in HOST_TARGETS]
    sites = []
    for d, t in web_hosts(v):
        pending = bool(_tls_manager and (d not in _tls_manager.names() or _tls_manager.needs_expand()))
        info = ("HTTPS ist aus" if not on else "Zertifikat wird um diese Domain erweitert …" if pending
                else "Hauptname des Zertifikats" if d == dom else "gleiches Zertifikat")
        if t == "portal" and not v.get("portal.enabled"):
            info += " · Portal-Seite ist aus – zeigt das Dashboard"
        sites.append({"domain": d, "label": "🔒 Hauptname" if d == dom else "", "target": t, "targets": targets,
                      "https": on and cert is not None and not pending, "cert": cert if on and not pending else None,
                      "dns": await asyncio.to_thread(_dns, d), "info": info})
    waiting = set(json.loads(ctx.db.kv_get("mail.dns_waiting") or "[]"))
    for mh in mailcfg.cert_names(v):
        pending = bool(_tls_manager and (mh not in _tls_manager.names() or _tls_manager.needs_expand()))
        if mh in waiting:
            sites.append({"domain": mh, "label": "", "target_label": "✉️ Mail" if mh.startswith("mail.") else "✉️ MTA-STS",
                          "https": False, "cert": None, "dns": await asyncio.to_thread(_dns, mh), "remove": False, "renew": False,
                          "info": "wartet auf DNS – kommt automatisch aufs Zertifikat, sobald der Eintrag auf diesen Server zeigt"})
            continue
        sites.append({"domain": mh, "label": "", "target_label": "✉️ Mail" if mh.startswith("mail.") else "✉️ MTA-STS",
                      "https": on and cert is not None and not pending, "cert": cert if on and not pending else None,
                      "dns": await asyncio.to_thread(_dns, mh), "remove": False,
                      "info": ("HTTPS ist aus – der Mailserver braucht das Let's-Encrypt-Zertifikat" if not on else
                               "Zertifikat wird um diese Domain erweitert …" if pending else "gleiches Zertifikat – Postfix und Dovecot nutzen es")})
    hint = "HTTPS ist an, aber es ist keine Domain eingetragen." if on and not dom else \
        ("HTTPS ist eingeschaltet, läuft aber erst nach einem Neustart des Dashboards." if on and _tls_manager is None else "")
    has_live = any(t == "live" for _, t in web_hosts(v))
    add = {"allowed": True, "email": v.get("https.email", ""), "staging": bool(v.get("https.staging")),
           "placeholder": "news.example.org" if dom else "frn.example.org", "targets": targets, "target": "portal" if has_live else "live",
           "button": "Domain eintragen & Zertifikat holen",
           "reason": ("Jede Domain oder Subdomain zeigt, was du unter „Zeigt“ wählst: 🎙️ das Live-Dashboard oder 📰 die Portal-Seite mit den "
                      "News – jederzeit umstellbar. Vorschlag nach dem Namen: www.… und die Hauptdomain → 📰 Portal, frn…. → 🎙️ Live. "
                      "Alle Domains kommen auf ein Let's-Encrypt-Zertifikat; die DNS-Einträge müssen auf diesen Server zeigen.")}
    return {"intro": "Eigene Domains und Subdomains mit kostenlosem Zertifikat von Let's Encrypt – je Domain wählbar, ob sie das 🎙️ Live-Dashboard "
                     "oder die 📰 Portal-Seite zeigt. Die 📰 Portal-Seite ist die Startseite: Namen ohne eigenen Eintrag zeigen bei www.… und "
                     "der Hauptdomain das Portal, bei frn…. das Live-Dashboard, sonst (z. B. IP-Adresse) die Startseite aus 📰 Portal → ⚙️ "
                     "Portal-Seite; das Live-Dashboard gibt es immer auch unter /dashboard. Das Dashboard macht HTTPS selbst (certbot, ohne nginx). Voraussetzung: die Domains "
                     "zeigen per DNS auf diesen Server und der HTTP-Port (Let's Encrypt prüft immer auf 80) und der HTTPS-Port sind aus dem "
                     "Internet erreichbar (siehe 🔌 Ports).",
            "hint": hint, "sites": sites, "renew_auto": True if (on and _tls_manager is not None) else None,
            "options": [{"key": "https.enabled", "label": "HTTPS mit Let's Encrypt", "value": on,
                         "help": "Aus = nur http://IP:Web-Port. Ein- und Ausschalten startet das Dashboard neu."}],
            "add": add}


def _restart_soon(why: str) -> None:
    from .n8_crash import mark_planned
    mark_planned(str(DATA), "frnadn.service", why)
    asyncio.get_running_loop().call_later(1.0, os._exit, 3)


@app.post("/api/admin/domains")
async def admin_domains_add(request: Request):
    b = await body(request)
    dom = str(b.get("domain") or "").strip().lower().rstrip(".")
    if not _HOST_RE.fullmatch(dom):
        raise HTTPError(400, "Keine gültige Domain")
    hosts = web_hosts()
    target = str(b.get("target") or auto_target(dom) or ("portal" if any(t == "live" for _, t in hosts) else "live"))
    if target not in dict(HOST_TARGETS):
        raise HTTPError(400, "Unbekanntes Ziel")
    if dom in dict(hosts) or dom in mailcfg.cert_names(ctx.settings.all()):
        raise HTTPError(400, "Diese Domain ist schon eingetragen.")
    what = "📰 Portal-Seite" if target == "portal" else "🎙️ Live-Dashboard"
    main = str(ctx.settings.get("https.domain") or "").strip().lower()
    if main:                                    # a further domain on the same certificate
        mail_kick()
        await _save(request, {**_hosts_changes(hosts + [(dom, target)]),
                              "https.email": str(b.get("email") or ctx.settings.get("https.email") or "").strip()})
        if ctx.settings.get("https.enabled"):
            if _tls_main is not None:            # 2.27: the certificate is extended in place – no restart
                ctx.tasks.append(asyncio.ensure_future(tls_refresh(f"Domain {dom}")))
                return {"ok": True, "message": f"{dom} zeigt jetzt die {what}. Das Zertifikat wird im laufenden Betrieb erweitert – "
                                               f"in einer Minute unter https://{dom}/ öffnen."}
            _restart_soon("Domain hinzugefügt")
            return {"ok": True, "message": f"{dom} zeigt jetzt die {what}. Das Dashboard startet neu und erweitert das Zertifikat – "
                                           f"in einer Minute unter https://{dom}/ öffnen."}
        return {"ok": True, "message": f"{dom} zeigt jetzt die {what} (HTTPS ist aus: http://{dom}/)."}
    await _save(request, {**_hosts_changes([(dom, target)] + hosts), "https.domain": dom, "https.email": str(b.get("email") or "").strip(),
                          "https.staging": bool(b.get("staging")), "https.enabled": True})
    _restart_soon("HTTPS/Domain geändert")
    return {"ok": True, "message": f"{dom} eingetragen ({what}), HTTPS ist an. Das Dashboard startet neu und holt das Zertifikat – "
                                   f"in einer Minute unter https://{dom}/ öffnen."}


@app.post("/api/admin/domains/{domain}/target")
async def admin_domains_target(domain: str, request: Request):
    b = await body(request)
    d, target = domain.strip().lower(), str(b.get("target") or "")
    if target not in dict(HOST_TARGETS):
        raise HTTPError(400, "Unbekanntes Ziel")
    hosts = web_hosts()
    if d not in dict(hosts):
        raise HTTPError(404, "Diese Domain ist nicht eingetragen.")
    await _save(request, _hosts_changes([(h, target if h == d else t) for h, t in hosts]))
    what = "die 📰 Portal-Seite" if target == "portal" else "das 🎙️ Live-Dashboard"
    note = " (Die Portal-Seite ist aus – bis sie unter 📰 Portal eingeschaltet ist, zeigt die Domain das Dashboard.)" \
        if target == "portal" and not ctx.settings.get("portal.enabled") else ""
    return {"ok": True, "message": f"{d} zeigt jetzt {what} – sofort, ohne Neustart.{note}"}


@app.post("/api/admin/domains/{domain}/renew")
async def admin_domains_renew(domain: str, request: Request):
    need_admin(request)
    if _tls_manager is None:
        raise HTTPError(400, "HTTPS läuft noch nicht – erst einschalten und das Dashboard neu starten.")
    if domain.strip().lower() not in _tls_manager.names():
        _restart_soon("Zertifikat um eine Domain erweitern")
        return {"ok": True, "message": "Die Domain ist noch nicht im laufenden Zertifikat – das Dashboard startet neu und erweitert es."}
    fresh = not _tls_manager.have_cert() or _tls_manager.needs_expand()
    ok = await (_tls_manager.obtain() if fresh else _tls_manager.renew())
    have = _tls_manager.have_cert()
    return {"ok": bool(ok) or have, "message": "Zertifikat geholt bzw. aktuell." if ok or have else
            "certbot ist fehlgeschlagen – zeigt die Domain auf diesen Server und ist Port 80 von außen erreichbar? Einzelheiten im Log."}


@app.delete("/api/admin/domains/{domain}")
async def admin_domains_remove(domain: str, request: Request):
    d = domain.strip().lower()
    hosts = web_hosts()
    if d not in dict(hosts):
        raise HTTPError(404, "Diese Domain ist nicht eingetragen.")
    rest = [(h, t) for h, t in hosts if h != d]
    main = str(ctx.settings.get("https.domain") or "").strip().lower()
    if d != main:
        await _save(request, _hosts_changes(rest))
        if ctx.settings.get("https.enabled"):
            if _tls_main is not None:
                ctx.tasks.append(asyncio.ensure_future(tls_refresh(f"Domain {d} entfernt")))
            else:
                _restart_soon("Domain entfernt")
        return {"ok": True, "message": f"{domain} entfernt." + (" Die Portal-Seite bleibt unter /portal erreichbar." if dict(hosts)[d] == "portal" else "")}
    if rest:                                    # the next domain becomes the certificate's main name
        await _save(request, {**_hosts_changes(rest), "https.domain": rest[0][0]})
        _restart_soon("Hauptdomain entfernt")
        return {"ok": True, "message": f"{domain} entfernt – {rest[0][0]} ist jetzt der Hauptname des Zertifikats. Das Dashboard startet neu."}
    await _save(request, {**_hosts_changes([]), "https.domain": "", "https.enabled": False})
    _restart_soon("HTTPS/Domain geändert")
    return {"ok": True, "message": f"{domain} entfernt, HTTPS ist aus. Das Dashboard startet neu."}


@app.post("/api/admin/domains/options")
async def admin_domains_options(request: Request):
    b = await body(request)
    if "https.enabled" not in b:
        raise HTTPError(400, "unbekannte Option")
    await _save(request, {"https.enabled": bool(b["https.enabled"])})
    _restart_soon("HTTPS ein/aus")
    return {"ok": True, "message": "HTTPS " + ("eingeschaltet" if b["https.enabled"] else "ausgeschaltet") + " – das Dashboard startet neu."}


@app.post("/api/admin/power")
async def power(request: Request):
    u = need_admin(request)
    if u["role"] != "superadmin":
        raise HTTPError(403, "Only the superadmin may reboot the machine.")
    b = await body(request)
    try:
        r = await ctx.system.power(str(b.get("action", "")))
    except ValueError as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit(str(b.get("action")), u["username"], "", ip_of(request))
    return {"ok": r["rc"] == 0}


# ---------------------------------------------------------------- Dienste, Berechtigungen & sudo, Update-Protokoll (scripts/n8-admin.sh)
@app.get("/api/admin/services")
async def services_list(request: Request):
    need_admin(request)
    return {"ready": ctx.n8.ready, "units": await ctx.n8.units()}


@app.post("/api/admin/services/{unit}/{action}")
async def services_action(unit: str, action: str, request: Request):
    u = need_admin(request)
    ok, out = await ctx.n8.unit_action(unit, action)
    ctx.auth.audit("service", u["username"], f"{action} {unit}: {'ok' if ok else out[:120]}", ip_of(request))
    if not ok:
        raise HTTPError(400, out or "failed")
    if unit == "frn-server.service":
        await asyncio.sleep(1.5)
        await ctx.server.poll_service()
    return {"ok": ok, "message": out, "units": await ctx.n8.units(), "self": action in ("restart", "stop") and unit == own_unit()}


@app.get("/api/admin/perms")
async def perms_check(request: Request):
    need_admin(request)
    return await ctx.n8.check_perms()


@app.post("/api/admin/perms/fix")
async def perms_fix(request: Request):
    u = need_admin(request)
    ok, out = await ctx.n8.fix_perms()
    ctx.auth.audit("perms_fix", u["username"], "ok" if ok else "errors remain", ip_of(request))
    return {"ok": ok, "message": out, "check": await ctx.n8.check_perms()}


# Abstürze (N8 Kit 1.3): crash-hook von scripts/n8-admin.sh (auch für den Java-FRN-Server), Keep-Alive und n8_crash.CrashWatch
# schreiben <Datenordner>/crashes.jsonl – gleiche Adressen in allen N8-Systemen
@app.get("/api/admin/crashes")
async def crashes_get(request: Request):
    need_admin(request)
    return await asyncio.to_thread(ctx.n8.crashes)


@app.get("/api/admin/crashes/{cid}")
async def crash_get(cid: str, request: Request):
    need_admin(request)
    txt = await asyncio.to_thread(ctx.n8.crash_log, cid)
    if txt is None:
        raise HTTPError(404, "Befund nicht gefunden")
    return {"id": cid, "log": txt}


@app.post("/api/admin/crashes/ack")
async def crashes_ack(request: Request):
    need_admin(request)
    b = await body(request)
    b = b if isinstance(b, dict) else {}
    ids = b.get("ids") if isinstance(b.get("ids"), list) else []
    return await asyncio.to_thread(ctx.n8.crash_ack, [str(i) for i in ids][:500], bool(b.get("all")))

@app.post("/api/admin/crashes/delete")
async def crashes_delete(request: Request):
    need_admin(request)
    b = await body(request)
    b = b if isinstance(b, dict) else {}
    ids = b.get("ids") if isinstance(b.get("ids"), list) else []
    return await asyncio.to_thread(ctx.n8.crash_delete, [str(i) for i in ids][:500], bool(b.get("all")))


@app.get("/api/admin/keepalive")
async def keepalive_get(request: Request):
    need_admin(request)
    return ctx.n8.keepalive()


@app.post("/api/admin/keepalive")
async def keepalive_set(request: Request):
    u = need_admin(request)
    b = await body(request)
    try:
        c = ctx.n8.keepalive_set(b)
    except (ValueError, TypeError) as e:
        raise HTTPError(400, str(e))
    ctx.auth.audit("keepalive", u["username"], ", ".join(f"{k}={'…' if 'url' in k and v else v}" for k, v in c.items()), ip_of(request))
    return ctx.n8.keepalive()


@app.get("/api/n8/health")
async def n8_health(request: Request):
    """Für den Keep-Alive (scripts/n8-admin.sh): Zustand der Teile – nur direkt von diesem Rechner, nie über einen Proxy."""
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1") or any(h in request.headers for h in ("x-forwarded-for", "x-real-ip", "forwarded", "via")):
        raise HTTPError(403, "local only")
    ctx.server.check_listen()          # 2.48: LISTEN socket counts, not only the line in the (hourly rotated) server.log
    st = ctx.server.state()
    ok = DEMO or bool(st.get("running"))
    why = ""
    if not ok:
        why = "FRN-Server " + (st.get("service") or "?")
        if st.get("service") == "active":
            why += f" – kein LISTEN-Socket auf Port {ctx.server.frn_port()}"
        if st.get("error"):
            why += f" ({st['error']})"
    return {"ok": True, "items": {
        "web": {"ok": True},
        "frn": {"ok": ok, "why": why, "listen": st.get("listen") or [], "source": st.get("listen_src") or ""},
        "sysman": {"ok": True, "warning": st.get("error") or ""},
    }}


@app.get("/api/admin/update-log")
async def update_log(request: Request):
    need_admin(request)
    return ctx.n8.update_state()


@app.get("/api/admin/logs")
async def logs(request: Request):
    need_admin(request)
    return {"entries": list(ctx.live.events)}


@app.get("/api/admin/journal")
async def journal(request: Request, lines: int = 300, unit: str = "frnadn", quiet: bool = False):
    """quiet=1 (2.48): harmless lines of the Java server (stations disconnecting, connections without FRN login) are counted
    at the top instead of shown."""
    need_admin(request)
    text = await ctx.system.journal(lines, "frn-server" if unit == "frn-server" else "frnadn")
    return {"text": quiet_text(text) if quiet else text}


@app.get("/api/admin/frnlog")
async def frnlog(request: Request, lines: int = 400, quiet: bool = False):
    """The last lines of server.log of the FRN server (passwords are masked by the server itself)."""
    need_admin(request)
    path = FRN_HOME / "logs" / "server.log"
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 400_000))
            text = f.read().decode("utf-8", "replace")
    except FileNotFoundError:
        return {"text": f"{path} does not exist yet – has the FRN server been started?"}
    text = "\n".join(text.splitlines()[-min(max(lines, 10), 3000):])
    return {"text": quiet_text(text) if quiet else text}


@app.get("/api/admin/visits")
async def visits(request: Request, limit: int = 200):
    need_admin(request)
    rows = ctx.db.q("SELECT * FROM visits ORDER BY login_ts DESC LIMIT ?", (min(max(limit, 1), 1000),))
    return {"entries": [dict(r) for r in rows]}


# ---------------------------------------------------------------- background
async def hourly_update_check() -> None:
    """One check shortly after start, then at every full hour. Never installs anything by itself."""
    await asyncio.sleep(30)
    while True:
        next_check = (int(time.time() // 3600) + 1) * 3600 + 5
        try: await check_all_updates(True)
        except Exception: log.exception("update check")
        await asyncio.sleep(max(1, next_check - time.time()))


def _seconds_to_local_midnight() -> float:
    now = time.time()
    tomorrow = datetime.fromtimestamp(now).date() + timedelta(days=1)
    midnight = time.mktime((tomorrow.year, tomorrow.month, tomorrow.day, 0, 0, 0, -1, -1, -1))
    return max(1.0, midnight - now)


async def midnight_site_icon_refresh() -> None:
    """Refresh the linked website icons at local midnight."""
    while True:
        await asyncio.sleep(_seconds_to_local_midnight())
        try:
            cfg = linkstore.read(LINKS_FILE)
            urls = [item["url"] for item in cfg["items"] if item.get("site_icon", True)]
            await asyncio.to_thread(siteicons.refresh_many, ctx.db, urls, True)
            log.info("Midnight site icon refresh completed (%s links)", len(urls))
        except Exception:
            log.exception("midnight site icon refresh")

# ---------------------------------------------------------------- public FRN error log (freeradionetwork.de)
_ERRLOG_SEEN: set = set()
if DEMO:   # demo without internet: a typical log with entries about the demo server
    def _demo_errorlog(timeout: float) -> str:
        ago = lambda m: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - m * 60))  # noqa: E731
        hint = " - Hint: Perform an FRN password request and use the assigned FRN password !"
        lines = [f"{ago(50 - i * 5)} ERROR - Server [frn-demo.example.org:10024], DE, Request SC - wrong FRN password{hint}" for i in range(6)]
        lines += [f"{ago(31)} ERROR - Server [frn-demo.example.org:10024], DE, Request SC - multiple connections at the same time "
                  "with the same connection data are not permitted",
                  f"{ago(9)} ERROR - Server [uhf3radionet.ddns.net:10024], GR, Request SC - not listening on specified port - Hint: "
                  "Check the firewall settings and port forwarding settings, if applicable !",
                  f"{ago(2)} ERROR - Client [DL9XYZ, Gateway], DE/DE, Request CC - wrong FRN password{hint}"]
        return json.dumps({"log": "\n".join(lines)})
    frn_errorlog._get = _demo_errorlog


def errorlog_scope() -> Tuple[List[str], List[str]]:
    """Callsigns and server addresses whose entries in the public FRN error log concern this server: the own server
    address, the owner's callsign and stations refused on this server in the last hour."""
    s = ctx.settings.all()
    calls = [s.get("frn.owner_callsign") or ""]
    now = time.time()
    for e in list(ctx.live.events):
        if e.get("kind") == "denied" and e.get("ts", 0) > now - 3600:
            calls.append(str(e.get("text", "")).split(" ", 1)[0])
    # Master & Backup: auch der Partner (dieselben Räume, oft dieselben Probleme – z. B. dasselbe FRN-Konto)
    hosts = [s.get("frn.address") or ""]
    if s.get("cluster.role") in ("master", "backup"):
        hosts.append(s.get("frn.backup_host") or cluster.peer_host(s.get("cluster.peer_url")))
    return [c for c in dict.fromkeys(calls) if c and c != "?"], [h for h in dict.fromkeys(hosts) if h]


async def errorlog_watch() -> None:
    """Look into the public FRN error log and report new entries about this server as event (once per message)."""
    entries, err = await frn_errorlog.fetch(force=True)
    if err:
        return
    calls, hosts = errorlog_scope()
    recent = [e for e in frn_errorlog.relevant(entries, calls, hosts) if e["time"] >= time.time() - 1800]
    for g in frn_errorlog.summarize(recent)[:5]:
        key = (g["kind"], g["id"], g["message"], g["first"])
        if key in _ERRLOG_SEEN:
            continue
        _ERRLOG_SEEN.add(key)
        who = f"client {g['id']}" + (f", {g['name']}" if g["name"] else "") if g["kind"] == "Client" else f"server {g['id']}"
        ctx.live.frn_errorlog(f"FRN error log: {who} – {g['message']}" + (f" ({g['count']}× since {g['first'][11:16]})" if g["count"] > 1 else "")
                              + (f" → {g['hint']}" if g["hint"] else ""))


@app.get("/api/admin/frn-errorlog")
async def frn_errorlog_get(request: Request, force: bool = False):
    """Public FRN error log of freeradionetwork.de – entries about this server (address, owner, refused stations)."""
    need_admin(request)
    calls, hosts = errorlog_scope()
    entries, err = await frn_errorlog.fetch(force=force)
    mine = frn_errorlog.relevant(entries, calls, hosts)
    seen = {(e["ts"], e["kind"], e["id"]) for e in mine}
    return {"ok": not err, "error": err, "page": frn_errorlog.PAGE, "fetched": frn_errorlog._cache["t"], "total": len(entries),
            "span": [entries[0]["ts"], entries[-1]["ts"]] if entries else None, "scope": {"callsigns": calls, "servers": hosts},
            "mine": frn_errorlog.summarize(mine),
            "others": frn_errorlog.summarize([e for e in entries if (e["ts"], e["kind"], e["id"]) not in seen])[:15]}


_ERRLOG_STATE = {"sig": None, "at": 0.0}


async def errorlog_on_problem() -> None:
    """Wie in N8 Crosslink: sobald der FRN-Server ein Problem meldet (Ablehnung durch den SystemManager, Ende, Neustart),
    nach ein paar Sekunden im öffentlichen Fehlerprotokoll nachsehen – dort steht der Grund, den der Server selbst nicht nennt.
    Höchstens einmal pro Minute; der Grund landet im Ereignisprotokoll."""
    st = ctx.server.state()
    sig = (bool(st.get("error")), st.get("error") or "", st.get("restarts") or 0, st.get("service"))
    prev, _ERRLOG_STATE["sig"] = _ERRLOG_STATE["sig"], sig
    if prev is None or sig == prev:
        return
    problem = bool(st.get("error")) or (st.get("restarts") or 0) > (prev[2] or 0) or st.get("service") not in ("active",)
    if problem and time.time() - _ERRLOG_STATE["at"] > 60:
        _ERRLOG_STATE["at"] = time.time()
        await asyncio.sleep(4)                       # der SystemManager schreibt den Eintrag kurz nach der Ablehnung
        await errorlog_watch()


async def background() -> None:
    n = 0
    while True:
        try:
            # public FRN error log: right after a problem of the FRN server, every 2 minutes while the SystemManager reports
            # one, otherwise every 10 minutes – new reasons go to the events (like N8 Crosslink)
            if not DEMO and ctx.settings.get("frn.address") and not ctx.settings.get("frn.standalone"):
                await errorlog_on_problem()
                if n % (24 if ctx.server.error else 120) == 7:
                    await errorlog_watch()
            if n % 12 == 0:
                ctx.live.sample()
            if n % 720 == 5:
                await asyncio.to_thread(cleanup)
            if n % 720 == 9:                            # 🧹 2.44: weekly database maintenance, checked every hour
                await dbmaint_check()
            if n % 12 == 3:                             # 💬 every minute: planned chat clean-up, leave idle chat rooms
                await chat_scheduled()
                await ctx.chat.tidy()
        except Exception:
            log.exception("background")
        n += 1
        await asyncio.sleep(5)


def cleanup() -> Dict[str, int]:
    """Every hour: old talks, logins, chat and samples go – in batches (2.44), so the live data never waits for a big DELETE."""
    s = ctx.settings.all()
    now = time.time()
    out = {"talks": ctx.db.purge("talks", "ts < ?", (now - s["data.talk_days"] * 86400,)),
           "visits": ctx.db.purge("visits", "login_ts < ?", (now - s["data.visit_days"] * 86400,)),
           "chat": ctx.db.purge("chat", "ts < ?", (now - s["data.chat_days"] * 86400,)),
           "samples": ctx.db.purge("samples", "ts < ?", (now - 400 * 86400,)),
           "sessions": ctx.db.purge("sessions", "expires_at < ?", (now,)),
           "oauth": ctx.db.purge("mcp_oauth", "expires_at < ?", (now - 86400,)),
           "mail_oauth": fmoauth.cleanup(ctx.db)}
    ctx.db.x("PRAGMA optimize")
    return out


# ---------------------------------------------------------------- 🧹 2.44: weekly database maintenance (n8_dbmaint.py)
DBMAINT_KEY, DBMAINT_HIST = "dbmaint.last", "dbmaint.history"
_DBMAINT_RUN = threading.Lock()


def _dbmaint_last() -> Optional[Dict[str, Any]]:
    try:
        d = json.loads(ctx.db.kv_get(DBMAINT_KEY) or "null")
        return d if isinstance(d, dict) else None
    except ValueError:
        return None


def _dbmaint_plan() -> Tuple[int, int]:
    """(weekday as in time.localtime – 0 = Monday, hour); the setting counts like cron (0 = Sunday)."""
    s = ctx.settings.all()
    try:
        wd = (int(s.get("dbmaint.weekday") or 0) - 1) % 7
    except ValueError:
        wd = 6
    return wd, max(0, min(23, int(s.get("dbmaint.hour") or 0)))


def db_maintenance(actor: str = "auto", vacuum: bool = False) -> Dict[str, Any]:
    """Purge old data, check, shrink, optimize, checkpoint – result in kv dbmaint.last (+ the last 12 in dbmaint.history)."""
    if not _DBMAINT_RUN.acquire(blocking=False):
        return {"ok": False, "error": "The maintenance is running already.", "running": True}
    try:
        def purge() -> Dict[str, int]:
            out = cleanup()
            out["portal_visits"] = fpstats.cleanup(ctx.db, ctx.settings.get("stats.portal_days") or 400) or 0
            return out
        res = ctx.db.maintain(purge=purge, vacuum=vacuum, actor=actor, log=log.warning)
        ctx.db.kv_set(DBMAINT_KEY, json.dumps(res))
        try:
            hist = json.loads(ctx.db.kv_get(DBMAINT_HIST) or "[]")
        except ValueError:
            hist = []
        hist = ([{k: res.get(k) for k in ("time", "ok", "mode", "duration", "freed_bytes", "check", "error", "actor")}]
                + [h for h in hist if isinstance(h, dict)])[:12]
        ctx.db.kv_set(DBMAINT_HIST, json.dumps(hist))
        mb = (res.get("freed_bytes") or 0) / 1048576
        if res.get("ok"):
            log.info("database maintenance: %s, %.1f MB freed, %.1f s", res.get("mode"), mb, res.get("duration") or 0)
            ctx.live.config_changed(f"🧹 Database optimized ({res.get('mode')}, {mb:.1f} MB freed, {res.get('duration', 0):.1f} s)")
        else:
            log.error("database maintenance failed: %s", res.get("error"))
            ctx.live.config_changed(f"⚠️ Database maintenance failed: {res.get('error')}")
        return res
    finally:
        _DBMAINT_RUN.release()


async def dbmaint_check() -> None:
    """Called every hour from background(): runs the maintenance when it is due."""
    if not ctx.settings.get("dbmaint.on"):
        return
    wd, hour = _dbmaint_plan()
    if fdbmaint.due(_dbmaint_last(), weekday=wd, hour=hour):
        await asyncio.to_thread(db_maintenance, "auto")


def _dbmaint_status() -> Dict[str, Any]:
    wd, hour = _dbmaint_plan()
    last = _dbmaint_last()
    with ctx.db.lock:
        info = fdbmaint.info(ctx.db.conn, ctx.db.path)
    try:
        hist = json.loads(ctx.db.kv_get(DBMAINT_HIST) or "[]")
    except ValueError:
        hist = []
    return {"on": bool(ctx.settings.get("dbmaint.on")), "weekday": wd, "hour": hour, "info": info, "last": last,
            "history": hist, "next": fdbmaint.next_run(last, weekday=wd, hour=hour) if ctx.settings.get("dbmaint.on") else None,
            "running": _DBMAINT_RUN.locked(), "encrypted": ctx.db.encrypted, "version": fdbmaint.VERSION}


@app.get("/api/admin/dbmaint")
async def dbmaint_status(request: Request):
    need_admin(request)
    return await asyncio.to_thread(_dbmaint_status)


@app.post("/api/admin/dbmaint/run")
async def dbmaint_run(request: Request):
    """🧹 Optimize now – with {"vacuum": true} a full VACUUM (also defragments; holds the database a moment)."""
    u = need_admin(request)
    b = await body(request)
    vac = bool(b.get("vacuum"))
    ctx.auth.audit("db_maintenance", u["username"], "full VACUUM" if vac else "optimize", ip_of(request))
    res = await asyncio.to_thread(db_maintenance, u["username"], vac)
    if res.get("running"):
        raise HTTPError(409, res["error"])
    return {"ok": bool(res.get("ok")), "result": res, "status": await asyncio.to_thread(_dbmaint_status)}


async def _startup() -> None:
    global ctx
    if ctx is None:
        ctx = Ctx()
    ctx.auth.on_mail_change = _mail_users_changed      # ✉️ new users / passwords → mailbox list of the mail server
    ctx.store.ensure_rooms()
    fwidgets.ensure_builtin(ctx.db)                     # 🧩 the three boxes of the own FRN server on the portal page
    try:
        fgallery.ensure_set(ctx.db, STATIC)              # 🗂️ the N8schicht logo set in the gallery of the authoring system
    except Exception as e:  # noqa: BLE001
        log.warning("gallery: logo set not added: %s", e)
    if not ctx.db.kv_get("migr.client_timeout_300k"):   # 2.32.0: new default 5 min instead of 8 s
        stored = ctx.db.q("SELECT value FROM settings WHERE key='frn.client_timeout'")
        if stored and str(stored[0]["value"]).strip() in ("8000", "8000.0"):
            ctx.settings.update({"frn.client_timeout": 300000}, "update 2.32.0")
            log.info("Client-Zeitlimit: alter Standard 8000 ms → neuer Standard 300000 ms")
        ctx.db.kv_set("migr.client_timeout_300k", "1")
    try:
        n = fdl.migrate(ctx.db)                       # 2.62: older downloads get their project and part
        if n:
            log.info("Downloads: %d Einträge in Projekte/Bereiche einsortiert", n)
    except Exception as e:  # noqa: BLE001
        log.warning("downloads: migration: %s", e)
    if not ctx.db.kv_get("migr.mail_outbound"):           # 2.35: sending mode – who had an upstream keeps it, the others send directly
        if not ctx.db.q("SELECT 1 FROM settings WHERE key='mail.outbound'"):
            ctx.settings.update({"mail.outbound": "relay" if str(ctx.settings.get("mail.relay_host") or "").strip() else "direct"},
                                "update 2.35.0")
        ctx.db.kv_set("migr.mail_outbound", "1")
    for error in ctx.acls.sync_from_files():
        log.warning("ACL import: %s", error)
    configured_links = linkstore.read(LINKS_FILE)
    ctx.tasks.append(asyncio.create_task(asyncio.to_thread(
        siteicons.refresh_many, ctx.db, [x["url"] for x in configured_links["items"] if x.get("site_icon", True)]
        + ([partner_link()["url"]] if partner_link() else []))))
    ctx.server.reload_rooms()
    try:
        ctx.java.write_config()
    except OSError as e:
        log.error("cannot write the FRN server configuration: %s", e)
    if _cluster_get("cluster.guard") or account_conflict():
        await account_guard("startup")                 # Backup mit dem Konto des Masters: FRN-Server bleibt aus
    elif ctx.java.direct:
        await ctx.java.control("start")
    elif _RESTORED.get("ok"):
        await ctx.java.control("restart")             # the FRN server reads the restored configuration
        ctx.auth.audit("backup_restored", "system", (_RESTORED.get("manifest") or {}).get("created_by", ""), "")
    await ctx.server.start()
    ctx.tasks.append(asyncio.ensure_future(background()))
    ctx.tasks.append(asyncio.ensure_future(hourly_update_check()))
    ctx.tasks.append(asyncio.ensure_future(midnight_site_icon_refresh()))
    ctx.tasks.append(asyncio.ensure_future(cluster_hourly()))
    ctx.tasks.append(asyncio.ensure_future(cluster_auto_return()))
    ctx.tasks.append(asyncio.ensure_future(cluster_standby_watch()))    # 💤 2.55: backup in standby while the master runs
    _standby_cache()
    ctx.tasks.append(asyncio.ensure_future(widget_loop()))
    ctx.tasks.append(asyncio.ensure_future(author_daily()))
    if not DEMO:
        ctx.tasks.append(asyncio.ensure_future(legal_sync_loop()))     # ⚖️ 2.65: Impressum & Datenschutz vom Portal
    pend = _cluster_get("cluster.return_pending")
    if pend:                                           # dashboard restarted while stations were sent back: start FRN again
        ctx.tasks.append(asyncio.ensure_future(_return_restart(float(pend.get("start_at") or 0))))
    ctx.tasks.append(asyncio.ensure_future(mail_auto_loop()))      # ✉️ new mail domains → certificate → mail server


async def _shutdown() -> None:
    if ctx:
        await ctx.server.stop()
        await ctx.java.stop_child()
        for t in ctx.tasks:
            t.cancel()


CRASH_SERVICES = [   # welcher Teil des Dashboards steckt in einem Stack (Absturz-Befunde, auch für den crash-hook)
    (r"/frnadn/frn/", "FRN-Protokoll"), (r"/frnadn/live\.py$", "Live-Daten"), (r"/frnadn/(sysman|clientsw)\.py$", "System Manager"),
    (r"/frnadn/frn_errorlog\.py$", "FRN-Fehlerprotokoll"), (r"/frnadn/stats\.py$", "Statistik"), (r"/frnadn/db\.py$", "Datenbank"),
    (r"/frnadn/(backup|n8mig)\.py$", "Backup"), (r"/frnadn/updater\.py$", "Update-Prüfung"), (r"/frnadn/tls\.py$", "HTTPS"),
    (r"/frnadn/auth\.py$", "Anmeldung"), (r"/frnadn/(settings|system)\.py$", "Einstellungen & System"), (r"/frnadn/siteicons\.py$", "Site-Icons"),
    (r"/frnadn/app\.py$", "Dashboard"), (r"/(uvicorn|starlette|fastapi|websockets)/", "Webinterface"),
]


@contextlib.asynccontextmanager
async def lifespan(_app):
    if not DEMO:       # Absturz-Melder (N8 Kit): Hänger der Event-Loop, abgestürzte Tasks, harter Absturz → Admin → System → 💥 Abstürze
        try:
            from .n8_crash import CrashWatch
            CrashWatch(str(DATA), app="ADN-FRN-Server", unit="frnadn.service", services=CRASH_SERVICES).install()
        except Exception as e:  # noqa: BLE001
            log.warning("Absturz-Melder nicht aktiv: %s", e)
    await _startup()
    yield
    await _shutdown()


app.router.lifespan_context = lifespan
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


_tls_manager = None


class _Server:
    """Uvicorn server without per-instance signal handlers (HTTP + HTTPS share one process)."""
    @staticmethod
    def make(app_, **kwargs):
        import contextlib
        import uvicorn

        class Server(uvicorn.Server):
            @contextlib.contextmanager
            def capture_signals(self):
                yield

        kwargs.setdefault("log_level", "warning")
        kwargs.setdefault("access_log", False)
        kwargs.setdefault("loop", "asyncio")
        kwargs.setdefault("proxy_headers", True)
        kwargs.setdefault("forwarded_allow_ips", "127.0.0.1")
        kwargs.setdefault("timeout_graceful_shutdown", 5)   # ⚡ 2.59: open live streams of the portal page do not hold a restart
        for k, v in _sec.UVICORN_KWARGS.items():
            kwargs.setdefault(k, v)          # no "server: uvicorn" header
        return Server(uvicorn.Config(app_, **kwargs))


_SELF = {"host": "127.0.0.1", "port": 8090}


async def _serve(host: str, port: int) -> None:
    """Run the dashboard and (when enabled) the ACME HTTP listener + HTTPS server."""
    _SELF.update(host=host, port=port)
    import signal
    global ctx, _tls_manager, _tls_main
    if ctx is None:
        res = fbackup.apply_pending(DATA, FRN_HOME)      # restore prepared in the web interface: before the DB opens
        if res:
            _RESTORED.update(res)
            log.warning("Backup restored: %s", "ok" if res.get("ok") else res.get("error"))
        res = n8_dbcrypt.apply_pending(DATA, "frnadn.db")   # 🔐 assistant: encrypt the database before it is opened
        if res:
            log.warning("Database encryption: %s", "ok" if res.get("ok") else res.get("error"))
        ctx = Ctx()
    https_cfg = {
        "enabled": ctx.settings.get("https.enabled"),
        "domain": ctx.settings.get("https.domain"),
        "email": ctx.settings.get("https.email"),
        "staging": ctx.settings.get("https.staging"),
        "http_port": ctx.settings.get("https.http_port"),
        "port": ctx.settings.get("https.port"),
        "letsencrypt": True,
        # the portal page's own domain goes on the same certificate (one more name, SAN)
        "extra": _cert_plan()["extra"],          # further domains (Live, 📰 portal) and ✉️ mail names whose DNS is ready          # ✉️ mail.<domain> (and mta-sts.<domain>) of N8 Mail
    }
    servers, server_tasks, helpers = [], [], []
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()

    def stop_all():
        stopping.set()
        for srv in servers:
            srv.should_exit = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_all)
        except (NotImplementedError, RuntimeError):
            pass

    async def serve_contained(srv):
        try:
            await srv.serve()
        except SystemExit:
            log.exception("Uvicorn server exited unexpectedly")

    async def start(srv, optional=False):
        servers.append(srv)
        task = asyncio.create_task(serve_contained(srv))
        while not srv.started and not task.done() and not stopping.is_set():
            await asyncio.sleep(0.05)
        if not srv.started and not stopping.is_set():
            servers.remove(srv)
            if optional:
                return None
            raise RuntimeError(f"Dashboard-Port {srv.config.port} ist belegt oder nicht erlaubt.")
        server_tasks.append(task)
        return srv

    if https_cfg["enabled"]:
        from .tls import CertManager, build_http_app
        cm = CertManager(https_cfg, DATA)
        _tls_manager = cm
        http_app = build_http_app(cm, redirect=True)
        await start(_Server.make(http_app, host=host, port=cm.http_port, lifespan="off"), optional=False)

        def tls_server(lifespan):
            return _Server.make(app, host=host, port=cm.https_port, lifespan=lifespan,
                                ssl_certfile=cm.cert_file, ssl_keyfile=cm.key_file)

        async def renew_loop(main_server):
            while not stopping.is_set():
                await asyncio.sleep(12 * 3600)
                if await cm.renew() and main_server.config.ssl is not None:
                    main_server.config.ssl.load_cert_chain(cm.cert_file, cm.key_file)
                    log.info("Let's Encrypt Zertifikat neu geladen.")
                    await _mail_after_cert("certs")

        if cm.have_cert():
            main = await start(tls_server("on"))
            _tls_main = main
            log.info("Dashboard HTTPS aktiv: %s", cm.https_url())
            if port not in (cm.http_port, cm.https_port):
                await start(_Server.make(http_app, host=host, port=port, lifespan="off"), optional=True)
            helpers.append(asyncio.create_task(renew_loop(main)))

            async def expand(main_server):
                """A domain was added (portal): fetch the certificate with all names, then reload it in place."""
                if await cm.obtain() and main_server.config.ssl is not None:
                    main_server.config.ssl.load_cert_chain(cm.cert_file, cm.key_file)
                    log.info("Zertifikat jetzt für %s", ", ".join(cm.names()))
                    await _mail_after_cert("apply")
                elif not stopping.is_set():
                    log.error("Zertifikat für %s konnte nicht erweitert werden – DNS und Port 80 prüfen", ", ".join(cm.names()))

            if cm.needs_expand():
                helpers.append(asyncio.create_task(expand(main)))
        else:
            # Keep the dashboard available while certbot obtains its first certificate.
            fallback_port = port if port not in (cm.http_port, cm.https_port) else 8080
            await start(_Server.make(app, host=host, port=fallback_port, lifespan="on"))
            log.info("Noch kein Zertifikat. Dashboard vorübergehend unter http://%s:%s erreichbar.", host, fallback_port)

            async def obtain_then_serve():
                if await cm.obtain() and not stopping.is_set():
                    main = await start(tls_server("off"), optional=True)
                    if main:
                        global _tls_main
                        _tls_main = main
                        log.info("Let's Encrypt HTTPS ist aktiv: %s", cm.https_url())
                        await renew_loop(main)
                    else:
                        log.error("HTTPS-Port %s konnte nicht geöffnet werden.", cm.https_port)
                elif not stopping.is_set():
                    log.error("Let's Encrypt Zertifikat nicht verfügbar; Dashboard bleibt vorübergehend auf HTTP.")

            helpers.append(asyncio.create_task(obtain_then_serve()))
    else:
        await start(_Server.make(app, host=host, port=port, lifespan="on"))
        log.info("Dashboard HTTP aktiv auf %s:%s", host, port)

    # 🔐 2.57: Dovecot asks here whether an OAuth token is valid (XOAUTH2 / OAUTHBEARER) – only on 127.0.0.1
    auth_srv = _Server.make(mailauth_app, host="127.0.0.1", port=mailcfg.mailauth_port(), lifespan="off", log_level="warning")
    servers.append(auth_srv)
    helpers.append(asyncio.create_task(serve_contained(auth_srv)))

    stop_wait = asyncio.create_task(stopping.wait())
    if server_tasks:
        await asyncio.wait([*server_tasks, stop_wait], return_when=asyncio.FIRST_COMPLETED)
    stop_all()
    for task in helpers:
        task.cancel()
    pending = [task for task in server_tasks if not task.done()]
    if pending:
        await asyncio.wait(pending, timeout=8)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        asyncio.run(_serve(os.environ.get("FRNADN_BIND", "0.0.0.0"),
                           int(os.environ.get("FRNADN_PORT", "8080"))))
    except KeyboardInterrupt:
        pass
