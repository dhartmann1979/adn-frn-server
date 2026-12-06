"""📰 Portal page: only admins write and publish news; visitors see published news only; own domain shows the portal."""
import pytest
from fastapi.testclient import TestClient

H = {"X-N8": "1"}


@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        yield c


def login(c, user="chef", pw="chef-passwort-1"):
    r = c.post("/api/auth/login", json={"username": user, "password": pw}, headers=H)
    assert r.status_code == 200, r.text


def test_only_admins_write_and_visitors_see_published(client):
    assert client.post("/api/admin/news", json={"title": "x"}, headers=H).status_code in (401, 403)
    login(client)
    r = client.post("/api/admin/news", json={"title": "Neuer Raum", "body": "**Hallo** <script>x</script>", "category": "net",
                                             "published": False}, headers=H)
    assert r.status_code == 200, r.text
    nid = r.json()["item"]["id"]
    assert client.post("/api/admin/news", json={"title": "  "}, headers=H).status_code == 400
    assert client.post("/api/admin/news", json={"title": "a", "category": "spam"}, headers=H).status_code == 400
    pub = client.get("/api/portal").json()
    assert pub["total"] == 0                                         # draft is not public
    assert client.get(f"/api/portal/news/{nid}").status_code == 404
    r = client.post(f"/api/admin/news/{nid}/publish", json={"published": True}, headers=H).json()
    assert r["item"]["published"] and r["item"]["published_at"]
    client.post("/api/auth/logout", json={}, headers=H)
    pub = client.get("/api/portal").json()
    assert pub["total"] == 1 and pub["news"][0]["title"] == "Neuer Raum" and "author" not in pub["news"][0]
    assert client.get(f"/api/portal/news/{nid}").json()["item"]["body"].startswith("**Hallo**")   # stored as written, rendered escaped
    rss = client.get("/portal/rss.xml")
    assert rss.status_code == 200 and "Neuer Raum" in rss.text and "<script>" not in rss.text
    assert client.delete(f"/api/admin/news/{nid}", headers=H).status_code in (401, 403)


def test_plain_user_is_no_author(client):
    chef = [u for u in client.A.ctx.auth.users() if u["username"] == "chef"][0]
    client.A.ctx.auth.create(chef, "leser", "leser-passwort-1", "user")
    login(client, "leser", "leser-passwort-1")
    assert client.post("/api/admin/news", json={"title": "x"}, headers=H).status_code == 403


def test_pinned_first_and_settings(client):
    login(client)
    a = client.post("/api/admin/news", json={"title": "A", "published": True}, headers=H).json()["item"]
    b = client.post("/api/admin/news", json={"title": "B", "published": True, "pinned": True}, headers=H).json()["item"]
    assert [n["id"] for n in client.get("/api/portal").json()["news"]] == [b["id"], a["id"]]
    assert client.post("/api/admin/portal/settings", json={"changes": {"portal.domain": "x.example.org"}}, headers=H).status_code == 400
    assert client.post("/api/admin/portal/settings", json={"changes": {"portal.title": "N8 News"}}, headers=H).json()["ok"]
    assert client.get("/api/portal").json()["title"] == "N8 News"
    client.post("/api/admin/portal/settings", json={"changes": {"portal.enabled": False}}, headers=H)
    assert client.get("/api/portal").status_code == 404
    assert client.get("/portal", follow_redirects=False).status_code == 302


