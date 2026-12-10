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
import html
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
          "downloads.write": "add and change downloads (links or files)",
          "news.delete": "delete news and gallery pictures"}
DEFAULT_SCOPES = ("news.read", "news.write", "gallery.read", "gallery.write", "downloads.read", "downloads.write")
FULL_SCOPES = tuple(SCOPES)   # 2.49: „Vollzugriff Autorensystem“ – everything an author can do in the dashboard
RATE = 64                     # calls per minute and token
MAX_BODY = 12 * 1024 * 1024
SYSTEMS = ("n8schicht", "frn", "hblink4", "crosslink", "hotspot", "gateway", "mail", "groupware", "portal", "client", "walkitalki", "aprs", "stats")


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


def set_scopes(db, tid: int, scopes) -> Dict[str, Any]:
    """2.49: new rights for an active token or OAuth connection – the access tokens of a connection follow at once."""
    sc = [s for s in SCOPES if s in (scopes or [])]
    if not sc:
        raise McpError("Choose at least one right.")
    if not db.x("UPDATE mcp_tokens SET scopes = ? WHERE id = ? AND revoked = 0", (" ".join(sc), int(tid))).rowcount:
        raise McpError("No such active token.")
    return _tok_row(db.q("SELECT * FROM mcp_tokens WHERE id = ?", (int(tid),))[0])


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
# 2.49: pictures with free size and position – like in the N8 Editor (click on a picture): around the text left/right,
# own line left/centre/right, full width, in the line of text; caption, shadow/round/frame; several pictures as a gallery.
POSITIONS = ("center", "wide", "left", "right", "blockleft", "blockright", "inline")
SIZES = {"xs": 20, "s": 30, "m": 45, "l": 65, "xl": 80, "full": 100}
DEFAULT_W = {"center": 80, "wide": 100, "left": 40, "right": 40, "blockleft": 50, "blockright": 50, "inline": 12}
LOOKS = ("shadow", "round", "frame")
_PIC = {"data": {"type": "string", "description": "A data URL (data:image/webp;base64,…) – goes into the gallery."},
        "gallery_id": {"type": "integer", "description": "An entry of the gallery (gallery_list, logo_set)."},
        "caption": {"type": "string", "maxLength": 300, "description": "Caption under the picture."},
        "alt": {"type": "string", "maxLength": 200}, "name": {"type": "string", "maxLength": 120}}
PICTURE = {"type": "object", "additionalProperties": False, "properties": {
    **_PIC,
    "position": {"type": "string", "enum": list(POSITIONS), "description":
                 "left / right: text flows around (picture left or right of the text) · center: own line, centred · "
                 "wide: full width · blockleft / blockright: own line at the left / right edge · inline: small, in the line of text."},
    "size": {"type": "string", "enum": list(SIZES), "description": "xs 20 % · s 30 % · m 45 % · l 65 % · xl 80 % · full 100 % of the text width."},
    "width": {"type": "integer", "minimum": 5, "maximum": 100, "description": "Exact width in % (instead of size)."},
    "gap": {"type": "integer", "minimum": 0, "maximum": 48, "description": "Gap to the text in px (default 16)."},
    "look": {"type": "array", "items": {"type": "string", "enum": list(LOOKS)}, "description": "shadow, round (corners), frame."},
    "gallery": {"type": "array", "minItems": 2, "maxItems": 12, "description": "Instead of one picture: a GALLERY – several pictures "
                "in a grid (the position/size/look above then apply to the whole gallery).",
                "items": {"type": "object", "additionalProperties": False, "properties": _PIC}},
    "columns": {"type": "integer", "minimum": 2, "maximum": 4, "description": "Columns of the gallery (default: number of pictures, at most 4)."}}}
IMAGES = {"type": "array", "maxItems": 12, "items": PICTURE, "description":
          "Pictures for the article (see PICTURE). Place picture N exactly with the placeholder [[bild:N]] on its own line in the text "
          "(N counts from 1) – a picture with position left/right placed before a paragraph floats beside it. Pictures without "
          "placeholder: the first above the text, the others at the end. Use them creatively: vary size and position (authoring_guide)."}
TOPIC_FIELDS = {
    "topic_image": {"type": "string", "description": "Topic (header) image as data URL (PNG/JPEG/WebP, at most 1.5 MB)."},
    "topic_image_gallery_id": {"type": "integer", "description": "Gallery entry as topic image (PNG/JPEG/WebP)."},
    "topic_image_remove": {"type": "boolean", "description": "Remove the topic image."},
    "topic_image_layout": {"type": "string", "enum": [k for k, _ in fportal.IMAGE_LAYOUTS], "description":
                           "wide 21:9 on top · banner 4:1 · classic 16:9 · original (not cut) · left / right of the text · card (only on the card)."},
    "topic_image_size": {"type": "string", "enum": [k for k, _ in fportal.IMAGE_SIZES]},
    "topic_image_focus": {"type": "string", "enum": [k for k, _ in fportal.IMAGE_FOCUS], "description": "Part that stays when cut."},
    "topic_image_alt": {"type": "string", "maxLength": 200}}
