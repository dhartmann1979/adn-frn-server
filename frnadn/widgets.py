"""🧩 Widgets of the portal page: shown at the side, in an order the admins choose.

Two kinds:

* the own FRN server – 📻 2.59: one compact box „FRN“ in the look of a radio display (who talks, who spoke last, numbers of the
  day, a graph of the last 24 hours, the address and a button to the live view). The older single boxes „Today“, „Rooms“ and
  „Connect“ are still there (switched off when „FRN“ comes) and can be switched on again.
* other N8 systems – HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot and N8 Gateway. ⚡ 2.66: systems that know it push their
  summary themselves whenever it changes (``store_push``, POST /api/n8/feed/push) – then they are asked only every 15 minutes.
  The others are asked every ``portal.widget_interval`` seconds for a short summary (n8feed.py, encrypted with the sync key of that system) and keeps
  the answer in SQLite (table ``portal_widgets``). Visitors only ever get the cached copy – a slow or switched-off system
  never slows down the portal page. N8 Hotspot and N8 Gateway are asked only in the local network.
"""
from __future__ import annotations

import json
import socket
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from . import emergency, n8feed

BUILTIN = {"frn": "📻 FRN", "frn_today": "📊 Today", "frn_rooms": "🎙️ Rooms", "frn_connect": "📻 Connect", "downloads": "⬇️ Downloads"}
REMOTE = {"hblink4": "📡 HBlink4 DMR", "crosslink": "🔀 N8 Crosslink", "hotspot": "📶 N8 Hotspot", "gateway": "🛰️ N8 Gateway", "groupware": "✉️ N8M-Groupware"}
LOCAL_ONLY = ("hotspot", "gateway")
KINDS = {**BUILTIN, **REMOTE}
STALE = 3                                   # missed answers (× interval) until a widget counts as stale
PUSH_ALIVE = n8feed.PUSH_BEAT + 60           # ⚡ 2.66: a widget counts as pushing while its last push is younger than this
PUSH_POLL = 900                             # … and is then asked only every 15 minutes (so the system keeps the push address)


class WidgetError(Exception):
    """Shown to the admin."""


OLD_FRN = ("frn_today", "frn_rooms", "frn_connect")     # the single boxes before 2.59


def ensure_builtin(db) -> None:
    """The built-in boxes (own FRN server, downloads) exist once – the first time in the order of before.

    📻 2.59: the box „FRN“ holds everything of the three single boxes. When it comes (new server or update), it takes the place
    of the first of them and the three are switched off – the admins can switch them on again in 📰 Portal → 🧩 Widgets."""
    rows = db.q("SELECT id, kind, position FROM portal_widgets ORDER BY position, id")
    have = {r["kind"] for r in rows}
    if "frn" not in have:
        old = [r for r in rows if r["kind"] in OLD_FRN]
        at = old[0]["position"] if old else 0
        db.tx([("UPDATE portal_widgets SET position=position+1 WHERE position>=?", (at,))] +
              [("UPDATE portal_widgets SET enabled=0 WHERE kind IN (%s)" % ",".join("?" * len(OLD_FRN)), OLD_FRN)] +
              [("INSERT INTO portal_widgets (kind, title, enabled, position, created_at) VALUES (?,?,?,?,?)", ("frn", "", 1, at, time.time()))])
        have.add("frn")
        fresh = not rows
    else:
        fresh = False
    pos = (db.q("SELECT COALESCE(MAX(position), -1) p FROM portal_widgets")[0]["p"] or 0) + 1
    for kind in BUILTIN:
        if kind not in have:
            db.x("INSERT INTO portal_widgets (kind, title, enabled, position, created_at) VALUES (?,?,?,?,?)",
                 (kind, "", 0 if fresh and kind in OLD_FRN else 1, pos, time.time()))
            pos += 1


