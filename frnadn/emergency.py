"""🆘 2.69: Notzugang – ein Admin-Zugang für den Notfall, hier im Portal festgelegt und an alle N8-Systeme verteilt.

* Ein Admin legt im Adminpanel (🔐 Admin → 🆘 Notzugang) einen Namen und ein Passwort fest. Gespeichert wird nur der
  scrypt-Hash (kv ``n8.emergency``, geht über Master & Backup an den Backup-Server).
* Verteilt wird er mit dem Portal-Feed (n8feed.py) an jedes N8-System mit Widget: HBlink4-FreeRadioID, N8 Crosslink,
  N8 Hotspot, N8 Gateway – verschlüsselt und signiert mit dem Sync-Schlüssel des Widgets, nur der Hash, nie das Passwort.
  Wird er festgelegt oder widerrufen, fragt das Portal sofort alle Systeme ab; sonst reist er mit jeder Abfrage mit.
* Jedes System meldet in seiner Zusammenfassung, welche Revision angekommen ist und wann der Notzugang benutzt wurde
  (n8_emergency.report). Das Portal merkt sich das je Widget (kv ``n8em.delivery``, nur auf diesem Server), schreibt jede
  Nutzung ins Protokoll und schickt allen Admins eine Sicherheits-Mail.
* Auch hier im Portal (und auf dem Backup-Server) gilt der Notzugang: Er legt beim ersten Gebrauch ein Admin-Konto mit
  seinem Namen an (ohne nutzbares eigenes Passwort, ohne Postfach); der Widerruf löscht es samt Sitzungen.
* 2FA bleibt freiwillig – der Notzugang hat keinen zweiten Faktor, gilt aber auch, wenn 2FA für Admins Pflicht ist.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
from typing import Any, Dict, List, Optional

from . import n8_emergency as n8em
from .auth import hash_password

KEY = "n8.emergency"           # Festlegung (gespiegelt auf den Backup-Server)
SEEN = "n8.emergency.seen"     # schon gemeldete Ereignisse der Systeme (gespiegelt – der Backup mailt nicht noch einmal)
DELIVERY = "n8em.delivery"     # was bei welchem Widget angekommen ist (je Server)
MAX_SEEN = 500
LOG_MAX = 100

NOTIFY = None                  # app.py: NOTIFY(events) – Protokoll und Sicherheits-Mail an die Admins
_lock = threading.RLock()
_fails: Dict[str, List[float]] = {}


class EmergencyError(Exception):
    """Text wird dem Admin gezeigt."""


def _j(db, key: str, default: Any) -> Any:
    try:
        v = json.loads(db.kv_get(key) or "null")
    except ValueError:
        v = None
    return v if isinstance(v, type(default)) else default


def config(db) -> Dict[str, Any]:
    c = _j(db, KEY, {})
    c.setdefault("rev", 0)
    c.setdefault("active", False)
    c.setdefault("made", [])
    c.setdefault("log", [])
    return c


def _put(db, c: Dict[str, Any]) -> None:
    db.kv_set(KEY, json.dumps(c, ensure_ascii=False))


def payload(db) -> Optional[Dict[str, Any]]:
    return n8em.payload(config(db))


def _drop_made(db, c: Dict[str, Any]) -> None:
    """Konten, die der Notzugang hier angelegt hat, samt Sitzungen löschen."""
    for uid in c.get("made") or []:
        db.x("DELETE FROM sessions WHERE user_id = ?", (uid,))
        db.x("DELETE FROM users WHERE id = ? AND display_name = ?", (uid, DISPLAY))
    c["made"] = []


DISPLAY = "🆘 Notzugang"


def _log(c: Dict[str, Any], kind: str, text: str, who: str = "", ip: str = "") -> None:
    c["log"] = ([{"ts": time.time(), "kind": kind, "text": text[:200], "who": who[:40], "ip": ip[:64]}] + list(c.get("log") or []))[:LOG_MAX]


def set_account(db, username: str, password: str, by: str) -> Dict[str, Any]:
    username = (username or "").strip()
    if not n8em.NAME_RE.match(username):
        raise EmergencyError("Name: 3–32 Zeichen, Buchstaben, Ziffern, . _ -")
    with _lock:
        c = config(db)
        mine = [int(u) for u in c.get("made") or []]
        rows = db.q("SELECT id FROM users WHERE username = ?", (username,))
        if rows and rows[0]["id"] not in mine:
            raise EmergencyError("Diesen Namen hat hier schon ein Konto – nimm einen eigenen, z. B. „n8-notzugang“.")
        h = n8em.make_hash(password)
        if c.get("active") and c.get("user", "").lower() != username.lower():
            _drop_made(db, c)                        # umbenannt: das alte Konto hier verschwindet
        c.update(rev=n8em.new_rev(c.get("rev")), active=True, user=username, hash=h, by=by[:40], set_at=time.time())
        _log(c, "set", f"Notzugang „{username}“ festgelegt", by)
        _put(db, c)
        for uid in c.get("made") or []:              # neues Passwort: Sitzungen des alten enden
            db.x("DELETE FROM sessions WHERE user_id = ?", (uid,))
        return status(db)


def revoke(db, by: str) -> Dict[str, Any]:
    with _lock:
        c = config(db)
        if not c.get("active"):
            raise EmergencyError("Es ist kein Notzugang festgelegt.")
        old = c.get("user", "")
        _drop_made(db, c)
        c.update(rev=n8em.new_rev(c.get("rev")), active=False, hash="", by=by[:40], set_at=time.time())
        _log(c, "revoked", f"Notzugang „{old}“ widerrufen", by)
        _put(db, c)
        return status(db)


def is_emergency_user(db, u: Optional[Dict[str, Any]]) -> bool:
    if not u:
        return False
    c = config(db)
    return bool(c.get("active")) and int(u.get("id") or 0) in [int(x) for x in c.get("made") or []]


# ---------------------------------------------------------------- Anmeldung hier im Portal (und auf dem Backup-Server)
def login(db, username: str, password: str, ip: str = "") -> Optional[int]:
    """Nach einer fehlgeschlagenen Anmeldung: Notzugang? Dann die Nummer des (ggf. neu angelegten) Admin-Kontos, sonst None."""
    name = (username or "").strip()
    c = config(db)
    if not c.get("active") or not c.get("hash") or name.lower() != str(c.get("user") or "").lower():
        return None
    now = time.time()
    with _lock:
        f = _fails[name.lower()] = [t for t in _fails.get(name.lower(), []) if now - t < n8em.WINDOW]
        if len(f) >= n8em.MAX_FAILS:
            return None
    if not n8em.verify(password, c["hash"]):
        with _lock:
            _fails.setdefault(name.lower(), []).append(now)
            if len(_fails[name.lower()]) == n8em.MAX_FAILS:
                c = config(db)
                _log(c, "locked", f"Notzugang nach {n8em.MAX_FAILS} falschen Passwörtern für 15 Minuten gesperrt (Portal)", "", ip)
                _put(db, c)
        return None
    with _lock:
        c = config(db)
        made = [int(u) for u in c.get("made") or []]
        rows = db.q("SELECT id, display_name FROM users WHERE username = ?", (c["user"],))
        if rows and rows[0]["id"] in made:
            uid = rows[0]["id"]
            db.x("UPDATE users SET disabled = 0, role = 'admin' WHERE id = ?", (uid,))
        elif rows:
            return None                               # ein echtes Konto dieses Namens – das gilt, nicht der Notzugang
        else:
            uid = db.x("INSERT INTO users (username, password_hash, role, display_name, created_at) VALUES (?,?,?,?,?)",
                       (c["user"], hash_password(secrets.token_urlsafe(24)), "admin", DISPLAY, now)).lastrowid
            made.append(uid)
        c["made"] = made
        _fails.pop(name.lower(), None)
        _log(c, "login", "Anmeldung mit dem Notzugang im Portal", c["user"], ip)
        _put(db, c)
        return uid


# ---------------------------------------------------------------- Rückmeldungen der Systeme
def ingest(db, wid: int, title: str, summary: Any) -> List[Dict[str, Any]]:
    """Nimmt die Rückmeldung aus der Zusammenfassung eines Systems (``summary`` wird verändert – sie ist nie öffentlich) und
    gibt die neuen Ereignisse zurück (für Protokoll und Sicherheits-Mail)."""
    rep = n8em.report_from(summary)
    if rep is None:
        return []
    with _lock:
        d = _j(db, DELIVERY, {})
        d[str(wid)] = {"rev": rep["rev"], "active": rep["active"], "accept": rep["accept"], "at": time.time()}
        db.kv_set(DELIVERY, json.dumps(d))
        seen = _j(db, SEEN, [])
        new = [e for e in rep["events"] if e["id"] not in seen]
        if not new:
            return []
        db.kv_set(SEEN, json.dumps((seen + [e["id"] for e in new])[-MAX_SEEN:]))
        c = config(db)
        texts = {"login": "Anmeldung mit dem Notzugang", "locked": "Notzugang nach 5 falschen Passwörtern gesperrt",
                 "revoked": "Widerruf angekommen"}
        for e in new:
            _log(c, e["kind"], f"{texts[e['kind']]} – {title}", e["user"], e["ip"])
        _put(db, c)
    out = [{**e, "system": title} for e in new]
    if NOTIFY:
        try:
            NOTIFY(out)
        except Exception:  # noqa: BLE001 – eine Meldung hält den Abruf nie auf
            pass
    return out


def status(db, widgets: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    c = config(db)
    d = _j(db, DELIVERY, {})
    systems = []
    for w in widgets or []:
        x = d.get(str(w["id"])) or {}
        rev = int(x.get("rev") or 0)
        state = ("off" if not c.get("rev") else "current" if rev == int(c["rev"]) and x.get("accept", True)
                 else "refused" if rev == int(c["rev"]) else "old" if rev else "unknown")
        systems.append({"id": w["id"], "kind": w["kind"], "title": w.get("title") or w.get("name") or w["kind"], "enabled": w.get("enabled", True),
                        "rev": rev, "at": x.get("at"), "state": state, "error": w.get("error") or ""})
    return {"version": n8em.VERSION, "rev": int(c.get("rev") or 0), "active": bool(c.get("active")), "user": c.get("user", "") if c.get("active") else "",
            "by": c.get("by", ""), "set_at": c.get("set_at", 0), "min_password": n8em.MIN_PASSWORD, "systems": systems,
            "log": list(c.get("log") or [])[:50]}
