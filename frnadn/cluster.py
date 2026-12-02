"""Master & Backup: two FRN servers with the same configuration.

The **master** (e.g. frn.auf-der-nachtschicht.de) is where rooms, access lists, server lists and FRN accounts are edited.
The **backup** (e.g. frn-backup.auf-der-nachtschicht.de) fetches that configuration from the master – on a button press
and every full hour – so the two differ by at most one hour.

Failover itself is done by FRN: every server tells its clients a backup address (``backup_server_addr``); if the server
is gone, the clients connect there by themselves. With a role set, that address defaults to the partner's host.
For maintenance the master can hand over by hand: sync, stop the own FRN server (clients move to the backup), and later
take back: start again, then the backup restarts its FRN server so the stations come back to the master.

What is synced (2.54: everything – see the registry TABLE_SYNC / KV_SYNC / FILE_SYNC / LOCAL_KEYS below, a test fails for anything
new that is not listed): the FRN configuration (rooms with their netNN index, access/admin/mute/block lists, FRN accounts, ACL files),
the portal (news, pictures, gallery, downloads with their files, widgets), the dashboard users with their mailboxes and all of
N8 Mail (aliases, signatures, shared mailboxes, groups, permissions, calendars and contacts), Claude & MCP access and OAuth clients,
the look (theme, logo, site icon, link menu, client logos), legal notice, and the settings. Visitor statistics and the station
directory are added up (merge). Each server keeps its own: server address and port, backup address, its FRN account at the
SystemManager, the account of the chat bot, HTTPS and its domains, the mail server of the machine (on/off, how it sends, DKIM),
logins, protocol, the radio traffic statistics and this section.

Transport – end-to-end encrypted with the shared sync key (on top of HTTPS; the key itself never travels):

    every request and every answer = b"N8CL1\n" | salt (16) | nonce (16) | ciphertext | tag (32)
    enc_key, mac_key = scrypt(sync key, salt, 2^14, 8, 1) (same primitives as the N8 backup format, n8mig.py)
    ciphertext = JSON XOR SHAKE-256 key stream · tag = HMAC-SHA-256(mac_key, header | ciphertext)

    request  {"path", "ts", "id", "data"}   – accepted only with a valid tag, for this path, at most 5 min old and once
    answer   {"id", "ts", "data"}          – must carry the id of the request (no replay of old answers)

Who does not know the key can neither read the configuration (FRN accounts!) nor send a request.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse

from . import __version__, n8mig
from .settings import BY_KEY, FIELDS

FORMAT = "adn-frn-cluster"
SCHEMA = 1
MAGIC = b"N8CL1\n"
CTYPE = "application/x-n8-cluster"
MAX_AGE = 300
MIN_KEY = 24
# ================================================================ 📋 2.54: what goes to the backup – ONE place for everything
# Every table of the database, every kv key, every data folder and every setting is listed here as
#   mirror – the backup gets exactly what the master has (the master is where things are edited)
#   merge  – the backup adds the master's rows to its own (statistics: both servers count)
#   blob   – file contents, fetched one by one (only what differs)
#   local  – stays on each server, with the reason
# tests/test_cluster_registry.py fails as soon as a new table, kv key or data folder is not listed here – a new feature
# cannot be forgotten in Master & Backup.
MIRROR, MERGE, BLOB, LOCAL = "mirror", "merge", "blob", "local"

TABLE_SYNC: Dict[str, tuple] = {
    # 📡 FRN configuration – the Java server reads it at its start
    "rooms": (MIRROR, "frn"), "room_access": (MIRROR, "frn"), "frn_lists": (MIRROR, "frn"), "frn_accounts": (MIRROR, "frn"),
    "stations": (MERGE, "frn"),
    # 📰 portal and authoring system
    "news": (MIRROR, "portal"), "news_images": (MIRROR, "portal"), "media": (MIRROR, "portal"),
    "downloads": (MIRROR, "portal"), "download_files": (BLOB, "portal"), "portal_widgets": (MIRROR, "portal"),
    # 👤 users of the dashboard (and their mailboxes) and ✉️ N8 Mail
    "users": (MIRROR, "users"),
    "mail_aliases": (MIRROR, "mail"), "mail_signatures": (MIRROR, "mail"), "mail_shared": (MIRROR, "mail"),
    "mail_oof": (MIRROR, "mail"), "mail_rules": (MIRROR, "mail"),
    "mail_groups": (MIRROR, "mail"), "mail_group_members": (MIRROR, "mail"), "mail_perms": (MIRROR, "mail"),
    # 🛡️ 2.57: second factor, passkeys, app passwords and OAuth of N8 Mail – the backup lets the same users in the same way
    "auth_mfa": (MIRROR, "users"), "auth_recovery": (MIRROR, "users"), "auth_passkeys": (MIRROR, "users"),
    "mail_app_passwords": (MIRROR, "mail"),
    "mail_oauth_clients": (MIRROR, "mail"), "mail_oauth_grants": (MIRROR, "mail"), "mail_oauth_tokens": (MIRROR, "mail"),
    # 🤖 Claude & MCP
    "mcp_tokens": (MIRROR, "mcp"), "mcp_clients": (MIRROR, "mcp"), "mcp_oauth": (MIRROR, "mcp"),
    # 🎨 look
    "client_logos": (MIRROR, "look"),
    # 📈 visitor statistics of the portal and of every domain
    "portal_visits": (MERGE, "stats"), "site_visits": (MERGE, "stats"), "site_areas": (MERGE, "stats"),
    "portal_reads": (MERGE, "stats"),
    # stays on each server
    "settings": (LOCAL, "settings: shared one by one, see LOCAL_KEYS"),
    "kv": (LOCAL, "kv: shared by prefix, see KV_SYNC"),
    "sessions": (LOCAL, "logins of this dashboard"),
    "audit": (LOCAL, "protocol of this server"),
    "talks": (LOCAL, "radio traffic on this server"), "talk_daily": (LOCAL, "radio traffic on this server"),
    "visits": (LOCAL, "radio traffic on this server"), "samples": (LOCAL, "radio traffic on this server"),
    "online_daily": (LOCAL, "radio traffic on this server"), "chat": (LOCAL, "radio traffic on this server"),
    "link_icons": (LOCAL, "cache of fetched site icons"),
    "eas_devices": (LOCAL, "phones: their sync state belongs to the mail store of this server"),
    "eas_state": (LOCAL, "phones: their sync state belongs to the mail store of this server"),
    "ews_state": (LOCAL, "EWS programs: their sync state belongs to the mail store of this server"),
}
TABLES = ("rooms", "room_access", "frn_lists", "frn_accounts")          # the FRN part – must always be there
MIRROR_TABLES = tuple(t for t, (m, _) in TABLE_SYNC.items() if m == MIRROR)
MERGE_TABLES = tuple(t for t, (m, _) in TABLE_SYNC.items() if m == MERGE)
OPTIONAL_TABLES = tuple(t for t in MIRROR_TABLES if t not in TABLES)    # an older partner may not have them
USER_TABLES = ("users", "mail_aliases", "mail_signatures", "mail_group_members", "mail_oof", "mail_rules",
               "auth_mfa", "auth_recovery", "auth_passkeys", "mail_app_passwords", "mail_oauth_grants")   # refer to users(id)
# merge: column that limits what is sent (only the last days), column that decides who is newer (None = the master)
MERGE_SPEC = {"portal_visits": ("day", "last_ts"), "site_visits": ("day", "last_ts"), "site_areas": ("day", None),
              "portal_reads": ("day", None), "stations": ("last_ts", "last_ts")}
VOLATILE = {"frn_accounts": {"last_login"},     # changes with every login – not a change of the configuration
            "users": {"last_login"},
            "downloads": {"hits"},
            "mcp_tokens": {"last_used", "last_ip", "uses"}, "mcp_clients": {"last_used"},
            "auth_mfa": {"totp_step", "updated_at"}, "auth_passkeys": {"sign_count", "last_used"},
            "mail_app_passwords": {"last_used", "last_proto"}, "mail_oauth_grants": {"last_used", "last_proto"},
            "mail_oauth_clients": {"last_used"},
            "portal_widgets": {"data", "fetched_at", "ok_at", "error", "push_at"}}   # the cached live data of the widgets

# settings: shared unless listed here – a new setting goes to the backup by itself
LOCAL_KEYS = {"frn.address", "frn.port", "frn.backup_host", "frn.backup_port",      # address of this server
              "sysman.email", "sysman.password",                                    # own FRN account at the SystemManager
              "portal.domain", "web.hosts",                                         # domains of this machine
              # the chat bot logs in at the FRN server with its own account – twice the same account kicks each other out
              "chat.send_enabled", "chat.callsign", "chat.name", "chat.email", "chat.password",
              # mail server of this machine: switched on, domains of its certificate, how it sends, its DKIM key
              "mail.enabled", "mail.domains", "mail.auto_domains", "mail.outbound", "mail.direct_ip", "mail.relay_host",
              "mail.relay_port", "mail.relay_tls", "mail.relay_user", "mail.relay_password", "mail.relay_spf",
              "mail.inbound_tls", "mail.dkim_selector"}
LOCAL_PREFIXES = ("https.", "cluster.")
# kv: mirrored by prefix (checked first), everything else listed as local
# "n8.legal" covers n8.legal (own details) and n8.legal.sync (2.65: taken over from the portal, its instance id, ETag)
KV_SYNC = ("acl-file-meta:", "branding-theme", "n8.legal", "n8.emergency", "mcp.release.", "dav.feed.", "dav.feedof.", "mail.bimi_svg")
KV_LOCAL = ("acl-file-sha:", "cluster.", "chat.", "dbcrypt.", "dbmaint.", "eas.", "mail.", "migr.", "n8em.")
# folders and files of the data directory
FILE_SYNC = {
    "branding": (MIRROR, "look"),          # logo, site icon, link menu
    "dav": (MIRROR, "mail"),               # calendars and address books (Radicale)
    "frn": (LOCAL, "Java server: the ACL files are synced, server.properties is written from the settings, logs stay"),
    "frnadn.db": (LOCAL, "the database – synced table by table above"),
    "mail": (LOCAL, "configuration of the mail server of this machine"),
    "letsencrypt": (LOCAL, "certificates of this machine"),
    "geoip": (LOCAL, "downloaded by each server itself"),
    "backups": (LOCAL, "backups of this server"),
    "n8-admin.json": (LOCAL, "sudo setup of this machine"),
    "update.log": (LOCAL, "update of this machine"), "update.request": (LOCAL, "update of this machine"),
    "update.result": (LOCAL, "update of this machine"),
    "restore-upload.frnbak": (LOCAL, "restore in progress"), "restore-check.tar": (LOCAL, "restore in progress"),
    "restore-cli.tar": (LOCAL, "restore in progress"), "restore.pending.tar": (LOCAL, "restore in progress"),
    "restore.done.json": (LOCAL, "restore in progress"), "update.pending": (LOCAL, "update of this machine"),
    ".dbkey": (LOCAL, "key of the database encryption of this machine"), ".dbkey.pending": (LOCAL, "key of the database encryption of this machine"),
    "dbcrypt.result.json": (LOCAL, "key of the database encryption of this machine"),
    "crashes.jsonl": (LOCAL, "crashes of this machine"), "crash": (LOCAL, "crashes of this machine"),
    "crashwatch.json": (LOCAL, "crashes of this machine"), "keepalive.json": (LOCAL, "keep-alive of this machine"),
    "keepalive.conf": (LOCAL, "keep-alive of this machine"), "keepalive.conf.tmp": (LOCAL, "keep-alive of this machine"),
    "keepalive.hold": (LOCAL, "keep-alive of this machine"),
}
FILE_DIRS = tuple(n for n, (m, _) in FILE_SYNC.items() if m == MIRROR)
FILE_SKIP = re.compile(r"(^|/)(\.Radicale\.(cache|lock|tmp)[^/]*|[^/]*\.n8sync)(/|$)")
CHUNK = 8 * 1024 * 1024                    # files and download files travel in pieces of 8 MB
GROUPS = ("frn", "portal", "users", "mail", "mcp", "look", "stats", "settings")

ACL_RE = re.compile(r"(AdminList|MuteList|BlockList|AccessList)\d{2}\.xml")
KV_RE = re.compile(r"acl-file-meta:(AdminList|MuteList|BlockList|AccessList)\d{2}\.xml")
TIMEOUT = 20


def kv_mode(key: str) -> Optional[str]:
    if key.startswith(KV_SYNC):
        return MIRROR if not key.startswith("acl-file-meta:") or KV_RE.fullmatch(key) else LOCAL
    return LOCAL if key.startswith(KV_LOCAL) else None


def scope() -> Dict[str, Any]:
    """For the box Master & Backup: what goes to the backup, grouped, and what stays here (with the reason)."""
    groups: Dict[str, List[str]] = {g: [] for g in GROUPS}
    for t, (m, g) in TABLE_SYNC.items():
        if m != LOCAL:
            groups[g].append(t)
    for f, (m, g) in FILE_SYNC.items():
        if m == MIRROR:
            groups[g].append(f + "/")
    groups["settings"] = ["settings", "kv: " + ", ".join(k.rstrip(".:") for k in KV_SYNC)]
    local: Dict[str, List[str]] = {}
    for name, (m, why) in list(TABLE_SYNC.items()) + list(FILE_SYNC.items()):
        if m == LOCAL and name not in ("settings", "kv"):
            local.setdefault(why, []).append(name)
    return {"synced": groups, "local": local, "local_settings": sorted(LOCAL_KEYS) + [p + "*" for p in LOCAL_PREFIXES]}


class ClusterError(Exception):
    """Message is shown to the user."""


def shared_keys() -> List[str]:
    return [f.key for f in FIELDS if f.key not in LOCAL_KEYS and not f.key.startswith(LOCAL_PREFIXES)]


def new_key() -> str:
    return secrets.token_urlsafe(32)


# ---------------------------------------------------------------- encryption with the sync key
def seal(obj: Any, key: str) -> bytes:
    salt, nonce = os.urandom(16), os.urandom(16)
    enc, mac = n8mig._keys(key, salt)
    plain = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
    ct = b"".join(n8mig._xor(plain[o:o + n8mig.CHUNK], enc, nonce, i) for i, o in enumerate(range(0, len(plain), n8mig.CHUNK)))
    head = MAGIC + salt + nonce
    return head + ct + hmac.new(mac, head + ct, hashlib.sha256).digest()


def unseal(blob: bytes, key: str) -> Any:
    """Raises ClusterError if the data was not sealed with this key or was changed on the way."""
    n = len(MAGIC)
    if not key or not isinstance(blob, (bytes, bytearray)) or len(blob) < n + 32 + 32 or blob[:n] != MAGIC:
        raise ClusterError("not encrypted with the sync key")
    salt, nonce, ct, tag = blob[n:n + 16], blob[n + 16:n + 32], blob[n + 32:-32], blob[-32:]
    enc, mac = n8mig._keys(key, salt)
    if not hmac.compare_digest(tag, hmac.new(mac, blob[:n + 32] + ct, hashlib.sha256).digest()):
        raise ClusterError("wrong sync key")
    plain = b"".join(n8mig._xor(ct[o:o + n8mig.CHUNK], enc, nonce, i) for i, o in enumerate(range(0, len(ct), n8mig.CHUNK)))
    try:
        return json.loads(plain)
    except ValueError:
        raise ClusterError("broken message") from None


class Replay:
    """Request ids seen in the last minutes – a recorded request cannot be sent again."""
    def __init__(self):
        self.seen: Dict[str, float] = {}

    def check(self, msg: Dict[str, Any], path: str) -> None:
        now = time.time()
        self.seen = {k: t for k, t in self.seen.items() if now - t < 2 * MAX_AGE}
        rid = str(msg.get("id") or "")
        if msg.get("path") != path or not rid or abs(now - float(msg.get("ts") or 0)) > MAX_AGE:
            raise ClusterError("request expired or for another address – are the clocks of both servers right?")
        if rid in self.seen:
            raise ClusterError("request already used")
        self.seen[rid] = now


def open_request(blob: bytes, key: str, path: str, replay: Replay) -> Dict[str, Any]:
    if not key or len(key) < MIN_KEY:
        raise ClusterError("no sync key set on this server")
    msg = unseal(blob, key)
    if not isinstance(msg, dict):
        raise ClusterError("broken message")
    replay.check(msg, path)
    return msg


def answer(msg: Dict[str, Any], data: Any, key: str) -> bytes:
    return seal({"id": msg.get("id"), "ts": time.time(), "data": data}, key)


def peer_host(url: str) -> str:
    try:
        return urlparse(url or "").hostname or ""
    except ValueError:
        return ""


def origin(url: str) -> str:
    """https://frn.example.org/dashboard → https://frn.example.org (2.55: where the backup in standby sends requests)."""
    try:
        u = urlparse(url or "")
    except ValueError:
        return ""
    if u.scheme not in ("http", "https") or not u.hostname:
        return ""
    return f"{u.scheme}://{u.netloc}"


