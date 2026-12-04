"""2.46: N8-Client stations make themselves known (POST /api/n8/hello), roles from the server response."""
import pytest
from fastapi.testclient import TestClient

from frnadn import n8hello
from frnadn.frn.logwatch import app_public, role_of

H = {"X-N8": "1"}

LOG = """2026-11-29 16:01:18,252 INFO  - socket connect from ip 127.0.0.1
2026-11-29 16:01:18,257 INFO  - CTRequest [version=2014003, email_address=a@example.org, password=********, operator_name=DL1AAA, Anke, client_type=2, band_channel=PC Only, description=N8, country=Germany, city=Minden, network=Test]
2026-11-29 16:01:18,363 INFO  - {Test [DL1AAA, Anke]}: server response: AL=OWNER, NT=Test, ID=~bf8d~, MT=
2026-11-29 16:01:18,365 INFO  - {Test [DL1AAA, Anke]}: >>> CLIENT CONNECT <<<
2026-11-29 16:01:19,252 INFO  - socket connect from ip 198.51.100.7
2026-11-29 16:01:19,257 INFO  - CTRequest [version=2014003, email_address=b@example.org, password=********, operator_name=DL2BBB, Bernd, client_type=2, band_channel=PC Only, description=, country=Germany, city=Bonn, network=Test]
2026-11-29 16:01:19,363 INFO  - {Test [DL2BBB, Bernd]}: server response: AL=ADMIN, NT=Test, ID=~c001~, MT=
2026-11-29 16:01:19,365 INFO  - {Test [DL2BBB, Bernd]}: >>> CLIENT CONNECT <<<
"""


def hello(**kw):
    b = {"callsign": "DL1AAA", "id": "~bf8d~", "room": "Test", "name": "N8-Client", "version": "1.22.0", "os": "android", "mode": "client"}
    b.update(kw)
    return b


def test_roles_and_public_view():
    assert [role_of(x) for x in ("OWNER", "NETOWNER", "ADMIN", "OK", "", None)] == ["owner", "netowner", "admin", "", "", ""]
    assert app_public({}) is None
    assert app_public({"name": "N8-Client", "version": "1", "os": "ios", "mode": "client", "ts": 5}) == \
        {"name": "N8-Client", "version": "1", "os": "ios", "mode": "client"}


def test_same_origin():
    assert n8hello.same_origin("203.0.113.5", "203.0.113.5")
    assert not n8hello.same_origin("203.0.113.5", "203.0.113.6")
    assert n8hello.same_origin("203.0.113.5", "2001:db8::1")          # dual stack: not comparable
    assert n8hello.same_origin("203.0.113.5", "::ffff:203.0.113.5")   # IPv4-mapped
    assert n8hello.same_origin("203.0.113.5", "127.0.0.1")            # local proxy without forwarded address
    assert n8hello.same_origin("", "203.0.113.6")


@pytest.fixture
def client(app_mod):
    with TestClient(app_mod.app, base_url="https://testserver") as c:       # 🔒 2.72: hellos only over HTTPS
        app_mod.ctx.server.feed_main(LOG.splitlines())
        c.A = app_mod
        yield c


def test_hello_marks_station_and_returns_roles(client):
    r = client.post("/api/n8/hello", json=hello(), headers=H)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["role"] == "owner" and d["room"] == "Test"
    st = {s["callsign"]: s for s in d["stations"]}
    assert st["DL1AAA"]["app"]["version"] == "1.22.0" and st["DL1AAA"]["id"] == "~bf8d~"
    assert st["DL2BBB"] == {"id": "~c001~", "callsign": "DL2BBB", "role": "admin", "pending": False, "app": None}
    # live list and station window
    client.A.ctx.settings.update({"dashboard.public": True}, "test")
    live = client.get("/api/live").json()
    c = next(c for r in live["rooms"] for c in r["clients"] if c["callsign"] == "DL1AAA")
    assert c["role"] == "owner" and c["app"]["os"] == "android"
    s = client.get("/api/station/DL1AAA").json()
    assert s["station"]["role"] == "owner" and s["station"]["app"]["name"] == "N8-Client" and s["station"]["app_ts"] > 0
    assert s["online"][0]["app"]["version"] == "1.22.0"
    dirs = {x["callsign"]: x for x in client.get("/api/stations").json()["stations"]}
    assert dirs["DL1AAA"]["app"]["version"] == "1.22.0" and dirs["DL2BBB"]["app"] is None and dirs["DL2BBB"]["role"] == "admin"
    assert any("uses N8-Client 1.22.0" in e["text"] for e in client.A.ctx.live.events)