def _row(r, admin: bool) -> Dict[str, Any]:
    d = dict(r)
    try:
        d["data"] = json.loads(d["data"]) if d["data"] else None
    except ValueError:
        d["data"] = None
    d["builtin"] = d["kind"] in BUILTIN
    d["kind_label"] = KINDS.get(d["kind"], d["kind"])
    d["local_only"] = d["kind"] in LOCAL_ONLY
    d["key_set"] = bool(d.pop("key", ""))
    d["push"] = bool(d.get("push_at")) and time.time() - float(d["push_at"]) < PUSH_ALIVE     # ⚡ 2.66: the system pushes
    if not admin:
        for k in ("url", "key_set", "error", "fetched_at", "created_at", "local_only", "push_at"):
            d.pop(k, None)
    return d


def list_all(db, admin: bool = True) -> List[Dict[str, Any]]:
    return [_row(r, admin) for r in db.q("SELECT * FROM portal_widgets ORDER BY position, id")]


def public(db, interval: int) -> List[Dict[str, Any]]:
    """What the portal page shows: enabled widgets in order; remote ones only with cached data."""
    out = []
    now = time.time()
    for w in list_all(db, admin=False):
        if not w["enabled"]:
            continue
        if not w["builtin"]:
            if not w["data"]:
                continue
            w["stale"] = not w.get("ok_at") or now - float(w["ok_at"]) > (PUSH_ALIVE if w.get("push") else max(STALE * interval, 180))
            w["link"] = w["link"] or ""
            lh = w["data"].get("last_heard") or []
            w["data"]["last_heard"] = lh[:max(0, int(w["lh_count"]))] if w["show_lh"] else []
        out.append(w)
    return out


