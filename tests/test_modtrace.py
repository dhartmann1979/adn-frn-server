"""2.74: moderation requests are traced with the server lines after them (why was the sender disconnected?)."""
import pytest
from fastapi.testclient import TestClient

from tests.test_n8hello import LOG


@pytest.fixture
def srv(app_mod):
    with TestClient(app_mod.app, base_url="https://testserver") as c:
        app_mod.ctx.server.feed_main(LOG.splitlines())
        c.A = app_mod
        yield c


def test_disconnect_after_mute_is_explained(srv):
    s = srv.A.ctx.server
    s.feed_main([
        "2026-11-29 16:03:00,000 INFO  - {Test [DL1AAA, Anke]}: MCRequest [id=~c999~]",
        "2026-11-29 16:03:00,010 ERROR - {Test [DL1AAA, Anke]}: main loop, Exception msg='Cannot invoke \"String.equalsIgnoreCase(String)\" because \"clientId\" is null'",
        "2026-11-29 16:03:00,020 INFO  - {Test [DL1AAA, Anke]}: >>> CLIENT DISCONNECT <<<",
        "2026-11-29 16:03:10,000 INFO  - socket connect from ip 127.0.0.1",
    ])
    t = s.moderation_trace()[0]
    assert t["cmd"] == "MC" and t["target"] == "~c999~" and not t["target_id_known"]
    assert t["disconnected"] and "clientId" in t["verdict"]
    assert len(t["lines"]) == 2                                             # the line after 6 s closes the trace
    assert any("Moderation MC von DL1AAA, Anke" in e["text"] for e in srv.A.ctx.live.events)


def test_known_target_and_quiet_server(srv):
    s = srv.A.ctx.server
    s.feed_main(["2026-11-29 16:04:00,000 INFO  - {Test [DL1AAA, Anke]}: MCRequest [id=~C001~]",
                 "2026-11-29 16:04:09,000 INFO  - socket connect from ip 127.0.0.1"])
    t = s.moderation_trace()[0]
    assert t["target_id_known"] and t["target_station"] == "DL2BBB, Bernd" and t["sender_access"] == "OWNER"
    assert t["verdict"] == "Keine Auffälligkeit im Server-Log" and not t["disconnected"]
    assert srv.get("/api/admin/moderation").status_code in (401, 403)       # admins only
