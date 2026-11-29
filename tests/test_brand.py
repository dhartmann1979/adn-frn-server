"""2.42: the site-icon set from the N8schicht logo set; an own site icon still wins."""
import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(app_mod):
    app_mod.ctx.settings.update({"portal.enabled": True}, "t")
    with TestClient(app_mod.app, base_url="https://portal.example.org") as c:
        yield c


def test_icons_and_manifest(client):
    r = client.get("/favicon.ico")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
    for n in (16, 32, 180, 192, 512):
        r = client.get(f"/branding/icon-{n}.png")
        assert r.status_code == 200 and r.content[:8] == bytes.fromhex("89504e470d0a1a0a"), n
    assert client.get("/branding/icon-77.png").status_code == 404
    m = client.get("/site.webmanifest").json()
    assert m["icons"][0]["src"] == "/branding/icon-192.png" and m["name"]
    r = client.get("/branding/logo")
    assert r.status_code == 200 and b"<svg" in r.content[:400]


def test_pages_link_the_icon_set(client):
    for path in ("/dashboard", "/portal"):
        h = client.get(path).text
        assert 'rel="manifest"' in h and "icon-180.png" in h and "icon-32.png" in h
