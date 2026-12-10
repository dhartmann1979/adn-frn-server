"""🧩 Portal widgets: own FRN boxes, live data of other N8 systems over the portal feed (widgets.py, n8feed.py)."""
import secrets
import time

import pytest
from fastapi.testclient import TestClient

from frnadn import n8feed, widgets

H = {"X-N8": "1"}
KEY = "w" * 32


@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        assert c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H).status_code == 200
        yield c


def fake_system(summary, key=KEY, got=None):
    """A system that answers like HBlink4 / Crosslink / Hotspot: the real encryption, without network. got: what the portal sent along."""
    replay = n8feed.Replay()

    def fetch(url, k, timeout=12, agent="", data=None):
        rid = secrets.token_hex(8)
        req = n8feed.seal({"path": n8feed.PATH, "ts": time.time(), "id": rid, "data": data or {}}, k)
        try:
            ans = n8feed.answer_request(req, key, replay, lambda: summary, got.append if got is not None else None)
        except n8feed.FeedError as e:
            raise n8feed.FeedError(f"refused: {e}")
        out = n8feed.unseal(ans, k)
        assert out["id"] == rid
        return out["data"]
    return fetch


def test_builtin_widgets_and_order(client):
    w = client.get("/api/admin/portal/widgets").json()["widgets"]
    assert [x["kind"] for x in w] == ["frn", "frn_today", "frn_rooms", "frn_connect", "downloads"]
    assert [x["enabled"] for x in w] == [1, 0, 0, 0, 1]                 # 📻 2.59: one box „FRN“, the single boxes off
    assert [x["kind"] for x in client.get("/api/portal").json()["widgets"]] == ["frn", "downloads"]
    assert client.delete(f"/api/admin/portal/widgets/{w[0]['id']}", headers=H).status_code == 400   # only switched off
    for x in w[1:4]:
        client.post("/api/admin/portal/widgets", json={"id": x["id"], "enabled": True}, headers=H)
    ids = [w[3]["id"], w[1]["id"], w[2]["id"]]
    assert client.post("/api/admin/portal/widgets/order", json={"ids": ids}, headers=H).status_code == 200
    assert [x["kind"] for x in client.get("/api/portal").json()["widgets"]] == ["frn_connect", "frn_today", "frn_rooms", "frn", "downloads"]
    client.post("/api/admin/portal/widgets", json={"id": w[2]["id"], "enabled": False}, headers=H)
    assert "frn_rooms" not in [x["kind"] for x in client.get("/api/portal").json()["widgets"]]


def test_frn_box_takes_the_place_of_the_single_boxes(app_mod):
    """Update from 2.58: „FRN“ comes where „Today“ stood, the three single boxes are switched off, the rest keeps its order."""
    db = app_mod.ctx.db
    db.x("DELETE FROM portal_widgets")
    for n, k in enumerate(["downloads", "frn_today", "frn_rooms", "frn_connect"]):
        db.x("INSERT INTO portal_widgets (kind, title, enabled, position, created_at) VALUES (?,?,?,?,?)", (k, "", 1, n, 0))
    widgets.ensure_builtin(db)
    rows = widgets.list_all(db)
    assert [(r["kind"], r["enabled"]) for r in rows] == [("downloads", 1), ("frn", 1), ("frn_today", 0), ("frn_rooms", 0), ("frn_connect", 0)]
    widgets.ensure_builtin(db)                                          # only once
    assert len(widgets.list_all(db)) == 5


def test_remote_widget_fetch_cache_and_public(client, monkeypatch):
    s = n8feed.summary("hblink4", "DMR Die N8schicht", "1.19.0", "ok", "", [("Repeaters & hotspots", 7), ("Calls today", 42)],
                       [{"call": "DL1ABC", "name": "Hans", "where": "TG 2623"}],
                       [{"call": f"DO{i}XX", "name": "", "where": "TG 262", "ts": time.time() - i * 60, "duration": 3} for i in range(8)])
    monkeypatch.setattr(n8feed, "fetch", fake_system(s))
    # validation
    assert client.post("/api/admin/portal/widgets", json={"kind": "hblink4", "url": "ftp://x", "key": KEY}, headers=H).status_code == 400
    assert client.post("/api/admin/portal/widgets", json={"kind": "hblink4", "url": "https://dmr.example.org", "key": "kurz"}, headers=H).status_code == 400
    r = client.post("/api/admin/portal/widgets", json={"kind": "hblink4", "url": "https://dmr.example.org", "key": KEY, "lh_count": 3,
                                                       "link": "https://dmr.example.org"}, headers=H).json()
    assert r["widget"]["test"]["ok"] and r["widget"]["key_set"] and "key" not in r["widget"]
    pub = client.get("/api/portal").json()["widgets"][-1]
    assert pub["kind"] == "hblink4" and pub["data"]["kpis"][0] == {"label": "Repeaters & hotspots", "value": "7"}
    assert len(pub["data"]["last_heard"]) == 3 and not pub["stale"] and "url" not in pub and "key" not in str(pub)
    # the key is never shown again; saving without key keeps it
    wid = r["widget"]["id"]
    assert client.post("/api/admin/portal/widgets", json={"id": wid, "url": "https://dmr.example.org", "key": "", "title": "DMR"}, headers=H).status_code == 200
    assert KEY not in client.get("/api/admin/portal/widgets").text
    # wrong key on the system: error kept, old data stays in the cache
    monkeypatch.setattr(n8feed, "fetch", fake_system(s, key="z" * 32))
    t = client.post(f"/api/admin/portal/widgets/{wid}/test", json={}, headers=H).json()
    assert not t["ok"] and "wrong sync key" in t["error"]
    w = [x for x in client.get("/api/admin/portal/widgets").json()["widgets"] if x["id"] == wid][0]
    assert w["error"] and w["data"]["title"] == "DMR Die N8schicht"
    assert client.delete(f"/api/admin/portal/widgets/{wid}", headers=H).status_code == 200


