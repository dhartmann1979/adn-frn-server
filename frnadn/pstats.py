"""📈 Visitors of the portal page (2.41) and of every domain/subdomain (2.45) – privacy friendly: no cookies, no IP addresses stored, nothing sent to others.

* 2.45: the **server** counts every page it delivers (portal, article, downloads, live dashboard) for the domain it was asked
  for (www…, frn…, mail…) – without JavaScript, so blockers and old browsers do not hide visitors any more. Before 2.45 only
  the beacon of the portal page counted, and frn…, the backup and mail… were never counted.
* The pages report by ``navigator.sendBeacon`` to ``/portal/beacon`` only what the server cannot see: how many seconds a page
  was looked at (every 30 s while visible and when it is left) and the tabs of the live dashboard (statistics, stations, chat,
  webmail …).
* A visitor is ``SHA-256(salt of the day + IP + browser)`` shortened – the salt is random, lives only in memory and changes at
  midnight: a visitor can be counted within a day, but never followed over days, and the IP cannot be found out from the number.
* Country/region come from the local GeoIP database (geoip.py) at the first view of the day; the IP is then forgotten.
* Bots (user agents with bot/crawler/spider/preview …) and – unless wanted – logged-in admins are not counted.
* Kept ``stats.portal_days`` days (default 400), then deleted.
"""
from __future__ import annotations

import hashlib
import re
import secrets
import time
from typing import Any, Dict, List, Optional, Tuple

BOT = re.compile(r"bot|crawl|spider|slurp|preview|fetch|monitor|uptime|curl|wget|python|httpx|headless|lighthouse|scan|facebookexternalhit|"
                 r"whatsapp|telegram|discord|feed|rss", re.I)
MAX_EVENTS = 240          # per visitor and hour
MAX_STEP = 120            # seconds one ping may add (the page pings every 30 s)


def day_of(t: Optional[float] = None) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(t))


# 2.45: 🌐 areas a visitor can open – the page itself (counted by the server) and the tabs of the live dashboard (beacon "tab")
AREAS = ("portal", "article", "downloads", "software", "live", "stats", "stations", "chat", "mail", "author", "admin", "account", "other")
PORTAL_AREAS = ("portal", "article", "downloads", "software")   # 2.73: 📦 N8-Software
TAB_AREAS = ("live", "stats", "stations", "chat", "mail", "author", "admin", "account")


def area_of(path: str, target: str) -> Tuple[str, int]:
    """(area, news id) of a page address. ``target`` is what / shows on this host ("portal" or "live")."""
    path = path or "/"
    if path == "/":
        return ("portal" if target == "portal" else "mail" if target == "n8m" else "live"), 0
    if path in ("/n8m", "/mail"):                     # 2.68: ✉️ N8M and N8-Mail
        return "mail", 0
    if path == "/dashboard":
        return "live", 0
    if path == "/portal":
        return "portal", 0
    if path == "/downloads":
        return "downloads", 0
    if path == "/software" or path.startswith("/software/"):   # 2.73: 📦 N8-Software
        return "software", 0
    m = re.match(r"^/news/(\d{1,9})$", path)
    if m:
        return "article", int(m.group(1))
    return "other", 0


def is_bot(ua: str) -> bool:
    return not ua or len(ua) > 500 or bool(BOT.search(ua))


