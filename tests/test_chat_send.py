"""💬 2.37: admins write in the room chat (small FRN client) and the planned clean-up of the chat history."""
import asyncio
import time

import pytest
from fastapi.testclient import TestClient

from frnadn.frn.chatclient import ChatError, ChatSender, clean_text

H = {"X-N8": "1"}


class FakeSettings:
    def __init__(self, **kw):
        self.v = {"chat.send_enabled": True, "chat.email": "chat@example.org", "chat.password": "geheim", "chat.callsign": "dl1chat",
                  "chat.name": "Dashboard", "chat.sign": True, "chat.stay_min": 10, "frn.port": 0, **kw}

    def all(self):
        return dict(self.v)

    def get(self, k):
        return self.v.get(k)


def test_clean_text():
    assert clean_text("Hallo\n<b>Runde</b>\x07") == "Hallo ‹b›Runde‹/b›"
    assert len(clean_text("x" * 1000)) == 400


def test_sender_logs_in_and_writes():
    async def run():
        got, logins = [], []

        async def handle(r, w):
            line = (await r.readline()).decode()
            logins.append(line)
            w.write(b"2014003\r\n")
            al = "WRONG" if "<PW>falsch</PW>" in line else "OK"
            w.write(f"<MT></MT><SV>2014003</SV><AL>{al}</AL><BN></BN><BP></BP>\r\n".encode())
            await w.drain()
            while True:
                x = await r.readline()
                if not x:
                    break
                if not x.startswith(b"P"):
                    got.append(x.decode().strip())
        srv = await asyncio.start_server(handle, "127.0.0.1", 0)
        port = srv.sockets[0].getsockname()[1]
        s = FakeSettings(**{"frn.port": port})
        cs = ChatSender(s)
        r = await cs.send("Nachtschicht", "Hallo <Runde>", "chef")
        await cs.send("Nachtschicht", "zweite", "chef")
        await asyncio.sleep(0.3)
        assert r["callsign"] == "DL1CHAT" and r["text"] == "[chef] Hallo ‹Runde›"
        assert "<EA>chat@example.org</EA>" in logins[0] and "<ON>DL1CHAT, Dashboard</ON>" in logins[0] and "<NT>Nachtschicht</NT>" in logins[0]
        assert len(logins) == 1                                      # stays in the room for the second message
        assert got == ["RX0", "TM:<ID></ID><MS>[chef] Hallo ‹Runde›</MS>", "TM:<ID></ID><MS>[chef] zweite</MS>"]
        assert cs.state()["rooms_state"][0]["sent"] == 2
        s.v["chat.stay_min"] = 1
        cs.conns["Nachtschicht"].last -= 120
        await cs.tidy()
        assert not cs.conns
        s.v["chat.password"] = "falsch"
        with pytest.raises(ChatError, match="wrong e-mail or password"):
            await cs.send("World", "x", "chef")
        s.v["chat.email"] = ""
        with pytest.raises(ChatError, match="not set up"):
            await cs.send("World", "x", "chef")
        srv.close()
    asyncio.run(run())


@pytest.fixture
def client(app_mod):
    app_mod.ctx.auth.set_superadmin("chef", "chef-passwort-1")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        c.post("/api/auth/login", json={"username": "chef", "password": "chef-passwort-1"}, headers=H)
        yield c


def test_schedule():
    import datetime as dt
    from frnadn import app as A
    now = dt.datetime(2026, 11, 29, 10, 0).timestamp()                 # Sunday
    s = {"chat.clean_mode": "daily", "chat.clean_time": "04:00"}
    r = A.chat_schedule(s, now)
    assert dt.datetime.fromtimestamp(r["last"]) == dt.datetime(2026, 11, 29, 4, 0) and dt.datetime.fromtimestamp(r["next"]) == dt.datetime(2026, 11, 30, 4, 0)
    r = A.chat_schedule({**s, "chat.clean_mode": "weekly", "chat.clean_weekday": "1"}, now)
    assert dt.datetime.fromtimestamp(r["last"]) == dt.datetime(2026, 11, 23, 4, 0) and dt.datetime.fromtimestamp(r["next"]) == dt.datetime(2026, 11, 30, 4, 0)
    r = A.chat_schedule({**s, "chat.clean_mode": "monthly"}, now)
    assert dt.datetime.fromtimestamp(r["last"]) == dt.datetime(2026, 11, 1, 4, 0) and dt.datetime.fromtimestamp(r["next"]) == dt.datetime(2026, 12, 1, 4, 0)
    assert A.chat_schedule({"chat.clean_mode": "days"}, now) == {"last": None, "next": None}


def test_chat_api_write_delete_clean(client):
    A = client.A
    A.ctx.settings.update({"dashboard.chat": "admin", "chat.callsign": "DL1CHAT", "chat.email": "c@example.org", "chat.password": "pw"}, "t")
    room = A.ctx.store.rooms()[-1]["name"]
    st = client.get("/api/admin/chat").json()
    assert st["configured"] and room in st["rooms"] and st["clean"]["mode"] == "days"
    assert client.post("/api/admin/chat/send", json={"room": "gibtsnicht", "text": "x"}, headers=H).status_code == 400
    r = client.post("/api/admin/chat/send", json={"room": room, "text": "Hallo Runde"}, headers=H).json()     # demo: straight in
    assert r["ok"] and r["text"] == "[chef] Hallo Runde"
    e = client.get("/api/chat").json()["entries"][0]
    assert e["callsign"] == "DL1CHAT" and e["text"] == "[chef] Hallo Runde"
    assert client.delete(f"/api/admin/chat/{e['id']}", headers=H).json()["ok"]
    assert not client.get("/api/chat").json()["entries"]
    for t in ("a", "b"):
        client.post("/api/admin/chat/send", json={"room": room, "text": t}, headers=H)
    A.ctx.db.x("UPDATE chat SET ts = ts - 7200 WHERE text LIKE '%a'")
    assert client.post("/api/admin/chat/clear", json={"room": room, "keep_h": 1}, headers=H).json()["deleted"] == 1
    assert client.post("/api/admin/chat/clear", json={}, headers=H).json()["deleted"] == 1
    # planned clean-up: not when the plan is switched on, but at the next due time
    client.post("/api/admin/chat/send", json={"room": room, "text": "c"}, headers=H)
    A.ctx.settings.update({"chat.clean_mode": "daily", "chat.clean_time": "04:00"}, "t")
    asyncio.run(A.chat_scheduled())
    assert A.ctx.db.q("SELECT COUNT(*) AS n FROM chat")[0]["n"] == 1
    A.ctx.db.kv_set("chat.cleaned_at", str(time.time() - 3 * 86400))
    asyncio.run(A.chat_scheduled())
    assert A.ctx.db.q("SELECT COUNT(*) AS n FROM chat")[0]["n"] == 0
    assert {"chat_sent", "chat_deleted", "chat_cleaned"} <= {x["action"] for x in A.ctx.auth.audit_log()}
    # plain users neither write nor delete
    chef = [u for u in A.ctx.auth.users() if u["username"] == "chef"][0]
    A.ctx.auth.create(chef, "leser", "leser-passwort-1", "user")
    client.post("/api/auth/logout", json={}, headers=H)
    client.post("/api/auth/login", json={"username": "leser", "password": "leser-passwort-1"}, headers=H)
    assert client.post("/api/admin/chat/send", json={"room": room, "text": "x"}, headers=H).status_code == 403
