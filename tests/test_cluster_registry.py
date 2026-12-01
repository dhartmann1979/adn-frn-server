"""2.54: Master & Backup takes over ALL features – every table, kv key, data folder and setting is listed in the
registry of frnadn/cluster.py. These tests fail as soon as something new is not listed (decide: mirror, merge or local)
and check that every mirrored table really arrives on the backup."""
import base64
import hashlib
import re
import sqlite3
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from frnadn import cluster, mcpauth
from frnadn.db import DB
from frnadn.frn.store import Store
from frnadn.settings import BY_KEY, Settings

SRC = Path(__file__).resolve().parent.parent / "frnadn"
H = {"X-N8": "1"}
KEY = "k" * 32


def tables_of(db):
    return {r[0] for r in db.q("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}


def fresh_db(path):
    db = DB(path)
    try:
        mcpauth.OAuth(db) if hasattr(mcpauth, "OAuth") else None
    except Exception:          # noqa: BLE001 – only the CREATE TABLEs matter
        pass
    return db


def test_every_table_is_in_the_registry(tmp_path):
    db = fresh_db(tmp_path / "x.db")
    missing = sorted(tables_of(db) - set(cluster.TABLE_SYNC))
    assert not missing, f"new table(s) {missing}: add them to cluster.TABLE_SYNC (mirror, merge, blob or local with reason)"
    stale = sorted(set(cluster.TABLE_SYNC) - tables_of(db))
    assert not stale, f"cluster.TABLE_SYNC lists tables that no longer exist: {stale}"
    for t, (mode, note) in cluster.TABLE_SYNC.items():
        assert mode in (cluster.MIRROR, cluster.MERGE, cluster.BLOB, cluster.LOCAL) and note
        if mode != cluster.LOCAL:
            assert note in cluster.GROUPS, t
    for t in cluster.MERGE_TABLES:
        assert t in cluster.MERGE_SPEC


def test_every_create_table_in_the_code_is_in_the_registry():
    names = set()
    for p in SRC.rglob("*.py"):
        names |= set(re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", p.read_text(encoding="utf-8")))
    assert names and not sorted(names - set(cluster.TABLE_SYNC)), sorted(names - set(cluster.TABLE_SYNC))


KV_PATTERNS = [r"kv_(?:get|set)\(\s*f?\"([^\"{]+)", r"_cluster_(?:get|set)\(\"([^\"]+)\"", r"key\s*(?:=|LIKE)\s*'([^'%]+)",
               r"\bkey = f?\"([a-z][a-z0-9_]*\.[^\"{]*)\"?", r"^DBMAINT_KEY, DBMAINT_HIST = \"([^\"]+)\", \"([^\"]+)\""]


def test_every_kv_key_is_in_the_registry():
    keys = set()
    for p in SRC.rglob("*.py"):
        text = p.read_text(encoding="utf-8")
        for pat in KV_PATTERNS:
            for m in re.finditer(pat, text, re.M):
                keys |= {g for g in m.groups() if g}
    assert len(keys) > 15
    unknown = sorted(k for k in keys if cluster.kv_mode(k) is None and k not in BY_KEY)     # BY_KEY: a setting, not kv
    assert not unknown, f"new kv key(s) {unknown}: add the prefix to cluster.KV_SYNC (backup gets it) or KV_LOCAL"


def test_every_data_file_is_in_the_registry():
    names = set()
    for p in SRC.rglob("*.py"):
        text = p.read_text(encoding="utf-8")
        names |= set(re.findall(r"(?:\bDATA|\bdata|Path\(data\)|data_dir|state_dir) / \"([^\"/]+)\"", text))
        names |= set(re.findall(r"os\.path\.join\(self\.dir, \"([^\"/]+)\"\)", text))
        names |= set(re.findall(r"^(?:PENDING|DONE|KEYFILE|RESULT) = \"([^\"/]+)\"", text, re.M))
    assert {"branding", "dav", "frnadn.db"} <= names
    unknown = sorted(names - set(cluster.FILE_SYNC))
    assert not unknown, f"new file/folder in the data directory {unknown}: add it to cluster.FILE_SYNC"


def test_local_settings_exist():
    assert not sorted(k for k in cluster.LOCAL_KEYS if k not in BY_KEY)
    shared = set(cluster.shared_keys())
    assert {"mail.quota_mb", "mail.activesync", "mcp.enabled", "dbmaint.on", "stats.portal", "portal.title"} <= shared
    assert not {"sysman.password", "chat.password", "mail.relay_password", "cluster.key", "https.domain"} & shared


# ---------------------------------------------------------------- every mirrored table arrives, generically
SPECIAL = {("frn_lists", "kind"): "mute", ("users", "role"): "superadmin", ("mcp_oauth", "kind"): "access"}


def fill(db, table, n=1):
    """A row with made-up values in every column – works for every table, also for new ones."""
    info = db.q(f"PRAGMA table_info({table})")
    vals = []
    for cid, name, typ, notnull, default, pk in info:
        typ = (typ or "").upper()
        v = SPECIAL.get((table, name))
        if v is None:
            v = n if "INT" in typ else n + 0.5 if "REAL" in typ else bytes([0, n, 255]) if "BLOB" in typ else f"{table}-{name}-{n}"
        vals.append(v)
    cols = [r[1] for r in info]
    with db.lock:
        db.conn.execute("PRAGMA foreign_keys = OFF")
        db.conn.execute(f"INSERT OR REPLACE INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", vals)
        db.conn.execute("PRAGMA foreign_keys = ON")


def node(tmp_path, name):
    root = tmp_path / name
    db = fresh_db(root / "frnadn.db")
    s = Settings(db)
    st = Store(db, s)
    st.ensure_rooms()
    acl = root / "frn" / "acl"
    acl.mkdir(parents=True)
    return db, s, st, acl, root


def test_every_mirrored_table_files_kv_and_statistics_reach_the_backup(tmp_path):
    mdb, ms, mst, macl, mdata = node(tmp_path, "m")
    bdb, bs, bst, bacl, bdata = node(tmp_path, "b")
    for t in cluster.MIRROR_TABLES:
        if t not in ("rooms",):
            mdb.x(f"DELETE FROM {t}")
        fill(mdb, t, 1)
    mst.invalidate()
    # the backup has its own admin with a login – same id and name on the master: the login stays
    fill(bdb, "users", 1)
    bdb.x("INSERT INTO sessions(token_hash,user_id,created_at,expires_at) VALUES('tok',1,1,9e9)")
    bdb.x("INSERT INTO users(id,username,password_hash,created_at) VALUES(7,'nur-backup','x',1)")
    bdb.x("INSERT INTO sessions(token_hash,user_id,created_at,expires_at) VALUES('tok7',7,1,9e9)")
    # download file, kv, files of the mirrored folders, statistics
    mdb.x("INSERT INTO download_files(download_id,data) VALUES(1,?)", (b"\x00datei" * 1000,))
    bdb.x("INSERT INTO download_files(download_id,data) VALUES(9,?)", (b"alt",))
    for k, v in {"branding-theme": '{"accent":"#123456"}', "n8.legal": '{"x":1}', "mcp.release.frn.2.54.0": "5",
                 "dav.feed.abc": "chef", "mail.webmail_secret": "nur-hier", "acl-file-meta:MuteList01.xml": "{}"}.items():
        mdb.kv_set(k, v)
    bdb.kv_set("mail.webmail_secret", "backup-eigen")
    bdb.kv_set("dav.feed.weg", "alt")
    (mdata / "branding").mkdir()
    (mdata / "branding" / "logo.png").write_bytes(b"\x89PNG-master")
    cal = mdata / "dav" / "collection-root" / "chef" / "kalender"
    cal.mkdir(parents=True)
    (cal / "termin.ics").write_text("BEGIN:VCALENDAR\nEND:VCALENDAR\n")
    (cal / ".Radicale.props").write_text('{"tag": "VCALENDAR"}')
    (cal / ".Radicale.cache").mkdir()
    (cal / ".Radicale.cache" / "x").write_text("cache")
    (bdata / "dav" / "collection-root" / "alt").mkdir(parents=True)
    (bdata / "dav" / "collection-root" / "alt" / "weg.ics").write_text("x")
    mdb.x("INSERT INTO portal_visits(day,vid,first_ts,last_ts,views) VALUES('2026-11-29','m1',1,5,3)")
    bdb.x("INSERT INTO portal_visits(day,vid,first_ts,last_ts,views) VALUES('2026-11-29','b1',1,2,1)")
    mdb.x("INSERT INTO stations(callsign,first_ts,last_ts,name) VALUES('DO1ABC',1,100,'vom Master')")
    bdb.x("INSERT INTO stations(callsign,first_ts,last_ts,name) VALUES('DO1ABC',1,200,'neuer auf dem Backup')")

    fetched = []

    def fetch(kind, name):
        fetched.append((kind, name))
        out, size = b"", None
        while size is None or len(out) < size:
            r = cluster.read_item(mdb, mdata, kind, name, len(out))
            size, out = r["size"], out + base64.b64decode(r["b64"])
        return out

    data = cluster.export(mdb, ms, macl, "M", mst, mdata)
    r = cluster.apply(bdb, bs, bst, bacl, data, "t", bdata, fetch)
    assert r["changed"] and not r["skipped"], r
    for t in cluster.MIRROR_TABLES:
        assert cluster.table_hash(t, cluster._rows(bdb, t)) == cluster.table_hash(t, cluster._rows(mdb, t)), t
    assert bdb.q("SELECT data FROM download_files")[0][0] == b"\x00datei" * 1000 and len(bdb.q("SELECT * FROM download_files")) == 1
    assert bdb.kv_get("branding-theme") == '{"accent":"#123456"}' and bdb.kv_get("n8.legal") == '{"x":1}'
    assert bdb.kv_get("mcp.release.frn.2.54.0") == "5" and bdb.kv_get("dav.feed.abc") == "chef" and not bdb.kv_get("dav.feed.weg")
    assert bdb.kv_get("mail.webmail_secret") == "backup-eigen"               # local stays local
    assert (bdata / "branding" / "logo.png").read_bytes() == b"\x89PNG-master"
    bcal = bdata / "dav" / "collection-root" / "chef" / "kalender"
    assert (bcal / "termin.ics").exists() and (bcal / ".Radicale.props").exists() and not (bcal / ".Radicale.cache").exists()
    assert not (bdata / "dav" / "collection-root" / "alt").exists()
    assert ("file", "dav/collection-root/chef/kalender/termin.ics") in fetched and ("download", "1") in fetched
    # statistics: added, nothing of the backup lost, the newer station wins
    assert {x[0] for x in bdb.q("SELECT vid FROM portal_visits")} == {"m1", "b1"}
    assert bdb.q("SELECT name FROM stations WHERE callsign='DO1ABC'")[0][0] == "neuer auf dem Backup"
    assert r["merged"]["portal_visits"] == 1
    # logins: the same user keeps it, a user the master does not know is gone with its login
    assert [x[0] for x in bdb.q("SELECT token_hash FROM sessions")] == ["tok"]

    # second sync: nothing to do, and with "have" the master sends the big tables without rows
    fetched.clear()
    have = cluster.parts(cluster.content(bdb, bs, bacl, bdata))
    data2 = cluster.export(mdb, ms, macl, "M", mst, mdata, have, time.time())
    assert data2["tables"]["media"].get("same") and "rows" not in data2["tables"]["media"]
    r2 = cluster.apply(bdb, bs, bst, bacl, data2, "t", bdata, fetch)
    assert r2["changed"] is False and not fetched, r2
    # a login on the master or a download counter is no change
    mdb.x("UPDATE users SET last_login=99"); mdb.x("UPDATE downloads SET hits=hits+1")
    assert cluster.apply(bdb, bs, bst, bacl, cluster.export(mdb, ms, macl, "M", mst, mdata), "t", bdata, fetch)["changed"] is False
    # a new calendar entry on the master arrives, only that file is fetched
    (cal / "neu.ics").write_text("BEGIN:VCALENDAR\nEND:VCALENDAR\n")
    r3 = cluster.apply(bdb, bs, bst, bacl, cluster.export(mdb, ms, macl, "M", mst, mdata), "t", bdata, fetch)
    assert r3["parts"] == ["files"] and fetched == [("file", "dav/collection-root/chef/kalender/neu.ics")]


def test_users_need_a_superadmin_on_the_master(tmp_path):
    mdb, ms, mst, macl, mdata = node(tmp_path, "m")
    bdb, bs, bst, bacl, bdata = node(tmp_path, "b")
    bdb.x("INSERT INTO users(id,username,password_hash,role,created_at) VALUES(1,'chef','x','superadmin',1)")
    r = cluster.apply(bdb, bs, bst, bacl, cluster.export(mdb, ms, macl, "M", mst, mdata), "t", bdata)
    assert "users" not in " ".join(r["parts"]) and any("superadmin" in x for x in r["skipped"])
    assert bdb.q("SELECT username FROM users")[0][0] == "chef"


def test_paths_of_files_are_checked(tmp_path):
    for bad in ["", "/etc/passwd", "../x", "dav/../frnadn.db", "frn/server.properties", "mail/spec.json", "dav", "dav/.Radicale.cache/x",
                "branding\\..\\x"]:
        with pytest.raises(cluster.ClusterError):
            cluster.safe_rel(tmp_path, bad)
    assert cluster.safe_rel(tmp_path, "dav/collection-root/a.ics") == tmp_path / "dav" / "collection-root" / "a.ics"


def test_old_master_without_new_parts(tmp_path):
    """An older master (2.53) sends only the old tables: nothing of the new parts is deleted on the backup."""
    mdb, ms, mst, macl, mdata = node(tmp_path, "m")
    bdb, bs, bst, bacl, bdata = node(tmp_path, "b")
    bdb.x("INSERT INTO users(id,username,password_hash,role,created_at) VALUES(1,'chef','x','superadmin',1)")
    bdb.kv_set("branding-theme", "{}")
    (bdata / "branding").mkdir()
    (bdata / "branding" / "logo.png").write_bytes(b"x")
    data = cluster.export(mdb, ms, macl, "M", mst)
    old = {k: v for k, v in data.items() if k not in ("parts", "kv_scope", "files", "file_dirs", "blobs", "merge")}
    old["tables"] = {t: d for t, d in data["tables"].items() if t in cluster.TABLES + ("news", "media", "downloads")}
    cluster.apply(bdb, bs, bst, bacl, old, "t", bdata)
    assert bdb.q("SELECT username FROM users")[0][0] == "chef" and bdb.kv_get("branding-theme") == "{}"
    assert (bdata / "branding" / "logo.png").exists()


def test_item_endpoint_and_scope(app_mod):
    import secrets
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"cluster.role": "master", "cluster.key": KEY, "cluster.peer_url": "https://frn-backup.example.org"}, "t")
    (A.DATA / "branding").mkdir(parents=True, exist_ok=True)
    (A.DATA / "branding" / "logo.png").write_bytes(b"LOGO" * 10)

    def peer(c, path, data):
        body = cluster.seal({"path": path, "ts": time.time(), "id": secrets.token_hex(8), "data": data}, KEY)
        return c.post(path, content=body, headers={**H, "Content-Type": cluster.CTYPE})
    with TestClient(A.app) as c:
        r = peer(c, "/api/cluster/item", {"kind": "file", "key": "branding/logo.png"})
        assert r.status_code == 200 and base64.b64decode(cluster.unseal(r.content, KEY)["data"]["b64"]) == b"LOGO" * 10
        assert peer(c, "/api/cluster/item", {"kind": "file", "key": "frnadn.db"}).status_code == 404
        assert peer(c, "/api/cluster/item", {"kind": "file", "key": "dav/../frnadn.db"}).status_code == 404
        exp = cluster.unseal(peer(c, "/api/cluster/export", {}).content, KEY)["data"]
        assert exp["files"]["branding/logo.png"] == hashlib.sha256(b"LOGO" * 10).hexdigest()
        assert "users" in exp["tables"] and "chef" in str(exp["tables"]["users"]["rows"])
        assert c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H).status_code == 200
        sc = c.get("/api/admin/cluster").json()["scope"]
        assert "users" in sc["synced"]["users"] and "dav/" in sc["synced"]["mail"] and "sessions" in sum(sc["local"].values(), [])


def test_legal_takeover_state_is_mirrored():
    """2.65: Übernahme von Impressum & Datenschutz vom Portal – Zustand geht mit zum Backup (erkennt dort den Master als Quelle)."""
    assert cluster.kv_mode("n8.legal") == cluster.MIRROR and cluster.kv_mode("n8.legal.sync") == cluster.MIRROR