class Tracker:
    def __init__(self) -> None:
        self._salt = (day_of(), secrets.token_bytes(32))
        self._seen: Dict[str, List[float]] = {}
        self._geo: Dict[str, Tuple[str, str]] = {}           # visitor → (country, region), only for today

    def vid(self, ip: str, ua: str) -> str:
        d = day_of()
        if self._salt[0] != d:
            self._salt = (d, secrets.token_bytes(32))          # new day: yesterday's numbers cannot be linked any more
            self._seen.clear()
            self._geo.clear()
        return hashlib.sha256(self._salt[1] + ip.encode() + b"|" + ua.encode()).hexdigest()[:20]

    def _flood(self, v: str, now: float) -> bool:
        s = [x for x in self._seen.get(v, []) if now - x < 3600]
        if len(s) >= MAX_EVENTS:
            return True
        self._seen[v] = s + [now]
        if len(self._seen) > 50000:
            self._seen.clear()
        return False

    def _where(self, geo, v: str, ip: str, level: str) -> Tuple[str, str]:
        if v not in self._geo:
            if len(self._geo) > 50000:
                self._geo.clear()
            self._geo[v] = geo.lookup(ip, level) if geo else ("", "")
        return self._geo[v]

    # ------------------------------------------------------------ a page delivered by the server (2.45)
    def hit(self, db, geo, ip: str, ua: str, host: str, area: str, nid: int = 0, ref: str = "", portal: bool = False,
            level: str = "country") -> bool:
        """One page view on ``host`` in ``area`` – counted by the server itself, so it works without JavaScript and
        without the beacon (blockers, old browsers). Returns False if it was not counted (bot, flood)."""
        if is_bot(ua) or area not in AREAS:
            return False
        v = self.vid(ip, ua)
        now = time.time()
        if self._flood(v, now):
            return False
        d = day_of(now)
        cc, region = self._where(geo, v, ip, level)
        ref = _ref(ref)
        host = (host or "*")[:120]
        db.x("INSERT INTO site_visits (day, host, vid, country, region, first_ts, last_ts, views, dur, ref) VALUES (?,?,?,?,?,?,?,1,0,?) "
             "ON CONFLICT(day, host, vid) DO UPDATE SET views = views + 1, last_ts = excluded.last_ts",
             (d, host, v, cc, region, now, now, ref))
        db.x("INSERT INTO site_areas (day, host, vid, area, views, dur) VALUES (?,?,?,?,1,0) "
             "ON CONFLICT(day, host, vid, area) DO UPDATE SET views = views + 1", (d, host, v, area))
        if portal and area in PORTAL_AREAS:
            self._portal_view(db, d, v, cc, region, now, ref, nid if area == "article" else 0)
        return True

    @staticmethod
    def _portal_view(db, d: str, v: str, cc: str, region: str, now: float, ref: str, nid: int) -> None:
        db.x("INSERT OR IGNORE INTO portal_visits (day, vid, country, region, first_ts, last_ts, views, articles, dur, ref) "
             "VALUES (?,?,?,?,?,?,0,0,0,?)", (d, v, cc, region, now, now, ref))
        db.x("UPDATE portal_visits SET views = views + 1, last_ts = ? WHERE day = ? AND vid = ?", (now, d, v))
        if nid:
            cur = db.x("INSERT OR IGNORE INTO portal_reads (day, vid, news_id, views, dur) VALUES (?,?,?,0,0)", (d, v, nid))
            if cur.rowcount:
                db.x("UPDATE portal_visits SET articles = articles + 1 WHERE day = ? AND vid = ?", (d, v))
            db.x("UPDATE portal_reads SET views = views + 1 WHERE day = ? AND vid = ? AND news_id = ?", (d, v, nid))

    # ------------------------------------------------------------ the beacon of the page: time on the page, tabs
    def event(self, db, geo, ip: str, ua: str, ev: Dict[str, Any], level: str = "country", host: str = "*",
              portal: Optional[bool] = None) -> bool:
        """One beacon: "ping"/"leave" add seconds, "tab" is a tab of the live dashboard (an area without a page load).
        "view" (sent by pages before 2.45) is only counted when the server has not counted this page already.
        Returns False if it was not counted (bot, flood, nonsense)."""
        if is_bot(ua):
            return False
        kind = str(ev.get("t") or "")
        if kind not in ("view", "ping", "leave", "tab"):
            return False
        try:
            nid = int(ev.get("n") or 0)
        except (TypeError, ValueError):
            nid = 0
        nid = nid if 0 < nid < 10 ** 9 else 0
        area = str(ev.get("a") or "")
        if area not in AREAS:
            area = ("article" if nid else "portal") if portal is not False else "live"
        if portal is None:
            portal = area in PORTAL_AREAS                      # pages before 2.45 send no area: the portal page
        host = (host or "*")[:120]
        if kind == "tab":
            return area in TAB_AREAS and self.hit(db, geo, ip, ua, host, area, 0, "", False, level)
        v = self.vid(ip, ua)
        d = day_of()
        if kind == "view":
            if db.q("SELECT 1 FROM site_visits WHERE day = ? AND host = ? AND vid = ?", (d, host, v)):
                return False                                   # the server counted this page already
            return self.hit(db, geo, ip, ua, host, area, nid, str(ev.get("r") or ""), portal, level)
        now = time.time()
        if self._flood(v, now):
            return False
        try:
            secs = max(0.0, min(float(ev.get("s") or 0), MAX_STEP))
        except (TypeError, ValueError):
            secs = 0.0
        if not secs:
            return False
        cur = db.x("UPDATE site_visits SET dur = dur + ?, last_ts = ? WHERE day = ? AND host = ? AND vid = ?", (secs, now, d, host, v))
        if not cur.rowcount:
            return False                                       # pings without a view (e.g. after midnight) are dropped
        db.x("UPDATE site_areas SET dur = dur + ? WHERE day = ? AND host = ? AND vid = ? AND area = ?", (secs, d, host, v, area))
        if portal:
            db.x("UPDATE portal_visits SET dur = dur + ?, last_ts = ? WHERE day = ? AND vid = ?", (secs, now, d, v))
            if nid:
                db.x("UPDATE portal_reads SET dur = dur + ? WHERE day = ? AND vid = ? AND news_id = ?", (secs, d, v, nid))
        return True


