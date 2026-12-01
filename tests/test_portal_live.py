"""⚡ 2.59: the widgets of the portal page live – pushed as Server-Sent Events, only the sections that changed (portalpush.py)."""
import asyncio
import json
import time

import pytest
from fastapi.testclient import TestClient

from frnadn import portalpush

H = {"X-N8": "1"}


def test_hub_sends_only_changed_sections_and_filters_per_page():
    state = {"live": {"online": 1}, "today": {"talks": 3}, "graph": {"minutes": [1]}, "widgets": [{"id": 1}], "side": "right"}

    async def build():
        return json.loads(json.dumps(state))

    async def run():
        hub = portalpush.Hub(build)
        pub = hub.open("1.2.3.4", True, True)
        hidden = hub.open("5.6.7.8", False, False)          # portal.show_live / show_stats not for this page
        first = await hub.update()
        assert set(first) == {"live", "today", "graph", "widgets", "side"}
        assert set(pub.queue.get_nowait()) == {"live", "today", "graph", "widgets", "side"}
        assert set(hidden.queue.get_nowait()) == {"widgets", "side"}
        assert await hub.update() == {}                     # nothing changed – nothing is sent
        assert pub.queue.empty() and hidden.queue.empty()
        state["live"]["online"] = 2
        assert await hub.update() == {"live": {"online": 2}}
        assert pub.queue.get_nowait() == {"live": {"online": 2}}
        assert hidden.queue.empty()                         # the live section is not for this page
        hub.close(pub), hub.close(hidden)
        assert not hub.streams

    asyncio.run(run())


def test_hub_limits_and_slow_page_gets_resync():
    async def build():
        return {"widgets": [], "side": "right"}

    async def run():
        hub = portalpush.Hub(build)
        for _ in range(portalpush.PER_IP):
            hub.open("9.9.9.9", True, True)
        assert not hub.can_open("9.9.9.9") and hub.can_open("8.8.8.8")
        s = hub.streams[0]
        for n in range(40):                                 # a page that does not read
            s.offer({"widgets": [n]})
        assert s.queue.qsize() == 1 and s.queue.get_nowait() == {"resync": True}
        for x in list(hub.streams):
            hub.close(x)

    asyncio.run(run())


def test_stream_body_starts_with_everything_then_changes():
    state = {"widgets": [1], "side": "left", "live": {"online": 0}}

    async def build():
        return dict(state)

    async def run():
        hub = portalpush.Hub(build)
        s = hub.open("1.1.1.1", False, True)
        gen = portalpush.events(hub, s)
        assert (await gen.__anext__()).startswith("retry:")
        first = await gen.__anext__()
        assert first.startswith("event: side\n") and '"full":true' in first and '"live"' not in first
        state["widgets"] = [1, 2]
        await hub.update()
        msg = await gen.__anext__()
        assert json.loads(msg.split("data: ", 1)[1]) == {"widgets": [1, 2]}
        await gen.aclose()
        assert s not in hub.streams                         # closed page: the hub forgets it

    asyncio.run(run())


@pytest.fixture
def client(app_mod):
    app_mod.ctx.settings.update({"portal.enabled": True, "dashboard.public": True, "portal.show_live": True, "portal.show_stats": True}, "test")
    with TestClient(app_mod.app) as c:
        c.A = app_mod
        yield c


def test_portal_live_once_and_frn_box(client):
    d = client.get("/api/portal/live?once=1").json()
    assert d["full"] and d["poll"] == 15
    assert {"live", "today", "graph", "widgets", "side"} <= set(d)
    assert len(d["graph"]["minutes"]) == len(d["graph"]["buckets"]) == len(d["graph"]["online"]) == 24
    assert "last_heard" in d["live"] and isinstance(d["live"]["rooms"], list)
    assert d["widgets"][0]["kind"] == "frn"
    p = client.get("/api/portal").json()                    # the page loads the same data
    assert p["graph"]["buckets"] == d["graph"]["buckets"] and p["widgets"] == d["widgets"]


def test_portal_live_hides_live_data_when_not_public(client):
    client.A.ctx.settings.update({"dashboard.public": False}, "test")
    d = client.get("/api/portal/live?once=1").json()
    assert "live" not in d and "today" not in d and "graph" not in d and "widgets" in d


def test_last_heard_on_the_frn_box(client):
    A = client.A
    A.ctx.live.last_heard.appendleft({"id": 1, "ts": time.time() - 30, "room": "Lobby", "callsign": "DL0DEMO", "name": "Demo",
                                      "duration": 12.34})
    lh = client.get("/api/portal/live?once=1").json()["live"]["last_heard"]
    assert lh[0] == {"call": "DL0DEMO", "name": "Demo", "where": "Lobby", "ts": pytest.approx(time.time() - 30, abs=5), "duration": 12.3}


def test_portal_live_switched_off(client):
    client.A.ctx.settings.update({"portal.enabled": False}, "test")
    assert client.get("/api/portal/live?once=1").status_code == 404
