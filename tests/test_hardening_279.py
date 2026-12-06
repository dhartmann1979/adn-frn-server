"""2.79: Härtung nach Vorbild N8-HotSpot 3.0–3.5 – strenge Content-Security-Policy ohne Inline-Code (static/act.js),
WebSocket nur von der eigenen Seite (4403), anonyme Live-Verbindungen beim Abschalten der öffentlichen Ansicht trennen,
kleine Anfragen (N8 Guard 1.2.1 + JSON beim Lesen begrenzt), Portal-Feed nacheinander, Live-Meldungen einmal serialisiert
und parallel gesendet (langsame Sockets fliegen nach 5 s), Abstand im Fuß."""
import asyncio
import glob
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

H = {"X-N8": "1"}
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
PAGES = ["index.html", "portal.html", "n8m.html"]
INLINE = re.compile(r"""\son(click|change|submit|input|keydown|keyup|error|load|toggle|mouse\w+|focus|blur)\s*=\s*\\?["']""", re.I)


@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        yield c


def _scripts():
    return sorted(glob.glob(str(STATIC / "*.js")))


# ------------------------------------------------------------------ CSP
def test_no_inline_handlers_or_scripts():
    for f in _scripts() + [str(STATIC / p) for p in PAGES]:
        text = Path(f).read_text(encoding="utf-8")
        m = INLINE.search(text)
        assert m is None, f"Inline-Handler in {f}: {m and m.group(0)}"
        assert 'href="javascript:' not in text
    for p in PAGES:
        html = (STATIC / p).read_text(encoding="utf-8")
        assert re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html) is None, f"Inline-<script> in {p}"
        assert "/static/act.js" in html
        # act.js vor allen Seitenskripten (ACT() wird beim Zeichnen gebraucht)
        assert html.index("/static/act.js") < min(html.index(s) for s in ("/static/app.js", "/static/portal.js", "/static/n8m.js") if s in html)


def test_every_handler_name_is_a_global_function():
    js = "\n".join(Path(f).read_text(encoding="utf-8") for f in _scripts())
    markup = js + "".join((STATIC / p).read_text(encoding="utf-8") for p in PAGES)
    names = set(re.findall(r'data-(?:click|change|input|submit|toggle|enter)="([A-Za-z_$][\w$]*)"', markup))
    assert len(names) > 80
    for n in names:
        assert re.search(rf"(?m)^\s*(async\s+)?function\s+{re.escape(n)}\(", js) or re.search(rf"window\.{re.escape(n)}\s*=", js), \
            f"Handler {n} ist keine globale Funktion"


def test_act_placeholders_and_image_fallback():
    act = (STATIC / "act.js").read_text(encoding="utf-8")
    for p in ("'@this'", "'@event'", "'@value'", "'@checked'", "'@form'"):
        assert p in act
    assert "dataset.err === 'src'" in act and "[data-stop]" in act
    assert 'data-err="src" data-src="${swSvg(sw)}"' in (STATIC / "app.js").read_text(encoding="utf-8")


def test_csp_header_without_unsafe_inline_scripts(client):
    for path in ("/", "/dashboard", "/portal", "/api/info"):
        csp = client.get(path).headers["content-security-policy"]
        script = next(p for p in csp.split(";") if p.strip().startswith("script-src"))
        assert script.strip() == "script-src 'self'", path
        assert "object-src 'none'" in csp
    # die gemeinsame n8_security.py bleibt unverändert – die strengere Regel kommt über csp=
    assert "script-src 'self' 'unsafe-inline'" in client.A._sec.CSP


def test_footer_links_have_space():
    assert ".site-footer .n8legal-links" in (STATIC / "app.css").read_text(encoding="utf-8")


# ------------------------------------------------------------------ WebSocket
def test_websocket_from_foreign_page_is_refused(client):
    client.A.ctx.settings.update({"dashboard.public": True}, "test")
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/ws", headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_text()
    assert e.value.code == 4403
    with client.websocket_connect("/ws", headers={"Origin": "http://testserver"}) as ws:
        assert ws.receive_json()["type"] == "hello"
    with client.websocket_connect("/ws") as ws:                       # kein Browser – zählt als nicht angemeldet
        assert ws.receive_json()["type"] == "hello"