def _ref(r: str) -> str:
    """Only the host of the page the visitor came from (no path, no query) – and nothing for the own pages."""
    m = re.match(r"^https?://([A-Za-z0-9.\-]{1,120})", r.strip())
    return m.group(1).lower().removeprefix("www.") if m else ""


def cleanup(db, keep_days: int) -> int:
    cut = day_of(time.time() - max(30, int(keep_days or 400)) * 86400)
    n = db.x("DELETE FROM portal_visits WHERE day < ?", (cut,)).rowcount
    db.x("DELETE FROM portal_reads WHERE day < ?", (cut,))
    n += db.x("DELETE FROM site_visits WHERE day < ?", (cut,)).rowcount
    db.x("DELETE FROM site_areas WHERE day < ?", (cut,))
    return n


def report(db, days: int = 30) -> Dict[str, Any]:
    days = max(1, min(int(days or 30), 400))
    first = day_of(time.time() - (days - 1) * 86400)
    rows = {r["day"]: dict(r) for r in db.q(
        "SELECT day, COUNT(*) visitors, SUM(articles > 0) readers, SUM(views) views, SUM(dur) dur FROM portal_visits "
        "WHERE day >= ? GROUP BY day", (first,))}
    series = []
    for i in range(days):
        d = day_of(time.time() - (days - 1 - i) * 86400)
        r = rows.get(d) or {"visitors": 0, "readers": 0, "views": 0, "dur": 0}
        series.append({"day": d, "visitors": r["visitors"] or 0, "readers": r["readers"] or 0, "views": r["views"] or 0,
                       "avg_dur": round((r["dur"] or 0) / r["visitors"], 1) if r["visitors"] else 0})
    tot = db.q("SELECT COUNT(*) visitors, SUM(articles > 0) readers, SUM(views) views, SUM(dur) dur, SUM(articles) reads "
               "FROM portal_visits WHERE day >= ?", (first,))[0]
    today = series[-1]
    countries = [dict(r) for r in db.q("SELECT country, COUNT(*) visitors, SUM(articles > 0) readers FROM portal_visits WHERE day >= ? "
                                       "GROUP BY country ORDER BY visitors DESC", (first,))]
    regions = [dict(r) for r in db.q("SELECT country, region, COUNT(*) visitors FROM portal_visits WHERE day >= ? AND region != '' "
                                     "GROUP BY country, region ORDER BY visitors DESC LIMIT 25", (first,))]
    top = [dict(r) for r in db.q(
        "SELECT r.news_id, n.title, n.icon, COUNT(*) readers, SUM(r.views) views, AVG(r.dur) avg_dur FROM portal_reads r "
        "LEFT JOIN news n ON n.id = r.news_id WHERE r.day >= ? GROUP BY r.news_id ORDER BY readers DESC LIMIT 15", (first,))]
    refs = [dict(r) for r in db.q("SELECT ref, COUNT(*) visitors FROM portal_visits WHERE day >= ? AND ref != '' GROUP BY ref "
                                  "ORDER BY visitors DESC LIMIT 10", (first,))]
    hours = [0] * 24
    for r in db.q("SELECT first_ts FROM portal_visits WHERE day >= ?", (first,)):
        hours[time.localtime(r["first_ts"]).tm_hour] += 1
    v = tot["visitors"] or 0
    return {"days": days, "series": series, "hours": hours,
            "total": {"visitors": v, "readers": tot["readers"] or 0, "views": tot["views"] or 0, "reads": tot["reads"] or 0,
                      "avg_dur": round((tot["dur"] or 0) / v, 1) if v else 0, "read_rate": round(100 * (tot["readers"] or 0) / v) if v else 0},
            "today": today, "countries": countries, "regions": regions, "top": [{**t, "avg_dur": round(t["avg_dur"] or 0, 1)} for t in top],
            "referrers": refs}