DOWNLOAD = {"type": "object", "additionalProperties": False, "properties": {
    "id": {"type": "integer", "description": "Change this entry (omit for a new one)."},
    "title": {"type": "string", "maxLength": 140}, "description": {"type": "string", "maxLength": 4000}, "version": {"type": "string", "maxLength": 40},
    "category": {"type": "string", "enum": [c for c, _ in fdl.CATEGORIES], "description": "Part (sub category) inside the project: software, "
                 "docs = manual, firmware … Omitted: guessed (manual/PDF → docs, else software)."},
    "system": {"type": "string", "enum": [x for x in fdl.SYSTEMS if x], "description": "Project (main category) = N8schicht system."},
    "keep": {"type": "boolean", "description": "📌 Never removed when only the newest versions of a project and part stay."},
    "kind": {"type": "string", "enum": ["link", "file"], "description": "link (DEFAULT): only an address, e.g. the GitHub release asset. "
             "file: the file itself is stored on the portal (data = base64, at most 50 MB; over MCP about 8 MB)."},
    "url": {"type": "string", "description": "For kind=link: https://…"}, "data": {"type": "string", "description": "For kind=file: base64 or data URL."},
    "filename": {"type": "string"}, "published": {"type": "boolean", "description": "Visible on the portal page – needs the right news.publish."}}}
DOWNLOAD_NOTE = (" The download center is sorted in two levels: project (system) → part (category: software, docs = manual …). Per project and "
                 "part only the newest versions stay (setting, default 5) – older ones are removed unless keep=true.")
NEWS_FIELDS = {
    "title": {"type": "string", "maxLength": 140}, "teaser": {"type": "string", "maxLength": 400, "description": "Short summary on the card."},
    "body": {"type": "string", "description": "The text. Markdown (default) or HTML (only formats; pictures only /api/portal/media/<id>)."},
    "format": {"type": "string", "enum": ["markdown", "html"]},
    "category": {"type": "string", "enum": [c for c, _ in fportal.CATEGORIES]}, "icon": {"type": "string", "maxLength": 8},
    "pinned": {"type": "boolean"}, **TOPIC_FIELDS, "images": IMAGES}
