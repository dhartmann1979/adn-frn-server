"""Portal page: news of the server operators, public, optionally on its own domain.

Only admins (role ``admin`` or ``superadmin``) write, edit, publish and delete news – there are no other authors.
Visitors see published news only. The text is stored as written (a small Markdown subset) and rendered in the browser
with everything escaped first, so no HTML or script of an author ever reaches a visitor.

2.34: pictures in the text. The editor uploads them (made small in the browser) into the table ``news_images``; the text
refers to them as ``![description](bild:ID)`` – optionally ``bild:ID links|rechts|klein``; several in one line become a
gallery. Pictures of a draft are visible to admins only; pictures not used in the text are removed when the news is saved.
"""
from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional

CATEGORIES = [("info", "ℹ️ Info"), ("important", "⚠️ Important"), ("tech", "🛠️ Technology"), ("event", "📅 Event"),
              ("net", "📻 Net & rooms")]
CAT_IDS = {c for c, _ in CATEGORIES}
LIMITS = {"title": 140, "teaser": 400, "body": 20000, "icon": 8, "html": 300000}
NEWS_IMG = re.compile(r"^/api/portal/(?:images|media)/\d+$")
COLS = ("id, title, teaser, body, body_format, category, icon, author, author_name, published, pinned, created_at, updated_at, published_at, updated_by, "
        "image_alt, image_layout, image_size, image_focus, (image != '') AS has_image, (SELECT COUNT(*) FROM news_images i WHERE i.news_id = news.id) AS images")
# 2.36: header image – layout, size and the part that stays when the picture is cut
IMAGE_LAYOUTS = [("wide", "Wide on top (21:9)"), ("banner", "Flat banner (4:1)"), ("classic", "Classic (16:9)"),
                 ("original", "Whole picture, not cut"), ("left", "Left of the text"), ("right", "Right of the text"),
                 ("card", "Only on the card, not in the article")]
IMAGE_SIZES = [("s", "Small"), ("m", "Medium"), ("l", "Large"), ("xl", "Very large")]
IMAGE_FOCUS = [("top", "Top"), ("center", "Middle"), ("bottom", "Bottom")]
IMAGE_RE = re.compile(r"^data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)$")
IMAGE_MAX = 1_500_000            # bytes after decoding – the browser makes the picture small (max. 1600 px) before uploading
MAGIC = {"image/jpeg": (b"\xff\xd8\xff",), "image/png": (b"\x89PNG\r\n\x1a\n",), "image/webp": (b"RIFF",)}


class PortalError(Exception):
    """Message is shown to the admin."""


def _row(r) -> Dict[str, Any]:
    d = dict(r)
    d["published"], d["pinned"], d["has_image"] = bool(d["published"]), bool(d["pinned"]), bool(d.get("has_image"))
    d["image_url"] = f"/api/portal/news/{d['id']}/image?v={int(d['updated_at'])}" if d["has_image"] else ""
    return d


def _public(d: Dict[str, Any], db=None) -> Dict[str, Any]:
    out = {k: d[k] for k in ("id", "title", "teaser", "body", "body_format", "category", "icon", "author_name", "pinned", "published_at", "updated_at",
                             "image_url", "image_alt", "image_layout", "image_size", "image_focus")}
    # 2.50: size of the header image – the overview and the article frame it so a banner logo (e.g. 1200×360) stays whole
    out["image_w"], out["image_h"] = image_dims(db, d["id"], d["updated_at"]) if db is not None and d.get("has_image") else (0, 0)
    # 2.50: reading time in minutes (about 200 words a minute) for the overview
    words = len(re.sub(r"<[^>]+>|!\[[^\]]*\]\([^)]*\)", " ", d.get("body") or "").split())
    out["read_min"] = max(1, round(words / 200)) if words else 0
    return out


_DIMS: Dict[Any, Any] = {}


def dims_of(data: bytes) -> tuple:
    """(width, height) of a JPEG, PNG or WebP picture from its header – (0, 0) if unknown. No image library needed."""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            kind = data[12:16]
            if kind == b"VP8 ":
                return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF
            if kind == b"VP8L":
                b = int.from_bytes(data[21:25], "little")
                return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
            if kind == b"VP8X":
                return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
        if data[:2] == b"\xff\xd8":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                m = data[i + 1]
                if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7 or m == 0xFF:
                    i += 1 if m == 0xFF else 2
                    continue
                if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
                i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    except (IndexError, ValueError):
        pass
    return 0, 0


