"""🌐 2.45: visitors of every domain and subdomain – counted by the server, per area and country, and all together."""
import json
import time

import pytest
from fastapi.testclient import TestClient

from frnadn import pstats

H = {"X-N8": "1"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0"}
UA2 = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile Safari/604.1"}


@pytest.fixture
def client(app_mod, monkeypatch):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"portal.enabled": True, "mail.enabled": True, "mail.domains": "example.org",
                           "web.hosts": "www.example.org=portal\nfrn.example.org=live\nfrn-backup.example.org=live"}, "t")

    class FakeGeo:
        def lookup(self, ip, level="country"):
            return ("AT", "") if "iPhone" in FakeGeo.ua else ("DE", "")

        def status(self, level):
            return {"file": "", "size": 0, "date": 0, "regions": False, "error": "", "available": True}
    FakeGeo.ua = ""
    monkeypatch.setattr(A, "_geoip", lambda: FakeGeo())
    with TestClient(A.app, base_url="https://www.example.org") as c:
        c.A, c.geo = A, FakeGeo
        yield c


def settle(c, n, table="site_areas"):
    for _ in range(150):
        if (c.A.ctx.db.q(f"SELECT COALESCE(SUM(views), 0) n FROM {table}")[0]["n"]) >= n:
            return
        time.sleep(0.02)
    raise AssertionError(f"{table}: not counted")


def get(c, host, path, ua=UA, **hdr):
    c.geo.ua = ua["User-Agent"]
    return c.get(path, headers={**ua, "Host": host, **hdr})


def test_every_domain_area_and_country(client):
    get(client, "www.example.org", "/")                                    # portal page
    get(client, "www.example.org", "/news/3")                              # an article
    get(client, "frn.example.org", "/")                                    # live dashboard
    get(client, "mail.example.org", "/", UA2)                              # mail.<domain>: shows the start page (portal)
    get(client, "frn.example.org", "/dashboard", UA2)
    settle(client, 5)
    client.geo.ua = UA["User-Agent"]
    client.post("/portal/beacon", content=json.dumps({"t": "tab", "a": "mail"}), headers={**UA, "Host": "frn.example.org"})   # webmail tab
    client.post("/portal/beacon", content=json.dumps({"t": "ping", "a": "mail", "s": 40}), headers={**UA, "Host": "frn.example.org"})
    client.post("/portal/beacon", content=json.dumps({"t": "tab", "a": "nonsense"}), headers={**UA, "Host": "frn.example.org"})
    rep = pstats.sites_report(client.A.ctx.db, 7)
    hosts = {h["host"]: h for h in rep["hosts"]}
    assert set(hosts) == {"www.example.org", "frn.example.org", "mail.example.org"}
    assert hosts["www.example.org"]["visitors"] == 1 and hosts["www.example.org"]["views"] == 2
    assert {a["area"] for a in hosts["www.example.org"]["areas"]} == {"portal", "article"}
    frn = hosts["frn.example.org"]
    assert frn["visitors"] == 2 and {a["area"]: a["visitors"] for a in frn["areas"]} == {"live": 2, "mail": 1}
    assert next(a for a in frn["areas"] if a["area"] == "mail")["avg_dur"] == 40 and frn["avg_dur"] == 20
    assert {(m["area"], m["country"]): m["visitors"] for m in frn["matrix"]} == {("live", "DE"): 1, ("live", "AT"): 1, ("mail", "DE"): 1}
    assert hosts["mail.example.org"]["countries"] == [{"country": "AT", "visitors": 1}]
    # all domains together: the same visitor on two domains is one visitor
    assert rep["total"]["visitors"] == 2 and rep["total"]["views"] == 6 and rep["total"]["hosts"] == 3
    assert {c["country"]: c["visitors"] for c in rep["countries"]} == {"DE": 1, "AT": 1}
    assert {a["area"]: a["visitors"] for a in rep["areas"]}["live"] == 2 and rep["series"][-1]["visitors"] == 2
    # portal statistics (articles) still work – only portal areas go there
    assert client.A.ctx.db.q("SELECT views, articles FROM portal_visits")[0]["views"] == 2
    # nothing personal in the tables
    dump = str([dict(r) for r in client.A.ctx.db.q("SELECT * FROM site_visits")])
    assert "127.0.0.1" not in dump and "testclient" not in dump and "Firefox" not in dump
    # the author hub gets it
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    r = client.get("/api/admin/author/stats?days=7").json()
    assert r["sites"]["total"]["visitors"] == 2 and r["sites"]["peer"] is None and r["sites"]["hosts"][0]["server"] == "here"