def test_hello_is_checked(client):
    assert client.post("/api/n8/hello", json=hello()).status_code == 403                                  # X-N8 header
    assert client.post("/api/n8/hello", json=hello(id="~ffff~"), headers=H).status_code == 404            # wrong ID
    # 2.47.1: a client that names another room is still found in the room it is online in
    r = client.post("/api/n8/hello", json=hello(room="Nachtschicht Ü"), headers=H)
    assert r.status_code == 200 and r.json()["room"] == "Test"
    assert client.post("/api/n8/hello", json=hello(id="bf8d", callsign="dl1aaa"), headers=H).status_code == 200   # ID without ~
    assert client.post("/api/n8/hello", json=hello(callsign="DL9ZZZ"), headers=H).status_code == 404
    assert client.post("/api/n8/hello", json=hello(version="1.0; rm -rf"), headers=H).status_code == 400
    assert client.post("/api/n8/hello", json=hello(name="Other"), headers=H).status_code == 400
    assert client.post("/api/n8/hello", json=hello(callsign=""), headers=H).status_code == 400
    # FRN connection from 198.51.100.7, HTTP request from the test client: not comparable (loopback) → accepted
    assert client.post("/api/n8/hello", json=hello(callsign="DL2BBB", id="~c001~"), headers=H).status_code == 200


def test_hello_wrong_address_and_rate_limit(app_mod):
    app_mod.ctx.server.feed_main(LOG.splitlines())
    h = n8hello.Hello(app_mod.ctx.live)
    # 2.47.1: the ID of the login is the proof – another address (proxy, IPv6, mobile network) does not matter
    assert h.hello(hello(callsign="DL2BBB", id="~c001~"), "198.51.100.8")["ok"]
    # a station whose ID the portal does not know is compared by address
    c = next(x for x in app_mod.ctx.server.rooms["Test"].clients if x.callsign == "DL2BBB")
    c.cid = ""
    with pytest.raises(n8hello.HelloError) as e:
        h.hello(hello(callsign="DL2BBB", id="~c001~"), "198.51.100.8")
    assert e.value.status == 403
    assert h.hello(hello(callsign="DL2BBB", id="~c001~"), "198.51.100.7")["ok"]
    assert [x["status"] for x in h.recent()[:3]] == [200, 403, 200]
    assert any("not recognised (403" in e["text"] for e in app_mod.ctx.live.events)
    for _ in range(n8hello.PER_MINUTE):
        h.hello(hello(), "198.51.100.9")
    with pytest.raises(n8hello.HelloError) as e:
        h.hello(hello(), "198.51.100.9")
    assert e.value.status == 429


STALE = """2026-11-29 16:05:00,000 INFO  - socket connect from ip 203.0.113.50
2026-11-29 16:05:30,000 INFO  - socket connect from ip 127.0.0.1
2026-11-29 16:06:00,000 INFO  - socket connect from ip 203.0.113.51
2026-11-29 16:06:10,000 INFO  - socket connect from ip 198.51.100.20
2026-11-29 16:06:10,100 INFO  - CTRequest [version=2014003, email_address=d@example.org, password=********, operator_name=DL4DDD, Dora, client_type=2, band_channel=PC Only, description=, country=Germany, city=Kiel, network=Test]
2026-11-29 16:06:10,200 INFO  - {Test [DL4DDD, Dora]}: server response: AL=OK, NT=Test, ID=~d004~, MT=
2026-11-29 16:06:10,300 INFO  - {Test [DL4DDD, Dora]}: >>> CLIENT CONNECT <<<
2026-11-29 16:07:10,100 INFO  - CTRequest [version=2014003, email_address=e@example.org, password=********, operator_name=DL5EEE, Emil, client_type=2, band_channel=PC Only, description=, country=Germany, city=Ulm, network=Test]
2026-11-29 16:07:10,300 INFO  - {Test [DL5EEE, Emil]}: >>> CLIENT CONNECT <<<
"""


