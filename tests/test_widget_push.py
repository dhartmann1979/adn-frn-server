"""⚡ 2.66: the other N8 systems push their summary when it changes (n8feed.Pusher → POST /api/n8/feed/push)."""
import io
import time
import urllib.error

import pytest
from fastapi.testclient import TestClient

from frnadn import n8feed, widgets

H = {"X-N8": "1"}
KEY = "p" * 32


def summary(talk="", n=1):
    return n8feed.summary("crosslink", "N8 Crosslink", "1.30.0", "ok", "", [("Links", n)],
                          [{"call": talk, "name": "", "where": "TG 2623"}] if talk else [], [])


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
    yield


def add_widget(client, monkeypatch, kind="crosslink", url="https://xl.example.org", got=None):
    def fetch(u, k, timeout=12, agent="", data=None):
        if got is not None:
            got.append(data or {})
        return summary()
    monkeypatch.setattr(n8feed, "fetch", fetch)
    r = client.post("/api/admin/portal/widgets", json={"kind": kind, "url": url, "key": KEY}, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["widget"]["id"]


def push_blob(data, key=KEY, path=n8feed.PUSH_PATH, ts=None):
    return n8feed.seal({"path": path, "ts": ts or time.time(), "id": n8feed.secrets.token_hex(8), "data": data}, key)


def post(client, wid, blob):
    return client.post(n8feed.PUSH_PATH, content=blob, headers={**H, n8feed.PUSH_HEADER: str(wid)})


# ---------------------------------------------------------------- protocol
def test_push_target_roundtrip_and_checks():
    t = n8feed.push_target("https://www.example.org/", 7)
    assert t == {"url": "https://www.example.org/api/n8/feed/push", "id": 7, "min": 1.0, "beat": n8feed.PUSH_BEAT}
    assert n8feed.push_target_from({"push": t}) == t
    assert n8feed.push_target_from({"push": {**t, "url": "https://evil.example/other"}}) is None
    assert n8feed.push_target_from({"push": {**t, "url": "javascript:alert(1)//api/n8/feed/push"}}) is None
    assert n8feed.push_target_from({"push": {**t, "id": 0}}) is None
    assert n8feed.push_target_from({"push": {**t, "beat": 1, "min": 0}})["beat"] == 30
    assert n8feed.push_target_from({}) is None and n8feed.push_target_from(None) is None


def test_open_push_checks_key_path_age_and_replay():
    rp = n8feed.Replay()
    blob = push_blob(summary())
    assert n8feed.open_push(blob, KEY, rp)["system"] == "crosslink"
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(blob, KEY, rp)                                   # only once
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(push_blob(summary()), "x" * 32, rp)            # wrong key
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(push_blob(summary(), path=n8feed.PATH), KEY, rp)   # a request, not a push
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(push_blob(summary(), ts=time.time() - 900), KEY, rp)
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(push_blob({"feed": 2}), KEY, rp)
    with pytest.raises(n8feed.FeedError):
        n8feed.open_push(b"x" * 70000, KEY, rp)


class Net:
    """urlopen of the system, without network: keeps what was sent, can fail."""

    def __init__(self):
        self.sent, self.fail = [], None

    def __call__(self, req, timeout=8, context=None):
        if self.fail:
            raise self.fail
        self.sent.append(req)
        return io.BytesIO(b'{"ok":true}')


def test_pusher_sends_only_changes_heartbeat_ttl_and_backoff(monkeypatch):
    net = Net()
    monkeypatch.setattr(n8feed.urllib.request, "urlopen", net)
    state = {"s": summary()}
    p = n8feed.Pusher(lambda: KEY, lambda: state["s"], agent="N8 Crosslink/1.30")
    t0 = time.time()
    assert not p.tick(t0)                                               # the portal has not asked yet
    p.note({"push": n8feed.push_target("https://www.example.org", 5)})
    assert p.tick(t0) and len(net.sent) == 1
    req = net.sent[0]
    assert req.full_url == "https://www.example.org/api/n8/feed/push" and req.get_header("X-n8-feed-widget") == "5"
    assert req.get_header("X-n8") == "1"
    msg = n8feed.unseal(req.data, KEY)
    assert msg["path"] == n8feed.PUSH_PATH and msg["data"]["system"] == "crosslink"
    assert not p.tick(t0 + 2)                                           # nothing changed
    state["s"] = {**summary(), "time": time.time() + 5}
    assert not p.tick(t0 + 3)                                           # only the time – no change
    state["s"] = summary("DL1ABC")
    assert not p.tick(t0 + 0.5) and p.tick(t0 + 4)                      # at most once a second
    assert p.tick(t0 + 4 + n8feed.PUSH_BEAT) and len(net.sent) == 3     # heartbeat
    # the portal is not reachable: wait longer and longer
    net.fail = urllib.error.URLError("down")
    state["s"] = summary("DL2XYZ")
    t1 = t0 + 400
    assert not p.tick(t1) and p.fails == 1 and "not reachable" in p.status()["error"]
    assert not p.tick(t1 + 2) and p.fails == 1                          # back off: no try
    net.fail = None
    assert p.tick(t1 + 11) and p.fails == 0
    # the portal does not want it any more → stop until its next request
    net.fail = urllib.error.HTTPError("u", 403, "no", {}, None)
    state["s"] = summary("DL3AAA")
    assert not p.tick(t1 + 20) and p.target is None
    # no request for 30 minutes → silence
    net.fail = None
    p.note({"push": n8feed.push_target("https://www.example.org", 5)})
    p.seen = time.time() - n8feed.PUSH_TTL - 1
    assert not p.tick(time.time())


# ---------------------------------------------------------------- the portal
def test_fetch_sends_the_push_target(client, monkeypatch):
    client.A.ctx.settings.update({"portal.domain": "www.example.org"})
    got = []
    wid = add_widget(client, monkeypatch, got=got)
    t = got[-1]["push"]
    assert t["id"] == wid and t["url"].endswith("/api/n8/feed/push") and "www.example.org" in t["url"]
    assert n8feed.push_target_from(got[-1]) == t


def test_push_endpoint_updates_widget_and_page(client, monkeypatch):
    wid = add_widget(client, monkeypatch)
    monkeypatch.setattr(client.A, "ip_of", lambda r: "8.8.8.8")
    assert post(client, wid, push_blob(summary("DL1ABC"))).json() == {"ok": True}
    pub = [w for w in client.get("/api/portal").json()["widgets"] if w["id"] == wid][0]
    assert pub["data"]["on_air"][0]["call"] == "DL1ABC" and pub["push"] and not pub["stale"]
    adm = [w for w in client.get("/api/admin/portal/widgets").json()["widgets"] if w["id"] == wid][0]
    assert adm["push"] and adm["push_at"]
    # too often, wrong key, unknown widget, no X-N8, portal off
    assert post(client, wid, push_blob(summary())).status_code == 429
    widgets._LAST_PUSH.clear()
    assert post(client, wid, push_blob(summary(), key="q" * 32)).status_code == 403
    assert post(client, 9999, push_blob(summary())).status_code == 404
    assert client.post(n8feed.PUSH_PATH, content=push_blob(summary()), headers={n8feed.PUSH_HEADER: str(wid)}).status_code == 403
    client.A.ctx.settings.update({"portal.enabled": False})
    assert post(client, wid, push_blob(summary())).status_code == 404


def test_hotspot_pushes_only_from_the_lan(client, monkeypatch):
    wid = add_widget(client, monkeypatch, kind="hotspot", url="http://192.168.1.20")
    monkeypatch.setattr(client.A, "ip_of", lambda r: "8.8.8.8")
    assert post(client, wid, push_blob(summary())).status_code == 403
    monkeypatch.setattr(client.A, "ip_of", lambda r: "192.168.1.20")
    assert post(client, wid, push_blob(summary())).status_code == 200


def test_pushing_widgets_are_asked_rarely(client, monkeypatch):
    wid = add_widget(client, monkeypatch)
    db = client.A.ctx.db
    now = time.time()
    db.x("UPDATE portal_widgets SET push_at=?, fetched_at=? WHERE id=?", (now - 10, now - 60, wid))
    assert wid not in widgets.due(db, now)                               # pushes – no request
    assert wid in widgets.due(db, now + widgets.PUSH_POLL)               # … but every 10 minutes
    db.x("UPDATE portal_widgets SET push_at=? WHERE id=?", (now - widgets.PUSH_ALIVE - 1, wid))
    assert wid in widgets.due(db, now)                                   # the push stopped – ask again as before
    db.x("UPDATE portal_widgets SET push_at=NULL WHERE id=?", (wid,))
    assert wid in widgets.due(db, now)


def test_pusher_to_portal_end_to_end(client, monkeypatch):
    """The Pusher of a system talks to the real endpoint – the portal page gets the change at once."""
    client.A.ctx.settings.update({"portal.domain": "www.example.org"})
    got = []
    wid = add_widget(client, monkeypatch, got=got)
    state = {"s": summary("DK9ZZZ", 3)}
    p = n8feed.Pusher(KEY, lambda: state["s"])
    p.note(got[-1])                                                      # the request of the portal carried the address

    def urlopen(req, timeout=8, context=None):
        r = client.post(n8feed.PUSH_PATH, content=req.data, headers=dict(req.header_items()))
        if r.status_code != 200:
            raise urllib.error.HTTPError(req.full_url, r.status_code, r.text, {}, None)
        return io.BytesIO(r.content)
    monkeypatch.setattr(n8feed.urllib.request, "urlopen", urlopen)
    assert p.tick() and p.sent == 1
    pub = [w for w in client.get("/api/portal").json()["widgets"] if w["id"] == wid][0]
    assert pub["push"] and pub["data"]["on_air"][0]["call"] == "DK9ZZZ" and pub["data"]["kpis"][0]["value"] == "3"