def image_dims(db, nid: int, updated_at: float) -> tuple:
    """Width and height of the header image of a news item – read once per change, then kept in memory."""
    key = (int(nid), int(updated_at or 0))
    if key not in _DIMS:
        img = get_image(db, int(nid))
        if len(_DIMS) > 2000:
            _DIMS.clear()
        _DIMS[key] = dims_of(img[1]) if img else (0, 0)
    return _DIMS[key]


def list_all(db) -> List[Dict[str, Any]]:
    return [_row(r) for r in db.q(f"SELECT {COLS} FROM news ORDER BY pinned DESC, COALESCE(published_at, created_at) DESC, id DESC")]


def list_public(db, offset: int = 0, limit: int = 10, category: str = "") -> Dict[str, Any]:
    where, args = "published = 1", []
    if category in CAT_IDS:
        where += " AND category = ?"
        args.append(category)
    total = db.q(f"SELECT COUNT(*) AS n FROM news WHERE {where}", args)[0]["n"]
    rows = db.q(f"SELECT {COLS} FROM news WHERE {where} ORDER BY pinned DESC, published_at DESC, id DESC LIMIT ? OFFSET ?",
                [*args, max(1, min(int(limit), 50)), max(0, int(offset))])
    return {"total": total, "news": [_public(_row(r), db) for r in rows]}


def ticker(db, limit: int = 6) -> List[Dict[str, Any]]:
    """2.63: the newest published headlines for the news ticker – pinned ones first, only what a visitor may see."""
    rows = db.q("SELECT id, title, category, icon, pinned, published_at FROM news WHERE published = 1 "
                "ORDER BY pinned DESC, published_at DESC, id DESC LIMIT ?", (max(1, min(int(limit), 15)),))
    return [{"id": r["id"], "title": r["title"], "category": r["category"], "icon": r["icon"], "pinned": bool(r["pinned"]),
             "published_at": r["published_at"]} for r in rows]


def get(db, nid: int, public: bool = False) -> Optional[Dict[str, Any]]:
    r = db.q(f"SELECT {COLS} FROM news WHERE id = ?" + (" AND published = 1" if public else ""), (int(nid),))
    if not r:
        return None
    d = _row(r[0])
    return _public(d, db) if public else d


