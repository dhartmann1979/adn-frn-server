"""🔐 OAuth 2.1 for Claude & MCP (2.43) – so claude.ai, Claude Desktop, the Claude app and Claude Code connect with nothing but the
portal address: https://<portal>/mcp.

Why: claude.ai connects custom connectors with OAuth; fixed request headers are a beta for a few organisations only.

What it is (the parts Claude needs, nothing more):
* RFC 9728 protected resource metadata  /.well-known/oauth-protected-resource[/mcp]
* RFC 8414 authorization server metadata /.well-known/oauth-authorization-server
* RFC 7591 dynamic client registration  POST /oauth/register   – only Claude's redirect addresses are accepted
* authorization code + PKCE S256         GET/POST /oauth/authorize – login as superadmin, choose rights and validity
* token endpoint                         POST /oauth/token        – code exchange and refresh (rotating, reuse = revoke all)
* RFC 7009 revocation                    POST /oauth/revoke

Every connection is a "grant": a row in mcp_tokens (it appears in the token list, can be revoked there, acts as the admin who agreed
and dies with that admin's rights). Access tokens (1 hour) and refresh tokens live in mcp_oauth – only their SHA-256.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import secrets
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlsplit

from . import mcp as fmcp

ACCESS_PREFIX, REFRESH_PREFIX = "n8oat_", "n8ort_"
ACCESS_TTL = 3600
CODE_TTL = 120
DAYS = (30, 90, 365)
MAX_CLIENTS = 100
# where an authorization may go back to: the Claude apps (claude.ai, Desktop, mobile) and Claude Code on the own computer
HOSTED = ("https://claude.ai/api/mcp/auth_callback", "https://claude.com/api/mcp/auth_callback")
LOOPBACK = re.compile(r"^http://(localhost|127\.0\.0\.1|\[::1\])(:\d{1,5})?(/[A-Za-z0-9._~/-]*)?$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS mcp_clients (        -- 2.43: OAuth clients registered by Claude (RFC 7591)
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL DEFAULT '',
    redirect_uris TEXT NOT NULL DEFAULT '[]',
    created_at    REAL NOT NULL,
    created_ip    TEXT NOT NULL DEFAULT '',
    last_used     REAL
);
CREATE TABLE IF NOT EXISTS mcp_oauth (          -- 2.43: codes, access and refresh tokens (only the SHA-256)
    hash       TEXT PRIMARY KEY,
    kind       TEXT NOT NULL,                   -- code | access | refresh
    grant_id   INTEGER,                         -- mcp_tokens.id
    client_id  TEXT NOT NULL DEFAULT '',
    data       TEXT NOT NULL DEFAULT '{}',
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    used       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS mcp_oauth_grant ON mcp_oauth (grant_id);
"""


class OAuthError(Exception):
    def __init__(self, error: str, desc: str = "", status: int = 400):
        super().__init__(desc or error)
        self.error, self.desc, self.status = error, desc, status

    def body(self) -> Dict[str, str]:
        return {"error": self.error, "error_description": self.desc} if self.desc else {"error": self.error}


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def ensure(db) -> None:
    for stmt in SCHEMA.split(";"):
        if stmt.strip():
            db.x(stmt)


# ---------------------------------------------------------------- metadata
def resource_metadata(base: str) -> Dict[str, Any]:
    return {"resource": f"{base}/mcp", "authorization_servers": [base], "scopes_supported": list(fmcp.SCOPES),
            "bearer_methods_supported": ["header"], "resource_name": "N8 Portal – Autorensystem"}


def server_metadata(base: str) -> Dict[str, Any]:
    return {"issuer": base, "authorization_endpoint": f"{base}/oauth/authorize", "token_endpoint": f"{base}/oauth/token",
            "registration_endpoint": f"{base}/oauth/register", "revocation_endpoint": f"{base}/oauth/revoke",
            "response_types_supported": ["code"], "response_modes_supported": ["query"],
            "grant_types_supported": ["authorization_code", "refresh_token"], "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": ["none"], "revocation_endpoint_auth_methods_supported": ["none"],
            "scopes_supported": list(fmcp.SCOPES) + ["offline_access"], "service_documentation":
            "https://github.com/dhartmann1979/adn-frn-server/blob/main/docs/de/portal.md"}


