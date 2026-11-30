from frnadn.frn.logwatch import LogWatch


def test_systemmanager_error_does_not_mark_listening_java_server_as_stopped():
    watch = LogWatch.__new__(LogWatch)
    watch.service = "active"
    watch.listen = ["10024"]
    watch.started = 123.0
    watch.error = "SystemManager: connection timed out"
    watch.version = "4.15.0 (1234)"
    watch.restarts = 0
    watch.rooms = {}

    state = watch.state()

    assert state["running"] is True
    assert state["service"] == "active"
    assert state["listen"] == ["10024"]
    assert state["warning"] == state["error"]


def test_java_server_without_listening_socket_is_not_reported_as_running():
    watch = LogWatch.__new__(LogWatch)
    watch.service = "active"
    watch.listen = []
    watch.started = None
    watch.error = ""
    watch.version = ""
    watch.restarts = 0
    watch.rooms = {}

    assert watch.state()["running"] is False


def test_port_listening_reads_kernel_table(tmp_path):
    from frnadn.frn.logwatch import port_listening
    head = "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
    (tmp_path / "tcp").write_text(head + "   0: 00000000:2728 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000 0 1\n"
                                  "   1: 0100007F:1F90 0100007F:2728 01 00000000:00000000 00:00000000 00000000  1000 0 2\n")
    assert port_listening(10024, tmp_path) is True          # 0x2728, LISTEN
    assert port_listening(8080, tmp_path) is False          # 0x1F90 only as an established connection
    assert port_listening(10025, tmp_path) is False


def test_dashboard_restart_after_log_rotation_still_sees_listening_server(monkeypatch):
    """2.47.2: server.log rolls every hour – after a dashboard restart the "listening" line was gone and the keep-alive
    restarted a healthy FRN server. The listening socket is now taken from the kernel."""
    import asyncio
    from frnadn.frn import logwatch

    class Java:
        class settings:
            @staticmethod
            def get(k):
                return 10024 if k == "frn.port" else None

        async def status(self):
            return {"active": "active", "restarts": 0}

    class Sink:
        def server_state(self, st):
            self.st = st

    watch = LogWatch.__new__(LogWatch)
    watch.java, watch.sink, watch.rooms = Java(), Sink(), {}
    watch.service, watch.restarts, watch.listen = "unknown", 0, []
    watch.started, watch.error, watch.version = None, "", ""
    monkeypatch.setattr(logwatch, "port_listening", lambda port: port == 10024)
    asyncio.run(watch.poll_service())
    assert watch.state()["running"] is True and watch.listen == ["10024"]
    assert watch.sink.st["running"] is True

    monkeypatch.setattr(logwatch, "port_listening", lambda port: False)
    watch.listen = []
    asyncio.run(watch.poll_service())
    assert watch.state()["running"] is False


def test_keepalive_checks_frn_port_without_connecting():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    sh = (root / "scripts" / "n8-admin.sh").read_text()
    assert "ka_listen()" in sh and "listen) ka_listen" in sh
    assert "frn-server.service|listen|" in (root / "scripts" / "n8-admin.conf").read_text()
