"""2.61: 🔀 the backup in standby passes FRN stations on to the master – only the FRN port, ends at once on take-over."""
import asyncio
import socket
import time

from fastapi.testclient import TestClient

from frnadn import frnforward
from frnadn.settings import BY_KEY
from tests.conftest import free_port

H = {"X-N8": "1"}


async def _echo_server():
    """Stands in for the FRN server of the master: answers every line with 'MASTER:' + line."""
    async def handle(r, w):
        try:
            while True:
                line = await r.readline()
                if not line:
                    break
                w.write(b"MASTER:" + line)
                await w.drain()
        finally:
            w.close()
    srv = await asyncio.start_server(handle, "127.0.0.1", 0)
    return srv, srv.sockets[0].getsockname()[1]


async def _talk(port, text=b"CT:FRN-Client\n"):
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(text)
    await w.drain()
    ans = await asyncio.wait_for(r.readline(), 5)
    return r, w, ans


def _port_free(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("0.0.0.0", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def test_forwarder_passes_bytes_and_stops():
    async def run():
        srv, tport = await _echo_server()
        fw = frnforward.Forwarder()
        listen = free_port()
        st = await fw.start(listen, "127.0.0.1", tport)
        assert st["running"] and st["port"] == listen and st["target"] == f"127.0.0.1:{tport}" and not st["error"]
        r, w, ans = await _talk(listen)
        assert ans == b"MASTER:CT:FRN-Client\n"                       # byte for byte to the master and back
        w.write(b"TX0\n")
        await w.drain()
        assert await asyncio.wait_for(r.readline(), 5) == b"MASTER:TX0\n"
        st = fw.status()
        assert st["active"] == 1 and st["total"] == 1 and st["connections"][0]["ip"] == "127.0.0.1"
        assert st["bytes_in"] == len(b"CT:FRN-Client\nTX0\n") and st["recent"][0]["ok"]
        assert (await fw.start(listen, "127.0.0.1", tport))["running"]          # idempotent
        n = await fw.stop("take-over")
        assert n == 1 and not fw.running
        assert await asyncio.wait_for(r.read(), 5) == b""                       # station cut off → it reconnects
        assert _port_free(listen)                                               # the own FRN server can bind now
        assert fw.status()["active"] == 0 and await fw.stop() == 0
        w.close()
        srv.close()
    asyncio.run(run())


def test_forwarder_master_away_and_busy_port():
    async def run():
        fw = frnforward.Forwarder()
        listen, dead = free_port(), free_port()
        await fw.start(listen, "127.0.0.1", dead)
        r, w = await asyncio.open_connection("127.0.0.1", listen)
        assert await asyncio.wait_for(r.read(), 15) == b""                     # master not there: closed at once
        st = fw.status()
        assert st["failed"] == 1 and "not reachable" in st["error"] and st["recent"][0]["ok"] is False
        w.close()
        await fw.stop()
        busy = free_port()
        blocker = socket.socket()
        blocker.bind(("0.0.0.0", busy))
        blocker.listen(1)
        try:
            st = await frnforward.Forwarder().start(busy, "127.0.0.1", dead)
            assert not st["running"] and "busy" in st["error"]                 # e.g. own FRN server still up
        finally:
            blocker.close()
    asyncio.run(run())


def test_forwarder_limits_per_ip(monkeypatch):
    monkeypatch.setattr(frnforward, "MAX_PER_IP", 2)

    async def run():
        srv, tport = await _echo_server()
        fw = frnforward.Forwarder()
        listen = free_port()
        await fw.start(listen, "127.0.0.1", tport)
        a = await _talk(listen)
        b = await _talk(listen)
        r, w = await asyncio.open_connection("127.0.0.1", listen)
        assert await asyncio.wait_for(r.read(), 5) == b""                      # third one from the same IP: refused
        assert fw.status()["active"] == 2 and fw.status()["failed"] == 1
        for x in (a, b):
            x[1].close()
        w.close()
        await fw.stop()
        srv.close()
    asyncio.run(run())


def test_check_target_prevents_loops():
    assert frnforward.check_target("", 10024, 10024)[1].startswith("no target")
    assert "not valid" in frnforward.check_target("frn.example.org", 0, 10024)[1]
    ips, err = frnforward.check_target("127.0.0.1", 10024, 10024)
    assert "loop" in err                                                      # to itself
    assert frnforward.check_target("127.0.0.1", 10025, 10024) == ({"127.0.0.1"}, "")   # other port: fine
    assert "loop" in frnforward.check_target("192.0.2.7", 10024, 10024, ["192.0.2.7"])[1]  # = own frn.address
    assert frnforward.check_target("192.0.2.7", 10024, 10024, ["192.0.2.8"]) == ({"192.0.2.7"}, "")
    assert "cannot be resolved" in frnforward.check_target("nix.invalid", 10024, 10024)[1]


def test_target_defaults(app_mod):
    A = app_mod
    A.ctx.settings.update({"cluster.role": "backup", "cluster.peer_url": "https://frn.example.org", "frn.port": 10030}, "t")
    assert A.forward_target() == ("frn.example.org", 10030)                  # nothing known: host of the partner, own port
    A._cluster_set("cluster.peer_account", {"host": "frn-master.example.org", "frn_port": 10024})
    assert A.forward_target() == ("frn-master.example.org", 10024)           # what the master reports
    A.ctx.settings.update({"cluster.frn_forward_host": "203.0.113.5", "cluster.frn_forward_port": 10099}, "t")
    assert A.forward_target() == ("203.0.113.5", 10099)                      # own setting wins
    assert A.cluster.kv_mode("cluster.peer_account") == A.cluster.LOCAL
    for k in ("cluster.standby_frn_forward", "cluster.frn_forward_host", "cluster.frn_forward_port"):
        assert k in BY_KEY and k.startswith(A.cluster.LOCAL_PREFIXES)      # every server its own – never synced


def test_standby_forwards_and_take_over_frees_the_port(app_mod, monkeypatch):
    A = app_mod
    listen = A.ctx.settings.get("frn.port")
    hello = {"ok": True, "frn": {"running": True, "since": time.time() - 600}, "mail": {"enabled": False}}

    def fake_call(url, path, key, method, data, timeout):
        if hello.get("raise"):
            raise A.cluster.ClusterError("timeout")
        return hello
    monkeypatch.setattr(A.cluster, "call", fake_call)
    ctl, running = [], {"on": True}

    async def control(action):
        ctl.append(action)
        running["on"] = action != "stop"
        return {"rc": 0, "out": ""}
    monkeypatch.setattr(A.ctx.java, "control", control)
    monkeypatch.setattr(A, "_frn_running", lambda: running["on"])

    async def run():
        srv, tport = await _echo_server()
        A.ctx.settings.update({"cluster.role": "backup", "cluster.peer_url": "https://frn.example.org", "cluster.key": "k" * 32,
                               "cluster.frn_forward_host": "127.0.0.1", "cluster.frn_forward_port": tport}, "t")
        st = await A.standby_check("test")
        assert st["mode"] == "standby" and ctl == ["stop"]
        assert A.ctx.forward.running and any("forwarding to the master on" in d for d in st["done"])
        _r, w, ans = await _talk(listen)
        assert ans == b"MASTER:CT:FRN-Client\n"                               # stray station lands on the master
        assert A._forward_brief()["active"] == 1
        st = await A.standby_check("test")                                    # next minute: stays as it is
        assert A.ctx.forward.running and ctl == ["stop"]
        # switched off in the settings → port free at the next check, FRN server stays off
        A.ctx.settings.update({"cluster.standby_frn_forward": False}, "t")
        await A.standby_check("test")
        assert not A.ctx.forward.running and _port_free(listen)
        A.ctx.settings.update({"cluster.standby_frn_forward": True}, "t")
        await A.standby_check("test")
        assert A.ctx.forward.running
        # master away 3 minutes → the forwarding ends first, then the own FRN server starts
        hello["raise"] = True
        for _ in range(3):
            st = await A.standby_check("test")
        assert st["mode"] == "active" and not A.ctx.forward.running and ctl[-1] == "start"
        assert any("forwarding to the master ended" in d for d in st["done"])
        assert _port_free(listen)
        w.close()
        srv.close()
    asyncio.run(run())


def test_frn_start_always_frees_the_port(app_mod):
    """Every start of the FRN server (button, restore, update …) releases the port before – never two on one port."""
    A = app_mod
    listen = A.ctx.settings.get("frn.port")

    async def run():
        srv, tport = await _echo_server()
        await A.ctx.forward.start(listen, "127.0.0.1", tport)
        assert A.ctx.forward.running
        r = await A.ctx.java.control("start")                                 # demo: no Java, but the hook runs
        assert r["rc"] == 0 and not A.ctx.forward.running and _port_free(listen)
        srv.close()
    asyncio.run(run())


def test_forward_status_api_and_hello(app_mod, monkeypatch):
    A = app_mod
    A.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    A.ctx.settings.update({"cluster.role": "backup", "cluster.peer_url": "https://frn.example.org", "cluster.key": "k" * 32,
                           "cluster.frn_forward_host": "198.51.100.4"}, "t")
    monkeypatch.setattr(A.cluster, "call", lambda *a, **k: (_ for _ in ()).throw(A.cluster.ClusterError("timeout")))
    with TestClient(A.app) as c:
        assert c.get("/api/admin/cluster/forward").status_code in (401, 403)
        assert c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H).status_code == 200
        d = c.get("/api/admin/cluster/forward").json()
        assert d["on"] is True and d["running"] is False and d["target_host"] == "198.51.100.4"
        assert d["target_port"] == A.ctx.settings.get("frn.port") and d["wanted"] is False
        s = c.get("/api/admin/cluster").json()["standby"]["forward"]
        assert s["on"] and s["target"] == f"198.51.100.4:{A.ctx.settings.get('frn.port')}" and s["running"] is False