def test_hotspot_only_in_the_lan(client):
    r = client.post("/api/admin/portal/widgets", json={"kind": "hotspot", "url": "http://8.8.8.8", "key": KEY}, headers=H)
    assert r.status_code == 400 and "local network" in r.json()["error"]
    with pytest.raises(widgets.WidgetError):
        widgets.check_url("http://8.8.4.4:8080", "gateway")
    assert widgets.check_url("http://192.168.79.150/", "hotspot") == "http://192.168.79.150"
    assert widgets.check_url("https://dmr.example.org", "hblink4")


def test_summary_is_clean():
    s = n8feed.summary("crosslink", "X" * 200, "1.0", "weird", "", [(f"k{i}", i) for i in range(9)], [], [{"call": "A", "ts": "x"}])
    assert len(s["title"]) == 80 and s["status"] == "warn" and len(s["kpis"]) == 4 and s["last_heard"][0]["ts"] == 0.0


def test_network_links_across(client, monkeypatch, tmp_path):
    """🔗 2.39: every system with a widget is in the link list of the portal (with logo), and the portal sends the others along."""
    got = []
    monkeypatch.setattr(n8feed, "fetch", fake_system(n8feed.summary("hblink4", "DMR Die N8schicht", "1"), got=got))
    client.A.ctx.settings.update({"portal.domain": "www.example.org", "portal.title": "Auf der NachtSchicht"}, "t")
    a = client.post("/api/admin/portal/widgets", json={"kind": "hblink4", "url": "https://dmr.example.org", "key": KEY}, headers=H).json()["widget"]
    b = client.post("/api/admin/portal/widgets", json={"kind": "crosslink", "url": "https://x.example.org/", "key": KEY, "title": "Crosslink"}, headers=H).json()["widget"]
    client.post("/api/admin/portal/widgets", json={"kind": "hotspot", "url": "http://192.168.79.150", "key": KEY}, headers=H)
    links = client.get("/api/links").json()["links"]       # the test client is no LAN address – the hotspot (LAN only) is missing
    auto = [x for x in links if x.get("auto") == "n8net"]
    assert [x["system"] for x in auto] == ["hblink4", "crosslink"]
    assert auto[0]["logo"] == "/static/n8logos/hblink4-mini.svg" and auto[0]["label"] == "DMR Die N8schicht" and auto[1]["label"] == "Crosslink"
    assert [x["system"] for x in widgets.link_items(client.A.ctx.db, viewer_local=True)] == ["hblink4", "crosslink", "hotspot"]
    # what the system with the widget gets: the portal and the others, not itself
    got.clear()
    client.post(f"/api/admin/portal/widgets/{b['id']}/test", json={}, headers=H)
    sent = n8feed.links_from(got[-1])
    assert [x["system"] for x in sent] == ["frn", "hblink4", "hotspot"] and sent[0]["url"] == "http://www.example.org/"
    assert sent[0]["title"] == "Auf der NachtSchicht" and sent[2]["local"] is True
    # the other side keeps them and shows them in its link list (24 h)
    net = n8feed.NetLinks(tmp_path / "net.json")
    net.store(got[-1])
    items = net.items(viewer_local=False)
    assert [x["system"] for x in items] == ["frn", "hblink4"] and items[0]["logo"] == "/static/n8logos/frn-mini.svg"
    assert len(net.items(viewer_local=True)) == 3
    assert a["id"]


def test_link_order_partner_first_then_widget_order(client, monkeypatch):
    """Master/Backup always first, then the systems in the order of the widgets (also in what the others get)."""
    monkeypatch.setattr(n8feed, "fetch", fake_system(n8feed.summary("hblink4", "x", "1")))
    client.A.ctx.settings.update({"cluster.role": "master", "cluster.peer_url": "https://frn-backup.example.org"}, "t")
    a = client.post("/api/admin/portal/widgets", json={"kind": "hblink4", "url": "https://dmr.example.org", "key": KEY, "title": "DMR"}, headers=H).json()["widget"]
    b = client.post("/api/admin/portal/widgets", json={"kind": "crosslink", "url": "https://x.example.org", "key": KEY, "title": "XL"}, headers=H).json()["widget"]
    labels = lambda: [x["label"] for x in client.get("/api/links").json()["links"]][:3]  # noqa: E731
    assert labels() == ["FRN Backup", "DMR", "XL"]
    ids = [w["id"] for w in client.get("/api/admin/portal/widgets").json()["widgets"]]
    ids.remove(b["id"]); ids.insert(0, b["id"])
    client.post("/api/admin/portal/widgets/order", json={"ids": ids}, headers=H)
    assert labels() == ["FRN Backup", "XL", "DMR"]
    sent = widgets.network(client.A.ctx.db, client.A._portal_self(), a["id"])
    assert [x["title"] for x in sent][1:] == ["FRN Backup", "XL"] and sent[0]["system"] == "frn"


def test_groupware_is_a_remote_system():
    """✉️ 2.80: die ausgekoppelte N8M-Groupware liefert ihre Live-Box wie die anderen N8-Systeme (nicht nur im LAN)."""
    from frnadn import n8feed, widgets
    assert "groupware" in widgets.REMOTE and "groupware" not in widgets.LOCAL_ONLY
    assert "groupware" in n8feed.SYSTEMS and n8feed.NET_ICONS["groupware"] == "✉️"
    assert n8feed.links_from({"links": [{"system": "groupware", "title": "Mail", "url": "https://mail.example.org"}]})[0]["system"] == "groupware"