def _clean(b: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    fmt = "html" if b.get("body_format") == "html" else "md"
    out["body_format"] = fmt
    for k in ("title", "teaser", "body", "icon"):
        v = str(b.get(k) or "")
        if k == "body" and fmt == "html":         # 2.38: N8 Editor – only the allowed formats, pictures only of this portal
            from . import htmlsafe
            if len(v) > LIMITS["html"]:
                raise PortalError(f"Text: at most {LIMITS['html'] // 1000} kB.")
            out[k] = htmlsafe.clean(v, lambda src: bool(NEWS_IMG.match(src)))
            continue
        v = v.replace("\r\n", "\n").replace("\r", "\n")
        v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", v)
        v = v.strip() if k != "body" else v.strip("\n ")
        if k in ("title", "teaser", "icon"):
            v = re.sub(r"\s+", " ", v)
        if len(v) > LIMITS[k]:
            raise PortalError(f"{ {'title': 'Title', 'teaser': 'Teaser', 'body': 'Text', 'icon': 'Icon'}[k] }: at most {LIMITS[k]} characters.")
        out[k] = v
    if not out["title"]:
        raise PortalError("Please enter a title.")
    cat = str(b.get("category") or "info")
    if cat not in CAT_IDS:
        raise PortalError("Unknown category.")
    out["category"] = cat
    out["image_alt"] = re.sub(r"\s+", " ", str(b.get("image_alt") or "")).strip()[:200] if "image_alt" in b else None
    img = b.get("image")
    if img is None or img == "keep":
        out["image"] = None                          # unchanged
    elif img == "":
        out["image"] = ""                            # removed
    else:
        out["image"] = check_image(str(img))
    for key, opts, default in (("image_layout", IMAGE_LAYOUTS, "wide"), ("image_size", IMAGE_SIZES, "m"), ("image_focus", IMAGE_FOCUS, "center")):
        v = str(b.get(key) or default)
        if v not in dict(opts):
            raise PortalError("Unknown setting of the header image.")
        out[key] = v
    out["pinned"] = 1 if b.get("pinned") else 0
    out["published"] = 1 if b.get("published") else 0
    return out


def check_image(data_url: str, label: str = "Topic image") -> str:
    """Only JPEG, PNG or WebP as data URL, at most 1.5 MB, and the bytes must really be that format."""
    import base64
    m = IMAGE_RE.fullmatch(data_url.strip())
    if not m:
        raise PortalError(f"{label}: JPEG, PNG or WebP only.")
    try:
        raw = base64.b64decode(m.group(2), validate=True)
    except ValueError:
        raise PortalError(f"{label}: damaged file.")
    if len(raw) > IMAGE_MAX:
        raise PortalError(f"{label}: at most 1.5 MB.")
    if not any(raw.startswith(x) for x in MAGIC[m.group(1)]) or (m.group(1) == "image/webp" and raw[8:12] != b"WEBP"):
        raise PortalError(f"{label}: the file is not what it claims to be.")
    return data_url.strip()


def get_image(db, nid: int, public: bool = True):
    """(content type, bytes) of the topic image or None."""
    import base64
    r = db.q("SELECT image FROM news WHERE id = ?" + (" AND published = 1" if public else ""), (int(nid),))
    if not r or not r[0]["image"]:
        return None
    m = IMAGE_RE.fullmatch(r[0]["image"])
    return (m.group(1), base64.b64decode(m.group(2))) if m else None


def save(db, b: Dict[str, Any], user: Dict[str, Any]) -> Dict[str, Any]:
    """Create (no id) or update a news item. Returns the stored item."""
    c = _clean(b)
    now = time.time()
    name = str(user.get("display_name") or user.get("username") or "")
    nid = b.get("id")
    if nid:
        old = get(db, int(nid))
        if not old:
            raise PortalError("This news item does not exist (any more).")
        pub_at = old["published_at"] if old["published"] and c["published"] else (now if c["published"] else old["published_at"])
        db.x("UPDATE news SET body_format=? WHERE id=?", (c["body_format"], int(nid)))
        db.x("UPDATE news SET title=?, teaser=?, body=?, category=?, icon=?, published=?, pinned=?, updated_at=?, published_at=?, "
             "updated_by=?, image_alt=COALESCE(?, image_alt), image_layout=?, image_size=?, image_focus=? WHERE id=?",
             (c["title"], c["teaser"], c["body"], c["category"], c["icon"], c["published"], c["pinned"], now, pub_at,
              user.get("username", ""), c["image_alt"], c["image_layout"], c["image_size"], c["image_focus"], int(nid)))
        if c["image"] is not None:
            db.x("UPDATE news SET image=? WHERE id=?", (c["image"], int(nid)))
        _sync_images(db, int(nid), c["body"])
        return get(db, int(nid))
    cur = db.x("INSERT INTO news (title, teaser, body, category, icon, author, author_name, published, pinned, created_at, updated_at, "
               "published_at, updated_by, image, image_alt, image_layout, image_size, image_focus) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (c["title"], c["teaser"], c["body"], c["category"], c["icon"], user.get("username", ""), name, c["published"],
                c["pinned"], now, now, now if c["published"] else None, user.get("username", ""), c["image"] or "", c["image_alt"] or "",
                c["image_layout"], c["image_size"], c["image_focus"]))
    db.x("UPDATE news SET body_format=? WHERE id=?", (c["body_format"], cur.lastrowid))
    _sync_images(db, cur.lastrowid, c["body"])
    return get(db, cur.lastrowid)


def set_published(db, nid: int, published: bool, user: Dict[str, Any]) -> Dict[str, Any]:
    old = get(db, nid)
    if not old:
        raise PortalError("This news item does not exist (any more).")
    now = time.time()
    db.x("UPDATE news SET published=?, published_at=?, updated_at=?, updated_by=? WHERE id=?",
         (1 if published else 0, (old["published_at"] if old["published"] else now) if published else old["published_at"], now,
          user.get("username", ""), int(nid)))
    return get(db, nid)