TOOLS = [
    {"name": "authoring_guide", "scope": "news.read", "title": "How to lay out an article",
     "description": "Everything the authoring system offers: categories, topic image layouts, picture positions, sizes, looks, galleries, "
                    "placeholders – with ideas for creative layouts. Read it once before writing.",
     "inputSchema": _s({}, []), "annotations": {"readOnlyHint": True}},
    {"name": "news_list", "scope": "news.read", "title": "List news",
     "description": "News of the portal, newest first (drafts too). Returns id, title, published, category, dates.",
     "inputSchema": _s({"limit": {"type": "integer", "minimum": 1, "maximum": 100}, "query": STR,
                        "status": {"type": "string", "enum": ["all", "draft", "published"]},
                        "category": {"type": "string", "enum": [c for c, _ in fportal.CATEGORIES]}}, []),
     "annotations": {"readOnlyHint": True}},
    {"name": "news_get", "scope": "news.read", "title": "Read a news item",
     "description": "One news item with its text (HTML), topic image settings and the gallery pictures it uses.",
     "inputSchema": _s({"id": {"type": "integer"}}, ["id"]), "annotations": {"readOnlyHint": True}},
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
    {"name": "news_delete", "scope": "news.delete", "title": "Delete a news item",
     "description": "Delete a news item for good (published ones also need news.publish). Pictures in the gallery stay.",
     "inputSchema": _s({"id": {"type": "integer"}}, ["id"]), "annotations": {"destructiveHint": True}},
    {"name": "release_announce", "scope": "news.write", "title": "Announce a release",
     "description": "Write a release article of an N8schicht system: wide logo of the system as topic image, a lead, highlights and the "
                    "changelog (Markdown, e.g. the section of CHANGELOG.md), pictures (screenshots) and a link. Saved as DRAFT unless "
                    "publish=true and the token has the right news.publish. Same system and version again = the existing article is updated. "
                    "Pictures creatively: position/size/look/gallery per picture, [[bild:N]] in the changelog places picture N there; "
                    "without positions the first screenshot floats right of the highlights and the others become a gallery.",
     "inputSchema": _s({"system": {"type": "string", "enum": list(SYSTEMS), "description": "Which N8schicht system (logo)."},
                        "product": {"type": "string", "description": "Name shown, e.g. „N8 Crosslink“ (default from the logo set)."},
                        "version": {"type": "string", "maxLength": 30}, "title": {"type": "string", "maxLength": 140},
                        "lead": {"type": "string", "maxLength": 1200, "description": "One or two sentences what is new – shown under the title and on the card."},
                        "highlights": {"type": "array", "maxItems": 12, "items": {"type": "string", "maxLength": 300}},
                        "changelog": {"type": "string", "maxLength": 60000, "description": "Markdown (headings, lists, **bold**, `code`, links)."},
                        "images": IMAGES, "link": {"type": "string", "description": "Release or repository address (https://…)."},
                        "downloads": {"type": "array", "maxItems": 10, "items": DOWNLOAD,
                                      "description": "Downloads of this release – sorted into the download center under the project (system) → "
                                                     "Software or Manual (category; a manual/PDF is recognised) and listed in the article." + DOWNLOAD_NOTE},
                        "auto_downloads": {"type": "boolean", "description": "Default true: with a GitHub link, the source package of the tag "
                                           "(→ Software) and the manual docs/de of the tag (→ Manual) are added by themselves when no "
                                           "download of that part is given."},
                        "tag": {"type": "string", "maxLength": 40, "description": "Git tag for auto_downloads (default v<version>)."},
                        "category": {"type": "string", "enum": [c for c, _ in fportal.CATEGORIES]}, "pinned": {"type": "boolean"},
                        **TOPIC_FIELDS, "publish": {"type": "boolean"}}, ["system", "version", "changelog"])},
    {"name": "downloads_list", "scope": "downloads.read", "title": "Show the downloads",
     "description": "The download database (title, version, project, part, kind link/file, published, clicks). tree=true: grouped by "
                    "project → part.",
     "inputSchema": _s({"query": STR, "project": {"type": "string", "enum": [x for x in fdl.SYSTEMS if x]}, "tree": {"type": "boolean"}}, []),
     "annotations": {"readOnlyHint": True}},
    {"name": "download_save", "scope": "downloads.write", "title": "Add or change a download",
     "description": "Put a download into the download database – as LINK (default; just the address, e.g. a GitHub release asset) or "
                    "as FILE (stored on the portal). Not visible to visitors until published (right news.publish)." + DOWNLOAD_NOTE,
     "inputSchema": DOWNLOAD},
    {"name": "gallery_list", "scope": "gallery.read", "title": "Show the gallery",
     "description": "Pictures, icons and logos of the gallery (id, name, kind, size, address). kind: image | icon | logo.",
     "inputSchema": _s({"kind": {"type": "string", "enum": ["", "image", "icon", "logo"]}, "query": STR}, []),
     "annotations": {"readOnlyHint": True}},
    {"name": "gallery_upload", "scope": "gallery.write", "title": "Upload a picture",
     "description": "Put a picture into the gallery (data URL: JPEG, PNG, WebP, GIF or SVG, at most 2 MB). Returns id and address.",
     "inputSchema": _s({"data": STR, "name": STR, "kind": {"type": "string", "enum": ["image", "icon", "logo"]}}, ["data"])},
    {"name": "gallery_update", "scope": "gallery.write", "title": "Rename a picture",
     "description": "Change name or kind (image | icon | logo) of a gallery entry.",
     "inputSchema": _s({"id": {"type": "integer"}, "name": STR, "kind": {"type": "string", "enum": ["image", "icon", "logo"]}}, ["id"])},
    {"name": "gallery_delete", "scope": "news.delete", "title": "Remove a picture",
     "description": "Remove a gallery entry (entries of the logo set are only hidden). Refused while a published news item shows it.",
     "inputSchema": _s({"id": {"type": "integer"}}, ["id"]), "annotations": {"destructiveHint": True}},
    {"name": "logo_set", "scope": "gallery.read", "title": "N8schicht logo set",
     "description": "The systems of the N8schicht logo set with the gallery ids of icon, wide logo, symbol and mini badge.",
     "inputSchema": _s({}, []), "annotations": {"readOnlyHint": True}},
]
TOOL = {t["name"]: t for t in TOOLS}


class Ctx:
    """What the tools need from the app – the app passes it in (no global state here)."""
    def __init__(self, db, static: Path, user: Dict[str, Any], audit: Callable[[str, str], None], changed: Callable[[], None], settings=None):
        self.db, self.static, self.user, self.audit, self.changed, self.settings = db, static, user, audit, changed, settings


def _need(token: Dict[str, Any], scope: str) -> None:
    if scope not in token["scopes"]:
        raise McpError(f"This token lacks the right „{scope}“ – an admin can give it under ✍️ Authoring system → 🤖 Claude & MCP.")


