"""⬇️ 2.62: download center in two levels (project → part), releases sorted in by themselves, only the newest 5 versions stay."""
import time

from frnadn import downloads as fdl, mcp
from frnadn.db import DB
from tests.test_mcp import H, client, make, tool  # noqa: F401  (fixture)


def add(db, **kw):
    b = {"title": "x", "url": "https://example.org/x", "published": True, **kw}
    return fdl.save(db, b, "admin", kw.pop("_keep", 0) if "_keep" in kw else 0)


def test_version_order():
    vs = ["2.9.1", "2.10.0", "2.60.0", "2.8", "1.0.0"]
    assert sorted(vs, key=fdl.vkey, reverse=True) == ["2.60.0", "2.10.0", "2.9.1", "2.8", "1.0.0"]


def test_guess_project_and_part():
    assert fdl.guess({"title": "ADN-FRN-Server 2.61.0", "category": ""}) == ("frn", "software")
    assert fdl.guess({"title": "Handbuch", "url": "https://github.com/a/b/tree/v1/docs/de", "system": "mail", "category": ""}) == ("mail", "docs")
    assert fdl.guess({"title": "Anleitung N8 Crosslink", "filename": "crosslink.pdf", "category": "other"}) == ("crosslink", "docs")
    assert fdl.guess({"title": "Ein Bild", "category": "media"}) == ("", "media")


def test_tree_projects_and_parts(tmp_path):
    db = DB(tmp_path / "t.db")
    add(db, title="N8 Mail 1.0", system="mail", version="1.0", category="software")
    add(db, title="ADN-FRN-Server 2.9", system="frn", version="2.9", category="software")
    add(db, title="ADN-FRN-Server 2.10", system="frn", version="2.10", category="software")
    add(db, title="Handbuch 2.10", system="frn", version="2.10", category="docs")
    add(db, title="Allgemein", category="other")
    add(db, title="Entwurf", system="frn", version="3.0", published=False)
    t = fdl.tree(db, True)
    assert [p["id"] for p in t] == ["frn", "mail", ""]                       # order of the logo set, general last
    frn = t[0]
    assert frn["title"] == "ADN-FRN-Server" and frn["logo"].endswith("frn-mini.svg")
    assert [p["id"] for p in frn["parts"]] == ["software", "docs"]          # software first, then the manual
    assert [d["version"] for d in frn["parts"][0]["items"]] == ["2.10", "2.9"]  # newest version first, drafts hidden
    assert fdl.tree(db, False, "frn")[0]["parts"][0]["items"][0]["version"] == "3.0"
    assert [p["id"] for p in fdl.tree(db, True, "mail")] == ["mail"]


def test_only_the_newest_versions_stay(tmp_path):
    db = DB(tmp_path / "p.db")
    pinned = fdl.save(db, {"title": "Alt, aber wichtig", "url": "https://e.org/a", "system": "frn", "version": "1.0", "keep": True}, "a", 5)
    file_e = fdl.save(db, {"title": "Datei", "kind": "file", "system": "frn", "version": "1.1"}, "a", 5)
    fdl.put_file(db, file_e["id"], b"PK\x03\x04data", "frn-1.1.zip")
    for i in range(2, 8):
        d = fdl.save(db, {"title": f"ADN-FRN-Server 2.{i}", "url": f"https://e.org/{i}", "system": "frn", "version": f"2.{i}"}, "a", 5)
        time.sleep(0.001)
    assert {x["version"] for x in d["pruned"]} <= {"2.2", "1.1"}
    left = sorted(x["version"] for x in fdl.list_all(db, False, "software", "", "frn"))
    assert left == ["1.0", "2.3", "2.4", "2.5", "2.6", "2.7"]                # 5 newest + the 📌 pinned one
    assert not db.q("SELECT 1 FROM download_files WHERE download_id = ?", (file_e["id"],))   # file went with it
    assert fdl.get(db, pinned["id"])["keep"]
    # other parts and projects are counted on their own; 0 = keep all
    fdl.save(db, {"title": "Handbuch 0.1", "url": "https://e.org/h", "system": "frn", "version": "0.1", "category": "docs"}, "a", 5)
    fdl.save(db, {"title": "Mail 0.1", "url": "https://e.org/m", "system": "mail", "version": "0.1"}, "a", 5)
    assert fdl.prune(db, "frn", "software", 0) == []
    # several files of one version count as one version
    for n in ("deb", "zip"):
        fdl.save(db, {"title": f"Paket {n}", "url": f"https://e.org/{n}", "system": "frn", "version": "2.8"}, "a", 5)
    assert sorted({x["version"] for x in fdl.list_all(db, False, "software", "", "frn")}) == ["1.0", "2.4", "2.5", "2.6", "2.7", "2.8"]
    # an older version saved later stays (the saved entry is never removed)
    old = fdl.save(db, {"title": "Nachtrag 1.5", "url": "https://e.org/o", "system": "frn", "version": "1.5"}, "a", 5)
    assert fdl.get(db, old["id"])