# ---------------------------------------------------------------- export (master) and content hash
def _enc(v: Any) -> Any:
    """BLOB columns travel as {"$b": base64} in the JSON."""
    return {"$b": base64.b64encode(bytes(v)).decode()} if isinstance(v, (bytes, bytearray, memoryview)) else v


def _dec(v: Any) -> Any:
    return base64.b64decode(v["$b"]) if isinstance(v, dict) and set(v) == {"$b"} else v


def _has_table(db, table: str) -> bool:
    return bool(db.q("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)))


def _rows(db, table: str, where: str = "", args: tuple = ()) -> Dict[str, Any]:
    cols = [r[1] for r in db.q(f"PRAGMA table_info({table})")]
    rows = db.q(f"SELECT {', '.join(cols)} FROM {table} {where} ORDER BY rowid", args)
    return {"columns": cols, "rows": [[_enc(v) for v in r] for r in rows]}


def _acl_files(acl_dir: Path) -> Dict[str, str]:
    out = {}
    for p in sorted(Path(acl_dir).glob("*.xml")):
        if ACL_RE.fullmatch(p.name):
            out[p.name] = p.read_text(encoding="utf-8", errors="replace")
    return out


def _sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def file_manifest(data_dir: Optional[Path]) -> Dict[str, str]:
    """{"branding/logo.png": sha256, "dav/collection-root/…": sha256} of the mirrored folders."""
    out: Dict[str, str] = {}
    if data_dir is None:
        return out
    for d in FILE_DIRS:
        root = Path(data_dir) / d
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(data_dir).as_posix()
            if p.is_file() and not p.is_symlink() and not FILE_SKIP.search(rel):
                out[rel] = _sha_file(p)
    return out


def safe_rel(data_dir: Path, rel: str) -> Path:
    """A path of the manifest → file in the data directory, only inside a mirrored folder."""
    parts = str(rel or "").split("/")
    if not rel or rel.startswith("/") or "\\" in rel or any(x in ("", ".", "..") for x in parts) or parts[0] not in FILE_DIRS \
            or len(parts) < 2 or FILE_SKIP.search(rel):
        raise ClusterError(f"path not allowed: {rel[:80]}")
    return Path(data_dir).joinpath(*parts)


def blob_manifest(db) -> Dict[str, str]:
    """{"<download id>": sha256} of the download files (table download_files)."""
    if not _has_table(db, "download_files"):
        return {}
    out = {}
    for r in db.q("SELECT download_id FROM download_files ORDER BY download_id"):
        row = db.q("SELECT data FROM download_files WHERE download_id=?", (r[0],))
        if row:
            out[str(r[0])] = hashlib.sha256(bytes(row[0][0])).hexdigest()
    return out


def read_item(db, data_dir: Path, kind: str, key: str, offset: int = 0) -> Dict[str, Any]:
    """Master: one piece (8 MB) of a file or download file for the backup."""
    offset = max(0, int(offset or 0))
    if kind == "file":
        p = safe_rel(data_dir, key)
        if not p.is_file():
            raise ClusterError("file gone")
        size = p.stat().st_size
        with open(p, "rb") as f:
            f.seek(offset)
            chunk = f.read(CHUNK)
    elif kind == "download":
        r = db.q("SELECT length(data), substr(data, ?, ?) FROM download_files WHERE download_id=?", (offset + 1, CHUNK, int(key)))
        if not r:
            raise ClusterError("download file gone")
        size, chunk = int(r[0][0]), bytes(r[0][1] or b"")
    else:
        raise ClusterError("unknown item")
    return {"size": size, "offset": offset, "b64": base64.b64encode(chunk).decode()}


def _kv(db) -> Dict[str, str]:
    return {r["key"]: r["value"] for r in db.q("SELECT key, value FROM kv ORDER BY key") if kv_mode(r["key"]) == MIRROR}


def content(db, settings, acl_dir: Path, data_dir: Optional[Path] = None) -> Dict[str, Any]:
    s = settings.all()
    return {"settings": {k: s[k] for k in shared_keys()},
            "tables": {t: _rows(db, t) for t in MIRROR_TABLES if _has_table(db, t)},
            "kv": _kv(db), "kv_scope": list(KV_SYNC), "acl_files": _acl_files(acl_dir),
            "files": file_manifest(data_dir), "file_dirs": list(FILE_DIRS) if data_dir is not None else [],
            "blobs": blob_manifest(db)}


def _h(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()


def table_hash(t: str, d: Dict[str, Any]) -> str:
    """Same rows → same hash, whatever the column order or the version of the other side."""
    cols = d.get("columns") or []
    skip = VOLATILE.get(t, set())
    return _h(sorted(json.dumps({k: v for k, v in sorted(zip(cols, r)) if k not in skip}, sort_keys=True, default=str)
                     for r in d.get("rows") or []))


def parts(c: Dict[str, Any]) -> Dict[str, str]:
    """Hash of every part of the content: settings, kv, ACL files, files, download files and each table."""
    out = {"settings": _h(c.get("settings", {})), "acl_files": _h(c.get("acl_files", {}))}
    if "kv_scope" in c:                       # an older master sends only the ACL meta in kv
        out["kv"] = _h(c.get("kv", {}))
    if c.get("file_dirs"):
        out["files"] = _h(c.get("files", {}))
    if "blobs" in c:
        out["blobs"] = _h(c.get("blobs", {}))
    for t, d in (c.get("tables") or {}).items():
        out["t:" + t] = d["hash"] if d.get("same") and d.get("hash") else table_hash(t, d)
    return out


def digest(c: Dict[str, Any]) -> str:
    return _h(parts(c))


def merge_rows(db, since: Optional[float]) -> Dict[str, Any]:
    """Statistics of the last days (all on the first sync) – the backup adds them to its own."""
    out = {}
    for t, (col, _) in MERGE_SPEC.items():
        if not _has_table(db, t):
            continue
        if since is None:
            out[t] = _rows(db, t)
        elif col == "day":
            out[t] = _rows(db, t, "WHERE day >= ?", (time.strftime("%Y-%m-%d", time.localtime(since - 2 * 86400)),))
        else:
            out[t] = _rows(db, t, f"WHERE {col} >= ?", (since - 2 * 86400,))
    return out


def export(db, settings, acl_dir: Path, title: str = "", store=None, data_dir: Optional[Path] = None,
           have: Optional[Dict[str, str]] = None, since: Optional[float] = None) -> Dict[str, Any]:
    """have: part hashes the backup already has – those tables are sent without rows. since: statistics from then on."""
    if store is not None:          # every room gets its netNN index before it goes out
        store.invalidate()
        store.rooms()
    c = content(db, settings, acl_dir, data_dir)
    counts = {t: len(c["tables"][t]["rows"]) for t in c["tables"]}
    p = parts(c)
    for t, d in c["tables"].items():
        if have and t not in TABLES and have.get("t:" + t) == p["t:" + t]:
            c["tables"][t] = {"columns": d["columns"], "same": True, "hash": p["t:" + t]}
    return {"format": FORMAT, "schema": SCHEMA, "version": __version__, "time": time.time(), "title": title,
            "hash": _h(p), "parts": p, "counts": counts, "merge": merge_rows(db, since), **c}


# ---------------------------------------------------------------- apply (backup)
def _users_ok(d: Dict[str, Any]) -> bool:
    """Protection: never take over a user list without a superadmin (empty or broken master)."""
    cols = d.get("columns") or []
    if "role" not in cols:
        return False
    i = cols.index("role")
    return any(r[i] == "superadmin" for r in d.get("rows") or [])


def _apply_merge(db, merge: Dict[str, Any]) -> Dict[str, int]:
    out = {}
    for t, d in (merge or {}).items():
        if t not in MERGE_SPEC or not isinstance(d, dict) or not _has_table(db, t):
            continue
        info = db.q(f"PRAGMA table_info({t})")
        mine = [r[1] for r in info]
        pk = [r[1] for r in sorted(info, key=lambda r: r[5]) if r[5]]
        src = d.get("columns") or []
        cols = [c for c in src if c in mine]
        if not pk or any(k not in cols for k in pk):
            continue
        idx = [src.index(c) for c in cols]
        newer = MERGE_SPEC[t][1]
        upd = ", ".join(f"{c}=excluded.{c}" for c in cols if c not in pk)
        sql = f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))}) ON CONFLICT({', '.join(pk)}) " + \
              (f"DO UPDATE SET {upd}" + (f" WHERE excluded.{newer} > {t}.{newer}" if newer in cols else "") if upd else "DO NOTHING")
        rows = [[_dec(r[i]) for i in idx] for r in d.get("rows") or []]
        if rows:
            db.many(sql, rows)
        out[t] = len(rows)
    return out


