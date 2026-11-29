#!/usr/bin/env python3
"""
🌐 Invented web visitors (2.45) for the authoring hub – every domain, area and country – for demos and screenshots.
Never use it on a real installation.

    FRNADN_DATA=/tmp/frndemo python3 tools/seed_visitors.py --days 30 --domain auf-der-nachtschicht.de
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from frnadn.db import DB                          # noqa: E402

COUNTRIES = [("DE", 60), ("AT", 9), ("CH", 7), ("NL", 5), ("BE", 3), ("GB", 3), ("US", 4), ("FR", 2), ("PL", 2), ("IT", 2),
             ("DK", 1), ("SE", 1), ("LAN", 1)]
REGIONS = {"DE": ["Nordrhein-Westfalen", "Bayern", "Niedersachsen", "Hessen", "Baden-Württemberg", "Berlin", "Sachsen"],
           "AT": ["Wien", "Steiermark", "Tirol"], "CH": ["Zürich", "Bern"], "NL": ["Noord-Holland", "Gelderland"]}
# host (sub name), share of the visitors, areas with weights
HOSTS = [("www", 1.0, [("portal", 10), ("article", 6), ("downloads", 2)]),
         ("frn", 0.55, [("live", 10), ("stats", 4), ("stations", 3), ("chat", 2), ("mail", 1)]),
         ("mail", 0.12, [("portal", 2), ("mail", 8)])]
REFS = ["google.com", "duckduckgo.com", "facebook.com", "bing.com", "qrz.com", ""]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--domain", default="example.org")
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    db = DB(Path(os.environ.get("FRNADN_DATA", "data")) / "frnadn.db")
    news = [r["id"] for r in db.q("SELECT id FROM news WHERE published = 1")] or [1, 2, 3]
    now = time.time()
    sv, sa, pv, pr = [], [], [], []
    for back in range(a.days):
        t0 = now - back * 86400
        day = time.strftime("%Y-%m-%d", time.localtime(t0))
        n = int(rnd.gauss(70 if time.localtime(t0).tm_wday < 5 else 95, 14) * (1 + (a.days - back) / a.days * 0.4))
        for i in range(max(10, n)):
            vid = f"demo{back:03d}{i:04d}"
            cc = rnd.choices([c for c, _ in COUNTRIES], weights=[w for _, w in COUNTRIES])[0]
            region = rnd.choice(REGIONS[cc]) if cc in REGIONS else ""
            hour = rnd.choices(range(24), weights=[1, 1, .5, .3, .3, .5, 1, 2, 3, 3, 3, 3, 3, 3, 3, 3, 4, 5, 6, 8, 9, 9, 6, 3])[0]
            ts = time.mktime(time.strptime(day, "%Y-%m-%d")) + hour * 3600 + rnd.uniform(0, 3599)
            if ts > now:
                ts = now - rnd.uniform(60, 3600)
            ref = rnd.choice(REFS)
            for sub, share, areas in HOSTS:
                if rnd.random() > share:
                    continue
                host = f"{sub}.{a.domain}"
                picked = {}
                for _ in range(rnd.choice([1, 1, 2, 2, 3, 4])):
                    ar = rnd.choices([x for x, _ in areas], weights=[w for _, w in areas])[0]
                    picked[ar] = picked.get(ar, 0) + 1
                tot_v, tot_d = 0, 0.0
                for ar, views in picked.items():
                    d = round(rnd.lognormvariate(4.0, 0.8), 1)
                    sa.append((day, host, vid, ar, views, d))
                    tot_v += views
                    tot_d += d
                sv.append((day, host, vid, cc, region, ts, ts + tot_d, tot_v, round(tot_d, 1), ref if sub == "www" else ""))
                if sub == "www":
                    arts = [rnd.choice(news) for _ in range(picked.get("article", 0))]
                    pv.append((day, vid, cc, region, ts, ts + tot_d, tot_v, len(set(arts)), round(tot_d, 1), ref))
                    for nid in set(arts):
                        pr.append((day, vid, nid, 1, round(rnd.lognormvariate(4.3, 0.6), 1)))
    db.many("INSERT OR IGNORE INTO site_visits (day, host, vid, country, region, first_ts, last_ts, views, dur, ref) VALUES (?,?,?,?,?,?,?,?,?,?)", sv)
    db.many("INSERT OR IGNORE INTO site_areas (day, host, vid, area, views, dur) VALUES (?,?,?,?,?,?)", sa)
    db.many("INSERT OR IGNORE INTO portal_visits (day, vid, country, region, first_ts, last_ts, views, articles, dur, ref) VALUES (?,?,?,?,?,?,?,?,?,?)", pv)
    db.many("INSERT OR IGNORE INTO portal_reads (day, vid, news_id, views, dur) VALUES (?,?,?,?,?)", pr)
    print(f"{len(sv)} visitors on domains, {len(sa)} areas, {len(pv)} on the portal page, {len(pr)} articles read")
    return 0


if __name__ == "__main__":
    sys.exit(main())
