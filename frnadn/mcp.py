"""🤖 MCP for the authoring system (2.40) – Claude (or another MCP client) writes news, e.g. release notes with changelog and pictures.

Model Context Protocol, transport „Streamable HTTP“ (JSON-RPC 2.0 by POST, answers as JSON, no server-sent stream):

    POST /mcp            Authorization: Bearer n8mcp_…
    claude.ai / Claude Desktop: custom connector with the header under „Request headers“; Claude Code: --header; scripts: curl
    The token never goes into the address (no logs, no browser history).

Safety – one decision after the other, everything off until an admin switches it on:
* **off by default** (Settings → 🤖 Claude & MCP); without the switch /mcp answers 404.
* **own tokens** (never the password or a session): 32 random bytes, shown once, only the SHA-256 is stored; name, **rights**
  (news.read · news.write · news.publish · gallery.read · gallery.write), expiry date, allowed IP addresses/networks; revoked at once.
  Standard rights: read and write **drafts** – publishing needs the extra right „news.publish“, so a human looks first.
* **HTTPS only** (except from this machine), Origin header checked (against DNS rebinding), 64 calls per minute and token,
  12 MB per request, 10 failed logins per IP in 15 minutes.
* **same checks as in the editor:** HTML through htmlsafe (only formats, pictures only from this portal), Markdown escaped first,
  pictures through the gallery checks (type by content, SVG without scripts/references, 2 MB). No access to users, settings, mail,
  the FRN server or the system – only news and gallery.
* **every call in the 📜 audit log** (``mcp_call`` with token name, tool and object); the token shows last use and IP.
"""
from __future__ import annotations

import base64
import hashlib
import ipaddress
import json
import re
import secrets
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import downloads as fdl
from . import gallery, htmlsafe, mdlite
from . import portal as fportal

PROTOCOL = "2025-06-18"
SUPPORTED = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
PREFIX = "n8mcp_"
SCOPES = {"news.read": "read news (also drafts)", "news.write": "write and change drafts",
          "news.publish": "publish, withdraw and change published news", "gallery.read": "see the gallery and the N8schicht logo set",
          "gallery.write": "upload pictures into the gallery", "downloads.read": "see the download database",
          "downloads.write": "add and change downloads (links or files)"}
DEFAULT_SCOPES = ("news.read", "news.write", "gallery.read", "gallery.write", "downloads.read", "downloads.write")
RATE = 64                     # calls per minute and token
MAX_BODY = 12 * 1024 * 1024
SYSTEMS = ("n8schicht", "frn", "hblink4", "crosslink", "hotspot", "gateway", "mail", "portal", "client", "walkitalki", "aprs", "stats")


class McpError(Exception):
    """Shown to the admin / sent to the client as a readable message."""


# ---------------------------------------------------------------- tokens
def _hash(tok: str) -> str:
    return hashlib.sha256(tok.encode()).hexdigest()


def _nets(v: str) -> List[str]:
    out = []
    for x in re.split(r"[\s,;]+", str(v or "").strip()):
        if not x:
            continue
        try:
            out.append(str(ipaddress.ip_network(x, strict=False)))
        except ValueError:
            raise McpError(f"Not an IP address or network: {x}")
    return out[:20]


def _tok_row(r) -> Dict[str, Any]:
    d = {k: r[k] for k in r.keys() if k != "hash"}
    d["scopes"] = [s for s in (r["scopes"] or "").split() if s in SCOPES]
    d["allow_ips"] = [s for s in (r["allow_ips"] or "").split() if s]
    d["expired"] = bool(r["expires_at"] and r["expires_at"] < time.time())
    return d


def tokens(db) -> List[Dict[str, Any]]:
    return [_tok_row(r) for r in db.q("SELECT * FROM mcp_tokens ORDER BY revoked, created_at DESC")]


