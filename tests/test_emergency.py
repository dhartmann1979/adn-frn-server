"""🆘 2.69: Notzugang – im Portal festlegen, über den Portal-Feed an die N8-Systeme verteilen, widerrufen, Rückmeldungen."""
import time

import pytest
from fastapi.testclient import TestClient

from frnadn import cluster, emergency, n8_emergency as n8em, n8feed, widgets

H = {"X-N8": "1"}
KEY = "p" * 32
PW = "Notfall-Passphrase-2026"


# ---------------------------------------------------------------- gemeinsamer Baustein (gleich in allen Repos)
def system(users=None):
    st, users = {}, users if users is not None else {}
    logs = []

    def ensure(name):
        new = name not in users
        users[name] = "admin"
        return new
    em = n8em.N8Emergency(lambda: st.get("v"), lambda d: st.__setitem__("v", d), "Test", ensure_user=ensure,
                          drop_user=lambda n: users.pop(n, None), log=lambda lv, t: logs.append(t))
    return em, users, logs


def cfg(rev, active=True, user="n8-notzugang", pw=PW):
    return {"rev": rev, "active": active, "user": user, "hash": n8em.make_hash(pw) if active else "", "by": "chef", "set_at": time.time()}


def test_hash_only_and_checked():
    h = n8em.make_hash(PW)
    assert PW not in h and h.startswith("scrypt$16384$8$1$") and n8em.verify(PW, h) and not n8em.verify("falsch", h)
    with pytest.raises(n8em.EmergencyError):
        n8em.make_hash("kurz")
    assert not n8em.check_hash("scrypt$1048576$8$1$" + h.split("$", 4)[4])     # riesiges scrypt wird abgelehnt
    p = n8em.payload(cfg(5))
    assert set(p) == {"v", "rev", "active", "user", "hash", "by", "set_at"} and "password" not in str(p)
    assert n8em.payload(cfg(6, active=False)) == {"v": 1, "rev": 6, "active": False}
    assert n8em.payload({}) is None


def test_system_takes_only_newer_and_logs_in():
    em, users, logs = system()
    assert em.report() is None and not em.active()
    assert em.from_feed({"emergency": n8em.payload(cfg(10))})
    assert em.active() and em.status()["user"] == "n8-notzugang"
    assert em.login("n8-notzugang", "falsch") is None
    assert em.login("jemand", PW) is None                    # anderer Name: nichts
    assert em.login("N8-Notzugang", PW) == "n8-notzugang"   # Groß/klein egal
    assert users == {"n8-notzugang": "admin"}
    ev = em.report()["events"]
    assert [e["kind"] for e in ev] == ["login"]
    # ein älterer (aufgezeichneter) Stand ändert nichts, ein Widerruf entfernt das angelegte Konto
    assert not em.from_feed({"emergency": n8em.payload(cfg(9, user="alt"))})
    assert em.from_feed({"emergency": n8em.payload(cfg(11, active=False))})
    assert not em.active() and users == {} and em.login("n8-notzugang", PW) is None
    assert em.report()["events"][-1]["kind"] == "revoked"
    assert not em.from_feed({"emergency": n8em.payload(cfg(10))})          # Widerruf bleibt


def test_existing_account_is_not_deleted_on_revoke():
    em, users, _ = system({"n8-notzugang": "user"})
    em.from_feed({"emergency": n8em.payload(cfg(10))})
    assert em.login("n8-notzugang", PW) == "n8-notzugang" and users["n8-notzugang"] == "admin"
    em.from_feed({"emergency": n8em.payload(cfg(11, active=False))})
    assert "n8-notzugang" in users                          # nicht vom Notzugang angelegt → bleibt


def test_lock_after_five_wrong_and_accept_switch():
    em, users, _ = system()
    em.from_feed({"emergency": n8em.payload(cfg(10))})
    for _ in range(5):
        assert em.login("n8-notzugang", "falsch") is None
    assert em.login("n8-notzugang", PW) is None             # gesperrt
    assert em.report()["events"][-1]["kind"] == "locked" and em.status()["locked_until"]
    em2, users2, _ = system()
    em2.from_feed({"emergency": n8em.payload(cfg(10))})
    em2.login("n8-notzugang", PW)
    em2.set_accept(False)
    assert users2 == {} and em2.login("n8-notzugang", PW) is None and em2.report()["accept"] is False


def test_bad_data_is_ignored():
    em, _, _ = system()
    for bad in ({"v": 2, "rev": 5, "active": True}, {"v": 1, "rev": "x"}, {"v": 1, "rev": 5, "active": True, "user": "a b", "hash": "x"},
                {"v": 1, "rev": 5, "active": True, "user": "gut.name", "hash": "md5$abc"}, "kaputt"):
        assert not em.from_feed({"emergency": bad})
    assert em.report() is None


def test_registry_and_report_from():
    assert cluster.kv_mode(emergency.KEY) == cluster.MIRROR and cluster.kv_mode(emergency.SEEN) == cluster.MIRROR
    assert cluster.kv_mode(emergency.DELIVERY) == cluster.LOCAL
    s = {"feed": 1, "emergency": {"v": 1, "rev": 3, "active": True, "events": [{"id": "abcdef0123", "ts": 1, "kind": "login", "user": "x", "ip": "1.2.3.4"},
                                                                               {"id": "zz", "kind": "login"}, {"id": "abcdef0124", "kind": "boom"}]}}
    r = n8em.report_from(s)
    assert "emergency" not in s and len(r["events"]) == 1 and r["rev"] == 3