def test_migration_sorts_in_older_downloads(tmp_path):
    db = DB(tmp_path / "m.db")
    a = add(db, title="HBlink4 Paket", category="software")
    b = add(db, title="ADN-FRN-Server Handbuch", category="other")
    c = add(db, title="Logos", category="media")
    assert fdl.migrate(db) == 2 and fdl.migrate(db) == 0
    assert (fdl.get(db, a["id"])["system"], fdl.get(db, b["id"])["system"], fdl.get(db, b["id"])["category"]) == ("hblink4", "frn", "docs")
    assert fdl.get(db, c["id"])["system"] == ""


def test_portal_api_and_page(client):
    for v in ("2.59.0", "2.60.0"):
        client.post("/api/admin/downloads", json={"title": f"ADN-FRN-Server {v}", "url": f"https://e.org/{v}", "system": "frn",
                                                  "version": v, "published": True}, headers=H)
    j = client.get("/api/portal/downloads").json()
    assert j["keep"] == 5 and j["projects"][0]["id"] == "frn" and len(j["items"]) == 2
    assert client.get("/api/portal/downloads?project=mail").json()["projects"] == []
    assert client.get("/downloads/frn").status_code == 200
    adm = client.get("/api/admin/downloads").json()
    assert ["frn", "ADN-FRN-Server"] in adm["projects"] and adm["keep"] == 5
    # the setting: keep only 1 version
    assert client.post("/api/admin/settings", json={"changes": {"downloads.keep_versions": 1}}, headers=H).status_code == 200
    r = client.post("/api/admin/downloads", json={"title": "ADN-FRN-Server 2.61.0", "url": "https://e.org/n", "system": "frn",
                                                  "version": "2.61.0", "published": True}, headers=H).json()
    assert len(r["item"]["pruned"]) == 2
    assert [d["version"] for d in client.get("/api/portal/downloads").json()["items"]] == ["2.61.0"]


def test_release_sorts_package_and_manual_in(client):
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok, _ = make(client, scopes=list(mcp.FULL_SCOPES))
    for i in range(1, 8):
        d = tool(client, tok, "release_announce", {"system": "frn", "version": f"2.{i}.0", "changelog": "- neu", "publish": True,
                                                    "link": "https://github.com/dhartmann1979/adn-frn-server"})
        assert not d.get("isError"), d
    db = client.A.ctx.db
    t = fdl.tree(db, True, "frn")[0]
    parts = {p["id"]: p["items"] for p in t["parts"]}
    assert [x["version"] for x in parts["software"]] == ["2.7.0", "2.6.0", "2.5.0", "2.4.0", "2.3.0"]
    assert [x["version"] for x in parts["docs"]] == ["2.7.0", "2.6.0", "2.5.0", "2.4.0", "2.3.0"]
    sw = db.q("SELECT url FROM downloads WHERE version='2.7.0' AND category='software'")[0]["url"]
    assert sw == "https://github.com/dhartmann1979/adn-frn-server/archive/refs/tags/v2.7.0.tar.gz"
    assert db.q("SELECT url FROM downloads WHERE version='2.7.0' AND category='docs'")[0]["url"].endswith("/tree/v2.7.0/docs/de")
    body = db.q("SELECT body FROM news WHERE id = ?", (d["structuredContent"]["id"],))[0]["body"]
    assert '/downloads/frn' in body and "Handbuch ADN-FRN-Server 2.7.0" in body
    # the same release again does not add a second package
    tool(client, tok, "release_announce", {"system": "frn", "version": "2.7.0", "changelog": "- neu", "publish": True,
                                           "link": "https://github.com/dhartmann1979/adn-frn-server"})
    assert db.q("SELECT count(*) AS n FROM downloads WHERE version='2.7.0'")[0]["n"] == 2
    # an own manual (PDF) is recognised and replaces the automatic one
    tool(client, tok, "release_announce", {"system": "mail", "version": "1.0.0", "changelog": "- x", "publish": True,
                                           "link": "https://github.com/dhartmann1979/adn-frn-server",
                                           "downloads": [{"title": "N8 Mail Anleitung", "url": "https://e.org/n8mail.pdf"}]})
    m = {x["category"]: x for x in fdl.list_all(db, False, "", "", "mail")}
    assert m["docs"]["url"] == "https://e.org/n8mail.pdf" and m["software"]["url"].endswith("v1.0.0.tar.gz") and len(m) == 2
    # downloads_list as a tree
    tr = tool(client, tok, "downloads_list", {"tree": True, "project": "mail"})["structuredContent"]["projects"]
    assert tr[0]["id"] == "mail" and {p["id"] for p in tr[0]["parts"]} == {"software", "docs"}