def create_token(db, name: str, scopes, days: int, allow_ips: str, user: str) -> Tuple[str, Dict[str, Any]]:
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:60]
    if not name:
        raise McpError("Please give the token a name (e.g. „Claude Code – releases“).")
    sc = [s for s in (scopes or []) if s in SCOPES]
    if not sc:
        raise McpError("Choose at least one right.")
    if db.q("SELECT COUNT(*) n FROM mcp_tokens WHERE revoked = 0")[0]["n"] >= 20:
        raise McpError("At most 20 active tokens.")
    try:
        days = int(days or 0)
    except (TypeError, ValueError):
        days = 0
    if days < 0 or days > 730:
        raise McpError("Validity: 0 (no end) to 730 days.")
    tok = PREFIX + secrets.token_urlsafe(32)
    now = time.time()
    cur = db.x("INSERT INTO mcp_tokens (name, prefix, hash, scopes, allow_ips, created_at, created_by, expires_at) VALUES (?,?,?,?,?,?,?,?)",
               (name, tok[:12], _hash(tok), " ".join(sc), " ".join(_nets(allow_ips)), now, user, now + days * 86400 if days else None))
    return tok, _tok_row(db.q("SELECT * FROM mcp_tokens WHERE id = ?", (cur.lastrowid,))[0])


def revoke(db, tid: int) -> bool:
    return db.x("UPDATE mcp_tokens SET revoked = 1 WHERE id = ? AND revoked = 0", (int(tid),)).rowcount > 0


def delete_token(db, tid: int) -> bool:
    return db.x("DELETE FROM mcp_tokens WHERE id = ? AND revoked = 1", (int(tid),)).rowcount > 0


class Gate:
    """Login of an MCP call: token, expiry, IP list, rate limit, failed attempts per IP."""
    def __init__(self) -> None:
        self.calls: Dict[int, List[float]] = {}
        self.fails: Dict[str, List[float]] = {}

    def check(self, db, token: str, ip: str) -> Dict[str, Any]:
        now = time.time()
        f = [t for t in self.fails.get(ip, []) if now - t < 900]
        if len(f) >= 10:
            raise McpError("Too many wrong tokens – wait 15 minutes.")
        if token.startswith(PREFIX):                  # a token made in the admin area
            row = db.q("SELECT * FROM mcp_tokens WHERE hash = ? AND prefix != 'oauth'", (_hash(token),))
        elif token.startswith("n8oat_"):              # 2.43: an OAuth access token (1 hour) → its connection (grant)
            row = db.q("SELECT t.* FROM mcp_oauth o JOIN mcp_tokens t ON t.id = o.grant_id "
                       "WHERE o.hash = ? AND o.kind = 'access' AND o.expires_at > ?", (_hash(token), now))
        else:
            row = []
        if not row or row[0]["revoked"] or (row[0]["expires_at"] and row[0]["expires_at"] < now):
            self.fails[ip] = f + [now]
            if len(self.fails) > 5000:
                self.fails.clear()
            raise McpError("Token unknown, revoked or expired.")
        t = _tok_row(row[0])
        if t["allow_ips"]:
            try:
                a = ipaddress.ip_address(ip.split("%")[0])
                if getattr(a, "ipv4_mapped", None):
                    a = a.ipv4_mapped
                ok = any(a in ipaddress.ip_network(n) for n in t["allow_ips"])
            except ValueError:
                ok = False
            if not ok:
                raise McpError(f"This token may not be used from {ip}.")
        c = [x for x in self.calls.get(t["id"], []) if now - x < 60]
        if len(c) >= RATE:
            raise McpError(f"At most {RATE} calls per minute.")
        self.calls[t["id"]] = c + [now]
        db.x("UPDATE mcp_tokens SET last_used = ?, last_ip = ?, uses = uses + 1 WHERE id = ?", (now, ip[:60], t["id"]))
        return t


# ---------------------------------------------------------------- tools
def _s(props: Dict[str, Any], req: List[str]) -> Dict[str, Any]:
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


STR = {"type": "string"}
IMAGES = {"type": "array", "maxItems": 12, "description": "Pictures for the article. Each: either data (a data URL: data:image/png;base64,…) "
          "or gallery_id (an entry of the gallery); caption optional; position: right | left | center (default center).",
          "items": {"type": "object", "additionalProperties": False, "properties": {
              "data": STR, "gallery_id": {"type": "integer"}, "caption": STR, "name": STR,
              "position": {"type": "string", "enum": ["center", "left", "right"]}, "width": {"type": "integer", "minimum": 10, "maximum": 100}}}}