def test_foreign_page_gets_no_login_even_with_cookie(client):
    client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    client.A.ctx.settings.update({"dashboard.public": False}, "test")
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/ws", headers={"Origin": "https://evil.example"}) as ws:
            ws.receive_text()
    assert e.value.code == 4403
    with client.websocket_connect("/ws", headers={"Origin": "http://testserver"}) as ws:     # die eigene Seite schon
        assert ws.receive_json()["type"] == "hello"


def test_private_dashboard_drops_anonymous_sockets(client):
    A = client.A
    A.ctx.settings.update({"dashboard.public": True}, "test")
    with client.websocket_connect("/ws", headers={"Origin": "http://testserver"}) as ws:
        ws.receive_json()
        assert [m["anon"] for m in A.ctx.sockets.values()] == [True]
        client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
        r = client.post("/api/admin/settings", json={"changes": {"dashboard.public": False}}, headers=H)
        assert r.status_code == 200, r.text
        with pytest.raises(WebSocketDisconnect) as e:
            while True:
                ws.receive_text()
        assert e.value.code == 4401
    assert not A.ctx.sockets


# ------------------------------------------------------------------ Größen
def test_request_size_limits(client):
    A = client.A
    r = client.post("/api/auth/login", content=b"x" * (9 * 1024 * 1024), headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 413                                       # N8 Guard: 8 MB
    r = client.post("/api/auth/login", content=b" " * (5 * 1024 * 1024) + b"{}", headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 413                                       # JSON: 4 MB, beim Lesen begrenzt
    assert A.json_limit("/api/mail/send") == 64 * 1024 * 1024 and A.json_limit("/api/admin/settings") == 4 * 1024 * 1024
    big = dict(A.BIG_BODIES)
    assert big["/api/mail/"] == big["/microsoft-server-activesync"] == big["/ews/"] == 64 * 1024 * 1024
    # Mail darf größer – hier scheitert es erst an der Anmeldung, nicht an der Größe
    r = client.post("/api/mail/send", content=b" " * (9 * 1024 * 1024) + b"{}", headers={**H, "Content-Type": "application/json"})
    assert r.status_code != 413


def test_json_body_is_still_readable_twice(client):
    r = client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
    assert r.status_code == 200


def test_feed_push_is_limited_and_serialised(client):
    A = client.A
    A.ctx.settings.update({"portal.enabled": True}, "test")
    r = client.post("/api/n8/feed/push", content=b"x" * (A.FEED_MAX + 1), headers={**H, "X-N8-Feed-Widget": "1"})
    assert r.status_code == 413
    src = (ROOT / "frnadn" / "app.py").read_text(encoding="utf-8")
    i = src.index("async def api_n8_feed_push")
    assert "async with _FEED_LOCK" in src[i:i + 2000]


# ------------------------------------------------------------------ Rundsendung
def test_push_once_in_parallel_and_slow_sockets_dropped(app_mod):
    A = app_mod

    class Fake:
        def __init__(self, delay):
            self.delay, self.got, self.closed = delay, [], None

        async def send_text(self, t):
            await asyncio.sleep(self.delay)
            self.got.append(t)

        async def close(self, code=1000):
            self.closed = code

    fast, slow, anon = Fake(0), Fake(60), Fake(0)
    A.ctx.settings.update({"dashboard.public": False}, "test")
    A.ctx.sockets.clear()
    A.ctx.sockets.update({fast: {"admin": True, "see_hidden": True, "chat": True, "anon": False},
                          slow: {"admin": True, "see_hidden": True, "chat": True, "anon": False},
                          anon: {"admin": False, "see_hidden": False, "chat": False, "anon": True}})
    saved, A.WS_SEND_TIMEOUT = A.WS_SEND_TIMEOUT, 0.2
    try:
        asyncio.run(asyncio.wait_for(A.push({"type": "log", "line": "x"}), 3))
    finally:
        A.WS_SEND_TIMEOUT = saved
    assert len(fast.got) == 1 and '"type":"log"' in fast.got[0]
    assert slow.closed is not None and anon.closed == 4401 and anon.got == []
    assert list(A.ctx.sockets) == [fast]
