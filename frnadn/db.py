"""
One SQLite database (WAL mode) holds everything – the FRN server and the dashboard:

* settings, users, sessions, audit           – admin area and server settings
* rooms, room_access, frn_lists, frn_accounts – rooms, access/admin/block/mute lists,
                                                FRN accounts (own password list)
* talks       – every transmission (room, station, start, duration)
* visits      – logins/logouts of stations (from the server log and the monitor)
* samples     – number of stations per room, once a minute (for "online" charts)
* chat        – text messages in the rooms
* news        – news of the portal page (only admins write and publish)
* news_images – pictures in the text of the news (2.34)
* mcp_tokens  – 🤖 tokens for Claude & MCP (2.40); OAuth connections are rows here too (prefix 'oauth', 2.43)
* mcp_clients, mcp_oauth – 🔐 OAuth clients of Claude, codes, access and refresh tokens (2.43, mcpauth.py)
* media       – 🗂️ gallery of the authoring system: pictures, icons, the N8schicht logo set (2.39)

Maintenance (2.44, n8_dbmaint.py): once a week check, incremental VACUUM, ANALYZE/optimize, WAL checkpoint – DB.maintain().

Encryption (2.34, n8_dbcrypt.py): with a key the file is a SQLCipher database (AES-256) – see the assistant under
Admin → System → 🔐 Database encryption.
* talk_daily  – roll-up per day/room/station, kept up to date on every talk;
* online_daily – highest number of stations online per day (for long ranges)
                long ranges (90 days, 1 year) are read from here instead of
                summing every single talk
"""
from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterable, List, Optional