def test_portal_domain_shows_portal(client):
    login(client)
    client.A.ctx.settings.update({"https.domain": "frn.example.org"}, "test")
    r = client.post("/api/admin/domains", json={"domain": "news.example.org", "email": "a@example.org", "target": "portal"}, headers=H)
    assert r.status_code == 200 and "Portal" in r.json()["message"]
    assert client.A.ctx.settings.get("portal.domain") == "news.example.org"
    d = client.get("/api/admin/domains").json()
    assert [(s["domain"], s["target"]) for s in d["sites"]] == [("frn.example.org", "live"), ("news.example.org", "portal")]
    assert d["add"]["allowed"] and [t["id"] for t in d["add"]["targets"]] == ["live", "portal", "n8m"]
    assert 'portal.js' in client.get("/", headers={"host": "news.example.org"}).text
    assert 'portal.js' not in client.get("/", headers={"host": "frn.example.org"}).text
    assert client.get("/api/info", headers={"host": "frn.example.org"}).json()["portal"]["url"] == "http://news.example.org/"
    assert client.delete("/api/admin/domains/news.example.org", headers=H).json()["ok"]
    assert client.A.ctx.settings.get("portal.domain") == ""


def test_choose_what_each_domain_shows(client, monkeypatch):
    monkeypatch.setattr(client.A, "_restart_soon", lambda why: None)
    login(client)
    client.A.ctx.settings.update({"https.domain": "frn.example.org"}, "test")
    for dom, t in (("www.example.org", "portal"), ("live.example.org", "live"), ("news.example.org", "portal")):
        assert client.post("/api/admin/domains", json={"domain": dom, "target": t}, headers=H).json()["ok"]
    assert client.post("/api/admin/domains", json={"domain": "www.example.org"}, headers=H).status_code == 400
    assert client.post("/api/admin/domains", json={"domain": "x.example.org", "target": "evil"}, headers=H).status_code == 400
    page = lambda h: "portal.js" in client.get("/", headers={"host": h}).text
    assert page("www.example.org") and page("news.example.org") and not page("live.example.org") and not page("frn.example.org")
    # switch: the main domain shows the portal, www the live dashboard – at once, no restart
    assert client.post("/api/admin/domains/frn.example.org/target", json={"target": "portal"}, headers=H).json()["ok"]
    assert client.post("/api/admin/domains/www.example.org/target", json={"target": "live"}, headers=H).json()["ok"]
    assert page("frn.example.org") and not page("www.example.org")
    assert client.post("/api/admin/domains/nope.example.org/target", json={"target": "live"}, headers=H).status_code == 404
    assert client.A.ctx.settings.get("portal.domain") == "frn.example.org"
    assert client.get("/api/info", headers={"host": "live.example.org"}).json()["portal"]["url"] == "http://frn.example.org/"
    # 2.36: the portal keeps its menu on its own address
    assert client.get("/api/portal", headers={"host": "frn.example.org"}).json()["dashboard_url"] == "/dashboard"
    # removing the certificate's main name promotes the next one
    assert client.delete("/api/admin/domains/frn.example.org", headers=H).json()["ok"]
    assert client.A.ctx.settings.get("https.domain") == "www.example.org"
    assert [s["domain"] for s in client.get("/api/admin/domains").json()["sites"]][0] == "www.example.org"
    # turning the portal page off: portal domains show the dashboard
    client.post("/api/admin/portal/settings", json={"changes": {"portal.enabled": False}}, headers=H)
    assert not page("news.example.org")


def test_cert_names_and_redirect_host(tmp_path):
    from frnadn.tls import CertManager, build_http_app
    cm = CertManager({"domain": "frn.example.org", "extra": ["news.example.org", "bad name"], "letsencrypt": True}, tmp_path)
    assert cm.names() == ["frn.example.org", "news.example.org"]
    assert cm.https_url("/x", "news.example.org:80") == "https://news.example.org/x"
    assert cm.https_url("/x", "evil.example.com") == "https://frn.example.org/x"
    c = TestClient(build_http_app(cm))
    assert c.get("/a", headers={"host": "news.example.org"}, follow_redirects=False).headers["location"] == "https://news.example.org/a"


