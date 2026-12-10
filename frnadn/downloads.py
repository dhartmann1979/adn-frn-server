"""⬇️ Download database of the authoring system (2.41) – programs, images, manuals … as a **link** (default) or as a **file**.

* Link: an https:// (or http://) address – the portal counts the click and forwards (``/dl/<id>``). Nothing is stored here.
* File: kept in SQLite (table ``download_files``, at most 50 MB each), served from ``/dl/<id>`` as attachment
  (``application/octet-stream`` unless it is a PDF/ZIP/image …, ``nosniff``, sandbox CSP), with SHA-256 shown for checking.
* Entries have title, description, version, category, system (logo of the N8schicht set), sort order and published / draft.
  Visitors see only published ones (portal page → ⬇️ Downloads); admins and Claude (MCP) fill the list.
* Master & Backup: the list (``downloads``) goes to the backup; the files stay on the master (too big for the hourly sync).

2.62 – 🗂️ categories in two levels: the **project** (main category = the N8schicht system, e.g. ADN-FRN-Server, N8 Mail) and the
**part** below it (sub category: 💾 Software, 📘 Manual, then firmware, images …). Releases announced by Claude (MCP
``release_announce``) are sorted in by themselves. Per project and part only the newest ``downloads.keep_versions`` versions (default 5)
stay – older ones are removed with their files, unless they are marked 📌 "keep".

2.69 – ⬇️ own menu entry, better order: inside a part the downloads are grouped **by version** (all files of a version together,
e.g. Windows, macOS and Linux of one release), every download gets its **platform** (recognised from file name, title and
address). Visitors without account see the whole list and can use links; **files** need an account (``downloads.login_for_files``,
on by default) – ``locked`` marks them in the public list, ``/dl/<id>`` sends guests to the login.
"""
from __future__ import annotations

import base64
import hashlib
import re
import time
from typing import Any, Dict, List, Optional, Tuple

MAX_FILE = 50 * 1024 * 1024
CATEGORIES = [("software", "💾 Software"), ("docs", "📘 Manual"), ("firmware", "🔧 Firmware"), ("image", "💿 System image"),
              ("config", "⚙️ Configuration"), ("media", "🖼️ Pictures & media"), ("other", "📦 Other")]
CAT_IDS = {c for c, _ in CATEGORIES}
SYSTEMS = ("", "n8schicht", "frn", "hblink4", "crosslink", "hotspot", "gateway", "mail", "groupware", "portal", "client", "walkitalki", "aprs", "stats")
# 2.62: the projects (main categories) – titles as in the N8schicht logo set (static/n8logos/set.json), "" = general
PROJECTS = {"frn": "ADN-FRN-Server", "mail": "N8 Mail", "groupware": "N8M-Groupware", "portal": "N8 Portal", "hblink4": "HBlink4 DMR", "crosslink": "N8 Crosslink",
            "hotspot": "N8 Hotspot", "gateway": "N8 Gateway", "client": "N8 Client", "walkitalki": "N8 WalkiTalki", "aprs": "N8 APRS",
            "stats": "N8 Statistik", "n8schicht": "Die N8schicht", "": "General"}
KEEP_DEFAULT = 5
# words that point to a project – used to sort in older downloads without a system (migration 2.62)
_GUESS = [("frn", r"adn[-_ ]?frn|frn[-_ ]?server|frnadn|freeradionetwork"), ("mail", r"n8[-_ ]?mail|webmail"),
          ("portal", r"n8[-_ ]?portal"), ("hblink4", r"hblink"), ("crosslink", r"crosslink"), ("hotspot", r"hotspot"),
          ("gateway", r"n8[-_ ]?gateway"), ("walkitalki", r"walki[-_ ]?talki"), ("client", r"n8[-_ ]?client|frn[-_ ]?client"),
          ("aprs", r"aprs"), ("stats", r"n8[-_ ]?stat")]
_DOCS = re.compile(r"handbuch|anleitung|manual|documentation|dokumentation|\bdocs?\b|\.pdf$|/docs/", re.I)
URL_RE = re.compile(r"^https?://[A-Za-z0-9.\-\[\]:]+(/[^\s\"'<>]*)?$")
SAFE_TYPES = {"application/pdf", "application/zip", "application/gzip", "application/x-tar", "application/x-7z-compressed",
              "image/png", "image/jpeg", "image/webp", "text/plain", "application/json", "application/vnd.android.package-archive"}


class DownloadError(Exception):
    """Message is shown to the admin."""


# 2.69: platforms – recognised from file name, title and address (first match wins), in this order on the page
PLATFORMS = [("source", "🧾 Source code", r"archive/refs/tags|/archive/|\bsource\b|quellcode|\bsrc\b"),
             ("windows", "🪟 Windows", r"\bwin(dows|32|64)?\b|\.exe\b|\.msi\b"),
             ("macos", "🍎 macOS", r"\bmac ?os\b|\bmacos\b|\bosx\b|\bdarwin\b|\.dmg\b|\.pkg\b"),
             ("linux", "🐧 Linux", r"\blinux\b|\.deb\b|\.rpm\b|appimage"),
             ("android", "🤖 Android", r"\bandroid\b|\.apk\b"),
             ("ios", "📱 iOS", r"\bios\b|\biphone\b|\.ipa\b"),
             ("sbc", "🍓 Single-board computer", r"\.img(\.xz|\.gz|\.zip)?\b|raspberry|\brpi\d?\b|orange ?pi|dietpi|tinker ?board|nanopi"),
             ("pdf", "📄 PDF", r"\.pdf\b")]