# ---------------------------------------------------------------- clients (RFC 7591)
def redirect_ok(uri: str) -> bool:
    return uri in HOSTED or bool(LOOPBACK.match(uri or ""))


def _same_redirect(given: str, registered: List[str]) -> bool:
    if given in registered:
        return True
    m = LOOPBACK.match(given or "")                    # Claude Code: the port changes every session (RFC 8252 7.3)
    if not m:
        return False
    strip = lambda u: re.sub(r"^(http://[^/:]+|http://\[::1\])(:\d+)?", r"\1", u)
    return any(LOOPBACK.match(r) and strip(r) == strip(given) for r in registered)


def register(db, b: Dict[str, Any], ip: str) -> Dict[str, Any]:
    uris = b.get("redirect_uris")
    if not isinstance(uris, list) or not uris or len(uris) > 5 or not all(isinstance(u, str) for u in uris):
        raise OAuthError("invalid_redirect_uri", "redirect_uris: 1 to 5 addresses")
    bad = [u for u in uris if not redirect_ok(u)]
    if bad:
        raise OAuthError("invalid_redirect_uri", "Only Claude may connect (claude.ai callback or Claude Code on this computer).")
    if str(b.get("token_endpoint_auth_method") or "none") != "none":
        raise OAuthError("invalid_client_metadata", "Only public clients (token_endpoint_auth_method=none).")
    for g in b.get("grant_types") or ["authorization_code"]:
        if g not in ("authorization_code", "refresh_token"):
            raise OAuthError("invalid_client_metadata", f"grant type {g} not supported")
    n = db.q("SELECT COUNT(*) n FROM mcp_clients")[0]["n"]
    if n >= MAX_CLIENTS:                               # make room: clients without any grant, oldest first
        db.x("DELETE FROM mcp_clients WHERE id IN (SELECT id FROM mcp_clients WHERE id NOT IN "
             "(SELECT DISTINCT client_id FROM mcp_oauth) ORDER BY COALESCE(last_used, created_at) LIMIT 10)")
        if db.q("SELECT COUNT(*) n FROM mcp_clients")[0]["n"] >= MAX_CLIENTS:
            raise OAuthError("temporarily_unavailable", "Too many registered clients – revoke old connections first.", 503)
    cid = "n8c_" + secrets.token_urlsafe(18)
    name = re.sub(r"[\x00-\x1f<>]", "", str(b.get("client_name") or "Claude"))[:60] or "Claude"
    now = time.time()
    db.x("INSERT INTO mcp_clients (id, name, redirect_uris, created_at, created_ip) VALUES (?,?,?,?,?)",
         (cid, name, json.dumps(uris), now, ip[:60]))
    return {"client_id": cid, "client_id_issued_at": int(now), "client_name": name, "redirect_uris": uris,
            "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"], "token_endpoint_auth_method": "none"}


def client(db, cid: str) -> Optional[Dict[str, Any]]:
    r = db.q("SELECT * FROM mcp_clients WHERE id = ?", (str(cid or "")[:80],))
    if not r:
        return None
    d = dict(r[0])
    d["redirect_uris"] = json.loads(d["redirect_uris"] or "[]")
    return d