def test_topic_image(client):
    import base64
    login(client)
    png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\0" * 64).decode()
    r = client.post("/api/admin/news", json={"title": "Mit Bild", "image": f"data:image/png;base64,{png}", "image_alt": "Antenne"}, headers=H)
    assert r.status_code == 200, r.text
    n = r.json()["item"]
    assert n["has_image"] and n["image_url"].startswith(f"/api/portal/news/{n['id']}/image") and "image" not in n
    assert client.get(n["image_url"]).headers["content-type"] == "image/png"          # admin sees the draft image
    # fake image, wrong type, too big
    for bad in ("data:image/png;base64," + base64.b64encode(b"<svg onload=alert(1)>").decode(), "data:image/svg+xml;base64,PHN2Zz4=",
                "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * 1_600_000).decode()):
        assert client.post("/api/admin/news", json={"id": n["id"], "title": "x", "image": bad}, headers=H).status_code == 400
    # keep the image when editing without a new one
    client.post("/api/admin/news", json={"id": n["id"], "title": "Mit Bild 2", "published": True}, headers=H)
    client.post("/api/auth/logout", json={}, headers=H)
    pub = client.get("/api/portal").json()["news"][0]
    assert pub["image_url"] and pub["image_alt"] == "Antenne"
    assert client.get(pub["image_url"]).content.startswith(b"\x89PNG")
    assert "<enclosure" in client.get("/portal/rss.xml").text
    login(client)
    client.post("/api/admin/news", json={"id": n["id"], "title": "Ohne Bild", "published": True, "image": ""}, headers=H)
    assert client.get(f"/api/portal/news/{n['id']}/image").status_code == 404


def test_portal_is_the_start_page(client):
    """2.34: / shows the portal on IP addresses and unknown names, www.… and the bare domain the portal, frn…. the live dashboard."""
    page = lambda h: "portal.js" in client.get("/", headers={"host": h}).text
    assert page("192.168.79.150:8080") and page("www.auf-der-nachtschicht.de") and page("auf-der-nachtschicht.de")
    assert not page("frn.auf-der-nachtschicht.de") and not page("frn-backup.auf-der-nachtschicht.de")
    assert "portal.js" not in client.get("/dashboard", headers={"host": "192.168.79.150"}).text
    assert client.get("/api/portal", headers={"host": "192.168.79.150"}).json()["dashboard_url"] == "/dashboard"
    assert client.get("/api/portal", headers={"host": "frn.example.org"}).json()["dashboard_url"] == "/"
    login(client)
    client.A.ctx.settings.update({"https.domain": "frn.example.org"}, "test")
    # 2.36: menu and login stay on www – the dashboard is www…/dashboard, not another domain
    assert client.get("/api/portal", headers={"host": "www.example.org"}).json()["dashboard_url"] == "/dashboard"
    assert client.get("/api/info", headers={"host": "www.example.org"}).json()["portal"]["url"] == "/"
    # an own setting wins; start page "live" for the rest
    assert client.post("/api/admin/domains", json={"domain": "www.example.org", "target": "live"}, headers=H).json()["ok"]
    assert not page("www.example.org")
    client.post("/api/admin/portal/settings", json={"changes": {"portal.start": "live"}}, headers=H)
    assert not page("192.168.79.150") and page("example.org")
    client.post("/api/admin/portal/settings", json={"changes": {"portal.start": "portal", "portal.enabled": False}}, headers=H)
    assert not page("192.168.79.150") and not page("www2.example.org")


def test_pictures_in_the_text(client):
    import base64
    login(client)
    png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\1" * 80).decode()
    # uploaded before the news exists (new news item), then saved with the reference
    a = client.post("/api/admin/news/images", json={"image": png, "alt": "Antenne [1]", "width": 800, "height": 600}, headers=H).json()["image"]
    b = client.post("/api/admin/news/images", json={"image": png, "alt": "Mast"}, headers=H).json()["image"]
    assert a["md"] == f"![Antenne 1](bild:{a['id']})" and a["news_id"] is None
    assert client.post("/api/admin/news/images", json={"image": "data:image/svg+xml;base64,PHN2Zz4="}, headers=H).status_code == 400
    n = client.post("/api/admin/news", json={"title": "Bilder", "body": f"Text\n{a['md']} ![x](bild:{b['id']} links)"}, headers=H).json()["item"]
    assert n["images"] == 2
    imgs = client.get(f"/api/admin/news/{n['id']}/images").json()["images"]
    assert [i["id"] for i in imgs] == [a["id"], b["id"]] and imgs[0]["width"] == 800
    assert client.get(a["url"]).content.startswith(b"\x89PNG")               # admin sees pictures of a draft
    client.post("/api/auth/logout", json={}, headers=H)
    assert client.get(a["url"]).status_code == 404                           # visitors not
    login(client)
    client.post(f"/api/admin/news/{n['id']}/publish", json={"published": True}, headers=H)
    client.post("/api/auth/logout", json={}, headers=H)
    r = client.get(a["url"])
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and "max-age" in r.headers["cache-control"]
    login(client)
    # picture b taken out of the text → removed when saving; delete the news → its pictures go too
    client.post("/api/admin/news", json={"id": n["id"], "title": "Bilder", "body": a["md"], "published": True}, headers=H)
    assert [i["id"] for i in client.get(f"/api/admin/news/{n['id']}/images").json()["images"]] == [a["id"]]
    assert client.delete(f"/api/admin/news/{n['id']}", headers=H).json()["ok"]
    assert client.get(a["url"]).status_code == 404
    # a foreign news item's picture cannot be taken over
    n1 = client.post("/api/admin/news", json={"title": "A"}, headers=H).json()["item"]
    c = client.post("/api/admin/news/images", json={"image": png, "news_id": n1["id"]}, headers=H).json()["image"]
    client.post("/api/admin/news", json={"id": n1["id"], "title": "A", "body": c["md"]}, headers=H)
    n2 = client.post("/api/admin/news", json={"title": "B", "body": c["md"]}, headers=H).json()["item"]
    assert n2["images"] == 0 and client.get(f"/api/admin/news/{n1['id']}/images").json()["images"][0]["id"] == c["id"]


def test_header_image_layout_and_login_on_portal(client):
    """2.36: header image layout/size/focus; the portal logs in on its own address."""
    import base64
    login(client)
    png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\1" * 40).decode()
    n = client.post("/api/admin/news", json={"title": "Kopf", "image": png, "image_layout": "right", "image_size": "l",
                                             "image_focus": "top", "published": True}, headers=H).json()["item"]
    assert (n["image_layout"], n["image_size"], n["image_focus"]) == ("right", "l", "top")
    assert client.post("/api/admin/news", json={"id": n["id"], "title": "Kopf", "image_layout": "evil"}, headers=H).status_code == 400
    n2 = client.post("/api/admin/news", json={"id": n["id"], "title": "Kopf", "published": True}, headers=H).json()["item"]
    assert n2["image_layout"] == "wide" and n2["has_image"]                # defaults, image kept
    adm = client.get("/api/admin/portal").json()
    assert ["banner", "Flat banner (4:1)"] in adm["image_layouts"] and adm["image_sizes"][0][0] == "s"
    p = client.get("/api/portal", headers={"host": "www.example.org"}).json()
    assert p["user"]["role"] == "superadmin" and p["news_url"] == "/" and "chat" in p and "mail" in p
    assert client.get(f"/api/portal/news/{n['id']}").json()["item"]["image_focus"] == "center"


# 2.50: the overview frames header images by their real size – a banner logo stays whole
def test_dims_of_png_jpeg_webp():
    import base64, struct
    from frnadn import portal as fp
    png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1200, 360) + b"\x08\x06\x00\x00\x00"
    assert fp.dims_of(png) == (1200, 360)
    jpg = b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00" + b"\x00" * 9 + b"\xff\xc0" + struct.pack(">HBHH", 17, 8, 1000, 1600) + b"\x03"
    assert fp.dims_of(jpg) == (1600, 1000)
    webp = b"RIFF" + b"\x00" * 4 + b"WEBPVP8X" + b"\x00" * 8 + (799).to_bytes(3, "little") + (239).to_bytes(3, "little")
    assert fp.dims_of(webp) == (800, 240)
    assert fp.dims_of(b"nonsense") == (0, 0) and fp.dims_of(b"\xff\xd8\xff") == (0, 0)