DOWNLOAD = {"type": "object", "additionalProperties": False, "properties": {
    "id": {"type": "integer", "description": "Change this entry (omit for a new one)."},
    "title": {"type": "string", "maxLength": 140}, "description": {"type": "string", "maxLength": 4000}, "version": {"type": "string", "maxLength": 40},
    "category": {"type": "string", "enum": [c for c, _ in fdl.CATEGORIES]}, "system": {"type": "string", "enum": [x for x in fdl.SYSTEMS if x]},
    "kind": {"type": "string", "enum": ["link", "file"], "description": "link (DEFAULT): only an address, e.g. the GitHub release asset. "
             "file: the file itself is stored on the portal (data = base64, at most 50 MB; over MCP about 8 MB)."},
    "url": {"type": "string", "description": "For kind=link: https://…"}, "data": {"type": "string", "description": "For kind=file: base64 or data URL."},
    "filename": {"type": "string"}, "published": {"type": "boolean", "description": "Visible on the portal page – needs the right news.publish."}}}
NEWS_FIELDS = {
    "title": {"type": "string", "maxLength": 140}, "teaser": {"type": "string", "maxLength": 400, "description": "Short summary on the card."},
    "body": {"type": "string", "description": "The text. Markdown (default) or HTML (only formats; pictures only /api/portal/media/<id>)."},
    "format": {"type": "string", "enum": ["markdown", "html"]},
    "category": {"type": "string", "enum": [c for c, _ in fportal.CATEGORIES]}, "icon": {"type": "string", "maxLength": 8},
    "pinned": {"type": "boolean"}, "topic_image_gallery_id": {"type": "integer", "description": "Gallery entry as topic image (PNG/JPEG/WebP)."},
    "images": IMAGES}
TOOLS = [
    {"name": "news_list", "scope": "news.read", "title": "List news",
     "description": "News of the portal, newest first (drafts too). Returns id, title, published, dates.",
     "inputSchema": _s({"limit": {"type": "integer", "minimum": 1, "maximum": 100}, "query": STR}, []),
     "annotations": {"readOnlyHint": True}},
    {"name": "news_get", "scope": "news.read", "title": "Read a news item",
     "description": "One news item with its text (HTML).", "inputSchema": _s({"id": {"type": "integer"}}, ["id"]),
     "annotations": {"readOnlyHint": True}},
    {"name": "news_create_draft", "scope": "news.write", "title": "Write a news draft",
     "description": "Create a news item as DRAFT (not visible to visitors). Markdown is converted; pictures go into the gallery and "
                    "are placed in the text. An admin publishes it in the dashboard – or news_publish with the right news.publish.",
     "inputSchema": _s(NEWS_FIELDS, ["title", "body"]), "annotations": {"destructiveHint": False}},
    {"name": "news_update", "scope": "news.write", "title": "Change a news item",
     "description": "Change fields of a news item. Published news only with the right news.publish. Fields not given stay.",
     "inputSchema": _s({"id": {"type": "integer"}, **NEWS_FIELDS}, ["id"]), "annotations": {"destructiveHint": False}},
    {"name": "news_publish", "scope": "news.publish", "title": "Publish or withdraw",
     "description": "Publish (published=true) or withdraw (false) a news item.",
     "inputSchema": _s({"id": {"type": "integer"}, "published": {"type": "boolean"}}, ["id", "published"])},
    {"name": "release_announce", "scope": "news.write", "title": "Announce a release",
     "description": "Write a release article of an N8schicht system: wide logo of the system as topic image, a lead, highlights and the "
                    "changelog (Markdown, e.g. the section of CHANGELOG.md), pictures (screenshots) and a link. Saved as DRAFT unless "
                    "publish=true and the token has the right news.publish. Same system and version again = the existing article is updated.",
     "inputSchema": _s({"system": {"type": "string", "enum": list(SYSTEMS), "description": "Which N8schicht system (logo)."},
                        "product": {"type": "string", "description": "Name shown, e.g. „N8 Crosslink“ (default from the logo set)."},
                        "version": {"type": "string", "maxLength": 30}, "title": {"type": "string", "maxLength": 140},
                        "lead": {"type": "string", "maxLength": 1200, "description": "One or two sentences what is new – shown under the title and on the card."},
                        "highlights": {"type": "array", "maxItems": 12, "items": {"type": "string", "maxLength": 300}},
                        "changelog": {"type": "string", "maxLength": 60000, "description": "Markdown (headings, lists, **bold**, `code`, links)."},
                        "images": IMAGES, "link": {"type": "string", "description": "Release or repository address (https://…)."},
                        "downloads": {"type": "array", "maxItems": 10, "items": DOWNLOAD,
                                      "description": "Downloads of this release – put into the download database (link by default) and listed in the article."},
                        "category": {"type": "string", "enum": [c for c, _ in fportal.CATEGORIES]}, "pinned": {"type": "boolean"},
                        "publish": {"type": "boolean"}}, ["system", "version", "changelog"])},
    {"name": "downloads_list", "scope": "downloads.read", "title": "Show the downloads",
     "description": "The download database (title, version, kind link/file, published, clicks).",
     "inputSchema": _s({"query": STR}, []), "annotations": {"readOnlyHint": True}},
    {"name": "download_save", "scope": "downloads.write", "title": "Add or change a download",
     "description": "Put a download into the download database – as LINK (default; just the address, e.g. a GitHub release asset) or "
                    "as FILE (stored on the portal). Not visible to visitors until published (right news.publish).",
     "inputSchema": DOWNLOAD},
    {"name": "gallery_list", "scope": "gallery.read", "title": "Show the gallery",
     "description": "Pictures, icons and logos of the gallery (id, name, kind, size, address). kind: image | icon | logo.",
     "inputSchema": _s({"kind": {"type": "string", "enum": ["", "image", "icon", "logo"]}, "query": STR}, []),
     "annotations": {"readOnlyHint": True}},
    {"name": "gallery_upload", "scope": "gallery.write", "title": "Upload a picture",
     "description": "Put a picture into the gallery (data URL: JPEG, PNG, WebP, GIF or SVG, at most 2 MB). Returns id and address.",
     "inputSchema": _s({"data": STR, "name": STR, "kind": {"type": "string", "enum": ["image", "icon", "logo"]}}, ["data"])},
    {"name": "logo_set", "scope": "gallery.read", "title": "N8schicht logo set",
     "description": "The systems of the N8schicht logo set with the gallery ids of icon, wide logo, symbol and mini badge.",
     "inputSchema": _s({}, []), "annotations": {"readOnlyHint": True}},
]
TOOL = {t["name"]: t for t in TOOLS}