# ---------------------------------------------------------------- authorize
def check_request(db, q: Dict[str, str], base: str) -> Dict[str, Any]:
    """Validate an authorization request. Errors before the redirect is known are shown on the page, never redirected."""
    c = client(db, q.get("client_id", ""))
    if not c:
        raise OAuthError("invalid_client", "Unknown client – please add the connector in Claude again.")
    ru = q.get("redirect_uri") or (c["redirect_uris"][0] if len(c["redirect_uris"]) == 1 else "")
    if not ru or not _same_redirect(ru, c["redirect_uris"]):
        raise OAuthError("invalid_request", "This return address is not registered for the client.")
    req = {"client_id": c["id"], "client_name": c["name"], "redirect_uri": ru, "state": q.get("state", "")[:500]}
    if q.get("response_type") != "code":
        raise OAuthError("unsupported_response_type", "Only response_type=code.", 302)
    ch, meth = q.get("code_challenge", ""), q.get("code_challenge_method", "")
    if meth != "S256" or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", ch):
        raise OAuthError("invalid_request", "PKCE with S256 is required.", 302)
    res = q.get("resource", "")
    if res and res.rstrip("/") not in (f"{base}/mcp", base):
        raise OAuthError("invalid_target", "This server only grants access to its own /mcp.", 302)
    asked = [s for s in re.split(r"\s+", q.get("scope", "").strip()) if s in fmcp.SCOPES]
    req.update({"code_challenge": ch, "resource": f"{base}/mcp", "scopes": asked or list(fmcp.DEFAULT_SCOPES)})
    return req


def error_redirect(req: Dict[str, Any], err: str, desc: str, base: str) -> str:
    p = {"error": err, "error_description": desc, "iss": base}
    if req.get("state"):
        p["state"] = req["state"]
    return req["redirect_uri"] + ("&" if "?" in req["redirect_uri"] else "?") + urlencode(p)


def issue_code(db, req: Dict[str, Any], user: str, scopes: List[str], days: int, base: str) -> str:
    scopes = [s for s in scopes if s in fmcp.SCOPES]
    if not scopes:
        raise OAuthError("invalid_scope", "Choose at least one right.")
    days = days if days in DAYS else 90
    code = secrets.token_urlsafe(32)
    now = time.time()
    db.x("INSERT INTO mcp_oauth (hash, kind, client_id, data, created_at, expires_at) VALUES (?,?,?,?,?,?)",
         (_h(code), "code", req["client_id"], json.dumps({"redirect_uri": req["redirect_uri"], "challenge": req["code_challenge"],
          "scopes": scopes, "user": user, "days": days, "resource": req["resource"], "client_name": req["client_name"]}), now, now + CODE_TTL))
    db.x("DELETE FROM mcp_oauth WHERE expires_at < ?", (now - 86400,))
    p = {"code": code, "iss": base}
    if req.get("state"):
        p["state"] = req["state"]
    return req["redirect_uri"] + ("&" if "?" in req["redirect_uri"] else "?") + urlencode(p)


# ---------------------------------------------------------------- tokens
def _tokens(db, grant_id: int, client_id: str, scopes: List[str], expires: float) -> Dict[str, Any]:
    now = time.time()
    at, rt = ACCESS_PREFIX + secrets.token_urlsafe(32), REFRESH_PREFIX + secrets.token_urlsafe(32)
    db.x("INSERT INTO mcp_oauth (hash, kind, grant_id, client_id, created_at, expires_at) VALUES (?,?,?,?,?,?)",
         (_h(at), "access", grant_id, client_id, now, min(now + ACCESS_TTL, expires)))
    db.x("INSERT INTO mcp_oauth (hash, kind, grant_id, client_id, created_at, expires_at) VALUES (?,?,?,?,?,?)",
         (_h(rt), "refresh", grant_id, client_id, now, expires))
    db.x("UPDATE mcp_clients SET last_used = ? WHERE id = ?", (now, client_id))
    return {"access_token": at, "token_type": "Bearer", "expires_in": int(min(ACCESS_TTL, expires - now)),
            "refresh_token": rt, "scope": " ".join(scopes)}


def _pkce(verifier: str, challenge: str) -> bool:
    if not re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", verifier or ""):
        return False
    d = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return secrets.compare_digest(d, challenge)


