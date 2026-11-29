"""🗂️ 2.39: gallery of the authoring system – pictures, icons, logos; the N8schicht logo set is in it from the start."""
import base64

import pytest
from fastapi.testclient import TestClient

from frnadn import gallery

H = {"X-N8": "1"}
PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (40).to_bytes(4, "big") + (30).to_bytes(4, "big") + b"\x08\x06\x00\x00\x00").decode()
SVG = "data:image/svg+xml;base64," + base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 32"><rect width="64" height="32" fill="url(#a)"/></svg>').decode()


@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
        yield c


def test_logo_set_is_there(client):
    r = client.get("/api/admin/gallery").json()
    builtin = [x for x in r["items"] if x["builtin"]]
    systems = {x["system"] for x in builtin}
    assert {"frn", "hblink4", "crosslink", "hotspot", "gateway", "mail", "portal", "n8schicht"} <= systems
    assert r["counts"]["logo"] >= 16 and r["counts"]["icon"] >= 8
    one = [x for x in builtin if x["builtin"] == "hblink4-logo.svg"][0]
    assert one["width"] == 1200 and one["height"] == 360 and one["kind"] == "logo"
    img = client.get(one["url"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/svg+xml" and "sandbox" in img.headers["content-security-policy"]
    # removing a logo of the set hides it, „restore“ brings it back
    assert client.delete(f"/api/admin/gallery/{one['id']}", headers=H).json()["how"] == "hidden"
    assert one["id"] not in [x["id"] for x in client.get("/api/admin/gallery").json()["items"]]
    assert client.post("/api/admin/gallery/restore", json={}, headers=H).json()["count"] == 1
    assert one["id"] in [x["id"] for x in client.get("/api/admin/gallery?kind=logo").json()["items"]]


def test_upload_rename_remove(client):
    r = client.post("/api/admin/gallery", json={"data": PNG, "name": "Shack", "kind": "image"}, headers=H).json()["item"]
    assert r["width"] == 40 and r["height"] == 30 and r["url"].startswith("/api/portal/media/")
    s = client.post("/api/admin/gallery", json={"data": SVG, "name": "Mein Logo", "kind": "logo"}, headers=H).json()["item"]
    assert s["width"] == 64 and s["mime"] == "image/svg+xml"
    assert client.get("/api/admin/gallery?q=Shack").json()["items"][0]["id"] == r["id"]
    assert client.post(f"/api/admin/gallery/{r['id']}", json={"name": "Shack 2", "kind": "icon"}, headers=H).json()["item"]["kind"] == "icon"
    assert client.delete(f"/api/admin/gallery/{r['id']}", headers=H).json()["how"] == "deleted"
    assert client.get(r["url"]).status_code == 404


@pytest.mark.parametrize("svg", [b'<svg><script>alert(1)</script></svg>', b'<svg onload="x()"></svg>', b'<svg><a href="https://evil"/></svg>',
                                 b'<svg><foreignObject/></svg>', b'<!DOCTYPE x [<!ENTITY a "b">]><svg/>', b'<svg><image href="http://x/y.png"/></svg>'])
def test_bad_svg_refused(client, svg):
    data = "data:image/svg+xml;base64," + base64.b64encode(svg).decode()
    assert client.post("/api/admin/gallery", json={"data": data, "name": "x", "kind": "icon"}, headers=H).status_code == 400


def test_wrong_files_and_rights(client):
    fake = "data:image/png;base64," + base64.b64encode(b"<html>").decode()
    assert client.post("/api/admin/gallery", json={"data": fake, "name": "x"}, headers=H).status_code == 400
    assert client.post("/api/admin/gallery", json={"data": "data:text/html;base64,PGh0bWw+", "name": "x"}, headers=H).status_code == 400
    client.post("/api/auth/logout", json={}, headers=H)
    assert client.get("/api/admin/gallery").status_code == 401
    assert client.post("/api/admin/gallery", json={"data": PNG}, headers=H).status_code == 401


def test_news_may_use_gallery_pictures(client):
    item = [x for x in client.get("/api/admin/gallery?kind=logo").json()["items"] if x["builtin"]][0]
    body = f'<p>Hallo <img src="{item["url"]}" style="width: 30%; float: right" data-wrap="right"><img src="https://evil/x.png"></p>'
    n = client.post("/api/admin/news", json={"title": "Logos", "body": body, "body_format": "html", "published": True}, headers=H).json()["item"]
    assert item["url"] in n["body"] and "evil" not in n["body"]


def test_size_of():
    assert gallery._size_of("image/gif", b"GIF89a" + (12).to_bytes(2, "little") + (8).to_bytes(2, "little")) == (12, 8)