def test_peer_is_the_latest_connect(app_mod):
    """2.47.1: connections that never log in (keep-alive, scanners) no longer shift the addresses of later stations."""
    srv = app_mod.ctx.server
    srv.feed_main(STALE.splitlines())
    peers = {x.callsign: x.peer for x in srv.rooms["Test"].clients}
    assert peers["DL4DDD"] == "198.51.100.20" and peers["DL5EEE"] == ""


def test_probe_admin_log_and_redirect(client):
    r = client.get("/api/n8/hello")
    assert r.status_code == 200 and r.json()["n8hello"] == 1
    assert client.get("/api/admin/n8hello").status_code in (401, 403)
    from starlette.testclient import TestClient as TC
    from frnadn.tls import build_http_app

    class CM:
        def https_url(self, path, host=""):
            return "https://portal.example.org" + path
    http = TC(build_http_app(CM()))
    assert http.post("/api/n8/hello", json={}, follow_redirects=False).status_code == 308
    assert http.get("/", follow_redirects=False).status_code == 301
    assert n8hello.norm_id(" ~BF8D~ ") == "bf8d"


ACL = """2026-11-29 16:02:00,000 INFO  - socket connect from ip 198.51.100.8
2026-11-29 16:02:00,100 INFO  - CTRequest [version=2014003, email_address=c@example.org, password=********, operator_name=DL3CCC, Carla, client_type=2, band_channel=PC Only, description=, country=Germany, city=Köln, network=Test]
2026-11-29 16:02:00,200 INFO  - {Test [DL3CCC, Carla]}: server response: AL=OK, NT=Test, ID=~c002~, MT=
2026-11-29 16:02:00,300 INFO  - {Test [DL3CCC, Carla]}: >>> CLIENT CONNECT <<<
2026-11-29 16:02:05,000 INFO  - {Test [DL2BBB, Bernd]}: AARequest [id=~c002~]
"""


def test_admin_rights_show_at_once(client):
    """2.47: AA/DA of the server owner change the role right away (the FRN server tells the station only at the next login)."""
    srv = client.A.ctx.server
    roles = lambda: {s["callsign"]: s["role"] for s in client.post("/api/n8/hello", json=hello(), headers=H).json()["stations"]}
    srv.feed_main(ACL.splitlines())        # 2.75: an admin (DL2BBB) may grant admin rights too
    assert roles()["DL3CCC"] == "admin"
    srv.feed_main(["2026-11-29 16:02:06,000 INFO  - {Test [DL1AAA, Anke]}: AARequest [id=~c002~]"])
    assert roles()["DL3CCC"] == "admin"
    dirs = {x["callsign"]: x for x in client.get("/api/stations").json()["stations"]}
    assert dirs["DL3CCC"]["role"] == "admin"
    assert any("DL3CCC (Carla) is admin now in Test" in e["text"] for e in client.A.ctx.live.events)
    srv.feed_main(["2026-11-29 16:02:07,000 INFO  - {Test [DL1AAA, Anke]}: DARequest [id=~c002~]"])
    assert roles()["DL3CCC"] == ""
    srv.feed_main(["2026-11-29 16:02:08,000 INFO  - {Test [DL2BBB, Bernd]}: MCRequest [id=~c002~]"])
    assert next(x for x in srv.rooms["Test"].clients if x.callsign == "DL3CCC").muted