def token(db, f: Dict[str, str], admin_ok, base: str) -> Dict[str, Any]:
    gt, now = f.get("grant_type", ""), time.time()
    cid = f.get("client_id", "")
    if gt == "authorization_code":
        r = db.q("SELECT * FROM mcp_oauth WHERE hash = ? AND kind = 'code'", (_h(f.get("code", "")),))
        if not r:
            raise OAuthError("invalid_grant", "Unknown code.")
        row, d = r[0], json.loads(r[0]["data"])
        if row["used"]:                                 # a code used twice: revoke what it gave
            if row["grant_id"]:
                revoke_grant(db, row["grant_id"])
            raise OAuthError("invalid_grant", "Code already used.")
        db.x("UPDATE mcp_oauth SET used = 1 WHERE hash = ?", (row["hash"],))
        if row["expires_at"] < now:
            raise OAuthError("invalid_grant", "Code expired.")
        if cid and cid != row["client_id"]:
            raise OAuthError("invalid_grant", "Code belongs to another client.")
        if f.get("redirect_uri", d["redirect_uri"]) != d["redirect_uri"]:
            raise OAuthError("invalid_grant", "redirect_uri does not match.")
        if not _pkce(f.get("code_verifier", ""), d["challenge"]):
            raise OAuthError("invalid_grant", "PKCE check failed.")
        res = f.get("resource", "")
        if res and res.rstrip("/") not in (d["resource"], d["resource"][:-4]):
            raise OAuthError("invalid_target", "Wrong resource.")
        if not admin_ok(d["user"]):
            raise OAuthError("invalid_grant", "The admin has no rights any more.")
        expires = now + d["days"] * 86400
        cur = db.x("INSERT INTO mcp_tokens (name, prefix, hash, scopes, allow_ips, created_at, created_by, expires_at) VALUES (?,?,?,?,?,?,?,?)",
                   (f"🔐 {d['client_name']} (OAuth)"[:60], "oauth", _h("grant:" + secrets.token_urlsafe(32)), " ".join(d["scopes"]), "",
                    now, d["user"], expires))
        db.x("UPDATE mcp_oauth SET grant_id = ? WHERE hash = ?", (cur.lastrowid, row["hash"]))
        return _tokens(db, cur.lastrowid, row["client_id"], d["scopes"], expires)
    if gt == "refresh_token":
        r = db.q("SELECT * FROM mcp_oauth WHERE hash = ? AND kind = 'refresh'", (_h(f.get("refresh_token", "")),))
        if not r:
            raise OAuthError("invalid_grant", "Unknown refresh token.")
        row = r[0]
        if row["used"]:                                 # reuse of a rotated refresh token: someone copied it – end the connection
            revoke_grant(db, row["grant_id"])
            raise OAuthError("invalid_grant", "Refresh token already used – the connection was ended for safety.")
        if cid and cid != row["client_id"]:
            raise OAuthError("invalid_grant", "Refresh token belongs to another client.")
        g = db.q("SELECT * FROM mcp_tokens WHERE id = ?", (row["grant_id"],))
        if not g or g[0]["revoked"] or row["expires_at"] < now or (g[0]["expires_at"] and g[0]["expires_at"] < now):
            raise OAuthError("invalid_grant", "Connection revoked or expired – please connect again.")
        if not admin_ok(g[0]["created_by"]):
            raise OAuthError("invalid_grant", "The admin has no rights any more.")
        db.x("UPDATE mcp_oauth SET used = 1 WHERE hash = ?", (row["hash"],))
        db.x("DELETE FROM mcp_oauth WHERE grant_id = ? AND kind = 'access'", (row["grant_id"],))
        scopes = [s for s in g[0]["scopes"].split() if s in fmcp.SCOPES]
        return _tokens(db, row["grant_id"], row["client_id"], scopes, g[0]["expires_at"] or now + 90 * 86400)
    raise OAuthError("unsupported_grant_type", "Only authorization_code and refresh_token.")


def revoke_grant(db, grant_id: Optional[int]) -> None:
    if grant_id:
        db.x("UPDATE mcp_tokens SET revoked = 1 WHERE id = ?", (grant_id,))
        db.x("DELETE FROM mcp_oauth WHERE grant_id = ? AND kind IN ('access', 'refresh')", (grant_id,))