# ---------------------------------------------------------------- Portal
@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        assert c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H).status_code == 200
        yield c


@pytest.fixture(autouse=True)
def _fresh():
    widgets._LAST_PUSH.clear()
    emergency._fails.clear()
    yield


def remote(monkeypatch, em, sent):
    """Ein N8-System hinter n8feed.fetch: übernimmt den Notzugang und meldet zurück – wie Crosslink & Co."""
    def fetch(u, k, timeout=12, agent="", data=None):
        sent.append(data or {})
        em.from_feed(data or {})
        s = n8feed.summary("crosslink", "N8 Crosslink", "1.40.0", "ok", "", [("Links", 1)], [], [])
        rep = em.report()
        if rep:
            s["emergency"] = rep
        return s
    monkeypatch.setattr(n8feed, "fetch", fetch)


def test_portal_sets_delivers_and_revokes(client, monkeypatch):
    em, users, _ = system()
    sent = []
    remote(monkeypatch, em, sent)
    wid = client.post("/api/admin/portal/widgets", json={"kind": "crosslink", "url": "https://xl.example.org", "key": KEY}, headers=H).json()["widget"]["id"]
    assert "emergency" not in sent[-1]                       # noch keiner festgelegt
    d = client.get("/api/admin/emergency").json()
    assert not d["active"] and d["systems"][0]["state"] == "off"

    r = client.post("/api/admin/emergency", json={"username": "n8-notzugang", "password": PW, "password2": PW}, headers=H)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["active"] and d["user"] == "n8-notzugang" and d["systems"][0]["state"] == "current"
    assert PW not in str(sent[-1]) and sent[-1]["emergency"]["hash"].startswith("scrypt$")
    assert em.active()
    stored = client.A.ctx.db.kv_get(emergency.KEY)
    assert PW not in stored

    # Anmeldung auf dem System → Rückmeldung → Protokoll und Mail an die Admins (nicht öffentlich)
    mails = []
    monkeypatch.setattr(client.A, "_sec_notify", lambda uid, ev, detail="", ip="": mails.append((uid, ev, detail, ip)))
    assert em.login("n8-notzugang", PW, "192.0.2.7")
    client.post(f"/api/admin/portal/widgets/{wid}/test", headers=H)
    assert mails and mails[0][1] == "emergency" and "N8 Crosslink" in mails[0][2] and mails[0][3] == "192.0.2.7"
    client.post(f"/api/admin/portal/widgets/{wid}/test", headers=H)
    assert len(mails) == 1                                   # jedes Ereignis nur einmal
    pub = client.get("/api/portal/widgets").text if client.get("/api/portal/widgets").status_code == 200 else ""
    assert "192.0.2.7" not in pub and "emergency" not in client.A.ctx.db.q("SELECT data FROM portal_widgets WHERE id=?", (wid,))[0]["data"]
    log = client.get("/api/admin/emergency").json()["log"]
    assert log[0]["kind"] == "login" and log[0]["ip"] == "192.0.2.7"

    r = client.post("/api/admin/emergency/revoke", json={}, headers=H)
    assert r.status_code == 200 and not r.json()["active"]
    assert not em.active() and em.login("n8-notzugang", PW) is None and users == {}


def test_portal_rules(client, monkeypatch):
    r = client.post("/api/admin/emergency", json={"username": "chef", "password": PW, "password2": PW}, headers=H)
    assert r.status_code == 400                              # Name eines echten Kontos
    r = client.post("/api/admin/emergency", json={"username": "n8-notzugang", "password": "kurz", "password2": "kurz"}, headers=H)
    assert r.status_code == 400
    r = client.post("/api/admin/emergency", json={"username": "n8-notzugang", "password": PW, "password2": PW + "x"}, headers=H)
    assert r.status_code == 400
    anon = TestClient(client.A.app)
    assert anon.get("/api/admin/emergency").status_code == 401
    assert anon.post("/api/admin/emergency", json={"username": "x-y-z", "password": PW, "password2": PW}, headers=H).status_code == 401


def test_portal_login_with_emergency(client, monkeypatch):
    mails = []
    monkeypatch.setattr(client.A, "_sec_notify", lambda uid, ev, detail="", ip="": mails.append((uid, ev)))
    assert client.post("/api/admin/emergency", json={"username": "n8-notzugang", "password": PW, "password2": PW}, headers=H).status_code == 200
    client.A.ctx.settings.update({"auth.mfa_required": "admins"}, "t")
    x = TestClient(client.A.app)
    assert x.post("/api/auth/login", json={"username": "n8-notzugang", "password": "falsch"}, headers=H).status_code in (400, 401, 403)
    r = x.post("/api/auth/login", json={"username": "n8-notzugang", "password": PW}, headers=H)
    assert r.status_code == 200, r.text
    assert x.get("/api/admin/emergency").status_code == 200   # Admin, auch ohne 2FA
    assert mails and all(ev == "emergency" for _, ev in mails)
    u = client.A.ctx.db.q("SELECT * FROM users WHERE username='n8-notzugang'")[0]
    assert u["role"] == "admin" and u["display_name"] == emergency.DISPLAY
    client.A.ctx.settings.update({"auth.mfa_required": "off"}, "t")
    # Widerruf: Konto und Sitzung sind weg
    assert client.post("/api/admin/emergency/revoke", json={}, headers=H).status_code == 200
    assert x.get("/api/admin/emergency").status_code == 401
    assert not client.A.ctx.db.q("SELECT 1 FROM users WHERE username='n8-notzugang'")
