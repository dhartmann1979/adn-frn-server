"""2.48: Keep-Alive des Java-FRN-Servers ohne Fehlalarme.

- „läuft“ hängt nicht mehr allein an der Zeile „server listening on port“ im (stündlich rotierten) server.log
- ältere server.log_* werden beim Start des Dashboards gelesen, sonst zählt der LISTEN-Socket aus /proc/net/tcp
- harmlose Zeilen (Abmeldungen, Verbindungen ohne Anmeldung) werden im Befund und im Journal nur gezählt
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from frnadn.frn import logwatch
from frnadn.frn.logwatch import LogWatch, quiet_text, split_noise, tcp_listening

ROOT = Path(__file__).resolve().parent.parent

HDR = "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"


def proc_dir(tmp_path, rows4="", rows6=""):
    d = tmp_path / "net"
    d.mkdir(exist_ok=True)
    (d / "tcp").write_text(HDR + rows4)
    (d / "tcp6").write_text(HDR + rows6)
    return str(d)


def test_tcp_listening_ipv4_and_ipv6(tmp_path):
    # 10024 = 0x2728; st 0A = LISTEN, 01 = ESTABLISHED
    p = proc_dir(tmp_path, "   0: 00000000:2728 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000 0 1 1\n")
    assert tcp_listening(10024, p) is True
    assert tcp_listening(10025, p) is False
    p = proc_dir(tmp_path, "   0: 0100007F:2728 0100007F:9C40 01 00000000:00000000 00:00000000 00000000  1000 0 1 1\n",
                 "   0: 00000000000000000000000000000000:2728 00000000000000000000000000000000:0000 0A 0 0 0 0 0 1 1\n")
    assert tcp_listening(10024, p) is True            # nur IPv6 (Java bindet oft an ::)
    p = proc_dir(tmp_path, "   0: 0100007F:2728 0100007F:9C40 01 00000000:00000000 00:00000000 00000000  1000 0 1 1\n")
    assert tcp_listening(10024, p) is False           # nur eine bestehende Verbindung, niemand lauscht
    assert tcp_listening(10024, str(tmp_path / "fehlt")) is None
    assert tcp_listening("x", p) is None and tcp_listening(0, p) is None


class Sink:
    def __getattr__(self, name):
        return lambda *a: None


class FakeStore:
    def rooms(self):
        return []


class FakeSettings:
    def get(self, key):
        return {"frn.port": 10024}.get(key)


class FakeJava:
    settings = FakeSettings()

    async def status(self):
        return {"active": "active", "restarts": 0}


def test_seed_finds_listen_in_rotated_log(tmp_path):
    """Dashboard startet um 15:25, der Java-Server läuft seit gestern: server.log (diese Stunde) hat keine Startzeilen."""
    logs = tmp_path / "logs"
    logs.mkdir()
    old = logs / "server.log_2026-11-28-09.log"
    old.write_text("2026-11-28 09:00:01,000 INFO  - Java FRN_Server V 1.2.3 Build [456]\n"
                   "2026-11-28 09:00:02,000 INFO  - server started at Fri Nov 28 09:00:02 CET 2026\n"
                   "2026-11-28 09:00:02,100 INFO  - server listening on port 10024\n")
    newer = logs / "server.log_2026-11-29-14.log"
    newer.write_text("2026-11-29 14:10:00,000 INFO  - socket connect from ip 203.0.113.5\n")
    os.utime(old, (1_000, 1_000))
    os.utime(newer, (2_000, 2_000))
    (logs / "server.log").write_text("2026-11-29 15:20:00,000 WARN  - Client behaviour not FRN protocol compliant (no input)! x\n")
    w = LogWatch(FakeStore(), Sink(), tmp_path, FakeJava())
    w._seed(logs)
    w.service = "active"
    assert w.listen == ["10024"] and w.listen_src == "log"
    assert w.state()["running"] is True and w.version == "1.2.3 (456)"


def test_restart_after_rotated_start_without_listen_keeps_empty(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    (logs / "server.log_2026-11-29-14.log").write_text("2026-11-29 14:00:02,000 INFO  - server started at x\n")
    (logs / "server.log").write_text("")
    w = LogWatch(FakeStore(), Sink(), tmp_path, FakeJava())
    w._seed(logs)
    assert w.listen == []                              # Start gefunden, aber (noch) kein Port – der Socket entscheidet


def test_check_listen_uses_socket(tmp_path, monkeypatch):
    w = LogWatch(FakeStore(), Sink(), tmp_path, FakeJava())
    w.service = "active"
    monkeypatch.setattr(logwatch, "port_listening", lambda port: port == 10024)
    assert w.state()["running"] is False
    assert w.check_listen() is True
    st = w.state()
    assert st["running"] is True and st["listen"] == ["10024"] and st["listen_src"] == "socket"
    # die echte Zeile aus server.log ersetzt den Socket-Befund
    w.feed_main(["2026-11-29 15:30:00,000 INFO  - server listening on port 10024"])
    assert w.listen == ["10024"] and w.listen_src == "log"


def test_check_listen_nothing_listens(tmp_path, monkeypatch):
    w = LogWatch(FakeStore(), Sink(), tmp_path, FakeJava())
    w.service = "active"
    monkeypatch.setattr(logwatch, "port_listening", lambda port: False)
    assert w.check_listen() is False and w.state()["running"] is False
    w.service = "inactive"
    monkeypatch.setattr(logwatch, "port_listening", lambda port: True)
    assert w.check_listen() is False                   # gestoppter Dienst gilt nie als laufend


def test_poll_service_fills_listen(tmp_path, monkeypatch):
    import asyncio
    w = LogWatch(FakeStore(), Sink(), tmp_path, FakeJava())
    monkeypatch.setattr(logwatch, "port_listening", lambda port: True)
    asyncio.run(w.poll_service())
    assert w.state()["running"] is True


JOURNAL = """2026-11-26T22:36:56+00:00 vps java[1]: WARN  - Client behaviour not FRN protocol compliant (no input)! The connection to the client will be terminated.
2026-11-26T22:38:22+00:00 vps java[1]: ERROR - {Krabbelgruppe [DGN, Torsten]}: main loop, IOException msg='end of stream (i=0)'
2026-11-26T22:39:00+00:00 vps java[1]: ERROR - SysmanConnection: Error -5, not accessible
2026-11-26T22:39:56+00:00 vps java[1]: WARN  - Client behaviour not FRN protocol compliant (no input)! The connection to the client will be terminated."""


def test_noise_split():
    keep, noise = split_noise(JOURNAL)
    assert keep == ["2026-11-26T22:39:00+00:00 vps java[1]: ERROR - SysmanConnection: Error -5, not accessible"]
    assert sum(noise.values()) == 3 and len(noise) == 2
    q = quiet_text(JOURNAL)
    assert q.startswith("── ausgeblendet (harmlos): 2× Verbindung ohne FRN-Anmeldung") and "Error -5" in q and "no input" not in q
    assert quiet_text("nur echt") == "nur echt"
    assert "(nur harmlose Meldungen)" in quiet_text(JOURNAL.splitlines()[0])


# ---------------------------------------------------------------- scripts/n8-admin.sh
bash = pytest.mark.skipif(not shutil.which("bash"), reason="needs bash")


def ka_listen(tmp_path, target, ss_out):
    """ka_listen aus n8-admin.sh mit einem falschen ss – es wird nie eine Verbindung aufgebaut."""
    src = (ROOT / "scripts" / "n8-admin.sh").read_text()
    start = src.index("ka_listen() {")
    fn = src[start:src.index("\n}\n", start) + 3]
    stub = tmp_path / "bin"
    stub.mkdir(exist_ok=True)
    log = tmp_path / "ss.args"
    (stub / "ss").write_text(f"#!/bin/bash\necho \"$@\" >> {log}\nprintf '%s' {ss_out!r}\n")
    (stub / "ss").chmod(0o755)
    r = subprocess.run(["bash", "-c", fn + f'\nka_listen "{target}"'], env={"PATH": f"{stub}:/usr/bin:/bin"},
                       capture_output=True, text=True)
    return r.returncode, (log.read_text() if log.exists() else "")


@bash
def test_ka_listen_asks_kernel(tmp_path):
    rc, args = ka_listen(tmp_path, "127.0.0.1:10024", "LISTEN 0 50 *:10024 *:*\n")
    assert rc == 0 and "-Hltn" in args and "sport = :10024" in args
    rc, _ = ka_listen(tmp_path, "127.0.0.1:1", "")
    assert rc != 0                                     # niemand lauscht (Port 1) → krank
    rc, _ = ka_listen(tmp_path, "127.0.0.1:x", "LISTEN")
    assert rc != 0


@bash
def test_crash_record_hides_noise(tmp_path):
    src = (ROOT / "scripts" / "n8-admin.sh").read_text()
    body = src[src.index("crash_record() {"):]
    py = body[body.index("<<'PY'"):body.index("\nPY\n")].split("\n", 1)[1]
    (tmp_path / "cr.py").write_text(py)
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "journalctl").write_text("#!/bin/sh\ncat <<'L'\n" + JOURNAL + "\nL\n")
    (stub / "journalctl").chmod(0o755)
    conf = (ROOT / "scripts" / "n8-admin.conf").read_text()
    noise = subprocess.run(["bash", "-c", conf + '\nn8_layout >/dev/null 2>&1\nfor e in "${N8_JOURNAL_NOISE[@]}"; do '
                            '[[ "${e%%|*}" == frn-server.service ]] && printf "%s\\n" "${e#*|}"; done'],
                           capture_output=True, text=True).stdout
    assert "no input" in noise
    env = {**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "N8C_NOISE": noise, "N8C_DIR": str(tmp_path),
           "N8C_UNIT": "frn-server.service", "N8C_KIND": "keepalive", "N8C_REASON": "Test", "N8C_SOURCE": "keepalive",
           "N8C_RESTARTED": "1", "N8C_JOURNAL": "1"}
    subprocess.run(["python3", str(tmp_path / "cr.py")], env=env, check=True, capture_output=True)
    log = next((tmp_path / "crash").glob("*.log")).read_text()
    assert "ohne harmlose Meldungen" in log and "Error -5" in log and "no input" not in log
    assert "2× Verbindung ohne FRN-Anmeldung" in log and "1× Station hat die Verbindung beendet" in log
