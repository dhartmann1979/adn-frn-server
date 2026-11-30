"""2.43: Claude connects with OAuth 2.1 (DCR + PKCE S256) – the way claude.ai does it – and the safety rules around it."""
import base64
import hashlib
import re
import secrets
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

CB = "https://claude.ai/api/mcp/auth_callback"


@pytest.fixture
def client(app_mod):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"mcp.enabled": True, "portal.enabled": True, "portal.domain": "portal.example.org",
                           "web.hosts": "portal.example.org=portal"}, "t")
    with TestClient(A.app, base_url="https://portal.example.org") as c:
        c.A = A
        yield c


def pkce():
    v = secrets.token_urlsafe(48)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


def connect(c, scopes=("news.read", "news.write"), password="chef-passwort-1", redirect=CB, action="allow"):
    r = c.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert r.status_code == 401
    meta_url = re.search(r'resource_metadata="([^"]+)"', r.headers["www-authenticate"]).group(1)
    assert meta_url == "https://portal.example.org/.well-known/oauth-protected-resource/mcp"
    pr = c.get(urlsplit(meta_url).path).json()
    assert pr["resource"] == "https://portal.example.org/mcp" and pr["authorization_servers"] == ["https://portal.example.org"]
    asm = c.get("/.well-known/oauth-authorization-server").json()
    assert asm["code_challenge_methods_supported"] == ["S256"] and "none" in asm["token_endpoint_auth_methods_supported"]
    reg = c.post("/oauth/register", json={"client_name": "Claude", "redirect_uris": [redirect], "token_endpoint_auth_method": "none"})
    assert reg.status_code == 201, reg.text
    cid = reg.json()["client_id"]
    v, ch = pkce()
    page = c.get("/oauth/authorize", params={"response_type": "code", "client_id": cid, "redirect_uri": redirect, "state": "xyz",
                                              "code_challenge": ch, "code_challenge_method": "S256", "resource": "https://portal.example.org/mcp"})
    assert page.status_code == 200 and "frame-ancestors 'none'" in page.headers["content-security-policy"]
    assert urlsplit(redirect).hostname in page.text
    rid = re.search(r'name="rid" value="([^"]+)"', page.text).group(1)
    csrf = re.search(r'name="csrf" value="([^"]+)"', page.text).group(1)
    form = [("rid", rid), ("csrf", csrf), ("action", action), ("days", "30"), ("username", "chef"), ("password", password)] + [("scope", s) for s in scopes]
    r = c.post("/oauth/authorize", data=dict(form) | {}, follow_redirects=False) if len(scopes) < 2 else \
        c.post("/oauth/authorize", content="&".join(f"{k}={v}" for k, v in form), headers={"Content-Type": "application/x-www-form-urlencoded"}, follow_redirects=False)
    return cid, v, r