def revoke_token(db, tok: str) -> None:
    r = db.q("SELECT grant_id FROM mcp_oauth WHERE hash = ? AND kind IN ('access', 'refresh')", (_h(tok or ""),))
    if r:
        revoke_grant(db, r[0]["grant_id"])


def grant_of_access(db, tok: str) -> Optional[Dict[str, Any]]:
    """Access token → its grant row in mcp_tokens (None if unknown or expired)."""
    r = db.q("SELECT grant_id, expires_at FROM mcp_oauth WHERE hash = ? AND kind = 'access'", (_h(tok),))
    if not r or r[0]["expires_at"] < time.time():
        return None
    g = db.q("SELECT * FROM mcp_tokens WHERE id = ?", (r[0]["grant_id"],))
    return g[0] if g else None


# ---------------------------------------------------------------- the consent page
LABELS = {"news.read": "📰 News lesen (auch Entwürfe)", "news.write": "✏️ Entwürfe schreiben und ändern",
          "news.publish": "🚀 Veröffentlichen, zurückziehen, veröffentlichte News ändern",
          "gallery.read": "🗂️ Galerie und Logo-Set ansehen", "gallery.write": "🖼️ Bilder in die Galerie legen",
          "downloads.read": "⬇️ Downloads ansehen", "downloads.write": "⬇️ Downloads anlegen und ändern",
          "news.delete": "🗑️ News und Galeriebilder löschen"}