def _pic(c: Ctx, token: Dict[str, Any], im: Dict[str, Any], label: str) -> Tuple[int, str]:
    """One picture → (gallery id, name): an existing entry or a new upload."""
    if im.get("gallery_id"):
        _need(token, "gallery.read")
        r = c.db.q("SELECT id, name FROM media WHERE id = ? AND hidden = 0", (int(im["gallery_id"]),))
        if not r:
            raise McpError(f"Gallery entry {im['gallery_id']} does not exist.")
        return r[0]["id"], r[0]["name"]
    if im.get("data"):
        _need(token, "gallery.write")
        try:
            item = gallery.add(c.db, im["data"], str(im.get("name") or im.get("caption") or label), "image", c.user["username"])
        except gallery.GalleryError as e:
            raise McpError(f"{label}: {e}")
        return item["id"], item["name"]
    raise McpError(f"{label}: data or gallery_id missing.")


def _alt(im: Dict[str, Any], name: str) -> str:
    return htmlsafe.to_text(str(im.get("alt") or im.get("caption") or name))[:200].replace('"', "'")


def place_style(pos: str, w: int, gap: int) -> str:
    """The same inline style the N8 Editor gives a picture (static/n8-editor.js, apply())."""
    g = f"{gap}px"
    return {"left": f"float: left; width: {w}%; margin: 4px {g} {g} 0", "right": f"float: right; width: {w}%; margin: 4px 0 {g} {g}",
            "center": f"display: block; width: {w}%; margin: {g} auto", "wide": f"display: block; width: {w}%; margin: {g} 0",
            "blockleft": f"display: block; width: {w}%; margin: {g} auto {g} 0", "blockright": f"display: block; width: {w}%; margin: {g} 0 {g} auto",
            "inline": f"width: {w}%; vertical-align: middle; margin: 0 {max(2, gap // 3)}px"}[pos]


def picture_html(c: Ctx, token: Dict[str, Any], im: Dict[str, Any], label: str) -> str:
    """A picture (or a gallery) of the MCP → HTML as the N8 Editor makes it: <img> or <figure class="n8-fig"> with caption,
    <div class="n8-gallery"> for several pictures. Size, position, gap and look are free."""
    if not isinstance(im, dict):
        raise McpError(f"{label}: not an object.")
    pos = im.get("position") if im.get("position") in POSITIONS else "center"
    try:
        w = int(im.get("width") or SIZES.get(str(im.get("size") or ""), 0) or DEFAULT_W[pos])
        gap = int(im["gap"]) if im.get("gap") is not None else 16
    except (TypeError, ValueError):
        raise McpError(f"{label}: width and gap are numbers.")
    w, gap = max(5, min(100, w)), max(0, min(48, gap))
    looks = " ".join(f"n8-{x}" for x in (im.get("look") or []) if x in LOOKS)
    style = place_style(pos, w, gap)
    if im.get("gallery"):
        items = [x for x in im["gallery"] if isinstance(x, dict)][:12]
        if len(items) < 2:
            raise McpError(f"{label}: a gallery needs at least 2 pictures.")
        cols = max(2, min(4, int(im.get("columns") or min(len(items), 4))))
        figs = []
        for k, x in enumerate(items, 1):
            mid, name = _pic(c, token, x, f"{label}.{k}")
            cap = f"<figcaption>{mdlite.inline(str(x['caption']))}</figcaption>" if x.get("caption") else ""
            figs.append(f'<figure class="n8-fig"><img src="/api/portal/media/{mid}" alt="{_alt(x, name)}">{cap}</figure>')
        gcap = f'<small class="n8-gcap">{mdlite.inline(str(im["caption"]))}</small>' if im.get("caption") else ""
        cls = " ".join(x for x in ("n8-gallery", f"n{cols}", looks) if x)
        style = style.replace("display: block; ", "")              # a gallery is a grid (extras.css)
        return f'<div class="{cls}" data-wrap="{pos}" data-gap="{gap}" style="{style}">{"".join(figs)}{gcap}</div>'
    mid, name = _pic(c, token, im, label)
    src, alt = f"/api/portal/media/{mid}", _alt(im, name)
    if im.get("caption") and pos != "inline":
        cls = " ".join(x for x in ("n8-fig", looks) if x)
        return (f'<figure class="{cls}" data-wrap="{pos}" data-gap="{gap}" style="{style}"><img src="{src}" alt="{alt}" style="width: 100%; height: auto">'
                f'<figcaption>{mdlite.inline(str(im["caption"]))}</figcaption></figure>')
    cl = f' class="{looks}"' if looks else ""
    tag = f'<img src="{src}" alt="{alt}"{cl} style="{style}; height: auto" data-wrap="{pos}" data-gap="{gap}">'
    return tag if pos == "inline" else f"<p>{tag}</p>"