def _sync_files(data_dir: Path, want: Dict[str, str], dirs: List[str], fetch: Callable[[str, str], bytes]) -> int:
    have = file_manifest(data_dir)
    n = 0
    for rel, sha in want.items():
        if have.get(rel) == sha:
            continue
        p = safe_rel(data_dir, rel)
        blob = fetch("file", rel)
        if hashlib.sha256(blob).hexdigest() != sha:
            raise ClusterError(f"file changed on the way: {rel[:80]}")
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".n8sync")
        tmp.write_bytes(blob)
        os.chmod(tmp, 0o600)
        os.replace(tmp, p)
        n += 1
    for rel in have:
        if rel not in want and rel.split("/")[0] in dirs:
            safe_rel(data_dir, rel).unlink(missing_ok=True)
            n += 1
    for d in dirs:                                   # empty folders of removed calendars
        root = Path(data_dir) / d
        if root.is_dir():
            for p in sorted(root.rglob("*"), key=lambda x: len(x.parts), reverse=True):
                if p.is_dir() and not p.is_symlink() and not FILE_SKIP.search(p.relative_to(data_dir).as_posix()):
                    try:
                        p.rmdir()
                    except OSError:
                        pass
    if "dav" in dirs and (Path(data_dir) / "dav").is_dir():
        os.chmod(Path(data_dir) / "dav", 0o700)
    return n