# ---------------------------------------------------------------- 2.69: menu entry, versions together, platforms, files only with an account
def test_platform_of():
    pf = lambda n: fdl.platform_of({"filename": n})  # noqa: E731
    assert pf("N8-Gateway-Image-Builder-Windows-x64.zip") == "windows"
    assert pf("N8-Gateway-Image-Builder-macOS.zip") == "macos"
    assert pf("N8-Gateway-Image-Builder-Linux-x64.tar.gz") == "linux"
    assert pf("n8client.apk") == "android" and pf("Handbuch.pdf") == "pdf" and pf("DietPi_OrangePiZero.img.xz") == "sbc"
    assert fdl.platform_of({"url": "https://github.com/a/b/archive/refs/tags/v1.0.0.tar.gz"}) == "source"
    assert pf("darwin-build.zip") == "macos" and pf("paket.bin") == ""


def test_tree_groups_the_files_of_a_version(tmp_path):
    db = DB(tmp_path / "v.db")
    for v in ("1.0.0", "1.1.0"):
        for n in ("Linux-x64.tar.gz", "Windows-x64.zip", "macOS.zip"):
            add(db, title=f"Image-Builder {n}", url=f"https://e.org/{v}/N8-Gateway-Image-Builder-{n}", system="gateway", version=v)
            time.sleep(0.001)
    add(db, title="Ohne Version", url="https://e.org/x", system="gateway")
    pt = fdl.tree(db, True, "gateway")[0]["parts"][0]
    vs = pt["versions"]
    assert [g["version"] for g in vs] == ["1.1.0", "1.0.0", ""]               # newest version first, all its files together
    assert [d["platform"] for d in vs[0]["items"]] == ["windows", "macos", "linux"]
    assert len(pt["items"]) == 7                                               # the flat list stays (older clients, MCP)


def test_guests_see_links_but_files_need_an_account(client):
    A = client.A
    link = client.post("/api/admin/downloads", json={"title": "Handbuch", "url": "https://e.org/h.pdf", "system": "gateway",
                                                     "category": "docs", "published": True}, headers=H).json()["item"]
    f = client.post("/api/admin/downloads", json={"title": "Konfig", "kind": "file", "system": "gateway", "category": "config"}, headers=H).json()["item"]
    assert client.post(f"/api/admin/downloads/{f['id']}/file", content=b"PK\x03\x04data", headers={**H, "x-filename": "konfig.zip"}).status_code == 200
    client.post("/api/admin/downloads", json={"id": f["id"], "published": True}, headers=H)
    # logged in: nothing locked, the file comes
    j = client.get("/api/portal/downloads").json()
    assert j["logged_in"] and not j["files_locked"] and not any(d["locked"] for d in j["items"])
    assert client.get(f"/dl/{f['id']}").content == b"PK\x03\x04data"
    # guest: sees the whole list, the file is 🔒, links work
    client.post("/api/auth/logout", headers=H)
    client.cookies.clear()
    j = client.get("/api/portal/downloads").json()
    assert not j["logged_in"] and j["files_locked"]
    lk = {d["id"]: d["locked"] for d in j["items"]}
    assert lk == {link["id"]: False, f["id"]: True}
    assert all(d["locked"] == (d["kind"] == "file") for p in j["projects"] for pt in p["parts"] for d in pt["items"])
    assert ["windows", "🪟 Windows"] in j["platforms"]
    r = client.get(f"/dl/{link['id']}", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "https://e.org/h.pdf"
    hits = A.ctx.db.q("SELECT hits FROM downloads WHERE id = ?", (f["id"],))[0]["hits"]
    r = client.get(f"/dl/{f['id']}", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == f"/downloads?login={f['id']}"      # to the login, then back
    assert b"PK" not in r.content and A.ctx.db.q("SELECT hits FROM downloads WHERE id = ?", (f["id"],))[0]["hits"] == hits
    # the page with the ⬇️ Downloads menu entry is open to guests
    page = client.get("/downloads")
    assert page.status_code == 200 and 'id="tabDownloads"' in page.text
    # a plain user (no admin) gets the file and it is counted
    chef = [u for u in A.ctx.auth.users() if u["username"] == "chef"][0]
    A.ctx.auth.create(chef, "leser", "leser-passwort-1", "user")
    client.post("/api/auth/login", json={"username": "leser", "password": "leser-passwort-1"}, headers=H)
    assert not client.get("/api/portal/downloads").json()["files_locked"]
    assert client.get(f"/dl/{f['id']}").content == b"PK\x03\x04data"
    assert A.ctx.db.q("SELECT hits FROM downloads WHERE id = ?", (f["id"],))[0]["hits"] == hits + 1
    client.post("/api/auth/logout", headers=H)
    client.cookies.clear()
    # switched off: files for everybody again
    A.ctx.settings.update({"downloads.login_for_files": False})
    assert not client.get("/api/portal/downloads").json()["files_locked"]
    assert client.get(f"/dl/{f['id']}").content == b"PK\x03\x04data"


def test_menu_entry_on_the_dashboard(client):
    assert 'id="tabDownloadsLink"' in client.get("/dashboard").text
    client.A.ctx.settings.update({"portal.enabled": True})
    info = client.get("/api/info").json()
    assert info["portal"]["downloads_url"].endswith("/downloads")
