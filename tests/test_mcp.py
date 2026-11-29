"""🤖 2.40: Claude & MCP for the authoring system – protocol, tokens, rights, safety, release articles."""
import base64

import pytest
from fastapi.testclient import TestClient

from frnadn import mcp, mdlite

H = {"X-N8": "1"}
PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + (64).to_bytes(4, "big") + (48).to_bytes(4, "big") + b"\x08\x06\x00\x00\x00").decode()


@pytest.fixture
def client(app_mod):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(A.app, base_url="https://portal.example.org") as c:
        c.A = A
        c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
        yield c


def rpc(c, token, method, params=None, rid=1, **kw):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    return c.post("/mcp", json={"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}, headers={**h, **kw.get("headers", {})})


def tool(c, token, name, args):
    r = rpc(c, token, "tools/call", {"name": name, "arguments": args}).json()["result"]
    return r


def make(c, scopes=None, **kw):
    r = c.post("/api/admin/mcp/tokens", json={"name": "Claude Code", "scopes": scopes or list(mcp.DEFAULT_SCOPES), **kw}, headers=H).json()
    return r["token"], r["item"]


def test_off_by_default_and_token_needed(client):
    assert rpc(client, "", "ping").status_code == 404                                # switched off
    assert client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H).json()["ok"]
    assert rpc(client, "", "ping").status_code == 401
    assert rpc(client, "n8mcp_" + "x" * 43, "ping").status_code == 401
    tok, item = make(client)
    assert item["prefix"] == tok[:12] and "hash" not in item and tok not in str(client.get("/api/admin/mcp").json())
    r = rpc(client, tok, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}).json()
    assert r["result"]["protocolVersion"] == "2025-06-18" and r["result"]["capabilities"]["tools"] is not None
    assert client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"}, headers={"Authorization": f"Bearer {tok}"}).status_code == 202
    names = [t["name"] for t in rpc(client, tok, "tools/list").json()["result"]["tools"]]
    assert "news_create_draft" in names and "release_announce" in names and "news_publish" not in names     # no right to publish
    assert client.get("/mcp", headers={"Authorization": f"Bearer {tok}"}).status_code == 405


def test_http_and_origin(app_mod):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"mcp.enabled": True}, "t")
    with TestClient(A.app, base_url="http://portal.example.org") as c:              # plain http from outside: refused
        assert c.post("/mcp", json={}).status_code == 403
    with TestClient(A.app, base_url="https://portal.example.org") as c:
        c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
        tok, _ = make(c)
        assert rpc(c, tok, "ping", headers={"Origin": "https://evil.example"}).status_code == 403
        assert rpc(c, tok, "ping", headers={"Origin": "https://claude.ai"}).status_code == 200
        assert c.post(f"/mcp/{tok}", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code in (404, 405)   # never in the address


def test_draft_publish_rights_and_cleaning(client):
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok, _ = make(client)
    r = tool(client, tok, "news_create_draft", {"title": "Test", "body": "Hallo **Welt** <script>alert(1)</script> [x](javascript:alert(1))",
                                                "images": [{"data": PNG, "caption": "Shack", "position": "right"}]})
    d = r["structuredContent"]
    assert not r.get("isError") and d["published"] is False
    n = client.A.ctx.db.q("SELECT body, published FROM news WHERE id = ?", (d["id"],))[0]
    assert "<b>Welt</b>" in n["body"] and "<script" not in n["body"] and "href=\"javascript" not in n["body"] and "/api/portal/media/" in n["body"]
    assert "float: right" in n["body"]
    # no right to publish → refused, and published news may not be changed
    assert tool(client, tok, "news_publish", {"id": d["id"], "published": True})["isError"]
    client.post(f"/api/admin/news/{d['id']}/publish", json={"published": True}, headers=H)
    r = tool(client, tok, "news_update", {"id": d["id"], "title": "Anders"})
    assert r["isError"] and "news.publish" in r["content"][0]["text"]
    tok2, _ = make(client, scopes=["news.read", "news.write", "news.publish"])
    assert tool(client, tok2, "news_update", {"id": d["id"], "title": "Anders"})["structuredContent"]["title"] == "Anders"
    assert tool(client, tok2, "news_publish", {"id": d["id"], "published": False})["structuredContent"]["published"] is False
    # the audit log shows who did what
    log = client.get("/api/admin/mcp").json()["log"]
    assert any(x["action"] == "mcp_news_saved" and "via Claude Code" in x["username"] for x in log)
    assert any(x["action"] == "mcp_refused" for x in log)


def test_release_announce(client):
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok, _ = make(client)
    args = {"system": "crosslink", "version": "1.31.0", "lead": "Die Systeme stehen jetzt über Kreuz im Link-Menü.",
            "highlights": ["Link-Menü über Kreuz", "Neustart nur bei Änderungen"],
            "changelog": "### 🔗 Link-Menü\n- **neu:** Portal oben\n  - mit Logo\n- `n8net.json`\n\n### Doku\n1. KONFIGURATION.md",
            "images": [{"data": PNG, "caption": "Das Link-Menü"}], "link": "https://github.com/dhartmann1979/N8Crosslink/releases"}
    d = tool(client, tok, "release_announce", args)["structuredContent"]
    assert d["published"] is False and d["title"] == "N8 Crosslink 1.31.0 ist da"
    body = client.A.ctx.db.q("SELECT body, image, category FROM news WHERE id = ?", (d["id"],))[0]
    assert "✨ Das Wichtigste" in body["body"] and "<h4>🔗 Link-Menü</h4>" in body["body"] and "<code>n8net.json</code>" in body["body"]
    assert body["image"].startswith("data:image/png") and body["category"] == "tech"
    # the same release again: the same article is updated
    d2 = tool(client, tok, "release_announce", {**args, "lead": "Neu formuliert."})["structuredContent"]
    assert d2["id"] == d["id"] and d2["updated_existing"]
    assert tool(client, tok, "release_announce", {**args, "publish": True})["isError"]          # publishing needs news.publish
    ls = tool(client, tok, "logo_set", {})["structuredContent"]["systems"]
    assert {"crosslink", "frn"} <= {s["id"] for s in ls} and "logo" in ls[0]


def test_token_limits(client):
    client.post("/api/admin/mcp/settings", json={"enabled": True}, headers=H)
    tok, item = make(client, allow_ips="10.0.0.0/8")
    r = rpc(client, tok, "ping")
    assert r.status_code == 403 and "may not be used" in r.json()["error"]
    tok2, item2 = make(client)
    assert client.post(f"/api/admin/mcp/tokens/{item2['id']}/revoke", json={}, headers=H).json()["ok"]
    assert rpc(client, tok2, "ping").status_code == 401
    assert client.post("/api/admin/mcp/tokens", json={"name": "x", "scopes": [], "days": 1}, headers=H).status_code == 400
    assert client.post("/api/admin/mcp/tokens", json={"name": "x", "allow_ips": "kein-netz"}, headers=H).status_code == 400
    # the token dies with the admin rights of its maker
    tok3, _ = make(client)
    client.A.ctx.db.x("UPDATE users SET role = 'user' WHERE username = 'chef'")
    assert rpc(client, tok3, "ping").status_code == 403


def test_mdlite():
    h = mdlite.to_html("# A\n\ntext with `<b>` and [link](https://x.de) https://y.de\n\n- a\n  - b\n- c\n\n| x | y |\n|---|---|\n| 1 | 2 |", 1)
    assert "<h2>A</h2>" in h and "<code>&lt;b&gt;</code>" in h and '<a href="https://x.de">link</a>' in h and "<ul>" in h and "1 · 2" in h