def _sync_blobs(db, want: Dict[str, str], fetch: Callable[[str, str], bytes]) -> int:
    have = blob_manifest(db)
    n = 0
    for k, sha in want.items():
        if have.get(k) == sha:
            continue
        blob = fetch("download", k)
        if hashlib.sha256(blob).hexdigest() != sha:
            raise ClusterError(f"download file {k} changed on the way")
        db.x("INSERT INTO download_files(download_id, data) VALUES(?,?) ON CONFLICT(download_id) DO UPDATE SET data=excluded.data",
             (int(k), blob))
        n += 1
    for k in have:
        if k not in want:
            db.x("DELETE FROM download_files WHERE download_id=?", (int(k),))
            n += 1
    return n


def _tx_nofk(db, statements: List[tuple], users_before: Dict[int, str]) -> None:
    """All tables in one transaction, without the ON DELETE CASCADE of the foreign keys (it would also delete the
    logins and local rows of this server) – checked at the end instead."""
    with db.lock:
        c = db.conn
        c.execute("PRAGMA foreign_keys = OFF")
        try:
            c.execute("BEGIN")
            try:
                for sql, args in statements:
                    c.execute(sql, tuple(args))
                # logins of users that are gone or are now someone else
                now = {r[0]: r[1] for r in c.execute("SELECT id, username FROM users")}
                gone = [i for i, n in users_before.items() if now.get(i, "").lower() != (n or "").lower()]
                for i in gone:
                    c.execute("DELETE FROM sessions WHERE user_id=?", (i,))
                bad = sorted({r[0] for r in c.execute("PRAGMA foreign_key_check")})
                if bad:
                    raise ClusterError(f"inconsistent data from the master ({', '.join(bad)}) – nothing taken over")
                c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK")
                raise
        finally:
            c.execute("PRAGMA foreign_keys = ON")