PLATFORM_IDS = [p for p, _, _ in PLATFORMS] + [""]


def platform_of(d: Dict[str, Any]) -> str:
    """2.69: the platform of a download ("" = any) from file name, title and address."""
    text = " ".join(str(d.get(k) or "") for k in ("filename", "title", "url"))
    return next((p for p, _, rx in PLATFORMS if re.search(rx, text, re.I)), "")


def _row(r, admin: bool = True) -> Dict[str, Any]:
    d = {k: r[k] for k in r.keys()}
    d["published"] = bool(d["published"])
    d["keep"] = bool(d.get("keep"))
    d["project"] = PROJECTS.get(d.get("system") or "", d.get("system") or "")
    d["href"] = f"/dl/{d['id']}"
    d["logo"] = f"/static/n8logos/{d['system']}-mini.svg" if d.get("system") else ""
    d["platform"] = platform_of(d)
    if not admin:
        for k in ("created_by", "updated_by", "published", "sort", "keep"):
            d.pop(k, None)
        if d["kind"] == "link":
            d.pop("url", None)                     # visitors go through /dl/<id> (counted)
    return d


COLS = ("id, title, description, category, kind, url, filename, mime, size, sha256, version, system, published, sort, hits, keep, created_at, "
        "updated_at, created_by, updated_by")


def list_all(db, public: bool = False, category: str = "", q: str = "", project: Optional[str] = None) -> List[Dict[str, Any]]:
    sql, a = f"SELECT {COLS} FROM downloads WHERE 1=1", []
    if public:
        sql += " AND published = 1"
    if category in CAT_IDS:
        sql += " AND category = ?"
        a.append(category)
    if project is not None and project in SYSTEMS:
        sql += " AND system = ?"
        a.append(project)
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR system LIKE ?)"
        a += [f"%{q}%"] * 3
    sql += " ORDER BY sort, updated_at DESC"
    return [_row(r, not public) for r in db.q(sql, a)]


def vkey(v: str) -> Tuple:
    """Sort key of a version: 2.10.0 after 2.9.1, numbers before letters (2.60.0 > 2.60.0-rc1 is not needed – newest first is enough)."""
    return tuple((1, int(p), "") if p.isdigit() else (0, 0, p.lower()) for p in re.findall(r"\d+|[A-Za-z]+", str(v or "")))


def tree(db, public: bool = True, project: Optional[str] = None) -> List[Dict[str, Any]]:
    """2.62: the downloads in two levels – projects (in the order of the logo set, "general" last) with their parts
    (software, manual, …); inside a part the newest version first. 2.69: each part also has ``versions`` – the files of one
    version together (newest version first, inside by platform), downloads without version each on their own."""
    items = list_all(db, public, "", "", project)
    order = {k: i for i, k in enumerate(list(PROJECTS))}
    cat_order = {k: i for i, (k, _) in enumerate(CATEGORIES)}
    by: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
    for d in items:
        by.setdefault(d["system"] or "", {}).setdefault(d["category"], []).append(d)
    out = []
    for sysid in sorted(by, key=lambda x: (order.get(x, 99), x)):
        parts = []
        for cat in sorted(by[sysid], key=lambda c: cat_order.get(c, 99)):
            lst = sorted(by[sysid][cat], key=lambda d: (vkey(d["version"]), d["created_at"]), reverse=True)
            parts.append({"id": cat, "title": dict(CATEGORIES).get(cat, cat), "items": lst, "versions": versions(lst)})
        newest = max((d["updated_at"] for p in parts for d in p["items"]), default=0)
        out.append({"id": sysid, "title": PROJECTS.get(sysid, sysid), "logo": f"/static/n8logos/{sysid}-mini.svg" if sysid else "",
                    "count": sum(len(p["items"]) for p in parts), "updated_at": newest, "parts": parts})
    return out