def delete(db, nid: int) -> bool:
    db.x("DELETE FROM news_images WHERE news_id = ?", (int(nid),))
    return db.x("DELETE FROM news WHERE id = ?", (int(nid),)).rowcount > 0


# ---------------------------------------------------------------- 🖼️ pictures in the text (2.34)
BODY_IMG_RE = re.compile(r"!\[[^\]\n]*\]\((?:bild|img):(\d+)|/api/portal/images/(\d+)")
MAX_IMAGES = 40                  # per news item
ORPHAN_AGE = 86400               # uploaded for a news item that was never saved


def _img(r) -> Dict[str, Any]:
    return {"id": r["id"], "news_id": r["news_id"], "alt": r["alt"], "width": r["width"], "height": r["height"], "bytes": r["bytes"],
            "url": f"/api/portal/images/{r['id']}", "md": f"![{r['alt'] or 'Bild'}](bild:{r['id']})", "created_at": r["created_at"]}


def body_image_ids(body: str) -> List[int]:
    return list(dict.fromkeys(int(a or b) for a, b in BODY_IMG_RE.findall(body or "")))


def add_image(db, data_url: str, alt: str, user: Dict[str, Any], news_id: Optional[int] = None,
              width: int = 0, height: int = 0) -> Dict[str, Any]:
    import base64
    url = check_image(str(data_url or ""), "Picture")
    m = IMAGE_RE.fullmatch(url)
    raw_len = len(base64.b64decode(m.group(2)))
    if news_id is not None:
        if not get(db, int(news_id)):
            raise PortalError("This news item does not exist (any more).")
        if db.q("SELECT COUNT(*) AS n FROM news_images WHERE news_id = ?", (int(news_id),))[0]["n"] >= MAX_IMAGES:
            raise PortalError(f"At most {MAX_IMAGES} pictures per news item.")
    now = time.time()
    db.x("DELETE FROM news_images WHERE news_id IS NULL AND created_at < ?", (now - ORPHAN_AGE,))
    alt = re.sub(r"[\[\]()\s]+", " ", str(alt or "")).strip()[:200]
    cur = db.x("INSERT INTO news_images (news_id, mime, data, alt, width, height, bytes, created_at, created_by) VALUES (?,?,?,?,?,?,?,?,?)",
               (int(news_id) if news_id is not None else None, m.group(1), m.group(2), alt, max(0, min(int(width or 0), 10000)),
                max(0, min(int(height or 0), 10000)), raw_len, now, user.get("username", "")))
    return _img(db.q("SELECT * FROM news_images WHERE id = ?", (cur.lastrowid,))[0])


def list_images(db, nid: int) -> List[Dict[str, Any]]:
    return [_img(r) for r in db.q("SELECT id, news_id, alt, width, height, bytes, created_at FROM news_images WHERE news_id = ? ORDER BY id",
                                  (int(nid),))]


def get_body_image(db, iid: int, public: bool = True):
    """(content type, bytes) – for visitors only pictures of published news."""
    import base64
    sql = "SELECT i.mime, i.data FROM news_images i"
    sql += " JOIN news n ON n.id = i.news_id WHERE i.id = ? AND n.published = 1" if public else " WHERE i.id = ?"
    r = db.q(sql, (int(iid),))
    return (r[0]["mime"], base64.b64decode(r[0]["data"])) if r else None


def delete_image(db, iid: int) -> bool:
    return db.x("DELETE FROM news_images WHERE id = ?", (int(iid),)).rowcount > 0


def _sync_images(db, nid: int, body: str) -> None:
    """After saving: pictures used in the text belong to this news item, the others of it are removed."""
    ids = body_image_ids(body)
    if ids:
        q = ",".join("?" * len(ids))
        db.x(f"UPDATE news_images SET news_id = ? WHERE id IN ({q}) AND (news_id IS NULL OR news_id = ?)", (int(nid), *ids, int(nid)))
        db.x(f"DELETE FROM news_images WHERE news_id = ? AND id NOT IN ({q})", (int(nid), *ids))
    else:
        db.x("DELETE FROM news_images WHERE news_id = ?", (int(nid),))


def host_is_portal(host: str, portal_domain: str) -> bool:
    h = (host or "").split(":")[0].strip().lower().rstrip(".")
    d = (portal_domain or "").strip().lower().rstrip(".")
    return bool(d) and h == d
