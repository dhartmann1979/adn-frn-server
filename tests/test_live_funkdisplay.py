"""2.81: 📟 Funkdisplay auf der Live-Seite – wie die Mini-Ansicht des N8-Clients auf PoC-Geräten, zusammen mit den Tageszahlen
in EINEM Kasten über die ganze Breite. Wer spricht, steht nur noch im Funkdisplay (kein eigener Bereich „On air“ mehr)."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "static"


def _live_section() -> str:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    return html[html.index('<section id="tab-live"'):html.index("</section>", html.index('<section id="tab-live"'))]


def test_funkdisplay_and_tiles_share_one_box():
    sec = _live_section()
    top = sec[sec.index('class="lv-top"'):sec.index('class="lv-lh"')]
    assert 'id="gdDisplay"' in top
    for tile in ("sOnline", "sTalks", "sAir", "sSt", "sPeak"):
        assert f'id="{tile}"' in top, tile
    css = (STATIC / "n8-live.css").read_text(encoding="utf-8")
    assert re.search(r"#tab-live > \.lv-top \{ grid-column: 1 / -1;", css), "Kasten über die ganze Breite"
    assert "align-items: stretch" in css[css.index("#tab-live > .lv-top { display: grid"):][:200], "beide Hälften gleich hoch"


def test_on_air_only_in_the_funkdisplay():
    sec = _live_section()
    assert 'id="onair"' not in sec and "lv-onair" not in sec
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "renderOnAir" not in js and "function renderFunk()" in js
    assert "'<span class=\"pill air\">ON AIR</span>'" not in js, "kein ON-AIR-Abzeichen mehr an den Raum-Reitern"
    css = (STATIC / "n8-live.css").read_text(encoding="utf-8")
    assert "body.on-live #chipAir { display: none" in css, "„On air“ der Statusleiste auf der Live-Seite aus"
    assert "classList.toggle('on-live', tab === 'live')" in js


def test_funkdisplay_looks_like_the_mini_view():
    css = (STATIC / "n8-live.css").read_text(encoding="utf-8")
    # Farben GdColors aus n8-client lib/ui/widgets/mini_meter.dart
    for c in ("#080C18", "#5ACAFF", "#293852", "#31CA62", "#9CAABD", "#FFB200", "#FF4040"):
        assert c in css, c
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    body = js[js.index("function renderFunk()"):js.index("// Sendezeit und Uhr laufen")]
    for part in ("gd-bar", "gd-chip", "gd-ch", "gd-big", "gd-bs", "gd-st", "gd-ln", "gdMeter("):
        assert part in body, part
    for chip in ("'RX'", "'zZz'", "'AUS'", "'···'"):
        assert chip in body
    i18n = (STATIC / "i18n-app.js").read_text(encoding="utf-8")
    for k, v in (("Receiving", "Empfang"), ("Also on air", "Auch auf Sendung"), ("in the room", "im Raum")):
        assert f"'{k}': '{v}'" in i18n


def test_no_inline_onclick_left_in_live_markup():
    # 2.79 verbietet Inline-Code per CSP – Stationen im Raum und im Funkdisplay öffnen über data-click
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'onclick="' not in js
    assert js.count('data-click="openStation"') >= 3


# ------------------------------------------------------------------ 2.82: eine Raum-Leiste für die ganze Live-Seite
def test_one_room_bar_for_the_whole_live_page():
    sec = _live_section()
    assert sec.count('id="liveRoomBar"') == 1
    assert sec.index('id="liveRoomBar"') < sec.index('class="lv-top"'), "Leiste über Funkdisplay und Kacheln"
    assert 'id="lhFilter"' not in sec, "kein eigener Raumfilter mehr bei Last heard"
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "lhRoom" not in js and "renderLHFilter" not in js
    rooms_fn = js[js.index("function renderRooms()"):js.index("function renderTiles()")]
    assert "room-tabs" not in rooms_fn, "keine Raum-Reiter mehr im Bereich Rooms"
    # die Leiste schaltet alles um
    set_fn = js[js.index("function setLiveRoom("):js.index("function renderRoomBar()")]
    for f in ("renderFunk()", "renderRooms()", "renderLH()", "renderTiles()"):
        assert f in set_fn, f
    assert "localStorage.setItem('frnadn.liveRoom'" in set_fn
    funk = js[js.index("function renderFunk()"):js.index("// Sendezeit und Uhr laufen")]
    assert "liveSel()" in funk and "elsewhere" in funk
    assert "liveSel() !== 'all') rows = rows.filter(e => e.room === liveSel())" in js


def test_today_stats_per_room(tmp_path):
    import time
    from frnadn.db import DB
    from frnadn.stats import Stats
    db = DB(tmp_path / "t.db")
    now = time.time()
    db.x("INSERT INTO samples (ts, net, clients) VALUES (?, ?, ?)", (now - 60, "World", 4))
    db.x("INSERT INTO samples (ts, net, clients) VALUES (?, ?, ?)", (now - 30, "World", 7))
    db.x("INSERT INTO samples (ts, net, clients) VALUES (?, ?, ?)", (now - 30, "Test", 2))
    d = Stats(db).summary("today")
    assert d["room_peaks"]["World"]["peak_online"] == 7
    assert d["room_peaks"]["Test"]["peak_online"] == 2
    assert d["totals"]["peak_online"] == 9
