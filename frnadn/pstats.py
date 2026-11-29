"""📈 Visitors of the portal page (2.41) – privacy friendly: no cookies, no IP addresses stored, nothing sent to others.

* The portal page reports by ``navigator.sendBeacon`` to ``/portal/beacon``: a page view (overview or article), and while it is
  visible, how many seconds it was looked at (every 30 s and when it is left).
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
from typing import Any, Dict, List, Optional

BOT = re.compile(r"bot|crawl|spider|slurp|preview|fetch|monitor|uptime|curl|wget|python|httpx|headless|lighthouse|scan|facebookexternalhit|"
                 r"whatsapp|telegram|discord|feed|rss", re.I)
MAX_EVENTS = 240          # per visitor and hour
MAX_STEP = 120            # seconds one ping may add (the page pings every 30 s)


def day_of(t: Optional[float] = None) -> str:
    return time.strftime("%Y-%m-%d", time.localtime(t))


class Tracker:
    def __init__(self) -> None:
        self._salt = (day_of(), secrets.token_bytes(32))
        self._seen: Dict[str, List[float]] = {}

    def vid(self, ip: str, ua: str) -> str:
        d = day_of()
        if self._salt[0] != d:
            self._salt = (d, secrets.token_bytes(32))          # new day: yesterday's numbers cannot be linked any more
            self._seen.clear()
        return hashlib.sha256(self._salt[1] + ip.encode() + b"|" + ua.encode()).hexdigest()[:20]

    def event(self, db, geo, ip: str, ua: str, ev: Dict[str, Any], level: str = "country") -> bool:
        """One beacon. Returns False if it was not counted (bot, flood, nonsense)."""
        if not ua or BOT.search(ua) or len(ua) > 500:
            return False
        kind = str(ev.get("t") or "")
        if kind not in ("view", "ping", "leave"):
            return False
        v = self.vid(ip, ua)
        now = time.time()
        s = [x for x in self._seen.get(v, []) if now - x < 3600]
        if len(s) >= MAX_EVENTS:
            return False
        self._seen[v] = s + [now]
        if len(self._seen) > 50000:
            self._seen.clear()
        d = day_of(now)
        try:
            nid = int(ev.get("n") or 0)
        except (TypeError, ValueError):
            nid = 0
        nid = nid if 0 < nid < 10 ** 9 else 0
        try:
            secs = max(0.0, min(float(ev.get("s") or 0), MAX_STEP))
        except (TypeError, ValueError):
            secs = 0.0
        have = db.q("SELECT 1 FROM portal_visits WHERE day = ? AND vid = ?", (d, v))
        if not have:
            if kind != "view":
                return False                                   # pings without a view (e.g. after midnight) are dropped
            cc, region = geo.lookup(ip, level) if geo else ("", "")
            ref = _ref(str(ev.get("r") or ""))
            db.x("INSERT OR IGNORE INTO portal_visits (day, vid, country, region, first_ts, last_ts, views, articles, dur, ref) "
                 "VALUES (?,?,?,?,?,?,0,0,0,?)", (d, v, cc, region, now, now, ref))
        if kind == "view":
            db.x("UPDATE portal_visits SET views = views + 1, last_ts = ? WHERE day = ? AND vid = ?", (now, d, v))
            if nid:
                cur = db.x("INSERT OR IGNORE INTO portal_reads (day, vid, news_id, views, dur) VALUES (?,?,?,0,0)", (d, v, nid))
                if cur.rowcount:
                    db.x("UPDATE portal_visits SET articles = articles + 1 WHERE day = ? AND vid = ?", (d, v))
                db.x("UPDATE portal_reads SET views = views + 1 WHERE day = ? AND vid = ? AND news_id = ?", (d, v, nid))
        elif secs:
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