def test_hello_only_over_https(client, app_mod):
    """🔒 2.72: the login ID is the proof – over plain HTTP the portal believes nothing and answers 426."""
    with TestClient(app_mod.app) as plain:                                   # http://testserver
        r = plain.post("/api/n8/hello", json=hello(), headers=H)
        assert r.status_code == 426 and "HTTPS" in r.json()["error"]
        # a made-up X-Forwarded-Proto from outside does not count (only a proxy on this computer may say so)
        assert plain.post("/api/n8/hello", json=hello(), headers={**H, "X-Forwarded-Proto": "https"}).status_code == 426
        assert plain.get("/api/n8/hello").json()["https"] is False
    assert client.get("/api/n8/hello").json()["https"] is True
    e = client.get("/api/admin/n8hello")
    assert e.status_code in (401, 403)                                       # admins only
    assert app_mod.ctx.n8hello.recent()[0]["status"] == 426
    assert app_mod.ctx.n8hello.recent()[0]["callsign"] == "DL1AAA"
    assert any("426" in x["text"] for x in app_mod.ctx.live.events)


ADMIN_XML = """<?xml version='1.0' encoding='utf-8'?>
<Admin>
  <Net>Test</Net>
  <Client>
    <ID>~c002~</ID>
    <EMailAddressEncrypted>xyz</EMailAddressEncrypted>
    <OperatorName>DL3CCC, Carla</OperatorName>
    <Admin>true</Admin>
  </Client>
</Admin>
"""


def test_rolebook_reads_server_files(tmp_path):
    """2.77: owner and room owner from server.properties, admins from AdminListNN.xml."""
    from frnadn.frn.roles import RoleBook
    (tmp_path / "acl").mkdir()
    (tmp_path / "server.properties").write_text("server_owner=Boss@example.org\nnet01=Test\nnet01_owner=r1@example.org, r2@example.org\n"
                                                "net02=N\\u00e4chte\n")
    (tmp_path / "acl" / "AdminList01.xml").write_text(ADMIN_XML)
    rb = RoleBook(tmp_path)
    assert rb.refresh() and not rb.refresh()                          # only read again when a file changed
    assert rb.role("Test", "OK", "", "boss@example.org", "DL0X") == "owner"
    assert rb.role("Test", "OK", "", "R2@example.org", "DL0X") == "netowner"
    assert rb.role("Nächte", "OK", "", "r2@example.org", "DL0X") == ""          # room owner only of his room
    assert rb.role("Test", "OK", "c002", "", "") == "admin"                     # by ID (~ and case do not matter)
    assert rb.role("Test", "OK", "~ffff~", "", "dl3ccc") == "admin"             # by callsign after a new login
    assert rb.role("Test", "ADMIN", "~c009~", "x@example.org", "DL9ZZZ") == ""  # AL of the login is outdated: list wins
    assert rb.role("Nächte", "ADMIN", "", "", "DL9ZZZ") == "admin"              # no admin list for the room: AL counts
    assert rb.role("Test", "OWNER", "", "", "") == "owner"


def test_admin_list_is_the_truth(client, tmp_path, monkeypatch):
    """2.77: badges follow the server's admin list – an AA the server does not write is taken back after the hold time."""
    from frnadn.frn import logwatch
    srv = client.A.ctx.server
    home = srv.roles.home
    (home / "acl").mkdir(parents=True, exist_ok=True)
    (home / "acl" / "AdminList07.xml").write_text(ADMIN_XML.replace("~c002~", "~zzzz~").replace("DL3CCC, Carla", "DL7XXX"))
    roles = lambda: {s["callsign"]: s["role"] for s in client.post("/api/n8/hello", json=hello(), headers=H).json()["stations"]}
    srv.apply_roles()
    assert roles()["DL2BBB"] == ""                     # AL=ADMIN at login, but no longer in the admin list
    srv.feed_main(ACL.splitlines()[:4])
    assert roles()["DL3CCC"] == ""
    srv.feed_main(["2026-11-29 16:02:06,000 INFO  - {Test [DL1AAA, Anke]}: AARequest [id=~c002~]"])
    st = {s["callsign"]: s for s in client.post("/api/n8/hello", json=hello(), headers=H).json()["stations"]}
    assert st["DL3CCC"]["role"] == "admin" and st["DL3CCC"]["pending"] is True     # shown at once, waiting for the list
    # the server does not write its list: after the hold time the badge goes back
    monkeypatch.setattr(logwatch.time, "time", lambda: 10 ** 10)
    srv.apply_roles()
    assert roles()["DL3CCC"] == ""
    assert any("nicht bestätigt" in e["text"] for e in client.A.ctx.live.events)
    # now the server writes the admin into its list → admin, confirmed
    monkeypatch.undo()
    srv.feed_main(["2026-11-29 16:02:09,000 INFO  - {Test [DL1AAA, Anke]}: AARequest [id=~c002~]"])
    (home / "acl" / "AdminList07.xml").write_text(ADMIN_XML)
    import os
    os.utime(home / "acl" / "AdminList07.xml", (1, 2))
    srv.apply_roles()
    st = {s["callsign"]: s for s in client.post("/api/n8/hello", json=hello(), headers=H).json()["stations"]}
    assert st["DL3CCC"]["role"] == "admin" and st["DL3CCC"]["pending"] is False
    info = client.A.ctx.server.roles_info()
    assert info["admin_lists"]["Test"] == ["DL3CCC"]


