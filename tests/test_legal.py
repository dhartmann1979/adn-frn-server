"""⚖️ 2.53: Impressum und Datenschutzerklärung (N8 Legal) – öffentlich lesbar, nur für Admins änderbar."""
import pytest
from fastapi.testclient import TestClient

from frnadn import n8_legal

H = {"X-N8": "1"}


@pytest.fixture
def client(app_mod):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(A.app, base_url="https://www.example.org") as c:
        yield c


def test_public_pages_with_defaults(client):
    r = client.get("/impressum")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "Dennis Prohl" in r.text and "info(at)auf-der-nachtschicht.de" in r.text and "§ 5 DDG" in r.text
    d = client.get("/datenschutz")
    assert d.status_code == 200 and "Datenschutzerklärung" in d.text and "E-Mail-Postfächer" in d.text
    assert client.get("/api/legal").json()["impressum"] == "/impressum"


def test_admin_only_and_save(client):
    assert client.get("/api/admin/legal").status_code == 401
    assert client.post("/api/admin/legal", json={"data": {"name": "X"}}, headers=H).status_code == 401
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    d = client.get("/api/admin/legal").json()
    assert d["data"]["confirmed"] is False and d["warnings"]
    r = client.post("/api/admin/legal", json={"data": {"name": "Erika Muster", "street": "Weg 1", "zip_city": "12345 Ort",
                                                       "email": "erika@example.org", "email_obfuscate": False,
                                                       "extra": "**fett** <script>alert(1)</script>"}}, headers=H)
    assert r.status_code == 200 and r.json()["warnings"] == []
    page = client.get("/impressum").text
    assert "Erika Muster" in page and "mailto:erika@example.org" in page and "<strong>fett</strong>" in page
    assert "<script>alert(1)" not in page
    assert client.post("/api/admin/legal", json={"data": {"email": "kaputt"}}, headers=H).status_code == 400
    client.post("/api/admin/legal/reset", json={}, headers=H)
    assert "Dennis Prohl" in client.get("/impressum").text


def test_custom_privacy_text():
    s = {}
    lg = n8_legal.N8Legal(lambda: s.get("v"), lambda d: s.__setitem__("v", d), system="T")
    lg.admin_set({"privacy_mode": "custom", "privacy_custom": "# Eigene Erklärung\n\n- Punkt"})
    html = lg.page("datenschutz")
    assert "Eigene Erklärung" in html and "<li>Punkt</li>" in html
