"""🗂️ Gallery of the authoring system (2.39): pictures, icons and logos for the news – kept in SQLite (table ``media``).

* Admins upload pictures (JPEG, PNG, WebP, GIF) and icons/logos (also SVG – checked: no scripts, no event attributes,
  no external references, no foreignObject), give them a name and a kind (picture · icon · logo) and remove them again.
* The **N8schicht logo set** (``static/n8logos``, made by ``tools/n8logos/make.py``) is in the gallery from the start: for
  every N8schicht system the app icon, the wide logo, the symbol and the mini badge. Removing one of them only hides it (``hidden``) –
  „Restore logo set“ brings them back; Master & Backup see the same gallery (the table is synced like the news).
* Every entry has a public address ``/api/portal/media/<id>`` – that is what the editor puts into a news item.
"""
from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

KINDS = ("image", "icon", "logo")
MAX_BYTES = 2_000_000
MAX_ITEMS = 2000
DATA_RE = re.compile(r"^data:(image/(?:jpeg|png|webp|gif|svg\+xml));base64,([A-Za-z0-9+/=\s]+)$")
MAGIC = {"image/jpeg": (b"\xff\xd8\xff",), "image/png": (b"\x89PNG\r\n\x1a\n",), "image/webp": (b"RIFF",), "image/gif": (b"GIF87a", b"GIF89a")}
SVG_BAD = re.compile(r"<\s*(script|foreignObject|iframe|object|embed|audio|video|handler|listener)\b|\bon[a-z]+\s*=|javascript\s*:|"
                     r"<!ENTITY|<!DOCTYPE|(?:xlink:)?href\s*=\s*[\"'](?!#|data:image/(?:png|jpeg|webp|gif);)|url\(\s*[\"']?(?!#)|@import",
                     re.I)
KIND_OF = {"": "logo", "logo": "logo", "symbol": "icon", "mini": "icon"}
VARIANT = {"": "Icon", "logo": "Logo (breit)", "symbol": "Symbol", "mini": "Mini-Badge"}


class GalleryError(Exception):
    """Message is shown to the admin."""


def _size_of(mime: str, raw: bytes) -> Tuple[int, int]:
    try:
        if mime == "image/png" and raw[12:16] == b"IHDR":
            return int.from_bytes(raw[16:20], "big"), int.from_bytes(raw[20:24], "big")
        if mime == "image/gif":
            return int.from_bytes(raw[6:8], "little"), int.from_bytes(raw[8:10], "little")
        if mime == "image/svg+xml":
            m = re.search(rb'viewBox\s*=\s*["\']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', raw)
            if m:
                return int(float(m.group(1))), int(float(m.group(2)))
        if mime == "image/jpeg":
            i = 2
            while i < len(raw) - 9:
                if raw[i] != 0xFF:
                    break
                mk, ln = raw[i + 1], int.from_bytes(raw[i + 2:i + 4], "big")
                if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                    return int.from_bytes(raw[i + 7:i + 9], "big"), int.from_bytes(raw[i + 5:i + 7], "big")
                i += 2 + ln
    except (IndexError, ValueError):
        pass
    return 0, 0


def check_svg(raw: bytes) -> None:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise GalleryError("SVG: the file is not UTF-8 text.")
    if not re.search(r"<svg[\s>]", text):
        raise GalleryError("SVG: this is not an SVG file.")
    if SVG_BAD.search(text):
        raise GalleryError("SVG: scripts, event attributes, external references and embedded HTML are not allowed.")


def decode(data_url: str) -> Tuple[str, bytes]:
    m = DATA_RE.fullmatch(str(data_url or "").strip())
    if not m:
        raise GalleryError("Only JPEG, PNG, WebP, GIF or SVG.")
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", m.group(2)), validate=True)
    except ValueError:
        raise GalleryError("Damaged file.")
    if not raw:
        raise GalleryError("Empty file.")
    if len(raw) > MAX_BYTES:
        raise GalleryError("At most 2 MB per file.")
    mime = m.group(1)
    if mime == "image/svg+xml":
        check_svg(raw)
    elif not any(raw.startswith(x) for x in MAGIC[mime]) or (mime == "image/webp" and raw[8:12] != b"WEBP"):
        raise GalleryError("The file is not what it claims to be.")
    return mime, raw


def _name(v: Any, fallback: str = "") -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()[:120] or fallback


def _row(r) -> Dict[str, Any]:
    return {"id": r["id"], "kind": r["kind"], "name": r["name"], "mime": r["mime"], "width": r["width"], "height": r["height"],
            "bytes": r["bytes"], "builtin": r["builtin"], "system": r["system"], "created_at": r["created_at"],
            "created_by": r["created_by"], "url": f"/api/portal/media/{r['id']}"}