# ---------------------------------------------------------------- checks
def _host_is_local(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        try:
            return n8feed.is_local(host)
        except ValueError:
            return False
    addrs = {i[4][0] for i in infos}
    return bool(addrs) and all(n8feed.is_local(a) for a in addrs)


def check_url(url: str, kind: str) -> str:
    url = (url or "").strip().rstrip("/")
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise WidgetError("Address: the dashboard address of the system, e.g. https://dmr.example.org or http://192.168.1.20")
    if kind in LOCAL_ONLY and not _host_is_local(p.hostname):
        raise WidgetError(f"{REMOTE[kind]} is asked only in the local network – enter its LAN address (e.g. http://192.168.1.20).")
    return url


def _link(v: str) -> str:
    v = (v or "").strip()
    if v and not urlparse(v).scheme in ("http", "https"):
        raise WidgetError("Link: an address starting with https:// or http://")
    return v[:300]


def save(db, b: Dict[str, Any]) -> Dict[str, Any]:
    wid = int(b.get("id") or 0)
    old = db.q("SELECT * FROM portal_widgets WHERE id=?", (wid,)) if wid else []
    if wid and not old:
        raise WidgetError("This widget does not exist.")
    kind = old[0]["kind"] if old else str(b.get("kind") or "")
    if kind not in KINDS:
        raise WidgetError("Unknown widget.")
    if not old and kind in BUILTIN:
        raise WidgetError("This widget exists already.")
    title = str(b.get("title") or "").strip()[:80]
    enabled = 1 if b.get("enabled", True) else 0
    show_lh = 1 if b.get("show_lh", True) else 0
    try:
        lh_count = max(0, min(8, int(b.get("lh_count", 5))))
    except (TypeError, ValueError):
        lh_count = 5
    if kind in BUILTIN:
        db.x("UPDATE portal_widgets SET title=?, enabled=? WHERE id=?", (title, enabled, wid))
        return get(db, wid)
    url = check_url(str(b.get("url") or ""), kind)
    key = str(b.get("key") or "")
    if key in ("", "••••••••") and old:
        key = old[0]["key"]
    if len(key) < n8feed.MIN_KEY:
        raise WidgetError(f"Sync key: at least {n8feed.MIN_KEY} characters – “🎲 New key” creates one.")
    link = _link(str(b.get("link") or ""))
    if old:
        changed = (url, key) != (old[0]["url"], old[0]["key"])
        db.x("UPDATE portal_widgets SET title=?, url=?, key=?, link=?, enabled=?, show_lh=?, lh_count=?" +
             (", data='', ok_at=NULL, error=''" if changed else "") + " WHERE id=?",
             (title, url, key, link, enabled, show_lh, lh_count, wid))
        return get(db, wid)
    pos = db.q("SELECT COALESCE(MAX(position), -1) p FROM portal_widgets")[0]["p"] + 1
    cur = db.x("INSERT INTO portal_widgets (kind, title, url, key, link, enabled, position, show_lh, lh_count, created_at) "
               "VALUES (?,?,?,?,?,?,?,?,?,?)", (kind, title, url, key, link, enabled, pos, show_lh, lh_count, time.time()))
    return get(db, cur.lastrowid)


def get(db, wid: int) -> Optional[Dict[str, Any]]:
    r = db.q("SELECT * FROM portal_widgets WHERE id=?", (wid,))
    return _row(r[0], True) if r else None


def delete(db, wid: int) -> None:
    r = db.q("SELECT kind FROM portal_widgets WHERE id=?", (wid,))
    if not r:
        raise WidgetError("This widget does not exist.")
    if r[0]["kind"] in BUILTIN:
        raise WidgetError("The widgets of the own FRN server cannot be deleted – switch them off.")
    db.x("DELETE FROM portal_widgets WHERE id=?", (wid,))


def order(db, ids: List[int]) -> None:
    have = [r["id"] for r in db.q("SELECT id FROM portal_widgets ORDER BY position, id")]
    try:
        ids = [int(i) for i in ids]
    except (TypeError, ValueError):
        raise WidgetError("Invalid order.") from None
    seq = [i for i in ids if i in have] + [i for i in have if i not in ids]
    db.tx([("UPDATE portal_widgets SET position=? WHERE id=?", (n, i)) for n, i in enumerate(seq)])


# ---------------------------------------------------------------- 🔗 links of the N8 network (2.39)
def network(db, portal: Optional[Dict[str, Any]] = None, exclude: Optional[int] = None) -> List[Dict[str, Any]]:
    """The portal itself and every remote system with a widget (enabled, with address) – for the link lists across the systems.
    ``portal``: {"title", "url"} of this server; ``exclude``: the widget that gets the list (it does not link to itself)."""
    out = [{"system": "frn", "title": portal["title"], "url": portal["url"], "local": False}] if portal and portal.get("url") else []
    if portal and portal.get("partner"):                                  # Master & Backup: the backup is in the list too
        out.append({"system": "frn", "title": portal["partner"]["title"], "url": portal["partner"]["url"], "local": False})
    for r in db.q("SELECT id, kind, title, url, data FROM portal_widgets WHERE enabled=1 AND url!='' ORDER BY position, id"):
        if r["kind"] not in REMOTE or r["id"] == exclude:
            continue
        try:
            name = (json.loads(r["data"]) if r["data"] else {}).get("title") or ""
        except ValueError:
            name = ""
        out.append({"system": r["kind"], "title": (r["title"] or name or REMOTE[r["kind"]].split(" ", 1)[1])[:60],
                    "url": r["url"].rstrip("/") + "/", "local": r["kind"] in LOCAL_ONLY})
    return out


def link_items(db, viewer_local: bool) -> List[Dict[str, Any]]:
    """Entries for the link list of the portal: every system with a widget, with its N8schicht logo (local-only ones only in the LAN)."""
    return [{"label": x["title"], "url": x["url"], "icon": n8feed.NET_ICONS.get(x["system"], "🔗"), "logo": f"/static/n8logos/{x['system']}-mini.svg",
             "system": x["system"], "new_tab": True, "site_icon": False, "auto": "n8net"}
            for x in network(db) if viewer_local or not x["local"]]


# ---------------------------------------------------------------- fetching (in a thread)
def fetch_one(db, wid: int, agent: str = "adn-frn-server", portal: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    r = db.q("SELECT * FROM portal_widgets WHERE id=?", (wid,))
    if not r or r[0]["kind"] in BUILTIN:
        raise WidgetError("This widget does not fetch anything.")
    w = r[0]
    now = time.time()
    try:
        if w["kind"] in LOCAL_ONLY:
            check_url(w["url"], w["kind"])      # the address may have changed in the DNS
        extra = {"links": network(db, portal, wid)} if portal else {}       # 🔗 2.39: the links go along
        if portal and portal.get("url"):
            extra["push"] = n8feed.push_target(portal["url"], wid)           # ⚡ 2.66: where the system may push its changes
        em = emergency.payload(db)
        if em:
            extra["emergency"] = em                                           # 🆘 2.69: the emergency access goes along (hash only)
        data = n8feed.fetch(w["url"], w["key"], 12, agent, extra)
        if data.get("feed") != 1:
            raise n8feed.FeedError("this is not a portal feed of an N8 system")
        emergency.ingest(db, wid, w["title"] or data.get("title") or w["kind"], data)   # takes the answer about it out of the data
        db.x("UPDATE portal_widgets SET data=?, fetched_at=?, ok_at=?, error='' WHERE id=?",
             (json.dumps(data, ensure_ascii=False), now, now, wid))
        return {"ok": True, "data": data}
    except (n8feed.FeedError, WidgetError) as e:
        db.x("UPDATE portal_widgets SET fetched_at=?, error=? WHERE id=?", (now, str(e)[:300], wid))
        return {"ok": False, "error": str(e)}


def due(db, now: Optional[float] = None) -> List[int]:
    """Widgets to ask now: every enabled remote one – the ones that push only every PUSH_POLL seconds."""
    now = time.time() if now is None else now
    out = []
    for r in db.q("SELECT id, push_at, fetched_at FROM portal_widgets WHERE enabled=1 AND kind NOT IN (%s) AND url!='' AND key!=''"
                  % ",".join("?" * len(BUILTIN)), tuple(BUILTIN)):
        pushing = r["push_at"] and now - float(r["push_at"]) < PUSH_ALIVE
        if pushing and r["fetched_at"] and now - float(r["fetched_at"]) < PUSH_POLL:
            continue
        out.append(r["id"])
    return out


# ---------------------------------------------------------------- ⚡ push of a system (2.66)
class PushError(Exception):
    def __init__(self, status: int, msg: str):
        super().__init__(msg)
        self.status = status


_REPLAY = n8feed.Replay()
_LAST_PUSH: Dict[int, float] = {}


def store_push(db, wid: int, blob: bytes, client_ip: str) -> Dict[str, Any]:
    """A system sends its summary by itself: check widget, address (Hotspot/Gateway only from the LAN), key, age and rate."""
    r = db.q("SELECT * FROM portal_widgets WHERE id=?", (wid,))
    if not r or r[0]["kind"] in BUILTIN or not r[0]["enabled"] or len(r[0]["key"] or "") < n8feed.MIN_KEY:
        raise PushError(404, "No such widget.")
    w = r[0]
    if w["kind"] in LOCAL_ONLY and not n8feed.is_local(client_ip):
        raise PushError(403, "Only from the local network.")
    now = time.time()
    if now - _LAST_PUSH.get(wid, 0) < n8feed.PUSH_MIN / 2:
        raise PushError(429, "Too often.")
    try:
        data = n8feed.open_push(blob, w["key"], _REPLAY)
    except n8feed.FeedError as e:
        raise PushError(403, str(e)) from None
    _LAST_PUSH[wid] = now
    emergency.ingest(db, wid, w["title"] or data.get("title") or w["kind"], data)   # 🆘 2.69: never stored with the public data
    db.x("UPDATE portal_widgets SET data=?, ok_at=?, push_at=?, error='' WHERE id=?", (json.dumps(data, ensure_ascii=False), now, now, wid))
    return data