def test_public_news_carries_image_size_and_reading_time(client, tmp_path):
    import base64
    from pathlib import Path
    logo = Path(__file__).resolve().parent.parent / "static" / "n8logos" / "frn-logo.png"
    login(client)
    body = "<p>" + "Wort " * 450 + "</p>"
    r = client.post("/api/admin/news", json={"title": "Release", "body": body, "body_format": "html", "published": True,
                                             "image": "data:image/png;base64," + base64.b64encode(logo.read_bytes()).decode()}, headers=H)
    assert r.status_code == 200, r.text
    n = client.get("/api/portal").json()["news"][0]
    assert (n["image_w"], n["image_h"]) == (1200, 360) and n["read_min"] == 2
    item = client.get(f"/api/portal/news/{n['id']}").json()["item"]
    assert item["image_w"] == 1200
    plain = client.post("/api/admin/news", json={"title": "Ohne Bild", "published": True}, headers=H).json()["item"]
    p = client.get(f"/api/portal/news/{plain['id']}").json()["item"]
    assert (p["image_w"], p["image_h"], p["read_min"]) == (0, 0, 0)


# 2.63: 📰 news ticker for the dashboard and the other N8 systems
def test_ticker_headlines_public_and_switchable(client):
    login(client)
    a = client.post("/api/admin/news", json={"title": "Erste", "published": True}, headers=H).json()["item"]
    client.post("/api/admin/news", json={"title": "Entwurf", "published": False}, headers=H)
    b = client.post("/api/admin/news", json={"title": "Angeheftet", "published": True, "pinned": True, "category": "important"}, headers=H).json()["item"]
    client.post("/api/auth/logout", json={}, headers=H)
    r = client.get("/api/portal/ticker")
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"
    d = r.json()
    assert d["enabled"] and [n["id"] for n in d["items"]] == [b["id"], a["id"]]          # pinned first, no draft
    assert d["items"][0]["url"].endswith(f"/news/{b['id']}") and d["items"][0]["category"] == "important"
    assert set(d["items"][0]) >= {"title", "icon", "published_at", "category_label", "pinned"}
    login(client)
    assert client.post("/api/admin/portal/settings", json={"changes": {"portal.ticker_count": 1}}, headers=H).json()["ok"]
    assert len(client.get("/api/portal/ticker").json()["items"]) == 1
    client.post("/api/admin/portal/settings", json={"changes": {"portal.ticker": False}}, headers=H)
    d = client.get("/api/portal/ticker").json()
    assert d["enabled"] is False and d["items"] == []


def test_dashboard_page_loads_the_ticker(client):
    html = client.get("/dashboard").text
    assert "/static/index-boot.js" in html               # 2.79: the start code moved out of the page (CSP)
    assert "N8Kit.ticker(" in client.get("/static/index-boot.js").text
    kit = client.get("/static/n8-kit.js").text
    assert "function ticker(" in kit and "version: '1.7.0'" in kit


# 2.67: 📰 the overview as a daily paper
def test_portal_page_is_laid_out_like_a_paper(client):
    html = client.get("/portal").text
    assert 'id="paperLine"' in html and 'id="catFilter"' in html
    js = client.get("/static/portal.js").text
    assert "function renderPaperHead(" in js and "pp-briefs" in js and "pp-archive" in js
    assert client.A.ctx.settings.get("portal.per_page") == 13       # lead + 3 in brief + 6 in columns + 3 in the archive
