"""⬇️ Download database of the authoring system (2.41) – programs, images, manuals … as a **link** (default) or as a **file**.

* Link: an https:// (or http://) address – the portal counts the click and forwards (``/dl/<id>``). Nothing is stored here.
* File: kept in SQLite (table ``download_files``, at most 50 MB each), served from ``/dl/<id>`` as attachment
  (``application/octet-stream`` unless it is a PDF/ZIP/image …, ``nosniff``, sandbox CSP), with SHA-256 shown for checking.
* Entries have title, description, version, category, system (logo of the N8schicht set), sort order and published / draft.
  Visitors see only published ones (portal page → ⬇️ Downloads); admins and Claude (MCP) fill the list.
* Master & Backup: the list (``downloads``) goes to the backup; the files stay on the master (too big for the hourly sync).
"""
from __future__ import annotations

import base64
import hashlib
import re
import time
from typing import Any, Dict, List, Optional, Tuple

MAX_FILE = 50 * 1024 * 1024
CATEGORIES = [("software", "💾 Software"), ("firmware", "🔧 Firmware"), ("image", "💿 System image"), ("docs", "📘 Manual & docs"),
              ("config", "⚙️ Configuration"), ("media", "🖼️ Pictures & media"), ("other", "📦 Other")]
CAT_IDS = {c for c, _ in CATEGORIES}
SYSTEMS = ("", "n8schicht", "frn", "hblink4", "crosslink", "hotspot", "gateway", "mail", "portal", "client", "walkitalki", "aprs", "stats")
URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-\[\]:]+(/[^\s\"'<>]*)?$")
SAFE_TYPES = {"application/pdf", "application/zip", "application/gzip", "application/x-tar", "application/x-7z-compressed",
              "image/png", "image/jpeg", "image/webp", "text/plain", "application/json", "application/vnd.android.package-archive"}


class DownloadError(Exception):
    """Message is shown to the admin."""


def _row(r, admin: bool = True) -> Dict[str, Any]:
    d = {k: r[k] for k in r.keys()}
    d["published"] = bool(d["published"])
    d["href"] = f"/dl/{d['id']}"
    d["logo"] = f"/static/n8logos/{d['system']}-mini.svg" if d.get("system") else ""
    if not admin:
        for k in ("created_by", "updated_by", "published", "sort"):
            d.pop(k, None)
        if d["kind"] == "link":
            d.pop("url", None)                     # visitors go through /dl/<id> (counted)
    return d


COLS = "id, title, description, category, kind, url, filename, mime, size, sha256, version, system, published, sort, hits, created_at, updated_at, created_by, updated_by"


def list_all(db, public: bool = False, category: str = "", q: str = "") -> List[Dict[str, Any]]:
    sql, a = f"SELECT {COLS} FROM downloads WHERE 1=1", []
    if public:
        sql += " AND published = 1"
    if category in CAT_IDS:
        sql += " AND category = ?"
        a.append(category)
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR system LIKE ?)"
        a += [f"%{q}%"] * 3
    sql += " ORDER BY sort, updated_at DESC"
    return [_row(r, not public) for r in db.q(sql, a)]


def get(db, did: int) -> Optional[Dict[str, Any]]:
    r = db.q(f"SELECT {COLS} FROM downloads WHERE id = ?", (int(did),))
    return _row(r[0]) if r else None