def versions(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """2.69: group the (newest first) downloads of a part by version; inside a version by platform, then title."""
    pord = {p: i for i, p in enumerate(PLATFORM_IDS)}
    out: List[Dict[str, Any]] = []
    seen: Dict[str, Dict[str, Any]] = {}
    for d in items:
        v = d.get("version") or ""
        g = seen.get(v) if v else None
        if g is None:
            g = {"version": v, "items": [], "updated_at": 0}
            out.append(g)
            if v:
                seen[v] = g
        g["items"].append(d)
        g["updated_at"] = max(g["updated_at"], d.get("updated_at") or 0)
    for g in out:
        g["items"].sort(key=lambda d: (pord.get(d.get("platform") or "", 99), d["title"].lower()))
    return out


def lock_files(items: List[Dict[str, Any]], locked: bool) -> List[Dict[str, Any]]:
    """2.69: guests see files in the list, but download them only with an account – ``locked`` marks them."""
    for d in items:
        d["locked"] = bool(locked and d.get("kind") == "file")
    return items


def keep_versions(settings=None) -> int:
    try:
        v = settings.get("downloads.keep_versions") if settings is not None else None
        return KEEP_DEFAULT if v is None else max(0, int(v))
    except (TypeError, ValueError):
        return KEEP_DEFAULT


def prune(db, system: str, category: str, keep: int = KEEP_DEFAULT, protect: int = 0) -> List[Dict[str, Any]]:
    """2.62: only the newest ``keep`` versions of a project and part stay (0 = all stay). Entries marked 📌 keep, entries without
    version and downloads without project are never removed. Returns the removed entries."""
    if keep <= 0 or not system or category not in CAT_IDS:
        return []
    rows = [_row(r) for r in db.q(f"SELECT {COLS} FROM downloads WHERE system = ? AND category = ? AND version != ''", (system, category))]
    newest: Dict[str, float] = {}
    for d in rows:
        newest[d["version"]] = max(newest.get(d["version"], 0), d["created_at"])
    versions = sorted(newest, key=lambda v: (vkey(v), newest[v]), reverse=True)
    stay = set(versions[:keep])
    gone = [d for d in rows if d["version"] not in stay and not d["keep"] and d["id"] != protect]
    for d in gone:
        delete(db, d["id"])
    return gone


def guess(d: Dict[str, Any]) -> Tuple[str, str]:
    """2.62: project and part of a download from title, address and file name (for older entries and releases)."""
    text = " ".join(str(d.get(k) or "") for k in ("title", "url", "filename", "description"))
    sysid = d.get("system") or next((s for s, rx in _GUESS if re.search(rx, text, re.I)), "")
    cat = d.get("category") or "software"
    if cat in ("software", "other") and _DOCS.search(" ".join(str(d.get(k) or "") for k in ("title", "url", "filename"))):
        cat = "docs"
    return sysid, cat


def migrate(db) -> int:
    """2.62: older downloads get their project (guessed from title/address) and manuals the part 📘 Manual. Once (kv migr.dl_tree)."""
    if db.kv_get("migr.dl_tree"):
        return 0
    n = 0
    for r in db.q(f"SELECT {COLS} FROM downloads"):
        d = _row(r)
        sysid, cat = guess(d)
        if (sysid, cat) != (d["system"], d["category"]) and sysid in SYSTEMS and cat in CAT_IDS:
            db.x("UPDATE downloads SET system = ?, category = ? WHERE id = ?", (sysid, cat, d["id"]))
            n += 1
    db.kv_set("migr.dl_tree", "1")
    return n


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
    out["keep"] = 1 if b.get("keep", (old or {}).get("keep", False)) else 0
    return out


def save(db, b: Dict[str, Any], user: str, keep: int = 0) -> Dict[str, Any]:
    """keep > 0: afterwards only the newest ``keep`` versions of the project and part stay (prune) – the saved entry always stays."""
    old = get(db, int(b["id"])) if b.get("id") else None
    if b.get("id") and not old:
        raise DownloadError("This download does not exist (any more).")
    c = _clean(b, old)
    now = time.time()
    if old:
        db.x("UPDATE downloads SET title=?, description=?, category=?, kind=?, url=?, version=?, system=?, published=?, sort=?, keep=?, "
             "updated_at=?, updated_by=? WHERE id=?", (c["title"], c["description"], c["category"], c["kind"], c["url"], c["version"],
                                                       c["system"], c["published"], c["sort"], c["keep"], now, user, old["id"]))
        if c["kind"] == "link":
            db.x("DELETE FROM download_files WHERE download_id = ?", (old["id"],))
            db.x("UPDATE downloads SET filename='', mime='', size=0, sha256='' WHERE id=?", (old["id"],))
        did = old["id"]
    else:
        cur = db.x("INSERT INTO downloads (title, description, category, kind, url, version, system, published, sort, keep, hits, "
                   "created_at, updated_at, created_by, updated_by) VALUES (?,?,?,?,?,?,?,?,?,?,0,?,?,?,?)",
                   (c["title"], c["description"], c["category"], c["kind"], c["url"], c["version"], c["system"], c["published"], c["sort"],
                    c["keep"], now, now, user, user))
        did = cur.lastrowid
    if c["kind"] == "file" and c["published"] and not db.q("SELECT 1 FROM download_files WHERE download_id = ?", (did,)):
        db.x("UPDATE downloads SET published = 0 WHERE id = ?", (did,))     # a file entry without file is never public
    d = get(db, did)
    if keep and d["version"] and d["system"]:
        d["pruned"] = [{"id": x["id"], "title": x["title"], "version": x["version"]} for x in prune(db, d["system"], d["category"], keep, did)]
    return d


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