class Ctx:
    """What the tools need from the app – the app passes it in (no global state here)."""
    def __init__(self, db, static: Path, user: Dict[str, Any], audit: Callable[[str, str], None], changed: Callable[[], None]):
        self.db, self.static, self.user, self.audit, self.changed = db, static, user, audit, changed


def _need(token: Dict[str, Any], scope: str) -> None:
    if scope not in token["scopes"]:
        raise McpError(f"This token lacks the right „{scope}“ – an admin can give it under ✍️ Authoring system → 🤖 Claude & MCP.")


def _place_images(c: Ctx, token: Dict[str, Any], images: List[Dict[str, Any]], prefix: str) -> List[str]:
    """Pictures → gallery → <figure>-like HTML blocks (as the N8 Editor makes them)."""
    out = []
    for n, im in enumerate(images or [], 1):
        if not isinstance(im, dict):
            continue
        if im.get("gallery_id"):
            _need(token, "gallery.read")
            r = c.db.q("SELECT id, name FROM media WHERE id = ? AND hidden = 0", (int(im["gallery_id"]),))
            if not r:
                raise McpError(f"Gallery entry {im['gallery_id']} does not exist.")
            mid, name = r[0]["id"], r[0]["name"]
        elif im.get("data"):
            _need(token, "gallery.write")
            try:
                item = gallery.add(c.db, im["data"], str(im.get("name") or im.get("caption") or f"{prefix} {n}"), "image", c.user["username"])
            except gallery.GalleryError as e:
                raise McpError(f"Picture {n}: {e}")
            mid, name = item["id"], item["name"]
        else:
            continue
        pos = im.get("position") if im.get("position") in ("left", "right", "center") else "center"
        w = max(10, min(100, int(im.get("width") or (45 if pos != "center" else 90))))
        style = {"left": f"float: left; width: {w}%; margin: 4px 16px 12px 0", "right": f"float: right; width: {w}%; margin: 4px 0 12px 16px",
                 "center": f"display: block; width: {w}%; margin: 12px auto"}[pos]
        alt = htmlsafe.to_text(str(im.get("caption") or name))[:200].replace('"', "'")
        cap = f'<p style="text-align: center"><i>{mdlite.inline(str(im["caption"]))}</i></p>' if im.get("caption") and pos == "center" else ""
        out.append(f'<p><img src="/api/portal/media/{mid}" alt="{alt}" style="{style}; height: auto" data-wrap="{pos}" data-gap="16"></p>{cap}')
    return out