def _clean(b: Dict[str, Any], old: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    t = lambda k, n: re.sub(r"\s+", " ", str(b.get(k, (old or {}).get(k, "")) or "")).strip()[:n]  # noqa: E731
    out = {"title": t("title", 140), "version": t("version", 40), "description": str(b.get("description", (old or {}).get("description", "")) or "").strip()[:4000]}
    if not out["title"]:
        raise DownloadError("Please enter a title.")
    out["category"] = str(b.get("category") or (old or {}).get("category") or "software")
    if out["category"] not in CAT_IDS:
        raise DownloadError("Unknown category.")
    out["system"] = str(b.get("system", (old or {}).get("system", "")) or "")
    if out["system"] not in SYSTEMS:
        raise DownloadError("Unknown system.")
    out["kind"] = str(b.get("kind") or (old or {}).get("kind") or "link")
    if out["kind"] not in ("link", "file"):
        raise DownloadError("Kind: link or file.")
    out["url"] = str(b.get("url", (old or {}).get("url", "")) or "").strip()
    if out["kind"] == "link" and not URL_RE.match(out["url"]):
        raise DownloadError("Link: an address with https:// (or http://).")
    if out["kind"] == "file":
        out["url"] = ""
    out["published"] = 1 if b.get("published", (old or {}).get("published", False)) else 0
    try:
        out["sort"] = max(-1000, min(1000, int(b.get("sort", (old or {}).get("sort", 0)) or 0)))
    except (TypeError, ValueError):
        out["sort"] = 0
    return out


def save(db, b: Dict[str, Any], user: str) -> Dict[str, Any]:
    old = get(db, int(b["id"])) if b.get("id") else None
    if b.get("id") and not old:
        raise DownloadError("This download does not exist (any more).")
    c = _clean(b, old)
    now = time.time()
    if old:
        db.x("UPDATE downloads SET title=?, description=?, category=?, kind=?, url=?, version=?, system=?, published=?, sort=?, updated_at=?, "
             "updated_by=? WHERE id=?", (c["title"], c["description"], c["category"], c["kind"], c["url"], c["version"], c["system"],
                                         c["published"], c["sort"], now, user, old["id"]))
        if c["kind"] == "link":
            db.x("DELETE FROM download_files WHERE download_id = ?", (old["id"],))
            db.x("UPDATE downloads SET filename='', mime='', size=0, sha256='' WHERE id=?", (old["id"],))
        did = old["id"]
    else:
        cur = db.x("INSERT INTO downloads (title, description, category, kind, url, version, system, published, sort, hits, created_at, "
                   "updated_at, created_by, updated_by) VALUES (?,?,?,?,?,?,?,?,?,0,?,?,?,?)",
                   (c["title"], c["description"], c["category"], c["kind"], c["url"], c["version"], c["system"], c["published"], c["sort"],
                    now, now, user, user))
        did = cur.lastrowid
    if c["kind"] == "file" and c["published"] and not db.q("SELECT 1 FROM download_files WHERE download_id = ?", (did,)):
        db.x("UPDATE downloads SET published = 0 WHERE id = ?", (did,))     # a file entry without file is never public
    return get(db, did)


def _name(n: str) -> str:
    n = re.sub(r"[^\w.\-+() ]", "_", str(n or "").replace("\\", "/").split("/")[-1]).strip(" .")[:120]
    return n or "download.bin"


def put_file(db, did: int, data: bytes, filename: str, mime: str = "") -> Dict[str, Any]:
    d = get(db, did)
    if not d:
        raise DownloadError("This download does not exist (any more).")
    if not data:
        raise DownloadError("Empty file.")
    if len(data) > MAX_FILE:
        raise DownloadError("At most 50 MB per file – larger files as a link (e.g. GitHub release).")
    name = _name(filename)
    mime = mime if mime in SAFE_TYPES else _guess(name, data)
    sha = hashlib.sha256(data).hexdigest()
    db.x("DELETE FROM download_files WHERE download_id = ?", (did,))
    db.x("INSERT INTO download_files (download_id, data) VALUES (?, ?)", (did, data))
    db.x("UPDATE downloads SET kind='file', url='', filename=?, mime=?, size=?, sha256=?, updated_at=? WHERE id=?",
         (name, mime, len(data), sha, time.time(), did))
    return get(db, did)


def put_file_b64(db, did: int, data_b64: str, filename: str) -> Dict[str, Any]:
    s = str(data_b64 or "")
    if s.startswith("data:"):
        s = s.split(",", 1)[1] if "," in s else ""
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", s), validate=True)
    except ValueError:
        raise DownloadError("File: not valid base64.")
    return put_file(db, did, raw, filename)


def _guess(name: str, data: bytes) -> str:
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    sig = {b"%PDF": "application/pdf", b"PK\x03\x04": "application/zip", b"\x1f\x8b": "application/gzip", b"\x89PNG": "image/png",
           b"\xff\xd8\xff": "image/jpeg", b"7z\xbc\xaf": "application/x-7z-compressed"}
    for k, v in sig.items():
        if data.startswith(k):
            return "application/vnd.android.package-archive" if v == "application/zip" and ext == "apk" else v
    if ext in ("txt", "md", "log", "ini", "conf", "csv") and not b"\x00" in data[:4096]:
        return "text/plain"
    return "application/octet-stream"


def file_of(db, did: int, public: bool = True) -> Optional[Tuple[Dict[str, Any], bytes]]:
    d = get(db, did)
    if not d or (public and not d["published"]) or d["kind"] != "file":
        return None
    r = db.q("SELECT data FROM download_files WHERE download_id = ?", (int(did),))
    return (d, bytes(r[0]["data"])) if r else None


def hit(db, did: int) -> None:
    db.x("UPDATE downloads SET hits = hits + 1 WHERE id = ?", (int(did),))


def delete(db, did: int) -> bool:
    db.x("DELETE FROM download_files WHERE download_id = ?", (int(did),))
    return db.x("DELETE FROM downloads WHERE id = ?", (int(did),)).rowcount > 0