def list_items(db, kind: str = "", q: str = "", hidden: bool = False) -> List[Dict[str, Any]]:
    sql, args = "SELECT id, kind, name, mime, width, height, bytes, builtin, system, created_at, created_by FROM media WHERE 1=1", []
    if not hidden:
        sql += " AND hidden = 0"
    if kind in KINDS:
        sql += " AND kind = ?"
        args.append(kind)
    if q:
        sql += " AND (name LIKE ? OR system LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY builtin = '' DESC, created_at DESC, id DESC" if not q else " ORDER BY name"
    return [_row(r) for r in db.q(sql, args)]


def counts(db) -> Dict[str, int]:
    out = {k: 0 for k in KINDS}
    for r in db.q("SELECT kind, COUNT(*) n FROM media WHERE hidden = 0 GROUP BY kind"):
        out[r["kind"]] = r["n"]
    out["hidden"] = db.q("SELECT COUNT(*) n FROM media WHERE hidden = 1")[0]["n"]
    return out


def add(db, data_url: str, name: str, kind: str, user: str) -> Dict[str, Any]:
    if kind not in KINDS:
        raise GalleryError("Kind: picture, icon or logo.")
    if db.q("SELECT COUNT(*) n FROM media")[0]["n"] >= MAX_ITEMS:
        raise GalleryError(f"The gallery is full ({MAX_ITEMS} entries) – remove some first.")
    mime, raw = decode(data_url)
    w, h = _size_of(mime, raw)
    cur = db.x("INSERT INTO media (kind, name, mime, data, width, height, bytes, created_at, created_by) VALUES (?,?,?,?,?,?,?,?,?)",
               (kind, _name(name, "Bild"), mime, base64.b64encode(raw).decode(), w, h, len(raw), time.time(), user))
    return _row(db.q("SELECT * FROM media WHERE id = ?", (cur.lastrowid,))[0])


def update(db, mid: int, name: Optional[str] = None, kind: Optional[str] = None) -> Dict[str, Any]:
    r = db.q("SELECT * FROM media WHERE id = ?", (int(mid),))
    if not r:
        raise GalleryError("No such entry.")
    if kind is not None and kind not in KINDS:
        raise GalleryError("Kind: picture, icon or logo.")
    db.x("UPDATE media SET name = ?, kind = ? WHERE id = ?", (_name(name, r[0]["name"]) if name is not None else r[0]["name"],
                                                            kind or r[0]["kind"], int(mid)))
    return _row(db.q("SELECT * FROM media WHERE id = ?", (int(mid),))[0])


def remove(db, mid: int) -> str:
    """Uploaded entries are deleted, entries of the logo set only hidden. Returns 'deleted' / 'hidden' / ''."""
    r = db.q("SELECT builtin FROM media WHERE id = ?", (int(mid),))
    if not r:
        return ""
    if r[0]["builtin"]:
        db.x("UPDATE media SET hidden = 1 WHERE id = ?", (int(mid),))
        return "hidden"
    db.x("DELETE FROM media WHERE id = ?", (int(mid),))
    return "deleted"


def get(db, mid: int) -> Optional[Tuple[str, bytes]]:
    r = db.q("SELECT mime, data FROM media WHERE id = ?", (int(mid),))
    return (r[0]["mime"], base64.b64decode(r[0]["data"])) if r else None


def logo_set(static: Path) -> List[Dict[str, Any]]:
    try:
        meta = json.loads((static / "n8logos" / "set.json").read_text(encoding="utf-8"))["systems"]
    except (OSError, ValueError, KeyError):
        return []
    out = []
    for s in meta:
        for var in ("", "logo", "symbol", "mini"):
            f = f"{s['id']}{'-' + var if var else ''}.svg"
            if (static / "n8logos" / f).exists():
                out.append({"file": f, "system": s["id"], "kind": KIND_OF[var], "name": f"{s['title']} – {VARIANT[var]}"})
    return out


def ensure_set(db, static: Path, restore: bool = False) -> int:
    """Put the N8schicht logo set into the gallery (missing files are added, changed files updated). restore: show hidden ones again."""
    n = 0
    for item in logo_set(static):
        raw = (static / "n8logos" / item["file"]).read_bytes()
        data = base64.b64encode(raw).decode()
        w, h = _size_of("image/svg+xml", raw)
        have = db.q("SELECT id, data FROM media WHERE builtin = ?", (item["file"],))
        if not have:
            db.x("INSERT INTO media (kind, name, mime, data, width, height, bytes, builtin, system, created_at, created_by) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?)", (item["kind"], item["name"], "image/svg+xml", data, w, h, len(raw), item["file"],
                                                    item["system"], time.time(), "N8schicht"))
            n += 1
        elif have[0]["data"] != data:
            db.x("UPDATE media SET data = ?, width = ?, height = ?, bytes = ? WHERE id = ?", (data, w, h, len(raw), have[0]["id"]))
    if restore:
        n += db.x("UPDATE media SET hidden = 0 WHERE builtin != '' AND hidden = 1").rowcount
    return n