def test_full_claude_flow_and_refresh_rotation(client):
    c = client
    cid, v, r = connect(c)
    assert r.status_code == 302, r.text
    q = parse_qs(urlsplit(r.headers["location"]).query)
    assert r.headers["location"].startswith(CB) and q["state"] == ["xyz"] and q["iss"] == ["https://portal.example.org"]
    code = q["code"][0]
    bad = c.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid, "redirect_uri": CB, "code_verifier": "x" * 50})
    assert bad.status_code == 400 and bad.json()["error"] == "invalid_grant"          # wrong PKCE verifier – and the code is gone
    cid, v, r = connect(c)
    code = parse_qs(urlsplit(r.headers["location"]).query)["code"][0]
    t = c.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid, "redirect_uri": CB, "code_verifier": v})
    assert t.status_code == 200, t.text
    tok = t.json()
    assert tok["token_type"] == "Bearer" and tok["scope"] == "news.read news.write"
    H = {"Authorization": "Bearer " + tok["access_token"]}
    lst = c.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=H).json()
    names = {x["name"] for x in lst["result"]["tools"]}
    assert "news_create_draft" in names and "news_publish" not in names and "gallery_upload" not in names
    # refresh rotates; the old access token is gone; reusing the old refresh token ends the connection
    r1 = c.post("/oauth/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": cid}).json()
    assert r1["refresh_token"] != tok["refresh_token"]
    assert c.post("/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "ping"}, headers=H).status_code == 401
    H2 = {"Authorization": "Bearer " + r1["access_token"]}
    assert c.post("/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "ping"}, headers=H2).status_code == 200
    reuse = c.post("/oauth/token", data={"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": cid})
    assert reuse.status_code == 400
    assert c.post("/mcp", json={"jsonrpc": "2.0", "id": 4, "method": "ping"}, headers=H2).status_code == 401
    # a code works only once – using it again ends what it gave
    cid, v, r = connect(c)
    code = parse_qs(urlsplit(r.headers["location"]).query)["code"][0]
    t = c.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid, "redirect_uri": CB, "code_verifier": v}).json()
    again = c.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid, "redirect_uri": CB, "code_verifier": v})
    assert again.status_code == 400
    assert c.post("/mcp", json={"jsonrpc": "2.0", "id": 5, "method": "ping"}, headers={"Authorization": "Bearer " + t["access_token"]}).status_code == 401
    # the connections show up in the admin list as revoked
    rows = c.A.ctx.db.q("SELECT * FROM mcp_tokens WHERE prefix = 'oauth'")
    assert rows and all(x["revoked"] for x in rows)


def test_only_claude_may_register_and_wrong_password(client):
    c = client
    r = c.post("/oauth/register", json={"client_name": "Evil", "redirect_uris": ["https://evil.example.com/cb"]})
    assert r.status_code == 400 and r.json()["error"] == "invalid_redirect_uri"
    ok = c.post("/oauth/register", json={"redirect_uris": ["http://localhost/callback"]})       # Claude Code: any port later
    assert ok.status_code == 201
    cid, v, r = connect(c, password="falsch")
    assert r.status_code == 401 and "code" not in r.headers.get("location", "")


def test_admin_shows_portal_address(client):
    c = client
    c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers={"X-N8": "1"})
    assert c.get("/api/admin/mcp").json()["url"] == "https://portal.example.org/mcp"


def test_forwarded_headers_only_from_local_proxy(client):
    c = client.A
    with TestClient(c.app, base_url="http://portal.example.org") as plain:
        r = plain.post("/mcp", json={}, headers={"X-Forwarded-Proto": "https", "X-Forwarded-For": "127.0.0.1"})
        assert r.status_code == 403                                                 # made-up headers from outside don't count


def test_loopback_port_free_but_nothing_else():
    from frnadn.mcpauth import _same_redirect, redirect_ok
    reg = ["http://localhost/callback", "http://127.0.0.1/callback"]
    assert _same_redirect("http://localhost:3118/callback", reg) and _same_redirect("http://127.0.0.1:50000/callback", reg)
    assert not _same_redirect("http://localhost:3118/other", reg) and not _same_redirect("http://evil.com/callback", reg)
    assert redirect_ok(CB) and not redirect_ok("https://claude.ai.evil.com/api/mcp/auth_callback") and not redirect_ok("http://localhost.evil.com/cb")


def test_full_author_access_button(client):
    """2.49: „Vollzugriff erlauben“ gives Claude every right of the authoring system – also delete."""
    c = client
    page_scopes = ("news.read",)
    cid, v, r = connect(c, scopes=page_scopes, action="allow_full")
    assert r.status_code == 302, r.text
    code = parse_qs(urlsplit(r.headers["location"]).query)["code"][0]
    tok = c.post("/oauth/token", data={"grant_type": "authorization_code", "code": code, "client_id": cid, "redirect_uri": CB, "code_verifier": v}).json()
    from frnadn import mcp
    assert set(tok["scope"].split()) == set(mcp.FULL_SCOPES)
    names = {x["name"] for x in c.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                                        headers={"Authorization": "Bearer " + tok["access_token"]}).json()["result"]["tools"]}
    assert {"news_delete", "news_publish", "gallery_delete", "authoring_guide"} <= names