# ---------------------------------------------------------------- 🌐 every domain and subdomain (2.45)
def sites_report(db, days: int = 30) -> Dict[str, Any]:
    """Visitors per domain: from which country into which area – and all domains together.
    A visitor is counted once per day (also over several domains: the number is the same on every domain of this server)."""
    days = max(1, min(int(days or 30), 400))
    first = day_of(time.time() - (days - 1) * 86400)
    hosts: Dict[str, Dict[str, Any]] = {}
    for r in db.q("SELECT host, COUNT(*) visitors, SUM(views) views, SUM(dur) dur FROM site_visits WHERE day >= ? GROUP BY host", (first,)):
        v = r["visitors"] or 0
        hosts[r["host"]] = {"host": r["host"], "visitors": v, "views": r["views"] or 0,
                            "avg_dur": round((r["dur"] or 0) / v, 1) if v else 0, "countries": [], "areas": [], "matrix": []}
    for r in db.q("SELECT host, country, COUNT(*) visitors FROM site_visits WHERE day >= ? GROUP BY host, country "
                  "ORDER BY visitors DESC", (first,)):
        if r["host"] in hosts:
            hosts[r["host"]]["countries"].append({"country": r["country"], "visitors": r["visitors"]})
    for r in db.q("SELECT host, area, COUNT(*) visitors, SUM(views) views, SUM(dur) dur FROM site_areas WHERE day >= ? "
                  "GROUP BY host, area ORDER BY visitors DESC", (first,)):
        if r["host"] in hosts:
            hosts[r["host"]]["areas"].append({"area": r["area"], "visitors": r["visitors"], "views": r["views"] or 0,
                                              "avg_dur": round((r["dur"] or 0) / r["visitors"], 1) if r["visitors"] else 0})
    for r in db.q("SELECT a.host, a.area, v.country, COUNT(*) visitors FROM site_areas a JOIN site_visits v "
                  "ON v.day = a.day AND v.host = a.host AND v.vid = a.vid WHERE a.day >= ? GROUP BY a.host, a.area, v.country", (first,)):
        if r["host"] in hosts:
            hosts[r["host"]]["matrix"].append({"area": r["area"], "country": r["country"], "visitors": r["visitors"]})
    tot = db.q("SELECT COUNT(DISTINCT day || vid) visitors, SUM(views) views, SUM(dur) dur FROM site_visits WHERE day >= ?", (first,))[0]
    vis = tot["visitors"] or 0
    countries = [dict(r) for r in db.q(
        "SELECT country, COUNT(DISTINCT day || vid) visitors FROM site_visits WHERE day >= ? GROUP BY country ORDER BY visitors DESC", (first,))]
    regions = [dict(r) for r in db.q(
        "SELECT country, region, COUNT(DISTINCT day || vid) visitors FROM site_visits WHERE day >= ? AND region != '' "
        "GROUP BY country, region ORDER BY visitors DESC LIMIT 25", (first,))]
    areas = [dict(r) for r in db.q(
        "SELECT area, COUNT(DISTINCT day || vid) visitors, SUM(views) views FROM site_areas WHERE day >= ? GROUP BY area "
        "ORDER BY visitors DESC", (first,))]
    per_day = {r["day"]: r["visitors"] for r in db.q(
        "SELECT day, COUNT(DISTINCT vid) visitors FROM site_visits WHERE day >= ? GROUP BY day", (first,))}
    series = [{"day": d, "visitors": per_day.get(d, 0)} for d in (day_of(time.time() - (days - 1 - i) * 86400) for i in range(days))]
    return {"days": days, "hosts": sorted(hosts.values(), key=lambda h: -h["visitors"]),
            "total": {"visitors": vis, "views": tot["views"] or 0, "avg_dur": round((tot["dur"] or 0) / vis, 1) if vis else 0,
                      "hosts": len(hosts)},
            "countries": countries, "regions": regions, "areas": areas, "series": series}