def test_strange_names_bots_prefetch_and_api_are_not_counted(client):
    get(client, "evil.invalid", "/")                                       # made-up Host header → "*"
    get(client, "203.0.113.9", "/")                                        # an IP address → "IP"
    get(client, "www.example.org", "/", **{"Sec-Purpose": "prefetch"})     # only fetched in advance
    get(client, "www.example.org", "/", {"User-Agent": "Mozilla/5.0 (compatible; bingbot/2.0)"})
    get(client, "www.example.org", "/api/branding")                        # API, not a page
    get(client, "www.example.org", "/static/portal.css")
    settle(client, 2)
    time.sleep(0.2)
    assert sorted(r["host"] for r in client.A.ctx.db.q("SELECT host FROM site_visits")) == ["*", "IP"]


def test_counting_switched_off(client):
    client.A.ctx.settings.update({"stats.portal": False}, "t")
    get(client, "www.example.org", "/")
    time.sleep(0.3)
    assert client.A.ctx.db.q("SELECT COUNT(*) n FROM site_visits")[0]["n"] == 0


def test_stats_host():
    import frnadn.app as A
    s = {"web.hosts": "www.example.org=portal", "https.domain": "frn.example.org", "mail.enabled": True, "mail.domains": "example.org"}
    assert A.stats_host("WWW.Example.org:443", s) == "www.example.org"
    assert A.stats_host("frn-backup.example.org", s) == "frn-backup.example.org"         # a subdomain of an own domain
    assert A.stats_host("mail.example.org", s) == "mail.example.org"
    assert A.stats_host("example.net", s) == "*" and A.stats_host("[2001:db8::1]:443", s) == "IP" and A.stats_host("", s) == "*"


def test_area_of():
    assert pstats.area_of("/", "portal") == ("portal", 0) and pstats.area_of("/", "live") == ("live", 0)
    assert pstats.area_of("/news/12", "live") == ("article", 12) and pstats.area_of("/downloads", "portal") == ("downloads", 0)
    assert pstats.area_of("/dashboard", "portal") == ("live", 0) and pstats.area_of("/setup", "portal") == ("other", 0)


def test_partner_server_is_added():
    local = {"hosts": [{"host": "frn.example.org", "visitors": 3, "views": 5, "avg_dur": 10, "countries": [], "areas": [], "matrix": [],
                        "server": "here"}],
             "total": {"visitors": 3, "views": 5, "avg_dur": 10, "hosts": 1}, "countries": [{"country": "DE", "visitors": 3}],
             "regions": [], "areas": [{"area": "live", "visitors": 3, "views": 5}], "series": [{"day": "2026-11-29", "visitors": 3}]}
    peer = {"hosts": [{"host": "frn-backup.example.org", "visitors": 1, "views": 1, "avg_dur": 40, "countries": [], "areas": [], "matrix": []}],
            "total": {"visitors": 1, "views": 1, "avg_dur": 40}, "countries": [{"country": "DE", "visitors": 1}, {"country": "CH", "visitors": 1}],
            "regions": [], "areas": [{"area": "live", "visitors": 1, "views": 1}], "series": [{"day": "2026-11-29", "visitors": 1}]}
    m = pstats.merge_peer(local, peer, "backup")
    assert [h["host"] for h in m["hosts"]] == ["frn.example.org", "frn-backup.example.org"] and m["hosts"][1]["server"] == "backup"
    assert m["total"] == {"visitors": 4, "views": 6, "avg_dur": 17.5, "hosts": 2}
    assert {c["country"]: c["visitors"] for c in m["countries"]} == {"DE": 4, "CH": 1}
    assert m["areas"][0]["visitors"] == 4 and m["series"][0]["visitors"] == 4


def test_cleanup_removes_old_days(client):
    db = client.A.ctx.db
    db.x("INSERT INTO site_visits (day, host, vid, first_ts, last_ts) VALUES ('2000-01-01', 'www.example.org', 'x', 0, 0)")
    db.x("INSERT INTO site_areas (day, host, vid, area) VALUES ('2000-01-01', 'www.example.org', 'x', 'portal')")
    assert pstats.cleanup(db, 400) == 1
    assert db.q("SELECT COUNT(*) n FROM site_areas")[0]["n"] == 0