from . import n8_dbcrypt, n8_dbmaint

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at REAL NOT NULL,
    updated_by TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user',      -- superadmin | admin | user
    display_name  TEXT NOT NULL DEFAULT '',
    disabled      INTEGER NOT NULL DEFAULT 0,
    default_pw    INTEGER NOT NULL DEFAULT 0,
    created_at    REAL NOT NULL,
    last_login    REAL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    ip         TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT ''
);
DROP TABLE IF EXISTS api_tokens;               -- until 2.10: old API tokens, no longer used
CREATE TABLE IF NOT EXISTS audit (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts       REAL NOT NULL,
    action   TEXT NOT NULL,
    username TEXT NOT NULL DEFAULT '',
    detail   TEXT NOT NULL DEFAULT '',
    ip       TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS talks (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        REAL NOT NULL,
    end_ts    REAL,
    net       TEXT NOT NULL,
    cid       TEXT NOT NULL DEFAULT '',
    callsign  TEXT NOT NULL DEFAULT '',
    name      TEXT NOT NULL DEFAULT '',
    band      TEXT NOT NULL DEFAULT '',
    country   TEXT NOT NULL DEFAULT '',
    city      TEXT NOT NULL DEFAULT '',
    duration  REAL NOT NULL DEFAULT 0,
    seq       INTEGER
);
CREATE INDEX IF NOT EXISTS talks_ts ON talks(ts);
CREATE INDEX IF NOT EXISTS talks_call ON talks(callsign, ts);
CREATE TABLE IF NOT EXISTS talk_daily (
    day       TEXT NOT NULL,
    net       TEXT NOT NULL,
    callsign  TEXT NOT NULL,
    talks     INTEGER NOT NULL DEFAULT 0,
    seconds   REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (day, net, callsign)
);
CREATE TABLE IF NOT EXISTS visits (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    login_ts  REAL NOT NULL,
    logout_ts REAL,
    net       TEXT NOT NULL,
    cid       TEXT NOT NULL DEFAULT '',
    callsign  TEXT NOT NULL DEFAULT '',
    name      TEXT NOT NULL DEFAULT '',
    email     TEXT NOT NULL DEFAULT '',
    peer      TEXT NOT NULL DEFAULT '',
    band      TEXT NOT NULL DEFAULT '',
    country   TEXT NOT NULL DEFAULT '',
    city      TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS visits_login ON visits(login_ts);
CREATE INDEX IF NOT EXISTS visits_open ON visits(logout_ts);
CREATE TABLE IF NOT EXISTS samples (
    ts      REAL NOT NULL,
    net     TEXT NOT NULL,
    clients INTEGER NOT NULL,
    PRIMARY KEY (ts, net)
);
CREATE TABLE IF NOT EXISTS online_daily (
    day     TEXT PRIMARY KEY,
    peak    INTEGER NOT NULL,
    peak_ts REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS chat (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    ts       REAL NOT NULL,
    net      TEXT NOT NULL,
    cid      TEXT NOT NULL DEFAULT '',
    callsign TEXT NOT NULL DEFAULT '',
    text     TEXT NOT NULL,
    private  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS chat_ts ON chat(ts);
CREATE TABLE IF NOT EXISTS rooms (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    position      INTEGER NOT NULL DEFAULT 0,
    enabled       INTEGER NOT NULL DEFAULT 1,
    hidden        INTEGER NOT NULL DEFAULT 0,
    owners        TEXT NOT NULL DEFAULT '',     -- comma separated e-mails
    notice        TEXT NOT NULL DEFAULT '',     -- info message (HTML)
    show_info     TEXT NOT NULL DEFAULT 'acl',  -- acl | always
    tot           INTEGER NOT NULL DEFAULT 180, -- max. transmission (s), 0 = unlimited
    speechpause   INTEGER NOT NULL DEFAULT 0,   -- ms
    speechpause_msg TEXT NOT NULL DEFAULT '',
    parrot        INTEGER NOT NULL DEFAULT 0,
    parrot_startstop INTEGER NOT NULL DEFAULT 1,
    unmute_min    INTEGER NOT NULL DEFAULT 0,   -- mutes end after N minutes, 0 = never
    access_on     INTEGER NOT NULL DEFAULT 0,   -- ENA: only the access list gets in
    txright_on    INTEGER NOT NULL DEFAULT 0,   -- TXR: only entries with tx right may talk
    acl_cl        TEXT NOT NULL DEFAULT '',     -- crosslinks allowed: '' = all, 'none' or e-mails
    acl_gw        TEXT NOT NULL DEFAULT '',     -- gateways allowed
    acl_info      TEXT NOT NULL DEFAULT '',
    bl_regexp     TEXT NOT NULL DEFAULT '',
    bl_info       TEXT NOT NULL DEFAULT '',
    max_clients   INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS room_access (
    room_id  INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    email    TEXT NOT NULL COLLATE NOCASE,
    can_tx   INTEGER NOT NULL DEFAULT 1,
    note     TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (room_id, email)
);
CREATE TABLE IF NOT EXISTS frn_lists (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    kind     TEXT NOT NULL CHECK (kind IN ('admin','block','mute')),
    room_id  INTEGER REFERENCES rooms(id) ON DELETE CASCADE,   -- NULL = whole server
    email    TEXT NOT NULL COLLATE NOCASE,
    callsign TEXT NOT NULL DEFAULT '',
    info     TEXT NOT NULL DEFAULT '',      -- <ON>/<NN>/... of the client, JSON
    added_by TEXT NOT NULL DEFAULT '',
    ts       REAL NOT NULL,
    until_ts REAL
);
CREATE UNIQUE INDEX IF NOT EXISTS frn_lists_u ON frn_lists(kind, IFNULL(room_id, 0), email);
CREATE TABLE IF NOT EXISTS frn_accounts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    callsign      TEXT NOT NULL DEFAULT '',
    name          TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    disabled      INTEGER NOT NULL DEFAULT 0,
    created_at    REAL NOT NULL,
    last_login    REAL
);
CREATE TABLE IF NOT EXISTS news (               -- portal page: news written by admins (portal.py)
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    teaser       TEXT NOT NULL DEFAULT '',
    body         TEXT NOT NULL DEFAULT '',
    category     TEXT NOT NULL DEFAULT 'info',
    icon         TEXT NOT NULL DEFAULT '',
    author       TEXT NOT NULL DEFAULT '',
    author_name  TEXT NOT NULL DEFAULT '',
    published    INTEGER NOT NULL DEFAULT 0,
    pinned       INTEGER NOT NULL DEFAULT 0,
    created_at   REAL NOT NULL,
    updated_at   REAL NOT NULL,
    published_at REAL,
    updated_by   TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS news_pub ON news(published, pinned, published_at);
CREATE TABLE IF NOT EXISTS news_images (        -- 2.34: pictures in the text of a news item (portal.py) – ![text](bild:ID)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    news_id    INTEGER,                         -- NULL while the news item is not saved yet (cleaned up after a day)
    mime       TEXT NOT NULL,
    data       TEXT NOT NULL,                   -- base64 (TEXT like news.image, so Master & Backup can sync it as JSON)
    alt        TEXT NOT NULL DEFAULT '',
    width      INTEGER NOT NULL DEFAULT 0,
    height     INTEGER NOT NULL DEFAULT 0,
    bytes      INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS news_images_news ON news_images(news_id);

CREATE TABLE IF NOT EXISTS media (              -- 2.39: 🗂️ gallery of the authoring system (gallery.py) – pictures, icons, logos
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind       TEXT NOT NULL DEFAULT 'image',   -- image | icon | logo
    name       TEXT NOT NULL DEFAULT '',
    mime       TEXT NOT NULL,
    data       TEXT NOT NULL,                   -- base64 (TEXT, so Master & Backup can sync it as JSON)
    width      INTEGER NOT NULL DEFAULT 0,
    height     INTEGER NOT NULL DEFAULT 0,
    bytes      INTEGER NOT NULL DEFAULT 0,
    builtin    TEXT NOT NULL DEFAULT '',        -- file of the N8schicht logo set (static/n8logos), '' = uploaded
    system     TEXT NOT NULL DEFAULT '',        -- N8schicht system of a logo (frn, hblink4, crosslink …)
    hidden     INTEGER NOT NULL DEFAULT 0,      -- removed logo of the set (comes back with „Restore logo set“)
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS media_kind ON media(kind);

CREATE TABLE IF NOT EXISTS downloads (          -- 2.41: ⬇️ download database of the authoring system (downloads.py)
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category    TEXT NOT NULL DEFAULT 'software',
    kind        TEXT NOT NULL DEFAULT 'link',   -- link | file
    url         TEXT NOT NULL DEFAULT '',
    filename    TEXT NOT NULL DEFAULT '',
    mime        TEXT NOT NULL DEFAULT '',
    size        INTEGER NOT NULL DEFAULT 0,
    sha256      TEXT NOT NULL DEFAULT '',
    version     TEXT NOT NULL DEFAULT '',
    system      TEXT NOT NULL DEFAULT '',        -- N8schicht system (logo)
    published   INTEGER NOT NULL DEFAULT 0,
    sort        INTEGER NOT NULL DEFAULT 0,
    hits        INTEGER NOT NULL DEFAULT 0,
    keep        INTEGER NOT NULL DEFAULT 0,      -- 2.62: 📌 never removed by "keep only the newest versions"
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL,
    created_by  TEXT NOT NULL DEFAULT '',
    updated_by  TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS download_files (     -- 2.41: the file of a download (2.54: synced to the backup file by file)
    download_id INTEGER PRIMARY KEY,
    data        BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS portal_visits (      -- 2.41: 📈 visitors of the portal page per day (pstats.py) – no IP, no cookie
    day      TEXT NOT NULL,
    vid      TEXT NOT NULL,                     -- hash with a salt of the day that only lives in memory
    country  TEXT NOT NULL DEFAULT '',
    region   TEXT NOT NULL DEFAULT '',
    first_ts REAL NOT NULL,
    last_ts  REAL NOT NULL,
    views    INTEGER NOT NULL DEFAULT 0,
    articles INTEGER NOT NULL DEFAULT 0,        -- different articles opened
    dur      REAL NOT NULL DEFAULT 0,           -- seconds the page was looked at
    ref      TEXT NOT NULL DEFAULT '',          -- host the visitor came from
    PRIMARY KEY (day, vid)
);
CREATE TABLE IF NOT EXISTS site_visits (       -- 2.45: 🌐 visitors of every domain/subdomain per day (pstats.py) – no IP, no cookie
    day      TEXT NOT NULL,
    host     TEXT NOT NULL,                     -- www.…, frn.…, mail.… – unknown names as "*"
    vid      TEXT NOT NULL,                     -- same number as in portal_visits (salt of the day, only in memory)
    country  TEXT NOT NULL DEFAULT '',
    region   TEXT NOT NULL DEFAULT '',
    first_ts REAL NOT NULL,
    last_ts  REAL NOT NULL,
    views    INTEGER NOT NULL DEFAULT 0,
    dur      REAL NOT NULL DEFAULT 0,
    ref      TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (day, host, vid)
);
CREATE TABLE IF NOT EXISTS site_areas (        -- 2.45: which areas (portal, article, live dashboard, webmail …) a visitor opened
    day   TEXT NOT NULL,
    host  TEXT NOT NULL,
    vid   TEXT NOT NULL,
    area  TEXT NOT NULL,
    views INTEGER NOT NULL DEFAULT 0,
    dur   REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (day, host, vid, area)
);
CREATE TABLE IF NOT EXISTS portal_reads (
    day     TEXT NOT NULL,
    vid     TEXT NOT NULL,
    news_id INTEGER NOT NULL,
    views   INTEGER NOT NULL DEFAULT 0,
    dur     REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (day, vid, news_id)
);

CREATE TABLE IF NOT EXISTS mcp_tokens (         -- 2.40: 🤖 tokens for Claude & MCP (mcp.py) – only the SHA-256 of the token is stored
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    prefix     TEXT NOT NULL,                   -- first characters, to recognise it
    hash       TEXT NOT NULL UNIQUE,
    scopes     TEXT NOT NULL DEFAULT '',        -- news.read news.write news.publish gallery.read gallery.write
    allow_ips  TEXT NOT NULL DEFAULT '',        -- IP addresses / networks, '' = everywhere
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT '',        -- the admin – the token acts as this admin and dies with the admin rights
    expires_at REAL,
    last_used  REAL,
    last_ip    TEXT NOT NULL DEFAULT '',
    uses       INTEGER NOT NULL DEFAULT 0,
    revoked    INTEGER NOT NULL DEFAULT 0
);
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
CREATE TABLE IF NOT EXISTS mail_aliases (       -- 2.38: own mail aliases per user (mailcfg.py), freely editable by admins
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    address    TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS eas_devices (        -- 2.52: 📱 Exchange ActiveSync devices (eas.py) – one row per user and device
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    device_id TEXT NOT NULL,
    device_type TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    friendly TEXT NOT NULL DEFAULT '',
    os TEXT NOT NULL DEFAULT '',
    user_agent TEXT NOT NULL DEFAULT '',
    version TEXT NOT NULL DEFAULT '',
    policy_key INTEGER NOT NULL DEFAULT 0,
    pending_key INTEGER NOT NULL DEFAULT 0,
    blocked INTEGER NOT NULL DEFAULT 0,
    first_seen REAL NOT NULL,
    last_seen REAL NOT NULL,
    last_ip TEXT NOT NULL DEFAULT '',
    last_cmd TEXT NOT NULL DEFAULT '',
    last_sync REAL NOT NULL DEFAULT 0,
    ping TEXT NOT NULL DEFAULT '',
    last_sync_req BLOB,
    UNIQUE (username, device_id)
);
CREATE TABLE IF NOT EXISTS eas_state (          -- 2.52: sync keys and what a device already has, per collection ('' = folder list)
    device INTEGER NOT NULL,
    collection TEXT NOT NULL,
    synckey TEXT NOT NULL,
    data TEXT NOT NULL,
    created REAL NOT NULL,
    PRIMARY KEY (device, collection, synckey)
);
CREATE TABLE IF NOT EXISTS ews_state (          -- 2.56: 🧭 EWS – sync states (SyncFolderItems/Hierarchy) and pull subscriptions
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL,
    folder     TEXT NOT NULL,                 -- folder id, '__h' = folder list, '__sub' = subscription
    token      TEXT NOT NULL UNIQUE,
    data       TEXT NOT NULL,
    created    REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ews_state_user ON ews_state(username, folder, created);
CREATE TABLE IF NOT EXISTS mail_signatures (    -- 2.38: signatures of the webmail, kept on the server (per user)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL,
    html       TEXT NOT NULL DEFAULT '',
    def_new    INTEGER NOT NULL DEFAULT 0,
    def_reply  INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS mail_oof (           -- 2.55: 🏖️ automatic replies like Exchange (mailrules.py, Sieve vacation)
    user_id       INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    state         INTEGER NOT NULL DEFAULT 0,          -- 0 off, 1 on, 2 only between start_ts and end_ts
    start_ts      REAL NOT NULL DEFAULT 0,
    end_ts        REAL NOT NULL DEFAULT 0,
    subject       TEXT NOT NULL DEFAULT '',
    internal      TEXT NOT NULL DEFAULT '',            -- reply to senders of the own mail domains
    external      TEXT NOT NULL DEFAULT '',            -- reply to everybody else
    external_mode INTEGER NOT NULL DEFAULT 2,          -- 0 nobody outside, 1 only own contacts, 2 everybody
    updated_at    REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS mail_rules (         -- 2.55: 📋 rules like Outlook, run by the mail server (mailrules.py, Sieve)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    position   INTEGER NOT NULL DEFAULT 0,
    name       TEXT NOT NULL DEFAULT '',
    enabled    INTEGER NOT NULL DEFAULT 1,
    match      TEXT NOT NULL DEFAULT 'all',          -- all | any
    conditions TEXT NOT NULL DEFAULT '[]',           -- JSON
    actions    TEXT NOT NULL DEFAULT '[]',           -- JSON
    stop       INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS auth_mfa (           -- 2.57: 🛡️ second factor of a user (mfa.py): TOTP app, password lock for mail programs
    user_id     INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    totp_secret TEXT NOT NULL DEFAULT '',            -- base32, only while switched on (or being set up)
    totp_on     INTEGER NOT NULL DEFAULT 0,
    totp_step   INTEGER NOT NULL DEFAULT 0,          -- last used 30-second step – a code works only once
    mail_pw_off INTEGER NOT NULL DEFAULT 0,          -- 1: mail programs only with app password or OAuth, not with the password
    updated_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS auth_recovery (       -- 2.57: one-time recovery codes (only the SHA-256)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    hash       TEXT NOT NULL UNIQUE,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS auth_passkeys (       -- 2.57: 🔑 FIDO2 security keys and passkeys (WebAuthn, webauthn.py)
    id          TEXT PRIMARY KEY,                    -- credential id (base64url)
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        TEXT NOT NULL DEFAULT '',
    public_key  TEXT NOT NULL,                       -- COSE key (base64url)
    alg         INTEGER NOT NULL,
    sign_count  INTEGER NOT NULL DEFAULT 0,
    aaguid      TEXT NOT NULL DEFAULT '',
    transports  TEXT NOT NULL DEFAULT '[]',
    rp_id       TEXT NOT NULL DEFAULT '',
    uv          INTEGER NOT NULL DEFAULT 0,          -- checked PIN / fingerprint at registration → usable alone (passkey)
    backup      INTEGER NOT NULL DEFAULT 0,          -- synced passkey (iCloud, Google, 1Password …)
    created_at  REAL NOT NULL,
    last_used   REAL
);
CREATE TABLE IF NOT EXISTS mail_app_passwords (  -- 2.57: app passwords for mail programs (IMAP, SMTP, ActiveSync, EWS, DAV)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name       TEXT NOT NULL DEFAULT '',
    hash       TEXT NOT NULL UNIQUE,                 -- SHA-256 of the password (random, 80 bit)
    hint       TEXT NOT NULL DEFAULT '',             -- last 4 characters
    mail_hash  TEXT NOT NULL DEFAULT '',             -- SHA512-CRYPT for Dovecot (IMAP/SMTP), see mailctl.py
    created_at REAL NOT NULL,
    last_used  REAL,
    last_proto TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS mail_oauth_clients (  -- 2.57: OAuth clients of N8 Mail (mail programs, apps; RFC 7591 or built in)
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL DEFAULT '',
    redirect_uris TEXT NOT NULL DEFAULT '[]',
    created_at    REAL NOT NULL,
    created_ip    TEXT NOT NULL DEFAULT '',
    last_used     REAL
);
CREATE TABLE IF NOT EXISTS mail_oauth_grants (   -- 2.57: a mail program a user allowed (OAuth) – listed and revocable in the account
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id  TEXT NOT NULL,
    scopes     TEXT NOT NULL DEFAULT 'mail',
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    last_used  REAL,
    last_proto TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS mail_oauth_tokens (   -- 2.57: codes, access and refresh tokens of N8 Mail OAuth (only the SHA-256)
    hash       TEXT PRIMARY KEY,
    kind       TEXT NOT NULL,                       -- code | access | refresh
    grant_id   INTEGER,
    client_id  TEXT NOT NULL DEFAULT '',
    data       TEXT NOT NULL DEFAULT '{}',
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    used       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS mail_oauth_tokens_grant ON mail_oauth_tokens (grant_id);
CREATE TABLE IF NOT EXISTS mail_shared (         -- 2.49: 👥 virtual shared mailboxes of N8 Mail (mailshare.py) – no login of their own
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    local        TEXT NOT NULL UNIQUE COLLATE NOCASE,  -- local part, the address is local@<first mail domain>
    display_name TEXT NOT NULL DEFAULT '',
    hash         TEXT NOT NULL,                        -- Dovecot needs a password: the hash of a random secret nobody knows
    disabled     INTEGER NOT NULL DEFAULT 0,
    created_at   REAL NOT NULL,
    created_by   TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS mail_groups (         -- 2.49: groups for the permissions of N8 Mail (mailshare.py)
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS mail_group_members (
    group_id INTEGER NOT NULL REFERENCES mail_groups(id) ON DELETE CASCADE,
    user_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    PRIMARY KEY (group_id, user_id)
);
CREATE TABLE IF NOT EXISTS mail_perms (          -- 2.49: 🔑 who may do what in a mailbox or calendar (mailshare.py)
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind       TEXT NOT NULL,                      -- box | cal
    target     TEXT NOT NULL,                      -- u:<user id> | s:<shared mailbox id>
    grantee    TEXT NOT NULL,                      -- u:<user id> | g:<group id> | *  (all users with a mailbox)
    rights     TEXT NOT NULL,                      -- comma list, e.g. read,write,delete,send_as,send_on_behalf,manage
    created_at REAL NOT NULL,
    created_by TEXT NOT NULL DEFAULT '',
    UNIQUE (kind, target, grantee)
);
CREATE TABLE IF NOT EXISTS portal_widgets (     -- portal page: widgets at the side (widgets.py), cache of the live data of other N8 systems
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,                         -- frn (2.59) | frn_today | frn_rooms | frn_connect | downloads | hblink4 | crosslink | hotspot | gateway
    title TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',               -- dashboard address of the other system (asked over n8feed.py)
    key TEXT NOT NULL DEFAULT '',               -- sync key of that system
    link TEXT NOT NULL DEFAULT '',              -- where a click on the widget leads (empty = url)
    enabled INTEGER NOT NULL DEFAULT 1,
    position INTEGER NOT NULL DEFAULT 0,
    show_lh INTEGER NOT NULL DEFAULT 1,         -- show "last heard"
    lh_count INTEGER NOT NULL DEFAULT 5,
    data TEXT NOT NULL DEFAULT '',              -- last summary (JSON), cached
    fetched_at REAL, ok_at REAL, error TEXT NOT NULL DEFAULT '',
    created_at REAL
);
CREATE TABLE IF NOT EXISTS kv (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS link_icons (
    url_hash    TEXT PRIMARY KEY,
    origin      TEXT NOT NULL,
    content_type TEXT NOT NULL DEFAULT '',
    data        BLOB,
    fetched_at  REAL NOT NULL,
    error       TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS client_logos (      -- own images for the client software avatars (clientsw.py)
    key          TEXT PRIMARY KEY,
    content_type TEXT NOT NULL,
    data         BLOB NOT NULL,
    updated_at   REAL NOT NULL,
    updated_by   TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS stations (
    callsign  TEXT PRIMARY KEY,
    cid       TEXT NOT NULL DEFAULT '',
    name      TEXT NOT NULL DEFAULT '',
    band      TEXT NOT NULL DEFAULT '',
    country   TEXT NOT NULL DEFAULT '',
    city      TEXT NOT NULL DEFAULT '',
    descr     TEXT NOT NULL DEFAULT '',
    client    INTEGER NOT NULL DEFAULT 0,
    first_ts  REAL NOT NULL,
    last_ts   REAL NOT NULL,
    last_net  TEXT NOT NULL DEFAULT ''
);
"""

# columns added after the first release
MIGRATIONS = [
    ("portal_widgets", "push_at", "REAL"),                       # ⚡ 2.66: last push of the system (it sends when something changes)
    ("rooms", "idx", "INTEGER"),                                 # netNN of server.properties, 0 = test/parrot room
    ("rooms", "tg_params", "TEXT NOT NULL DEFAULT ''"),          # netNN_tgbot_params
    ("frn_accounts", "password", "TEXT NOT NULL DEFAULT ''"),    # FRNPasswd.xml needs the password itself
    ("users", "mail_hash", "TEXT NOT NULL DEFAULT ''"),
    ("news", "image", "TEXT NOT NULL DEFAULT ''"),               # 2.28: topic image as data URL (JPEG/PNG/WebP, made small in the browser)
    ("news", "image_alt", "TEXT NOT NULL DEFAULT ''"),
    ("news", "body_format", "TEXT NOT NULL DEFAULT 'md'"),       # 2.38: md (older news) | html (N8 Editor, cleaned by htmlsafe.py)
    ("news", "image_layout", "TEXT NOT NULL DEFAULT 'wide'"),    # 2.36: header image – wide | banner | classic | original | left | right | card
    ("news", "image_size", "TEXT NOT NULL DEFAULT 'm'"),         # s | m | l | xl
    ("news", "image_focus", "TEXT NOT NULL DEFAULT 'center'"),   # top | center | bottom – which part stays when it is cut           # 2.25: SHA512-CRYPT of the password for the mailbox (mailpw.py)
    ("stations", "role", "TEXT NOT NULL DEFAULT ''"),           # 2.46: owner | netowner | admin | '' at the last login (AL)
    ("stations", "app", "TEXT NOT NULL DEFAULT ''"),            # 2.46: JSON of the N8-Client that registered last (POST /api/n8/hello)
    ("stations", "app_ts", "REAL NOT NULL DEFAULT 0"),
    ("downloads", "keep", "INTEGER NOT NULL DEFAULT 0"),         # 2.62: 📌 never removed when only the newest versions stay
]


class DB:
    """key: 64 hex characters of the SQLCipher key (n8_dbcrypt) – the database is then encrypted (a new file is created
    encrypted). Without a key a plain SQLite file is opened with the standard library."""

    def __init__(self, path: Path, key: Optional[str] = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.conn, mod = n8_dbcrypt.connect(self.path, key, check_same_thread=False, isolation_level=None, timeout=10)
        self.encrypted = mod is not sqlite3
        self.conn.row_factory = mod.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.execute("PRAGMA journal_mode = WAL")
        self.conn.execute("PRAGMA synchronous = NORMAL")
        self.conn.execute("PRAGMA temp_store = MEMORY")
        self.conn.execute("PRAGMA cache_size = -8000")
        n8_dbmaint.tune(self.conn)                    # 2.44: -wal file limited to 64 MB, planner statistics checked at start
        self.conn.executescript(SCHEMA)
        for table, col, decl in MIGRATIONS:
            cols = {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}
            if col not in cols:
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")

    def q(self, sql: str, args: Iterable[Any] = ()) -> List[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, tuple(args)).fetchall()

    def x(self, sql: str, args: Iterable[Any] = ()) -> sqlite3.Cursor:
        with self.lock:
            return self.conn.execute(sql, tuple(args))

    def many(self, sql: str, rows: Iterable[Iterable[Any]]) -> None:
        with self.lock:
            self.conn.execute("BEGIN")
            try:
                self.conn.executemany(sql, rows)
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise

    def kv_get(self, key: str, default: str = "") -> str:
        rows = self.q("SELECT value FROM kv WHERE key = ?", (key,))
        return rows[0]["value"] if rows else default

    def kv_set(self, key: str, value: str) -> None:
        self.x("INSERT INTO kv (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def tx(self, statements: Iterable[tuple]) -> None:
        """Several statements in one transaction: [(sql, args), …]."""
        with self.lock:
            self.conn.execute("BEGIN")
            try:
                for sql, args in statements:
                    self.conn.execute(sql, tuple(args))
                self.conn.execute("COMMIT")
            except Exception:
                self.conn.execute("ROLLBACK")
                raise

    def purge(self, table: str, where: str, args: Iterable[Any] = (), batch: int = 5000) -> int:
        """2.44: DELETE old rows in batches – the lock is free between them, the live data does not wait."""
        return n8_dbmaint.purge_batched(self.conn, table, where, args, batch=batch, lock=self.lock)

    def maintain(self, **kw) -> dict:
        """2.44: the weekly maintenance (n8_dbmaint.run) – never raises."""
        return n8_dbmaint.run(self.conn, self.path, lock=self.lock, **kw)