def _download(c: Ctx, token: Dict[str, Any], a: Dict[str, Any]) -> Dict[str, Any]:
    _need(token, "downloads.write")
    if a.get("published"):
        _need(token, "news.publish")
    old = fdl.get(c.db, int(a["id"])) if a.get("id") else None
    if old and old["published"]:
        _need(token, "news.publish")
    kind = a.get("kind") or (old or {}).get("kind") or "link"
    if kind == "file" and not a.get("data") and not (old and old["kind"] == "file"):
        raise McpError("kind=file needs data (base64) – or use kind=link with url (the default).")
    try:
        d = fdl.save(c.db, {**a, "kind": kind, "published": False if kind == "file" and a.get("data") else a.get("published", (old or {}).get("published", False))},
                     c.user["username"])
        if kind == "file" and a.get("data"):
            d = fdl.put_file_b64(c.db, d["id"], a["data"], str(a.get("filename") or a.get("title") or "download.bin"))
            if a.get("published"):
                d = fdl.save(c.db, {"id": d["id"], "published": True}, c.user["username"])
    except fdl.DownloadError as e:
        raise McpError(f"Download: {e}")
    c.audit("mcp_download", f"#{d['id']} {d['title'][:60]} ({d['kind']}{', published' if d['published'] else ''})")
    return {k: v for k, v in d.items() if k not in ("created_by", "updated_by")}


def _body(fields: Dict[str, Any]) -> str:
    body = str(fields.get("body") or "")
    return mdlite.to_html(body) if fields.get("format", "markdown") != "html" else body


def _topic_image(c: Ctx, gid: Optional[int]) -> Optional[str]:
    if not gid:
        return None
    m = gallery.get(c.db, int(gid))
    if not m or m[0] not in ("image/png", "image/jpeg", "image/webp"):
        raise McpError("Topic image: a gallery entry in PNG, JPEG or WebP.")
    return f"data:{m[0]};base64,{base64.b64encode(m[1]).decode()}"


def _summary(n: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": n["id"], "title": n["title"], "published": bool(n["published"]), "category": n["category"], "pinned": bool(n["pinned"]),
            "created_at": n["created_at"], "updated_at": n["updated_at"], "published_at": n.get("published_at"),
            "admin_url": "/dashboard#admin/news", "public_url": f"/news/{n['id']}" if n["published"] else None}