def apply(db, settings, store, acl_dir: Path, data: Dict[str, Any], who: str = "sync", data_dir: Optional[Path] = None,
          fetch: Optional[Callable[[str, str], bytes]] = None) -> Dict[str, Any]:
    """Take over the master's configuration and data. Returns {changed, frn_changed, counts, skipped, parts, merged, files}.
    fetch(kind, key) → bytes: gets a file ("file", path) or download file ("download", id) from the master."""
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ClusterError("The partner did not send a configuration of adn-frn-server.")
    if int(data.get("schema") or 0) > SCHEMA:
        raise ClusterError(f"The master is newer (version {data.get('version')}) – update this server first.")
    tables = {t: d for t, d in (data.get("tables") or {}).items() if t in MIRROR_TABLES and isinstance(d, dict)}
    if any(t not in tables or tables[t].get("same") for t in TABLES):
        raise ClusterError("Incomplete configuration from the master.")
    counts = {t: len(d.get("rows") or []) for t, d in tables.items() if not d.get("same")}
    if counts["rooms"] == 0:
        raise ClusterError("The master sent no rooms – nothing taken over (protection against an empty master).")
    acl_dir = Path(acl_dir)
    data = {**data, "tables": tables}
    if data_dir is None:
        data["file_dirs"] = []
    local = content(db, settings, acl_dir, data_dir)
    mine, theirs = parts(local), parts(data)
    skipped: List[str] = []
    if "users" in tables and not tables["users"].get("same") and not _users_ok(tables["users"]):
        skipped.append("users (the master sent no superadmin)")       # protection: users and mailboxes stay as they are
        theirs = {p: h for p, h in theirs.items() if p[2:] not in USER_TABLES}
    changed = sorted(p for p, h in theirs.items() if mine.get(p) != h)
    res: Dict[str, Any] = {"changed": bool(changed), "frn_changed": False, "counts": counts, "skipped": skipped,
                           "parts": changed, "merged": {}, "files": 0, "blobs": 0}
    if changed:
        _apply_changed(db, settings, store, acl_dir, data, changed, skipped, who, res)
        if "files" in changed and data_dir is not None:
            if fetch is None:
                skipped.append("files")
            else:
                res["files"] = _sync_files(Path(data_dir), data.get("files") or {},
                                           [d for d in data.get("file_dirs") or [] if d in FILE_DIRS], fetch)
        if "blobs" in changed:
            if fetch is None or not _has_table(db, "download_files"):
                skipped.append("download files")
            else:
                res["blobs"] = _sync_blobs(db, {str(k): v for k, v in (data.get("blobs") or {}).items()}, fetch)
    res["merged"] = _apply_merge(db, data.get("merge") or {})
    return res


