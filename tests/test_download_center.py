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