def _save(c: Ctx, b: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return fportal.save(c.db, b, {**c.user, "display_name": c.user.get("display_name") or c.user["username"]})
    except fportal.PortalError as e:
        raise McpError(str(e))


def call(c: Ctx, token: Dict[str, Any], name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    t = TOOL.get(name)
    if not t:
        raise McpError(f"Unknown tool: {name}")
    _need(token, t["scope"])
    a = args if isinstance(args, dict) else {}
    db = c.db
    if name == "news_list":
        lim = max(1, min(100, int(a.get("limit") or 20)))
        items = fportal.list_all(db)
        q = str(a.get("query") or "").lower()
        items = [n for n in items if not q or q in n["title"].lower()]
        return {"items": [_summary(n) for n in items[:lim]], "total": len(items)}
    if name == "news_get":
        n = fportal.get(db, int(a["id"]))
        if not n:
            raise McpError("No such news item.")
        return {**_summary(n), "teaser": n["teaser"], "body": n["body"], "body_format": n["body_format"], "icon": n["icon"]}
    if name in ("news_create_draft", "news_update"):
        old = fportal.get(db, int(a["id"])) if name == "news_update" else None
        if name == "news_update" and not old:
            raise McpError("No such news item.")
        if old and old["published"]:
            _need(token, "news.publish")
        body = _body(a) if "body" in a else (old["body"] if old else "")
        if old and "body" not in a and old["body_format"] != "html":
            body = mdlite.to_html(old["body"])
        pics = _place_images(c, token, a.get("images") or [], a.get("title") or (old or {}).get("title") or "Bild")
        b = {"id": old["id"] if old else None, "title": a.get("title", (old or {}).get("title")), "teaser": a.get("teaser", (old or {}).get("teaser", "")),
             "body": "\n".join(pics[:1] + [body] + pics[1:]), "body_format": "html", "category": a.get("category", (old or {}).get("category", "info")),
             "icon": a.get("icon", (old or {}).get("icon", "")), "pinned": a.get("pinned", (old or {}).get("pinned", False)),
             "published": bool(old and old["published"]), "image": _topic_image(c, a.get("topic_image_gallery_id")) or "keep",
             "image_layout": (old or {}).get("image_layout", "wide"), "image_size": (old or {}).get("image_size", "m"),
             "image_focus": (old or {}).get("image_focus", "center")}
        n = _save(c, b)
        c.audit("mcp_news_saved", f"#{n['id']} {n['title'][:60]} ({'published' if n['published'] else 'draft'})")
        c.changed()
        return {**_summary(n), "note": "Saved as draft – an admin publishes it in the dashboard (Portal → News)." if not n["published"] else "Saved."}
    if name == "news_publish":
        try:
            n = fportal.set_published(db, int(a["id"]), bool(a["published"]), c.user)
        except fportal.PortalError as e:
            raise McpError(str(e))
        c.audit("mcp_news_published" if n["published"] else "mcp_news_unpublished", f"#{n['id']} {n['title'][:60]}")
        c.changed()
        return _summary(n)
    if name == "release_announce":
        sysid = a["system"]
        if sysid not in SYSTEMS:
            raise McpError("Unknown system.")
        if a.get("publish"):
            _need(token, "news.publish")
        meta = {}
        try:
            meta = {x["id"]: x for x in json.loads((c.static / "n8logos" / "set.json").read_text(encoding="utf-8"))["systems"]}.get(sysid, {})
        except (OSError, ValueError, KeyError):
            pass
        product = re.sub(r"\s+", " ", str(a.get("product") or meta.get("title") or sysid)).strip()[:60]
        version = re.sub(r"[^\w.\-+]", "", str(a.get("version") or ""))[:30]
        if not version:
            raise McpError("Version missing.")
        title = str(a.get("title") or f"{product} {version} ist da")[:140]
        parts = []
        logo = db.q("SELECT id FROM media WHERE builtin = ?", (f"{sysid}-logo.svg",))
        if logo:
            parts.append(f'<p><img src="/api/portal/media/{logo[0]["id"]}" alt="{product}" style="display: block; width: 100%; margin: 0 auto 12px; height: auto" data-wrap="center" data-gap="12"></p>')
        if a.get("highlights"):
            parts.append("<h3>✨ Das Wichtigste</h3><ul>" + "".join(f"<li>{mdlite.inline(str(h))}</li>" for h in a["highlights"][:12]) + "</ul>")
        pics = _place_images(c, token, a.get("images") or [], f"{product} {version}")
        if pics:
            parts.append(pics[0])
        gh = re.match(r"^(https://github\.com/[\w.-]+/[\w.-]+)", str(a.get("link") or ""))
        parts.append("<h3>📋 Alle Änderungen</h3>" + mdlite.to_html(str(a["changelog"]), shift=1, base=f"{gh.group(1)}/blob/HEAD/" if gh else ""))
        parts += pics[1:]
        dls = [_download(c, token, {**x, "system": x.get("system") or sysid, "version": x.get("version") or version,
                                    "published": bool(a.get("publish")) and x.get("published", True)}) for x in (a.get("downloads") or [])[:10]]
        if dls:
            parts.append("<h3>⬇️ Downloads</h3><ul>" + "".join(
                f'<li><a href="{d["href"]}">{mdlite.inline(d["title"])}</a>' + (f' – {mdlite.inline(d["version"])}' if d["version"] else "")
                + (f' <i>({d["filename"]}, {round(d["size"] / 1048576, 1)} MB)</i>' if d["kind"] == "file" else "") + "</li>" for d in dls) + "</ul>")
        link = str(a.get("link") or "")
        if link:
            if not re.match(r"^https://[^\s\"'<>]{3,300}$", link):
                raise McpError("Link: an https:// address.")
            parts.append(f'<p>🔗 <a href="{link}">{mdlite.inline(link)}</a></p>')
        teaser = htmlsafe.to_text(str(a.get("lead") or "") or (a.get("highlights") or [""])[0] or f"Neue Version {version} von {product}.")[:400]
        topic = None
        png = c.static / "n8logos" / f"{sysid}-logo.png"
        if png.exists() and png.stat().st_size <= fportal.IMAGE_MAX:
            topic = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
        key = f"mcp.release.{sysid}.{version}"
        prev = db.kv_get(key, "")
        old_n = fportal.get(db, int(prev)) if prev.isdigit() else None
        if old_n and old_n["published"]:
            _need(token, "news.publish")
        b = {"id": old_n["id"] if old_n else None, "title": title, "teaser": teaser, "body": "\n".join(parts), "body_format": "html",
             "category": a.get("category") or "tech", "icon": "🚀", "pinned": bool(a.get("pinned")),
             "published": bool(a.get("publish")) or bool(old_n and old_n["published"]),
             "image": topic or "keep", "image_alt": f"{product} – Logo", "image_layout": "card", "image_size": "m", "image_focus": "center"}
        n = _save(c, b)
        db.kv_set(key, str(n["id"]))
        c.audit("mcp_release", f"#{n['id']} {product} {version} ({'published' if n['published'] else 'draft'})")
        c.changed()
        return {**_summary(n), "updated_existing": bool(old_n)}
    if name == "downloads_list":
        return {"items": [{k: v for k, v in d.items() if k not in ("created_by", "updated_by")}
                          for d in fdl.list_all(db, False, "", str(a.get("query") or "")[:60])]}
    if name == "download_save":
        d = _download(c, token, a)
        c.changed()
        return d
    if name == "gallery_list":
        return {"items": gallery.list_items(db, str(a.get("kind") or ""), str(a.get("query") or "")[:60])[:200]}
    if name == "gallery_upload":
        try:
            item = gallery.add(db, a.get("data"), str(a.get("name") or "Bild"), str(a.get("kind") or "image"), c.user["username"])
        except gallery.GalleryError as e:
            raise McpError(str(e))
        c.audit("mcp_gallery_added", f"#{item['id']} {item['name']}")
        return item
    if name == "logo_set":
        rows = db.q("SELECT id, builtin, system FROM media WHERE builtin != '' AND hidden = 0")
        by: Dict[str, Dict[str, Any]] = {}
        for r in rows:
            var = r["builtin"][len(r["system"]):].lstrip("-").replace(".svg", "") or "icon"
            by.setdefault(r["system"], {})[var] = {"gallery_id": r["id"], "url": f"/api/portal/media/{r['id']}"}
        return {"systems": [{"id": s, **by.get(s, {})} for s in SYSTEMS if s in by]}
    raise McpError(f"Unknown tool: {name}")


# ---------------------------------------------------------------- JSON-RPC
def _ok(rid, result) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid, code: int, msg: str) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}