def _apply_changed(db, settings, store, acl_dir: Path, data: Dict[str, Any], changed: List[str], skipped: List[str],
                   who: str, res: Dict[str, Any]) -> None:
    tables = data["tables"]
    res["frn_changed"] = any(p in changed for p in ["acl_files"] + ["t:" + t for t in TABLES])

    # 1) settings – one by one, an unknown or invalid value of the other version is skipped, not fatal
    if "settings" in changed:
        shared = set(shared_keys())
        for k, v in (data.get("settings") or {}).items():
            if k not in shared or k not in BY_KEY:
                continue
            try:
                settings.update({k: v}, who)
            except Exception:     # noqa: BLE001 – SettingsError and odd values of another version
                skipped.append(k)

    # 2) the changed tables in one transaction
    todo = [t for t in MIRROR_TABLES if "t:" + t in changed and not tables[t].get("same") and _has_table(db, t)]
    users_before = {r[0]: r[1] for r in db.q("SELECT id, username FROM users")}
    st: List[tuple] = [(f"DELETE FROM {t}", ()) for t in todo]
    for t in todo:
        mine = [r[1] for r in db.q(f"PRAGMA table_info({t})")]
        src = tables[t].get("columns") or []
        cols = [c for c in src if c in mine]
        idx = [src.index(c) for c in cols]
        sql = f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
        for row in tables[t].get("rows") or []:
            st.append((sql, [_dec(row[i]) for i in idx]))
    # 3) kv: ACL meta of the Java server's files, look, legal notice, release news, calendar feeds …
    files = {n: t for n, t in (data.get("acl_files") or {}).items() if ACL_RE.fullmatch(n) and isinstance(t, str)}
    scope_ = tuple(p for p in (data.get("kv_scope") or ["acl-file-meta:"]) if p in KV_SYNC)
    for k in [r["key"] for r in db.q("SELECT key FROM kv")]:
        if k.startswith(scope_) or k.startswith("acl-file-sha:"):
            st.append(("DELETE FROM kv WHERE key=?", (k,)))
    for k, v in (data.get("kv") or {}).items():
        if k.startswith(scope_) and kv_mode(k) == MIRROR:
            st.append(("INSERT INTO kv(key,value) VALUES(?,?)", (k, str(v))))
    for n, t in files.items():
        st.append(("INSERT INTO kv(key,value) VALUES(?,?)", (f"acl-file-sha:{n}", hashlib.sha256(t.encode("utf-8")).hexdigest())))
    _tx_nofk(db, st, users_before)
    store.invalidate()

    # 4) ACL files – old ones are kept in acl/backups
    acl_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bdir = acl_dir / "backups"
    for p in acl_dir.glob("*.xml"):
        if ACL_RE.fullmatch(p.name) and files.get(p.name) != p.read_text(encoding="utf-8", errors="replace"):
            bdir.mkdir(parents=True, exist_ok=True)
            os.chmod(bdir, 0o700)
            shutil.copy2(p, bdir / f"{p.name}.{stamp}.sync.bak")
            if p.name not in files:
                p.unlink()
    for n, t in files.items():
        tmp = acl_dir / (n + ".tmp")
        tmp.write_text(t, encoding="utf-8")
        os.chmod(tmp, 0o600)
        os.replace(tmp, acl_dir / n)


