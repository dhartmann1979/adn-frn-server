"""✍️ 2.41: authoring system – visitor statistics (no cookie, no IP stored), downloads (link default / file), MCP for downloads."""
import base64
import json

import pytest
from fastapi.testclient import TestClient

from frnadn import mcp, pstats

H = {"X-N8": "1"}
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0"}


@pytest.fixture
def client(app_mod, monkeypatch):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"portal.enabled": True, "web.hosts": "portal.example.org=portal\nfrn.example.org=live"}, "t")

    class FakeGeo:
        def lookup(self, ip, level="country"):
            return ("DE", "Nordrhein-Westfalen") if level == "region" else ("DE", "")

        def status(self, level):
            return {"file": "", "size": 0, "date": 0, "regions": False, "error": "", "available": True}
    monkeypatch.setattr(A, "_geoip", lambda: FakeGeo())
    with TestClient(A.app, base_url="https://portal.example.org") as c:
        c.A = A
        yield c


def beacon(c, **ev):
    return c.post("/portal/beacon", content=json.dumps(ev), headers={"Content-Type": "text/plain", **UA})


def settle(c, n=1, table="site_visits"):
    """The server counts a page in the background – wait until the rows are there."""
    import time
    for _ in range(100):
        if len(c.A.ctx.db.q(f"SELECT * FROM {table}")) >= n:
            return
        time.sleep(0.02)


def test_visitors_articles_time_and_privacy(client):
    assert beacon(client, t="ping", s=30).status_code == 204            # ping without a view: not counted
    assert client.get("/", headers={**UA, "Referer": "https://www.google.com/search?q=frn"}).status_code == 200   # the server counts
    settle(client)
    beacon(client, t="ping", s=30)
    client.get("/news/5", headers=UA)
    settle(client, 1, "portal_reads")
    beacon(client, t="ping", n=5, a="article", s=45)
    beacon(client, t="leave", n=5, a="article", s=999)                    # capped at 120 s
    beacon(client, t="view", n=5)                                          # old pages (before 2.45): already counted by the server
    client.get("/", headers={"User-Agent": "Googlebot/2.1"})                # bots: never
    client.post("/portal/beacon", content=json.dumps({"t": "view"}), headers={"User-Agent": "Googlebot/2.1"})
    rows = client.A.ctx.db.q("SELECT * FROM portal_visits")
    assert len(rows) == 1 and rows[0]["views"] == 2 and rows[0]["articles"] == 1 and rows[0]["dur"] == 30 + 45 + 120
    assert rows[0]["country"] == "DE" and rows[0]["ref"] == "google.com" and "127.0.0.1" not in str(dict(rows[0])) and "testclient" not in str(dict(rows[0]))
    # admins are not counted (default)
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    client.get("/", headers={**UA, "User-Agent": "Other Browser"})
    client.post("/portal/beacon", content=json.dumps({"t": "view"}), headers={**UA, "User-Agent": "Other Browser"})
    import time
    time.sleep(0.3)
    assert len(client.A.ctx.db.q("SELECT * FROM portal_visits")) == 1
    r = client.get("/api/admin/author/stats?days=7").json()
    assert r["total"]["visitors"] == 1 and r["total"]["readers"] == 1 and r["total"]["read_rate"] == 100 and r["total"]["avg_dur"] == 195
    assert r["countries"][0]["country"] == "DE" and r["today"]["visitors"] == 1 and len(r["series"]) == 7 and r["referrers"][0]["ref"] == "google.com"
    assert r["top"][0]["news_id"] == 5 and r["top"][0]["avg_dur"] == 165


def test_visitor_id_changes_with_the_day():
    t = pstats.Tracker()
    a = t.vid("203.0.113.7", "x")
    assert a == t.vid("203.0.113.7", "x") and a != t.vid("203.0.113.8", "x")
    t._salt = ("1999-01-01", t._salt[1])
    assert t.vid("203.0.113.7", "x") != a                                  # new day, new salt