INSTRUCTIONS = ("Authoring system of the portal (adn-frn-server). Write news for the visitors in German. For a new release of an "
                "N8schicht system use release_announce with the changelog section in Markdown and screenshots; it is saved as a draft "
                "unless publishing is allowed. Gallery entries and the N8schicht logo set can be placed in articles.")


def handle(msg: Any, c: Ctx, token: Dict[str, Any], version: str) -> Optional[Dict[str, Any]]:
    """One JSON-RPC message → answer (None for notifications)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(None, -32600, "Invalid request")
    rid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if rid is None:
        return None                                   # notifications (initialized, cancelled …)
    if method == "initialize":
        want = str((params or {}).get("protocolVersion") or PROTOCOL)
        return _ok(rid, {"protocolVersion": want if want in SUPPORTED else PROTOCOL,
                         "capabilities": {"tools": {"listChanged": False}},
                         "serverInfo": {"name": "adn-frn-server-portal", "title": "N8 Portal – Autorensystem", "version": version},
                         "instructions": INSTRUCTIONS})
    if method == "ping":
        return _ok(rid, {})
    if method == "tools/list":
        return _ok(rid, {"tools": [{k: v for k, v in t.items() if k != "scope"} for t in TOOLS if t["scope"] in token["scopes"]]})
    if method == "tools/call":
        name = str(params.get("name") or "")
        try:
            res = call(c, token, name, params.get("arguments") or {})
        except McpError as e:
            c.audit("mcp_refused", f"{name}: {str(e)[:120]}")
            return _ok(rid, {"content": [{"type": "text", "text": str(e)}], "isError": True})
        except (KeyError, TypeError, ValueError) as e:
            return _ok(rid, {"content": [{"type": "text", "text": f"Invalid arguments: {e}"}], "isError": True})
        return _ok(rid, {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, default=str)}], "structuredContent": res})
    if method in ("resources/list", "prompts/list"):
        return _ok(rid, {method.split("/")[0]: []})
    return _err(rid, -32601, f"Method not found: {method}")