def test_portal_sets_room_admin_without_owner(client):
    """2.78: portal admins make a station admin of its room (and take it back) – no FRN owner needed, AdminListNN.xml
    is written by the portal, the badge shows at once and waits for the restart of the FRN server."""
    import xml.etree.ElementTree as ET
    A = client.A
    srv = A.ctx.server
    srv.feed_main(ACL.splitlines()[:4])                    # DL3CCC (AL=OK, ~c002~) joins room Test
    room = next(r for r in A.ctx.store.rooms() if r["name"] == "Test")
    path = srv.roles.home / "acl" / ("AdminList%02d.xml" % int(room["idx"]))
    # not logged in → no
    assert client.post("/api/admin/room-admin", json={"room": "Test", "id": "~c002~", "admin": True}, headers=H).status_code in (401, 403)
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    assert client.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H).status_code == 200
    r = client.post("/api/admin/room-admin", json={"room": "Test", "id": "~c002~", "admin": True}, headers=H)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["changed"] and d["role"] == "admin" and d["pending"] and d["restart_needed"]
    xml = ET.fromstring(path.read_bytes())
    entry = next(n for n in xml.iter("Client"))
    assert entry.findtext("ID") == "~c002~" and entry.findtext("Admin") == "true"
    assert entry.findtext("EMailAddressEncrypted") == "c@example.org" and entry.findtext("OperatorName") == "DL3CCC, Carla"
    st = {s["callsign"]: s for s in client.post("/api/n8/hello", json=hello(), headers=H).json()["stations"]}
    assert st["DL3CCC"]["role"] == "admin" and st["DL3CCC"]["pending"] is True
    srv.apply_roles()                                      # the 3-s check keeps it (the list says admin now)
    assert srv.find_client("Test", "~c002~").role == "admin"
    assert any("set in the portal" in e["text"] for e in A.ctx.live.events)
    # twice is fine, nothing changes
    assert client.post("/api/admin/room-admin", json={"room": "Test", "id": "~c002~", "admin": True}, headers=H).json()["changed"] is False
    # owner of the server: refused
    assert client.post("/api/admin/room-admin", json={"room": "Test", "id": "~bf8d~", "admin": True}, headers=H).status_code == 400
    # unknown station
    assert client.post("/api/admin/room-admin", json={"room": "Test", "id": "~ffff~", "admin": True}, headers=H).status_code == 404
    # take it away again
    d = client.post("/api/admin/room-admin", json={"room": "Test", "id": "~c002~", "admin": False}, headers=H).json()
    assert d["changed"] and d["role"] == "" and d["entries"] == []
    assert not list(ET.fromstring(path.read_bytes()).iter("Client"))
    # after the restart the station logs in again: a new entry without the waiting mark
    srv.feed_main(["2026-11-29 16:03:00,000 INFO  - {Test [DL3CCC, Carla]}: >>> CLIENT DISCONNECT <<<"])
    srv.feed_main(ACL.splitlines()[:4])
    assert srv.find_client("Test", "~c002~").pending is False