def test_downloads_link_default_file_and_visibility(client):
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    d = client.post("/api/admin/downloads", json={"title": "N8 Crosslink 1.31.0", "url": "https://github.com/x/y/releases/tag/v1.31.0",
                                                  "system": "crosslink", "version": "1.31.0"}, headers=H).json()["item"]
    assert d["kind"] == "link" and d["published"] is False and d["logo"] == "/static/n8logos/crosslink-mini.svg"
    assert client.post("/api/admin/downloads", json={"title": "x", "url": "javascript:alert(1)"}, headers=H).status_code == 400
    assert client.get("/api/portal/downloads").json()["items"] == []                  # draft
    client.post("/api/admin/downloads", json={"id": d["id"], "published": True, "title": d["title"]}, headers=H)
    pub = client.get("/api/portal/downloads").json()["items"]
    assert pub[0]["href"] == f"/dl/{d['id']}" and "url" not in pub[0]
    # file: upload, draft until published, served as attachment with checksum
    f = client.post("/api/admin/downloads", json={"title": "Handbuch", "kind": "file", "category": "docs", "published": True}, headers=H).json()["item"]
    assert f["published"] is False                                                       # no file yet → never public
    up = client.post(f"/api/admin/downloads/{f['id']}/file", content=b"%PDF-1.7 hallo", headers={**H, "X-Filename": "../../etc/handbuch.pdf",
                                                                                                    "Content-Type": "application/pdf"}).json()["item"]
    assert up["filename"] == "handbuch.pdf" and up["mime"] == "application/pdf" and len(up["sha256"]) == 64
    client.post("/api/auth/logout", json={}, headers=H)
    assert client.get(f"/dl/{f['id']}").status_code == 404                              # not published
    r = client.get(f"/dl/{d['id']}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"].startswith("https://github.com/")
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    client.post("/api/admin/downloads", json={"id": f["id"], "published": True, "title": "Handbuch"}, headers=H)
    client.post("/api/auth/logout", json={}, headers=H)
    assert client.get(f"/dl/{f['id']}", follow_redirects=False).status_code == 303   # 2.69: files only with an account (not counted)
    client.A.ctx.settings.update({"downloads.login_for_files": False})                  # switched off: for everybody
    g = client.get(f"/dl/{f['id']}")
    assert g.content == b"%PDF-1.7 hallo" and "attachment" in g.headers["content-disposition"] and g.headers["x-content-type-options"] == "nosniff"
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    assert {x["id"]: x["hits"] for x in client.get("/api/admin/downloads").json()["items"]} == {d["id"]: 1, f["id"]: 1}


def test_mcp_downloads(client):
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok = client.post("/api/admin/mcp/tokens", json={"name": "c", "scopes": list(mcp.DEFAULT_SCOPES)}, headers=H).json()["token"]
    call = lambda n, a: client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": n, "arguments": a}},  # noqa: E731
                                    headers={"Authorization": f"Bearer {tok}"}).json()["result"]
    r = call("download_save", {"title": "HBlink4 1.20.0", "url": "https://github.com/a/b/archive/v1.20.0.zip", "system": "hblink4"})
    assert r["structuredContent"]["kind"] == "link" and r["structuredContent"]["published"] is False          # link is the default
    assert call("download_save", {"title": "x", "kind": "file"})["isError"]                                    # file needs data
    f = call("download_save", {"title": "Config", "kind": "file", "filename": "hblink.json", "data": base64.b64encode(b'{"a": 1}').decode()})
    assert f["structuredContent"]["filename"] == "hblink.json" and f["structuredContent"]["size"] == 8
    assert call("download_save", {"title": "y", "url": "https://x.de/y", "published": True})["isError"]      # publishing: news.publish
    a = call("release_announce", {"system": "hblink4", "version": "1.20.0", "changelog": "- neu",
                                  "downloads": [{"title": "Quellcode", "url": "https://github.com/a/b/archive/v1.20.0.zip"}]})
    body = client.A.ctx.db.q("SELECT body FROM news WHERE id = ?", (a["structuredContent"]["id"],))[0]["body"]
    assert "⬇️ Downloads" in body and '<a href="/dl/' in body
    assert len(call("downloads_list", {})["structuredContent"]["items"]) == 3