def merge_peer(local: Dict[str, Any], peer: Dict[str, Any], label: str) -> Dict[str, Any]:
    """Adds the domains of the partner server (Master & Backup). Its visitors cannot be matched with ours (every server
    has its own salt), so in the total they are simply added."""
    out = dict(local)
    hosts = list(local.get("hosts") or [])
    for h in peer.get("hosts") or []:
        if isinstance(h, dict) and h.get("host"):
            hosts.append({**h, "server": label})
    out["hosts"] = sorted(hosts, key=lambda h: -(h.get("visitors") or 0))
    t, p = dict(local.get("total") or {}), peer.get("total") or {}
    v = (t.get("visitors") or 0) + (p.get("visitors") or 0)
    dur = (t.get("avg_dur") or 0) * (t.get("visitors") or 0) + (p.get("avg_dur") or 0) * (p.get("visitors") or 0)
    out["total"] = {"visitors": v, "views": (t.get("views") or 0) + (p.get("views") or 0), "avg_dur": round(dur / v, 1) if v else 0,
                    "hosts": len(hosts)}

    def add(a: List[Dict[str, Any]], b: List[Dict[str, Any]], key) -> List[Dict[str, Any]]:
        m: Dict[Any, Dict[str, Any]] = {key(x): dict(x) for x in a}
        for x in b or []:
            if not isinstance(x, dict):
                continue
            k = key(x)
            if k in m:
                for f in ("visitors", "views"):
                    if f in x:
                        m[k][f] = (m[k].get(f) or 0) + (x.get(f) or 0)
            else:
                m[k] = dict(x)
        return sorted(m.values(), key=lambda x: -(x.get("visitors") or 0))
    out["countries"] = add(local.get("countries") or [], peer.get("countries"), lambda x: x.get("country"))
    out["regions"] = add(local.get("regions") or [], peer.get("regions"), lambda x: (x.get("country"), x.get("region")))[:25]
    out["areas"] = add(local.get("areas") or [], peer.get("areas"), lambda x: x.get("area"))
    ps = {x.get("day"): x.get("visitors") or 0 for x in peer.get("series") or [] if isinstance(x, dict)}
    out["series"] = [{**x, "visitors": x["visitors"] + ps.get(x["day"], 0)} for x in local.get("series") or []]
    return out