PLACEHOLDER = re.compile(r"<p>\s*\[\[(?:bild|img|image):(\d+)\]\]\s*</p>|\[\[(?:bild|img|image):(\d+)\]\]", re.I)


def place_images(c: Ctx, token: Dict[str, Any], images: List[Dict[str, Any]], html_text: str, label: str) -> Tuple[str, List[str]]:
    """[[bild:N]] in the text → picture N there. Returns (text, the pictures without placeholder in their order)."""
    pics = [picture_html(c, token, im, f"{label} – Bild {n}") for n, im in enumerate((images or [])[:12], 1)]
    used = set()

    def sub(m):
        n = int(m.group(1) or m.group(2))
        if not 1 <= n <= len(pics):
            raise McpError(f"Placeholder [[bild:{n}]]: there is no picture {n} in images.")
        used.add(n)
        return pics[n - 1]
    out = PLACEHOLDER.sub(sub, html_text or "")
    return out, [p for n, p in enumerate(pics, 1) if n not in used]


def _download(c: Ctx, token: Dict[str, Any], a: Dict[str, Any]) -> Dict[str, Any]:
    _need(token, "downloads.write")
    if a.get("published"):
        _need(token, "news.publish")
    old = fdl.get(c.db, int(a["id"])) if a.get("id") else None
    if old and old["published"]:
        _need(token, "news.publish")
    kind = a.get("kind") or (old or {}).get("kind") or "link"
    if not old:                                                    # 2.62: project and part guessed when not given
        sysid, cat = fdl.guess({**a, "category": a.get("category") or ""})
        a = {**a, "system": a.get("system") or sysid, "category": a.get("category") or (cat if cat else "software")}
    if kind == "file" and not a.get("data") and not (old and old["kind"] == "file"):
        raise McpError("kind=file needs data (base64) – or use kind=link with url (the default).")
    try:
        d = fdl.save(c.db, {**a, "kind": kind, "published": False if kind == "file" and a.get("data") else a.get("published", (old or {}).get("published", False))},
                     c.user["username"], fdl.keep_versions(c.settings))
        pruned = d.get("pruned") or []
        if kind == "file" and a.get("data"):
            d = fdl.put_file_b64(c.db, d["id"], a["data"], str(a.get("filename") or a.get("title") or "download.bin"))
            if a.get("published"):
                d = fdl.save(c.db, {"id": d["id"], "published": True}, c.user["username"])
    except fdl.DownloadError as e:
        raise McpError(f"Download: {e}")
    c.audit("mcp_download", f"#{d['id']} {d['title'][:60]} ({d['kind']}{', published' if d['published'] else ''})")
    for x in pruned:
        c.audit("mcp_download_pruned", f"#{x['id']} {x['title'][:60]} {x['version']}")
    return {**{k: v for k, v in d.items() if k not in ("created_by", "updated_by")}, "pruned": pruned}


def _body(fields: Dict[str, Any]) -> str:
    body = str(fields.get("body") or "")
    return mdlite.to_html(body) if fields.get("format", "markdown") != "html" else body


def _topic_image(c: Ctx, a: Dict[str, Any]) -> Optional[str]:
    """Topic image of the arguments → data URL, "" (remove) or None (keep)."""
    if a.get("topic_image_remove"):
        return ""
    if a.get("topic_image"):
        try:
            return fportal.check_image(str(a["topic_image"]))
        except fportal.PortalError as e:
            raise McpError(str(e))
    gid = a.get("topic_image_gallery_id")
    if not gid:
        return None
    m = gallery.get(c.db, int(gid))
    if not m or m[0] not in ("image/png", "image/jpeg", "image/webp"):
        raise McpError("Topic image: a gallery entry in PNG, JPEG or WebP.")
    return f"data:{m[0]};base64,{base64.b64encode(m[1]).decode()}"