def page(title: str, body: str) -> str:
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><title>{html.escape(title)}</title><link rel="icon" href="/static/n8logos/portal-mini.svg">
<style>
:root{{color-scheme:dark}}*{{box-sizing:border-box}}
body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;font:15px/1.5 Inter,system-ui,-apple-system,Segoe UI,sans-serif;
color:#e6edf3;background:radial-gradient(1200px 600px at 20% -10%,#1d3b6b55,transparent),radial-gradient(900px 500px at 110% 110%,#5b2a8655,transparent),#0b1020}}
.card{{width:min(560px,100%);background:rgba(20,28,48,.86);border:1px solid rgba(255,255,255,.1);border-radius:22px;padding:28px 30px;
box-shadow:0 24px 60px rgba(0,0,0,.45);backdrop-filter:blur(14px)}}
.head{{display:flex;gap:14px;align-items:center;margin-bottom:18px}}.head img{{width:56px;height:56px;border-radius:14px}}
h1{{font-size:20px;margin:0}}.sub{{color:#9aa4b8;font-size:13px}}
.who{{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:12px 14px;margin:14px 0}}
.who b{{color:#fff}}.host{{font-family:ui-monospace,monospace;color:#5ac8fa;font-weight:700}}
.warn{{background:rgba(255,214,10,.08);border:1px solid rgba(255,214,10,.35);color:#ffe27a;border-radius:12px;padding:10px 12px;font-size:13px;margin:10px 0}}
.err{{background:rgba(255,99,99,.1);border:1px solid rgba(255,99,99,.4);color:#ffb3b3;border-radius:12px;padding:10px 12px;margin:10px 0}}
h2{{font-size:12px;letter-spacing:.07em;text-transform:uppercase;color:#9aa4b8;margin:18px 0 8px}}
label.sc{{display:flex;gap:10px;align-items:center;padding:7px 2px;cursor:pointer}}input[type=checkbox]{{width:18px;height:18px;accent-color:#5ac8fa}}
.row{{display:flex;flex-direction:column;gap:6px;margin:10px 0}}
input[type=text],input[type=password],select{{width:100%;padding:10px 12px;border-radius:11px;border:1px solid rgba(255,255,255,.14);
background:#0d1424;color:#e6edf3;font:inherit}}
.btns{{display:flex;gap:10px;justify-content:flex-end;margin-top:22px}}
button{{font:inherit;font-weight:700;border-radius:999px;padding:10px 20px;border:1px solid rgba(255,255,255,.14);cursor:pointer;
background:rgba(255,255,255,.06);color:#e6edf3}}button.go{{background:#5ac8fa;color:#06121f;border-color:#5ac8fa}}
.foot{{color:#7d879b;font-size:12px;margin-top:18px}}
button.pk{{padding:6px 14px;font-size:13px;margin-left:6px}}input[name=code]:not(:placeholder-shown){{letter-spacing:.12em}}
</style></head><body><main class="card">{body}</main></body></html>"""


def consent(req: Dict[str, Any], rid: str, csrf: str, portal: str, user: Optional[str], error: str = "") -> str:
    e = html.escape
    host = urlsplit(req["redirect_uri"]).hostname or "?"
    local = bool(LOOPBACK.match(req["redirect_uri"]))
    scopes = "".join(f'<label class="sc"><input type="checkbox" name="scope" value="{s}"{" checked" if s in req["scopes"] and s != "news.publish" else ""}>'
                     f'{e(LABELS.get(s, s))}</label>' for s in fmcp.SCOPES)
    login = (f'<div class="sub">Angemeldet als <b>{e(user)}</b>.</div>' if user else
             '<h2>Als Superadmin anmelden</h2><div class="row"><input type="text" name="username" autocomplete="username" placeholder="Benutzername" required>'
             '<input type="password" name="password" autocomplete="current-password" placeholder="Passwort" required>'
             '<input type="text" name="code" inputmode="numeric" autocomplete="one-time-code" placeholder="2FA-Code (nur wenn eingerichtet)"></div>')
    body = f"""<div class="head"><img src="/static/n8logos/portal.svg" alt=""><div><h1>Claude mit dem Autorensystem verbinden</h1>
<div class="sub">{e(portal)}</div></div></div>
{f'<div class="err">{e(error)}</div>' if error else ''}
<div class="who"><b>{e(req['client_name'])}</b> möchte im Autorensystem dieses Portals arbeiten.<br>
Nach der Freigabe geht es zurück zu <span class="host">{e(host)}</span>.</div>
{'<div class="warn">⚠️ Die Rückkehr geht an ein Programm <b>auf deinem eigenen Rechner</b> (Claude Code). Erlaube das nur, wenn du die Verbindung gerade selbst gestartet hast.</div>' if local else ''}
{'' if host in ('claude.ai', 'claude.com') or local else '<div class="warn">⚠️ Unbekannte Rückkehradresse – nicht erlauben.</div>'}
<form method="post" action="/oauth/authorize" autocomplete="off">
<input type="hidden" name="rid" value="{e(rid)}"><input type="hidden" name="csrf" value="{e(csrf)}">
<h2>Was Claude darf</h2>{scopes}
<h2>Gültig</h2><select name="days">{''.join(f'<option value="{d}"{" selected" if d == 90 else ""}>{d} Tage</option>' for d in DAYS)}</select>
{login}
<div class="btns"><button type="submit" name="action" value="deny">Ablehnen</button><button type="submit" name="action" value="allow">✅ Erlauben</button>
<button class="go" type="submit" name="action" value="allow_full" title="Alle Rechte oben – alles, was ein Autor im Dashboard kann">🔓 Vollzugriff erlauben</button></div>
</form>
<div class="foot">Claude handelt als dieser Admin, nur mit den gewählten Rechten. Jede Aktion steht im Protokoll; die Verbindung lässt sich unter
✍️ Autorensystem → 🤖 Claude &amp; MCP jederzeit widerrufen oder ihre Rechte ändern. Ohne <i>Veröffentlichen</i> schreibt Claude nur Entwürfe.
<b>Vollzugriff</b> gibt Claude alles, was ein Autor kann: schreiben, veröffentlichen, löschen, Galerie und Downloads – nie Benutzer, Einstellungen, Mail oder System.</div>"""
    return page("Claude verbinden – N8 Portal", body)


def message(title: str, text: str) -> str:
    return page(title, f'<div class="head"><img src="/static/n8logos/portal.svg" alt=""><div><h1>{html.escape(title)}</h1></div></div>'
                       f'<p>{html.escape(text)}</p>')