def fetch_item(url: str, key: str, kind: str, name: str, timeout: float = 120) -> bytes:
    """Backup: a file or download file of the master, piece by piece."""
    out, size = bytearray(), None
    while size is None or len(out) < size:
        r = call(url, "/api/cluster/item", key, "POST", {"kind": kind, "key": name, "offset": len(out)}, timeout)
        piece = base64.b64decode(r.get("b64") or "")
        size = int(r.get("size") or 0)
        if not piece and len(out) < size:
            raise ClusterError(f"{name}: transfer broken")
        out += piece
    return bytes(out)


# ---------------------------------------------------------------- talking to the partner
def call(url: str, path: str, key: str, method: str = "GET", payload: Optional[Dict[str, Any]] = None,
         timeout: float = TIMEOUT) -> Dict[str, Any]:
    url = (url or "").strip().rstrip("/")
    if not re.match(r"^https?://[A-Za-z0-9.\-\[\]:]+$", url):
        raise ClusterError("Partner address: enter the dashboard address of the other server, e.g. https://frn-backup.example.org")
    if not key:
        raise ClusterError("No sync key set.")
    rid = secrets.token_hex(16)
    body = seal({"path": path, "ts": time.time(), "id": rid, "data": payload or {}}, key)
    req = urllib.request.Request(url + path, data=body, method="POST",
                                 headers={"X-N8": "1", "Content-Type": CTYPE, "Accept": CTYPE,
                                          "User-Agent": f"adn-frn-server/{__version__} (cluster)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            raw = r.read(64 * 1024 * 1024)
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read(4096) or b"{}").get("error") or ""
        except ValueError:
            msg = ""
        if e.code in (401, 403):
            raise ClusterError(f"The partner refused: {msg or 'wrong sync key'} – the key must be the same on both servers.") from None
        if e.code in (404, 405):
            raise ClusterError("The partner does not know Master & Backup yet – update it to the same version.") from None
        raise ClusterError(f"Partner answered HTTP {e.code}{': ' + msg if msg else ''}.") from None
    except (urllib.error.URLError, OSError) as e:
        reason = getattr(e, "reason", e)
        raise ClusterError(f"Partner {urlparse(url).hostname} not reachable ({reason}).") from None
    try:
        out = unseal(raw, key)
    except ClusterError:
        raise ClusterError("The answer of the partner is not encrypted with the sync key (wrong address or key?).") from None
    if not isinstance(out, dict) or out.get("id") != rid:
        raise ClusterError("The answer of the partner does not belong to this request.")
    return out.get("data") or {}


def next_full_hour(now: Optional[float] = None) -> float:
    now = time.time() if now is None else now
    return (int(now // 3600) + 1) * 3600