def _topic_fields(a: Dict[str, Any], old: Optional[Dict[str, Any]], layout: str = "wide") -> Dict[str, Any]:
    o = old or {}
    out = {"image_layout": a.get("topic_image_layout") or o.get("image_layout") or layout,
           "image_size": a.get("topic_image_size") or o.get("image_size") or "m",
           "image_focus": a.get("topic_image_focus") or o.get("image_focus") or "center"}
    if a.get("topic_image_alt") is not None:
        out["image_alt"] = str(a["topic_image_alt"])
    return out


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
        q, st, cat = str(a.get("query") or "").lower(), a.get("status") or "all", a.get("category") or ""
        items = [n for n in items if (not q or q in n["title"].lower() or q in (n["teaser"] or "").lower())
                 and (st == "all" or n["published"] == (st == "published")) and (not cat or n["category"] == cat)]
        return {"items": [_summary(n) for n in items[:lim]], "total": len(items)}
    if name == "news_get":
        n = fportal.get(db, int(a["id"]))
        if not n:
            raise McpError("No such news item.")
        used = [int(x) for x in re.findall(r"/api/portal/media/(\d+)", n["body"] or "")]
        return {**_summary(n), "teaser": n["teaser"], "body": n["body"], "body_format": n["body_format"], "icon": n["icon"],
                "topic_image": {"present": n["has_image"], "url": n["image_url"] or None, "layout": n["image_layout"], "size": n["image_size"],
                                "focus": n["image_focus"], "alt": n["image_alt"]},
                "gallery_ids_used": list(dict.fromkeys(used))}
    if name in ("news_create_draft", "news_update"):
        old = fportal.get(db, int(a["id"])) if name == "news_update" else None
        if name == "news_update" and not old:
            raise McpError("No such news item.")
        if old and old["published"]:
            _need(token, "news.publish")
        body = _body(a) if "body" in a else (old["body"] if old else "")
        if old and "body" not in a and old["body_format"] != "html":
            body = mdlite.to_html(old["body"])
        body, pics = place_images(c, token, a.get("images") or [], body, a.get("title") or (old or {}).get("title") or "Bild")
        topic = _topic_image(c, a)
        b = {"id": old["id"] if old else None, "title": a.get("title", (old or {}).get("title")), "teaser": a.get("teaser", (old or {}).get("teaser", "")),
             "body": "\n".join(pics[:1] + [body] + pics[1:]), "body_format": "html", "category": a.get("category", (old or {}).get("category", "info")),
             "icon": a.get("icon", (old or {}).get("icon", "")), "pinned": a.get("pinned", (old or {}).get("pinned", False)),
             "published": bool(old and old["published"]), "image": "keep" if topic is None else topic, **_topic_fields(a, old)}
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
    if name == "news_delete":
        n = fportal.get(db, int(a["id"]))
        if not n:
            raise McpError("No such news item.")
        if n["published"]:
            _need(token, "news.publish")
        fportal.delete(db, n["id"])
        for k in [r["k"] for r in db.q("SELECT key AS k FROM kv WHERE key LIKE 'mcp.release.%' AND value = ?", (str(n["id"]),))]:
            db.kv_set(k, "")
        c.audit("mcp_news_deleted", f"#{n['id']} {n['title'][:60]}")
        c.changed()
        return {"deleted": True, "id": n["id"], "title": n["title"]}
    if name == "authoring_guide":
        return guide()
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
        # 2.49: creative defaults – picture 1 floats right of the highlights, the other screenshots become a gallery; positions,
        # sizes, looks, galleries and [[bild:N]] in the changelog are free
        ims = [dict(x) for x in (a.get("images") or [])[:12] if isinstance(x, dict)]
        free = bool(ims) and not any(x.get(k) for x in ims for k in ("position", "gallery", "size", "width")) \
            and not PLACEHOLDER.search(str(a["changelog"]))
        hl = bool(a.get("highlights"))
        if free:
            head, rest = (ims[:1], ims[1:]) if hl else ([], ims)
            for x in head:
                x.update(position="right", size="m", look=x.get("look") or ["shadow", "round"])
            if len(rest) >= 2:
                rest = [{"gallery": [{k: v for k, v in x.items() if k in _PIC} for x in rest], "position": "wide", "look": ["round"]}]
            for x in rest[:1]:
                x.setdefault("position", "wide" if x.get("gallery") else "center")
                x.setdefault("look", ["shadow", "round"])
            ims = head + rest
        gh = re.match(r"^(https://github\.com/[\w.-]+/[\w.-]+)", str(a.get("link") or ""))
        changes, pics = place_images(c, token, ims, mdlite.to_html(str(a["changelog"]), shift=1, base=f"{gh.group(1)}/blob/HEAD/" if gh else ""),
                                     f"{product} {version}")
        if pics and free and hl:
            parts.append(pics.pop(0))                                  # floats right of the highlights
        if hl:
            parts.append("<h3>✨ Das Wichtigste</h3><ul>" + "".join(f"<li>{mdlite.inline(str(h))}</li>" for h in a["highlights"][:12]) + "</ul>")
        if pics:
            parts.append(("<h3>🖼️ Bilder</h3>" if free and ims[-1].get("gallery") else "") + pics.pop(0))
        parts.append("<h3>📋 Alle Änderungen</h3>" + changes)
        parts += pics
        want = [dict(x) for x in (a.get("downloads") or [])[:10] if isinstance(x, dict)]
        want = [{**x, "category": x.get("category") or fdl.guess({**x, "system": sysid, "category": ""})[1]} for x in want]
        if a.get("auto_downloads", True) and gh and "downloads.write" in token["scopes"]:                     # 2.62: package and manual of the tag by themselves
            tag = re.sub(r"[^\w.\-+]", "", str(a.get("tag") or f"v{version}"))[:40]
            have = {x["category"] for x in want}
            if "software" not in have:
                want.append({"title": f"{product} {version}", "category": "software", "kind": "link",
                             "url": f"{gh.group(1)}/archive/refs/tags/{tag}.tar.gz",
                             "description": f"Quellpaket von {product} {version} (Git-Tag {tag}) – Installation siehe Handbuch."})
            if "docs" not in have:
                want.append({"title": f"Handbuch {product} {version}", "category": "docs", "kind": "link",
                             "url": f"{gh.group(1)}/tree/{tag}/docs/de", "description": f"Deutsches Handbuch zu {product} {version}."})
        dls = []
        for x in want:
            prev_dl = [d for d in fdl.list_all(db, False, x["category"], "", sysid)
                       if d["version"] == (x.get("version") or version) and d["title"] == str(x.get("title") or "")[:140]] if not x.get("id") else []
            dls.append(_download(c, token, {**x, "id": x.get("id") or (prev_dl[0]["id"] if prev_dl else None), "system": x.get("system") or sysid,
                                            "version": x.get("version") or version,
                                            "published": bool(a.get("publish")) and x.get("published", True)}))
        if dls:
            label = dict(fdl.CATEGORIES)
            parts.append(f'<h3>⬇️ Downloads</h3><p>Alles zu {html.escape(product)} im <a href="/downloads/{sysid}">Download-Center → '
                         f'{html.escape(product)}</a> (je Bereich die letzten {fdl.keep_versions(c.settings)} Versionen).</p><ul>' + "".join(
                f'<li>{label.get(d["category"], "").split(" ")[0]} <a href="{d["href"]}">{mdlite.inline(d["title"])}</a>'
                + (f' – {mdlite.inline(d["version"])}' if d["version"] and d["version"] not in d["title"] else "")
                + (f' <i>({d["filename"]}, {round(d["size"] / 1048576, 1)} MB)</i>' if d["kind"] == "file" else "") + "</li>" for d in dls) + "</ul>")
        link = str(a.get("link") or "")
        if link:
            if not re.match(r"^https://[^\s\"'<>]{3,300}$", link):
                raise McpError("Link: an https:// address.")
            parts.append(f'<p>🔗 <a href="{link}">{html.escape(link)}</a></p>')
        teaser = htmlsafe.to_text(str(a.get("lead") or "") or (a.get("highlights") or [""])[0] or f"Neue Version {version} von {product}.")[:400]
        topic = _topic_image(c, a)
        own_topic = bool(topic)
        png = c.static / "n8logos" / f"{sysid}-logo.png"
        if topic is None and png.exists() and png.stat().st_size <= fportal.IMAGE_MAX:
            topic = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
        key = f"mcp.release.{sysid}.{version}"
        prev = db.kv_get(key, "")
        old_n = fportal.get(db, int(prev)) if prev.isdigit() else None
        if old_n and old_n["published"]:
            _need(token, "news.publish")
        b = {"id": old_n["id"] if old_n else None, "title": title, "teaser": teaser, "body": "\n".join(parts), "body_format": "html",
             "category": a.get("category") or "tech", "icon": "🚀", "pinned": bool(a.get("pinned")),
             "published": bool(a.get("publish")) or bool(old_n and old_n["published"]),
             "image": "keep" if topic is None else topic, "image_alt": f"{product} – Logo",
             **_topic_fields(a, None, "wide" if own_topic else "card")}
        n = _save(c, b)
        db.kv_set(key, str(n["id"]))
        c.audit("mcp_release", f"#{n['id']} {product} {version} ({'published' if n['published'] else 'draft'})")
        c.changed()
        return {**_summary(n), "updated_existing": bool(old_n)}
    if name == "downloads_list":
        p = a.get("project") if a.get("project") in fdl.SYSTEMS else None
        if a.get("tree"):
            return {"projects": fdl.tree(db, False, p)}
        return {"items": [{k: v for k, v in d.items() if k not in ("created_by", "updated_by")}
                          for d in fdl.list_all(db, False, "", str(a.get("query") or "")[:60], p)]}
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
    if name == "gallery_update":
        try:
            item = gallery.update(db, int(a["id"]), a.get("name"), a.get("kind"))
        except gallery.GalleryError as e:
            raise McpError(str(e))
        c.audit("mcp_gallery_changed", f"#{item['id']} {item['name']}")
        return item
    if name == "gallery_delete":
        mid = int(a["id"])
        shown = [r["id"] for r in db.q("SELECT id, body FROM news WHERE published = 1") if re.search(rf"/api/portal/media/{mid}(?!\d)", r["body"] or "")]
        if shown:
            raise McpError(f"Picture {mid} is shown in published news {', '.join('#' + str(x) for x in shown)} – take it out there first.")
        how = gallery.remove(db, mid)
        if not how:
            raise McpError("No such gallery entry.")
        c.audit("mcp_gallery_removed", f"#{mid} ({how})")
        return {"id": mid, "result": how}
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


def guide() -> Dict[str, Any]:
    """authoring_guide: what the authoring system offers and how to use pictures creatively (German texts for the author)."""
    return {
        "language": "Deutsch – News für die Besucher immer auf Deutsch schreiben.",
        "categories": [{"id": k, "label": v} for k, v in fportal.CATEGORIES],
        "topic_image": {"layouts": [{"id": k, "label": v} for k, v in fportal.IMAGE_LAYOUTS], "sizes": [k for k, _ in fportal.IMAGE_SIZES],
                        "focus": [k for k, _ in fportal.IMAGE_FOCUS], "fields": list(TOPIC_FIELDS)},
        "pictures": {"positions": {"left": "links, Text fließt rechts daneben", "right": "rechts, Text fließt links daneben",
                                   "center": "eigene Zeile, mittig", "wide": "volle Breite", "blockleft": "eigene Zeile am linken Rand",
                                   "blockright": "eigene Zeile am rechten Rand", "inline": "klein in der Textzeile (Symbol, Logo)"},
                     "sizes": SIZES, "width": "5–100 % frei", "gap": "0–48 px Abstand zum Text", "looks": list(LOOKS),
                     "caption": "Bildunterschrift (caption) – das Bild steht dann in einem Rahmen mit Text darunter",
                     "gallery": "{\"gallery\": [{…}, {…}, {…}], \"columns\": 3} – mehrere Bilder im Raster, auch umflossen (position left/right)",
                     "placeholder": "[[bild:N]] in einer eigenen Zeile des Textes setzt Bild N genau dorthin (N ab 1)"},
        "creative_rule": "Alle News nutzen Bilder kreativ (Regel für alle N8-Projekte): Größe und Position abwechseln – z. B. Titelbild breit, "
                         "ein Screenshot rechts umflossen neben dem Einstieg, ein Detail klein links, mehrere Bilder als Galerie, ein Panorama "
                         "über die volle Breite, Logos inline. Nie nur alle Bilder untereinander in voller Breite.",
        "recipes": [
            {"name": "Magazin", "images": [{"position": "right", "size": "m", "look": ["shadow", "round"], "caption": "…"},
                                           {"position": "left", "size": "s", "look": ["round"]},
                                           {"gallery": ["…", "…", "…"], "position": "wide", "columns": 3}]},
            {"name": "Großes Bild", "topic_image_layout": "wide", "images": [{"position": "wide", "look": ["shadow"], "caption": "…"}]},
            {"name": "Vorher/Nachher", "images": [{"gallery": ["vorher", "nachher"], "columns": 2, "caption": "Links vorher, rechts nachher"}]},
            {"name": "Release", "tool": "release_announce", "note": "ohne Angaben: Bild 1 rechts neben den Highlights, weitere als Galerie"}],
        "tools": {"write": "news_create_draft, news_update", "publish": "news_publish", "delete": "news_delete (Recht news.delete)",
                  "pictures": "gallery_upload, gallery_list, gallery_update, gallery_delete, logo_set", "releases": "release_announce",
                  "downloads": "download_save, downloads_list"},
        "tips": ["Screenshots als WebP (ca. 640–1200 px) hochladen, erfundene Demo-Daten zeigen.",
                 "Erst gallery_upload, dann im Artikel mit gallery_id verwenden – so bleibt der Aufruf klein.",
                 "Umflossene Bilder (left/right) vor den Absatz setzen, neben dem sie stehen sollen; auf dem Handy stehen sie automatisch voll breit."]}


INSTRUCTIONS = ("Authoring system of the portal (adn-frn-server). Write news for the visitors in German. Full author access: write, change, "
                "publish, delete news, topic image, categories, gallery and downloads. Use pictures CREATIVELY in every article: vary "
                "position (left/right with text around, wide, small, inline), size, looks and galleries, and place them with [[bild:N]] – "
                "authoring_guide explains everything. For a new release of an N8schicht system use release_announce with the changelog "
                "section in Markdown and screenshots. Gallery entries and the N8schicht logo set can be placed in articles.")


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
