# Änderungen

Format: neueste Version zuerst. Die Versionsnummer steht in `frnadn/__init__.py`.

## 2.82.0 – 2026-12-10

### 🗂️ Live-Seite: eine Raum-Leiste für alle Bereiche

**Der Wunsch (Daniel, 10.12.2026):** „Nur noch eine Tableiste zum Umschalten der Räume für alle Widgets der Live-Ansicht.“

- Über Funkdisplay und Kacheln steht jetzt **eine** Reiterleiste: **Alle** und jeder Raum mit seiner Stationszahl. Sie schaltet
  **Funkdisplay, Kacheln, Last heard und Rooms** zusammen um.
- Weg sind die eigenen Raum-Reiter in *Rooms* und der Raumfilter bei *Last heard*.
- **Funkdisplay** mit gewähltem Raum: nur wer dort spricht, in Ruhe dieser Raum; *Zuletzt* und *Heute* gelten für den Raum. Spricht
  jemand in einem anderen Raum, steht darunter „Auf Sendung in Nachtschicht: DB0NAC“.
- **Kacheln** mit gewähltem Raum: Stationen im Raum, Durchgänge, Sprechzeit, gehörte Stationen und Spitze online **dieses Raums**
  heute. Dafür liefert `/api/stats` neu `room_peaks` (Spitze online je Raum aus den 5-Minuten-Proben).
- **Rooms** bei *Alle*: alle Räume untereinander; mit gewähltem Raum nur dieser.
- Die Wahl merkt sich der Browser (`frnadn.liveRoom`); fällt der Raum weg, gilt wieder *Alle*. Am Handy rollt die Leiste waagrecht.
- Raumnamen werden nicht mehr übersetzt (aus „Test“ wurde vorher „Testen“).
- Behoben: Der Knopf „Alle … anzeigen“ unter *Last heard* stand am Desktop als leere Pille da, obwohl er versteckt sein sollte.
- Doku `docs/de/dashboard.md` (Abschnitt **🗂️ Eine Raum-Leiste für alles**), neuer Screenshot `live-raum.png`, alle Live-Bilder
  erneuert; Tests für die Leiste und `room_peaks`. Keine neuen Daten – Master-Backup-Abgleich unverändert.

## 2.81.0 – 2026-12-10

### 📟 Live-Seite: Funkdisplay wie in der Mini-Ansicht des N8-Clients

**Der Wunsch (Daniel, 10.12.2026):** „In der Live-Ansicht das Funkdisplay Mini vom PoC Mini übernehmen und mit den oberen
Statistiken in der Live-Ansicht zu einem gleich großen Kasten über Seitenbreite bearbeiten, so dass die Live-Einblendungen nur noch
im Funkdisplay sind.“

#### 🖥️ Ein Kasten über die ganze Breite
- Oben auf der Live-Seite steht jetzt **ein** Kasten über die ganze Breite: links das **Funkdisplay**, rechts die **Tageszahlen**
  (*Online now*, *Talks today*, *Airtime today*, *Stations heard*, *Peak online* als 2 + 2 + 1). **Beide Hälften sind gleich hoch**,
  die Spalten passen zu *Last heard* und *Rooms* darunter.
- Tablet: Funkdisplay über den 5 Kacheln in einer Reihe; Handy: Funkdisplay, darunter die Kacheln 3 + 2.

#### 📟 Funkdisplay im N8-GD-88-Stil
- Aufbau, Farben (`GdColors`) und Monospace-Schrift wie die Funk-Seite der **Mini-Ansicht auf PoC-Geräten** im N8-Client
  (`lib/ui/widgets/mini_funk.dart`): blaue Statuszeile mit **RX / zZz / AUS / ···**, Live-Verbindung, 👥 online und Uhr;
  Kanalzeile mit Raum und Position `2/3`; großes Rufzeichen; Detailzeile; Kästchen **FRN** + **QRV/QRL/QRT** + Client-Art, Band,
  Land; **Empfang** mit laufender Zeit; *Zuletzt* und *Heute*; unten das Pegelfeld.
- **Pegelfeld ehrlich:** Das Portal hört kein Audio – statt eines erfundenen Pegels zeigt der Balken die **Sendezeit** gegen die
  maximale Sendezeit des Raums (`TOT`, rechts die Restzeit; ohne TOT gegen 3 Minuten). Grün, ab 70 % gelb, ab 90 % rot.
- Sprechen mehrere Räume gleichzeitig, steht unter *Empfang* „Auch auf Sendung: DL2XYZ (World)“.
- In Ruhe zeigt es Server, gewählten bzw. vollsten Raum mit Stationen, `TOT 3:00` und den letzten Durchgang.
- Klick auf das große Rufzeichen öffnet die Detailansicht der Station. Uhr und Sendezeit laufen jede Sekunde mit.
- Das Display bleibt auch im hellen Schema *Daylight* dunkel, wie ein Funkgerät.

#### 🔕 Live-Einblendungen nur noch im Funkdisplay
- Der Bereich **On air** (Karten pro Raum bzw. die Zeile „Quiet“) ist weg.
- Kein **ON AIR**-Abzeichen mehr an den Raum-Reitern und kein grüner Rahmen um den Raum, in dem gesprochen wird (das kleine
  Mikrofon-Zeichen an der Station bleibt).
- Die Statusleiste unter dem Menü blendet *On air / Quiet* **auf der Live-Seite** aus; auf den anderen Reitern bleibt es.

#### 🐛 Nebenbei behoben
- Ein Klick auf eine Station in der Raumliste öffnete seit 2.79 nichts mehr: dort stand noch ein Inline-`onclick`, das die strenge
  Content-Security-Policy blockiert. Jetzt `data-click="openStation"` wie überall.

#### 📖 Doku und Tests
- `docs/de/dashboard.md`: neuer Abschnitt **📟 Funkdisplay** mit Tabelle aller Zeilen; neue Screenshots `live-funkdisplay.png`,
  `live-funkdisplay-ruhe.png`, erneuert `live.png`, `live-mobile.png`, `live-public.png`; readme angepasst.
- Neue Tests `tests/test_live_funkdisplay.py` (ein Kasten, kein On-air-Bereich, Farben der Mini-Ansicht, deutsche Texte, kein
  Inline-`onclick`). Keine neuen Daten – am Master-Backup-Abgleich ändert sich nichts.

## 2.80.0 – 2026-12-10

### ✉️ N8M-Groupware als eigenes System – das Portal arbeitet mit ihr zusammen

Die Groupware (N8 Mail mit Web-Client N8M, ActiveSync, EWS, Autodiscover, CalDAV/CardDAV, Ordner, Regeln, Abwesenheit, Mail-OAuth,
App-Passwörtern, 2FA und Passkeys) gibt es jetzt **ausgekoppelt** zum Selbst-Installieren:
**[N8M-Groupware](https://github.com/dhartmann1979/n8m-groupware)** 1.0.0 mit eigenem Installer, eigenem Admin-Center, eigenen
Benutzern und Paketen. **Im Portal bleibt N8 Mail eingebaut** – bestehende Installationen laufen unverändert weiter.

#### 🔀 Externe Groupware eintragen
- Neue Einstellung **`mail.n8m_url`** („N8M-Groupware (extern)“) unter *✉️ E-Mail → 📮 Mailserver* in einer eigenen Kachel
  **✉️ N8M-Groupware auf eigenem Server**, mit Knopf zur Installationsanleitung.
- Ist sie gesetzt, leiten **`/mail`, `/n8m`, `/owa` und `/webmail`** (neu) sowie Domains mit dem Ziel *N8M* auf `<adresse>/n8m`
  weiter; der Reiter **✉️ Mail** und der Menüpunkt *Webmail* im Dashboard öffnen die Groupware. `/api/info` meldet dann
  `mail: {"webmail": false, "external": "…/n8m"}`.
- Nur `http(s)://host[:port]` wird angenommen (kein Pfad, kein `javascript:`). Die Einstellung geht im Master-Backup-Betrieb mit
  zum Backup (kein lokaler Schlüssel).

#### 🧩 Live-Box und N8-Netz
- Neue Widget-Art **✉️ N8M-Groupware** (auch übers Internet, nicht nur im LAN) mit Hilfetext für die Einrichtung in der Groupware.
- `n8feed`: `groupware` in `SYSTEMS`, in den Links des N8-Netzes und mit Symbol ✉️ – die Groupware bekommt darüber
  🆘 Notzugang, News-Ticker und Links wie die anderen N8-Systeme. `n8feed.py` ist in beiden Repos wieder identisch.
- Symbole in Portal-Seite (`portal.js`) und Notzugang-Admin (`admin-emergency.js`).

#### 📦 N8-Software und Paketquelle
- Neues Produkt **N8M-Groupware** auf `/software/groupware`: Anleitungen für DEB, RPM, Arch und TAR.GZ (Befehle passen für x86_64
  und ARM64), Download-Knöpfe für beide Architekturen, Bilder aus dem Web-Client und dem Admin-Center.
- Paketquelle: Paket **`n8m-groupware`** (apt, dnf, pacman; amd64/arm64).
- Logo-Set `groupware` (Logo, Mini, Symbol, Banner) in `static/n8logos/`, Eintrag in `set.json`; Download-Center und MCP kennen das
  System `groupware`.

#### 📖 Doku und Tests
- `docs/de/email.md`: Umzug ins eigene System Schritt für Schritt; `docs/de/software.md`: Rubrik N8M-Groupware; neue Screenshots
  `software-groupware.png`, `software-groupware-deb.png`, `mail-n8m-extern.png`.
- Tests: Produkt, Pakete und Anleitungen, Paketquelle, Weiterleitungen samt ungültiger Adresse, Widget-Art.

## 2.79.0 – 2026-12-06

### 🛡️ Härtung wie im N8-HotSpot 3.0–3.5: strenge CSP, WebSocket-Schutz, kleinere Anfragen

Die Sicherheits-Fixes aus dem N8-HotSpot (3.0.0 bis 3.5.0) gibt es jetzt auch im Portal – genauso wie in n8-gateway 1.11.0,
N8 Crosslink 1.39.0 und HBlink4-FreeRadioID 1.29.0.

#### 🔒 Content-Security-Policy ohne `'unsafe-inline'` für Skripte
- Die Seiten senden jetzt `script-src 'self'`. Der Browser führt nur noch Skripte aus Dateien des eigenen Servers aus – ein
  eingeschleustes `<script>` oder `onclick=` in einem Rufzeichen, Chat, einer Mail oder News läuft nicht mehr.
- Rund **200 Inline-Handler** in 14 Dateien umgebaut: statt `onclick="fn(…)"` steht `data-click="fn"` mit den Argumenten als JSON
  in `data-args` (maskiert über `ACT(…)`); ebenso `data-change`, `data-input`, `data-submit`. Der neue Verteiler
  **`static/act.js`** reicht die Ereignisse an die Funktionen weiter (Platzhalter `@this`, `@event`, `@value`, `@checked`, `@form`).
- `event.stopPropagation()` → `data-stop` (Pfeile ▲▼ in der Raumliste), `onerror` an Bildern → `data-err="remove"` bzw.
  `data-err="src"` (Ersatzbild der Client-Software), die Raumfilter bei *Last heard* stoppen den Klick jetzt im Skript.
- Kleine Inline-Ausdrücke (z. B. `SEC.codes=null; secLoad()`) sind jetzt benannte Funktionen (`secCodesDone`, `amfaFilter`,
  `themeReset`, `roomSelect`, `copyToast`, `mailFormSubmit` …).
- Die `<script>`-Blöcke aus `index.html`, `portal.html` und `n8m.html` stehen jetzt in `index-boot.js`, `portal-boot.js`, `n8m-boot.js`.
- `n8_security.py` bleibt in allen N8-Systemen gleich – die strengere Regel gibt `app.py` mit `csp=` weiter.
- Geprüft im Browser: Portal, Impressum, Datenschutz, alle 7 Reiter, alle **38 Admin-Seiten** und N8-Mail – **0 CSP-Fehler**,
  kein Handler ohne Funktion, keine Inline-Attribute mehr im DOM.

#### 🔌 Live-Verbindung (WebSocket)
- `/ws` prüft `Origin` gegen `Host`: eine fremde Webseite wird mit **Code 4403** abgewiesen (Schutz vor *Cross-Site WebSocket
  Hijacking*). Ohne `Origin` (kein Browser) gilt die Verbindung als nicht angemeldet.
- Schaltet ein Admin die **öffentliche Ansicht** aus, werden anonyme Live-Verbindungen **sofort** getrennt (4401).
- Live-Meldungen werden nur **einmal** in JSON verwandelt und an alle Browser **parallel** geschickt; wer 5 s nicht abnimmt, wird
  getrennt und hält die anderen nicht mehr auf.

#### 📦 Größe von Anfragen
- **N8 Guard 1.2.1:** Grenze im Normalfall **8 MB** statt 64 MB. Größer nur für Mail (`/api/mail/`, `/dav`, ActiveSync, EWS) 64 MB,
  MCP 16 MB, Download-Center 64 MB und das Hochladen einer Sicherung (bis 4 GB, wie `backup.MAX_BYTES` – vorher schnitt der
  Guard schon bei 64 MB ab). Die Pfade gelten ohne Rücksicht auf Groß-/Kleinschreibung (Handys schreiben
  `/Microsoft-Server-ActiveSync`, Outlook `/EWS/Exchange.asmx`).
- JSON wird beim Lesen gezählt und bei **4 MB** abgeschnitten (`413`), für Mail bei 64 MB.
- **Portal-Feed** (`POST /api/n8/feed/push`): höchstens 256 KB, die teure Entschlüsselung (scrypt) läuft nur eine gleichzeitig.

#### 🎨 Fuß der Seite
- *Impressum* und *Datenschutz* klebten als „ImpressumDatenschutz“ zusammen – jetzt mit Abstand (`.site-footer .n8legal-links`).

#### 🧰 N8 Kit
- `n8_guard.py` 1.2.1 und `scripts/n8-admin.sh` (pipefail-Fix aus dem Hotspot) sind wieder in allen N8-Systemen gleich.

Tests: `tests/test_hardening_279.py` (13 Tests), `test_big_body_only_for_named_paths`, `test_big_body_prefix_ignores_case`.
Doku: [Sicherheit → Sicherheits-Header, Live-Verbindung, Größe von Anfragen](docs/de/sicherheit.md#sicherheits-header-bei-jeder-antwort).

## 2.78.0 – 2026-12-04

### 🛡️ Raum-Admins setzen ohne Owner

**Das Problem (Daniel, 04.12.2026):** In einem FRN-Raum ließ sich kein Admin ernennen, ohne dass der Server-Owner es tut. Der
Java-FRN-Server nimmt `AA`/`DA` nur vom Server-Owner an – schickt ein Raum-Owner oder Admin den Befehl (FRN-Client, N8-Client),
schreibt der Server nichts in seine Admin-Liste und das Portal meldet seit 2.77 *„nicht bestätigt“*.

**Jetzt:**
- Im **Stationsfenster** (🎙️ Live → Klick auf die Station) gibt es für Admins des Portals je Raum, in dem die Station verbunden ist,
  **🛡️ Admin in &lt;Raum&gt;** mit **Zum Admin machen** bzw. **Admin-Rechte entziehen**. Kein FRN-Owner nötig.
- Das Portal schreibt die Station selbst in die Admin-Liste des Raums (`acl/AdminListNN.xml`) – mit Client-ID, E-Mail, Rufzeichen,
  Name, Typ, Band, Land und Ort aus der Live-Liste, dieselben Felder wie *Add to list* unter 🛡️ Lists; die alte Datei wird vorher
  unter `acl/backups/` gesichert. Beim Entziehen fallen alle Einträge weg, die über ID, E-Mail oder Rufzeichen passen.
- Der FRN-Server übernimmt die Liste beim **Neustart** (Hinweis oben wie bei jeder Konfigurationsänderung). Bis dahin zeigt das
  Portal die neue Rolle **blass** mit *⏳ nach Neustart des FRN-Servers*, `role_pending`/`restart_wait` in `/api/live` und `pending`
  in `POST /api/n8/hello`. Nach dem Neustart melden sich die Stationen neu an, die Markierung ist weg.
- Server-Owner und Raum-Owner bekommen keinen Knopf (sie haben ohnehin alle Rechte; die API lehnt mit 400 ab).
- Ereignisprotokoll *„… is admin now in … (set in the portal – the FRN server uses it after its restart)“*, Änderungsprotokoll mit
  dem Portal-Admin; `GET /api/admin/moderation` → `roles.stations[].portal`.
- Neue API `POST /api/admin/room-admin` `{"room", "id", "admin": true|false}` (Admin-Login, Header `X-N8: 1`).
- Hilfetext bei *Room owners (_owner)* weist darauf hin, dass Raum-Admins keinen Owner brauchen.
- Master & Backup: die Admin-Listen gehören schon zum Abgleich (`AdminListNN.xml` in der Cluster-Registry) – nichts Neues einzutragen.

Test: `test_portal_sets_room_admin_without_owner`. Doku: [Dashboard → Raum-Admins setzen ohne Owner](docs/de/dashboard.md#️-raum-admins-setzen-ohne-owner-seit-278) mit drei neuen Bildern.

## 2.77.0 – 2026-12-04

### 👑 Rollen der Stationen aus den Listen des FRN-Servers

**Das Problem (Daniel, 04.12.2026):** Die Abzeichen an den Stationen passten nicht zu dem, was im Raum gesetzt ist.

**Die Ursachen:** Die Rolle war die `AL=` der Anmeldung – sie stimmt nur im Moment der Anmeldung. Ein später entzogener Admin
behielt sein 🛡️, ein später ernannter bekam es nur über eine Vermutung aus `AARequest` im Log – auch dann, wenn der FRN-Server
den Befehl abgelehnt hatte. Nach einem Neustart des Dashboards hatten die Stationen aus der wiederhergestellten Liste gar keine Rolle.

**Jetzt:**
- Neu `frnadn/frn/roles.py` (**RoleBook**): liest `server.properties` (`server_owner` → Server-Owner, `netNN_owner` → Raum-Owner) und
  `acl/AdminListNN.xml` (Admins des Raums; Treffer über Client-ID, E-Mail oder Rufzeichen) – nur neu, wenn sich eine Datei ändert.
  Die Rollen werden bei jeder Anmeldung und alle 3 s geprüft; eine Änderung landet im Ereignisprotokoll und in der Stationsdatenbank.
- Räume ohne Admin-Liste: es zählt weiter die `AL=` der Anmeldung.
- `AA`/`DA` zeigen die neue Rolle sofort als **vermutet** (`role_pending`, blass mit gestricheltem Rand). Schreibt der FRN-Server
  seine Admin-Liste nicht innerhalb von 20 s, gilt wieder die Liste und das Ereignisprotokoll meldet *„⚠ … nicht bestätigt“*.
- `MC`/`UM` und `AA`/`DA` prüfen die Rolle des Absenders jetzt über dieselbe Quelle.
- **Abzeichen** wie im N8-Client (ab 1.35.0) und im DMR-Dashboard (HBlink4-FreeRadioID ab 1.27.0): 👑 Server owner (gelb),
  ⭐ Room owner (orange, bisher dieselbe Krone wie der Owner), 🛡️ Admin (blau).
- `POST /api/n8/hello` liefert je Station zusätzlich `pending` – der N8-Client zählt eine nur vermutete Rolle nicht als Bestätigung.
- `GET /api/admin/moderation` enthält `roles`: gelesene Admin-Listen, Anzahl Owner je Raum, Fehler beim Lesen und Rolle/AL/offene
  Vergabe jeder Station.

Tests: `test_rolebook_reads_server_files`, `test_admin_list_is_the_truth`.

## 2.76.0 – 2026-12-03

### 🛡️ Admin-Vergabe durch Raum-Owner und Admins sofort sichtbar

- `AARequest`/`DARequest` im Server-Log setzen die Rolle der Station jetzt auch dann sofort, wenn ein **Raum-Owner (NETOWNER)
  oder Admin** sie schickt – bisher nur beim Server-Owner. Der Java-Server nimmt die Befehle auch von ihnen an (N8-Client ab
  1.32.0 gibt die Knöpfe *Admin* und *Admin entziehen* dafür frei).
- Test `test_admin_rights_show_at_once` angepasst: ein Admin vergibt Admin-Rechte.

## 2.75.0 – 2026-12-03

### 🍓 N8-Software für ARM64: Raspberry Pi 4/5, Snapdragon- und andere ARM-Notebooks

**Anlass:** Daniel wünscht, dass alle N8-Software-Produkte auch auf ARM/ARM64 funktionieren.

**Was neu ist**
- **N8 Client 1.30.0**, **N8 Image-Builder 3.2.0** (Hotspot) und **N8 Gateway Image-Builder 1.4.0** gibt es für Linux und Windows
  zusätzlich als **ARM64** – gebaut nativ auf den ARM-Runnern von GitHub:

  | System | x86_64 (PC) | ARM64 |
  |---|---|---|
  | Debian, Ubuntu, Mint, Raspberry Pi OS | `…_amd64.deb` | `…_arm64.deb` |
  | Fedora, openSUSE | `….x86_64.rpm` | `….aarch64.rpm` |
  | Arch, CachyOS, Manjaro / Arch Linux ARM | `…-x86_64.pkg.tar.zst` | `…-aarch64.pkg.tar.zst` |
  | alle anderen | `…-linux-x64.tar.gz` | `…-linux-arm64.tar.gz` |
  | Windows | `…-windows-x64.zip` | `…-windows-arm64.zip` |

- **Seite N8-Software:** Neben jedem Download-Knopf steht der ARM64-Knopf (🖥️ x86_64 · 🍓 ARM64); meldet der Browser ein ARM-System,
  steht ARM64 vorne. Die Befehle passen für beide Architekturen (`$(dpkg --print-architecture)`, `$(uname -m)`, `linux-*.tar.gz`),
  jede Anleitung erklärt, welche Datei die richtige ist (`uname -m`, unter Windows *Einstellungen → System → Info*). Die Karten der
  Übersicht zeigen **🍓 ARM64**. Raspberry Pi OS, Fedora ARM, Arch Linux ARM und Manjaro ARM stehen bei den Distributionen.
- **N8-Paketquelle:** apt mit `binary-amd64` und `binary-arm64`, dnf mit `x86_64` und `aarch64` in einer Quelle, pacman mit einer
  Datenbank je Architektur (`arch/x86_64`, `arch/aarch64` – passt zu `Server = …/arch/$arch`). Die Befehle zum Einbinden bleiben
  gleich. Getestet in Docker: Debian 12 (`apt-get download n8-client:arm64`), Fedora 41 (`--forcearch aarch64`, `rpm -K`:
  Signaturen OK), pacman-Datenbank für aarch64 signiert.
- Nicht möglich: 32-Bit-ARM (armhf) und i386 – Flutter baut Desktop-Programme nur für 64 Bit. macOS ist ohnehin universell, Android
  enthält ARM64 und ARMv7. Das N8 WalkiTalki ist ESP32-Firmware.

Die Paketquelle führt seit dem Zusammenführen auch `n8-opengd77-cps` (ohne eigenen Abschnitt auf der N8-Software-Seite); der
Abgleichstest verlangt deshalb nur noch, dass jedes Paket der Seite in der Quelle steht.

Tests: `test_arm64_gets_its_own_buttons`, `test_commands_fit_both_architectures`, `test_package_source_keeps_architectures_apart`.
Doku: [N8-Software → x86_64 und ARM64](docs/de/software.md#-x86_64-und-arm64) mit neuen Bildern; alle Bilder der Seite neu.

## 2.74.0 – 2026-12-03

### 🛡️ Moderations-Diagnose: was der FRN-Server mit Stumm, Sperren und Admin-Befehlen macht

**Anlass:** Im N8-Client wirkten Stummschalten, Sperren, Aufheben und Entsperren nicht – der eigene Client wurde kurz getrennt
und verband sich neu, an der Ziel-Station änderte sich nichts. Der Client sendet die Befehle genau im Format des offiziellen
FRN-Protokolls (`MC:<ID>…</ID>` usw.). Das Server-Log zeigte `main loop, Exception msg='Cannot invoke
"String.equalsIgnoreCase(String)" because "clientId" is null'`: der Java-Server liest die Ziel-Station aus `<IP>` (behoben im
N8-Client 1.29.0). Damit so etwas künftig sofort sichtbar ist, hält das Portal jetzt fest, was der Server mit jedem
Moderationsbefehl macht.

- **Jeder Moderationsbefehl** (`MC`/`UM`/`BC`/`UC`/`AA`/`DA`/`AT`/`DT`/`ETX`/`RTX`/`ENA`/`TXR`) wird mit den Zeilen des
  Server-Logs der folgenden 6 Sekunden gespeichert (die letzten 30): Absender und sein Zugang, Befehl, Ziel-ID, **ob es eine
  Station mit dieser ID gibt** (Vergleich mit der Login-ID aus `server response: … ID=`), ob der Absender danach getrennt wurde,
  Warnungen/Exceptions und eine kurze Einschätzung.
- **Ereignisprotokoll:** Trennt der Server den Absender oder meldet er einen Fehler, steht dort
  „⚠ Moderation MC von DL1AAA, Anke: Der FRN-Server hat … getrennt: …“.
- **Neu:** `GET /api/admin/moderation` (nur Admins) liefert die Einträge mit allen Log-Zeilen.
- Tests: `tests/test_modtrace.py` (Trennung nach `MC` mit unbekannter ID, bekannte ID ohne Auffälligkeit, nur für Admins).

## 2.73.1 – 2026-12-03

### 📦 N8-Software: Kopf der Anleitung scrollt mit

- Der Kopf jeder Produktseite (Logo, Beschreibung, Screenshot) und die Überschrift der Anleitung blieben beim Scrollen oben am
  Bildschirm stehen und verdeckten den Text. Ursache: Sie sind als `<header>` gebaut und erbten die feste Kopfzeile des Portals
  (`header { position: sticky }` aus `app.css`). Jetzt scrollen beide ganz normal mit, auf dem Rechner und auf dem Handy.
- Test `test_software_heads_scroll_with_the_page` prüft die Regel.

## 2.73.0 – 2026-12-03

### 📦 N8-Software: Installationsanleitungen je Distribution, N8-Paketquelle und Image-Builder Schritt für Schritt

**Anlass:** Daniel wünscht sich auf der Portal-Seite einen Bereich „N8-Software“, in dem N8-Client, N8-Hotspot, N8-Gateway und
N8-WalkiTalki je eine Rubrik mit Symbol und eine Schritt-für-Schritt-Anleitung mit Download-Link direkt zum passenden Paket bekommen –
für DEB- (Ubuntu, Mint), RPM- (Fedora) und TAR.GZ-Systeme (CachyOS, Arch, Slackware und alle anderen). Bei Hotspot und Gateway auch
der Image-Builder, ordentlich bebildert. Dazu Paket-Repositories für die Distributionen mit Anleitung zum Einbinden.

**📦 Neue Seite N8-Software (`/software`, Menüpunkt neben ⬇️ Downloads)**

| Rubrik | Inhalt |
|---|---|
| N8 Client | DEB, RPM, Arch (Paket oder PKGBUILD), TAR.GZ, Windows, macOS, Android, iOS – jeweils Laden, Installieren, Starten, FRN-Konto, Gateway-Rechte (`dialout`/`uucp`) |
| N8 Hotspot | N8 Image-Builder installieren (DEB/RPM/Arch/TAR.GZ/Windows/macOS) und **Schritt für Schritt** mit 6 Bildern der App: Board, Modem, Netzwerk, Hotspot, Bauen, Fertig, microSD, erster Start; aufklappbar die Installation ohne Image-Builder |
| N8 Gateway | N8 Gateway Image-Builder (mit `n8image`) installieren und **Schritt für Schritt** mit 8 Bildern: Willkommen, Platine, Verdrahtung, Netzwerk, System, Bauen, SD-Karte, erster Start |
| N8 WalkiTalki | Firmware im Browser (ESP Web Flasher) oder mit `esptool` aus der Distribution; Tabelle aller 7 Geräte mit Erstinstallation (`0x0`), Update ohne Datenverlust (`-ota.bin`, `0x10000`) und Download-Modus |

- **Rubriken mit Symbol** aus dem N8schicht-Logo-Set, Übersicht als Karten mit Bild, Version und den unterstützten Systemen.
- **Reiter je System** mit Distributionen (🟠 DEB · 🔴 RPM · 🔵 Arch · 📦 TAR.GZ · 🪟 · 🍎 · 🤖 · 📱 · 🌐). Die Seite schlägt das
  System des Besuchers vor und merkt sich die Wahl; Links mit Reiter: `/software/client#arch`.
- **Download-Knöpfe direkt zur Datei** (Name, Version, Größe): zuerst ein veröffentlichter Eintrag des **Download-Centers** mit dieser
  Datei (gezählt über `/dl/<id>`, Dateien wie dort erst nach Anmeldung), sonst die Datei am **neuesten GitHub-Release**. Release-Daten
  holt der Server höchstens einmal pro Stunde (im Speicher, bei Fehlern nach 10 Minuten neu); ohne Internet führen die Knöpfe zur
  Release-Seite, die Anleitungen bleiben vollständig.
- Jeder Befehl mit **⧉ Kopieren**, Bilder groß per Klick, Image-Builder-Bilder abwechselnd links und rechts, Terminal-Bilder für
  `apt`, `dnf` und `pacman`, auf dem Handy einspaltig.
- **🔁 N8-Paketquelle** bei DEB, RPM und Arch: einbinden (Schlüssel, Quelle), installieren, Updates, wieder entfernen – mit echter
  Adresse und dem **Fingerabdruck** des Schlüssels (aus `n8schicht.json` der Quelle). openSUSE mit `zypper`.
- Einstellungen (Admin → Portal-Seite): `software.enabled` (an), `software.repo_url`. Statistik: eigener Bereich **📦 N8-Software**.
- API `GET /api/portal/software`; Modul `frnadn/n8software.py`, Oberfläche `static/n8-software.js`.

**🔁 N8-Paketquelle (GitHub Pages dieses Repos)**

- Workflow `.github/workflows/paketquelle.yml` sammelt stündlich die Linux-Pakete aus den Releases von **N8-Client**, **N8-HotSpot**
  (Image-Builder) und **N8-Gateway** (Image-Builder) – je Paket die zwei neuesten Versionen – und baut nur neu, wenn sich etwas
  geändert hat:
  - **apt:** `Packages`, `Release`, signiert als `InRelease`/`Release.gpg`; Einbindung mit `signed-by` (eigener Schlüsselbund)
  - **dnf/zypper:** jedes RPM signiert (`rpmsign`), `createrepo_c`, `repomd.xml.asc`, fertige `n8schicht.repo`
  - **pacman:** jedes Paket mit `.sig`, Datenbank `n8schicht.db` signiert (`repo-add --sign`)
- `paketquelle/build.py` (stand/bauen), `paketquelle/schluessel-erzeugen.sh` (Signierschlüssel einmalig erzeugen und als Secret
  `N8_REPO_GPG_KEY` hinterlegen), `paketquelle/README.md`.
- Getestet mit **Debian 12** (apt), **Fedora 41** (dnf, `rpm -K`: Signaturen OK) und **Arch Linux** (pacman mit `SigLevel = Required`).
- **Einmalig einzurichten:** Pages auf „GitHub Actions“ stellen und den Schlüssel als Secret hinterlegen (siehe README).

**Gegenstücke in den anderen Repos:** N8-Client 1.27.0 (DEB, RPM, Arch, PKGBUILD; Selbst-Update aus bei Paket-Installation),
N8-Hotspot 3.1.0 und N8-Gateway 1.3.0 (Image-Builder als DEB/RPM/Arch, hochauflösende hicolor-Icons, Fenster-Icon unter GNOME und KDE).

**Nebenbei behoben:** Das Formular *Admin → Portal → ⚙️ Portal-Seite* schickt alle Felder seines Bereichs – `downloads.*` und
`stats.*` wurden vom Server bisher abgelehnt („Invalid request“). Jetzt gelten alle Felder des Bereichs (außer `portal.domain`).

Tests: `tests/test_software.py` (Zuordnung der Dateien, Download-Center vor GitHub, Zwischenspeicher, Anleitungen und Bilder je
System, Fingerabdruck, Seite/API/Schalter, Statistik-Bereich, Auswahl der Pakete für die Quelle). Doku: [N8-Software](docs/de/software.md).

## 2.72.0 – 2026-12-02

### 🔒 N8-Kennung nur noch verschlüsselt – Gegenstück zu N8-Client 1.26.0

**Anlass:** Die Kommunikation zwischen den N8-Systemen soll verschlüsselt sein. Bestandsaufnahme:

| Weg | Stand |
|---|---|
| Portal ↔ Portal (Master/Backup `cluster.py`, N8-Feed `n8feed.py`, Push) | HTTPS mit Zertifikatsprüfung **plus** Ende-zu-Ende-Verschlüsselung mit gemeinsamem Schlüssel – unverändert |
| N8-Client → Portal (`POST /api/n8/hello`: Rufzeichen, **Login-ID**, Raum) | lief bisher auch über **HTTP** (Portal ohne Zertifikat auf `:8080`), der Client fiel auf HTTP zurück → **jetzt nur HTTPS** |
| N8-Client → Portal (`GET /api/live`, öffentliche Raumübersicht) | Client fragt jetzt nur noch HTTPS |
| FRN (Anmeldung, Sprache, Chat) | Klartext-TCP, vom FRN-Protokoll vorgegeben – unverändert, sonst bräche jeder FRN-Client |

**Änderungen**
- `POST /api/n8/hello` nimmt Meldungen **nur über HTTPS** an. Über HTTP: **426 „HTTPS required“** – nichts wird geglaubt, nichts gespeichert,
  keine Rollen ausgeliefert. Die Login-ID ist der Beweis einer Station; im Klartext hätte sie jeder im selben Netz mitlesen können.
- Hinter einem Reverse-Proxy **auf diesem Rechner** zählt dessen `X-Forwarded-Proto: https` (gleiche Regel wie bei MCP); von außen
  mitgeschickt zählt der Kopf nicht – ein gefälschtes `X-Forwarded-Proto` über HTTP wird ebenfalls mit 426 abgelehnt.
- Abgelehnte Klartext-Meldungen erscheinen mit **Status 426** unter `GET /api/admin/n8hello` und im **Ereignisprotokoll** (einmal in
  10 Minuten je Station) – so sieht man ältere Clients oder ein Portal ohne Zertifikat.
- `GET /api/n8/hello` meldet zusätzlich `"https": true|false` – ob die Anfrage als verschlüsselt erkannt wurde.
- Port 80 leitet weiter mit **308** auf HTTPS um und verarbeitet selbst nichts; ältere N8-Clients (1.23.1–1.24.0) wechseln so auf HTTPS.
- **Hinweis:** Ein Portal ohne Zertifikat (nur `http://IP:8080`) erkennt N8-Clients nicht mehr – unter *Einstellungen → HTTPS* Let's Encrypt
  einschalten.
- Doku: Dashboard → *Rollen und N8-Client*, Übersicht im readme. Test `test_hello_only_over_https`.
- Nebenbei: `frnadn/eas.py` lief unter **Python 3.11** nicht (Backslash in einem f-String-Ausdruck, seit 2.69 rot in der Prüfung) – behoben.

## 2.71.0 – 2026-12-02

### 🆘 Notzugang für alle N8-Systeme – im Portal festlegen, verschlüsselt verteilen, jederzeit widerrufen

**Wozu**
- Ein **Admin-Zugang für den Notfall**: Sind auf einem N8-System die eigenen Konten kaputt, vergessen oder gesperrt, kommt ein Admin
  trotzdem hinein. Festgelegt wird er **einmal im Portal** unter **🔐 Admin → 👥 Benutzer & Zugang → 🆘 Notzugang** (Name + Passwort,
  mindestens 12 Zeichen, zweimal eingeben; ist die Anmeldung älter als 10 Minuten, fragt das Portal nach dem eigenen Passwort).
- Das Portal verteilt ihn an **HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot und N8 Gateway** (alle Systeme mit Widget) und über
  **Master & Backup** an den Backup-Server. Er gilt auch im Portal selbst.

**Verteilen, Stand, Widerruf**
- Beim Festlegen und Widerrufen fragt das Portal **sofort** alle Systeme ab, danach reist der Stand mit jeder normalen Abfrage mit.
- Neue Übersicht **🛰️ Systeme**: je System ✅ aktuell, ⏳ alter Stand, – noch keine Rückmeldung oder 🚫 abgelehnt, mit Zeit der letzten
  Rückmeldung und Fehler der Abfrage; Knopf **🔄 Jetzt verteilen**.
- **🗑️ Widerrufen** sperrt den Notzugang überall; Konten, die er auf den Systemen und hier angelegt hat, werden samt Sitzungen gelöscht.
- Jeder Stand trägt eine **Revision** (Zeit in ms) – ein System übernimmt nur eine neuere, ein alter Stand hebt keinen Widerruf auf.

**Anmelden**
- Im normalen Anmeldefenster. Beim ersten Gebrauch entsteht ein Admin-Konto mit dem Namen des Notzugangs (Anzeigename „🆘 Notzugang“,
  ohne nutzbares eigenes Passwort, ohne Postfach). Sitzung höchstens 12 Stunden, „angemeldet bleiben“ gilt nicht.
- **5 falsche Passwörter in 15 Minuten** sperren den Notzugang 15 Minuten (zusätzlich zur Sperre je Adresse).
- **2FA bleibt freiwillig**: Der Notzugang hat keinen zweiten Faktor und gilt auch, wenn 2FA für Admins Pflicht ist. Der Sudo-Modus
  („mit Passwort bestätigen“) nimmt beim Notzugang dessen Passwort.
- Nur Anmeldefenster – nicht für Mailprogramme, App-Passwörter oder OAuth.

**Protokoll und Sicherheits-Mail**
- Jede Anmeldung mit dem Notzugang – im Portal oder auf einem System – und jede Sperre steht im **📜 Protokoll** der Seite (System,
  Konto, Adresse) und im Audit-Protokoll (`emergency_login`, `emergency_set`, `emergency_revoked`, …).
- Alle Admins bekommen eine **🔔 Sicherheits-Mail** „🆘 Notzugang: …“ (mit N8 Mail und eingeschalteten Sicherheits-Mails). Jedes
  Ereignis nur einmal (gemerkt unter `n8.emergency.seen`, gespiegelt – der Backup mailt nicht noch einmal).

**Sicherheit**
- Gespeichert und übertragen wird **nur der scrypt-Hash** (N = 2¹⁴, r = 8, p = 1), nie das Passwort.
- Transport im **Portal-Feed** (`n8feed.py`): verschlüsselt und signiert mit dem Sync-Schlüssel des Widgets (HMAC-SHA-256),
  höchstens 5 Minuten alt, nur einmal gültig; über HTTPS zusätzlich mit Zertifikatsprüfung. Kein neuer offener Endpunkt.
- Die Rückmeldung der Systeme (Revision, Anmeldungen mit Adresse) wird aus der Zusammenfassung herausgenommen und **nie öffentlich**
  in den Widgets gezeigt.
- Systeme lehnen unvernünftige scrypt-Werte ab und können den Notzugang im eigenen Adminbereich ablehnen.

**Master & Backup**
- Registry: `n8.emergency` (Festlegung, Protokoll, gemeldete Ereignisse) wird gespiegelt, `n8em.delivery` (was bei welchem Widget
  angekommen ist) bleibt je Server.

**Technik**
- Neu: `frnadn/n8_emergency.py` (**N8 Notzugang 1.0**, gemeinsamer Baustein, in allen N8-Repositorys gleich), `frnadn/emergency.py`,
  `static/admin-emergency.js`; API `GET/POST /api/admin/emergency`, `POST /api/admin/emergency/revoke`, `POST /api/admin/emergency/deliver`.
- Tests: `tests/test_emergency.py` (Hash, Revisionen, Sperre, Ablehnen, Verteilen über den Feed, Rückmeldung, Mail, Anmeldung im Portal
  auch bei 2FA-Pflicht, Widerruf).
- Doku: [docs/de/notzugang.md](docs/de/notzugang.md), Verweis in [docs/de/sicherheit.md](docs/de/sicherheit.md).

## 2.70.0 – 2026-12-02

### 🔒 Sicherheit verbessert · Bausteine für alle N8-Systeme

- **EWS:** Eine DTD wird im ganzen Vorspann der SOAP-Anfrage erkannt und abgelehnt, nicht nur in den ersten 4 KB.
- **N8 DB-Wartung 1.1:** neue Klasse `Weekly` für Systeme ohne eigenen Zeitplan – damit pflegen jetzt auch HBlink4, N8 Hotspot,
  N8 Crosslink und N8 Gateway ihre SQLite-Datenbank einmal pro Woche (Regel für alle N8-Systeme). Im Portal ändert sich nichts.
- **N8 Admin-Kit angeglichen:** `scripts/n8-admin.sh` ist wieder in allen N8-Systemen gleich. Die Root-Helfer (Keep-Alive,
  Absturz-Wächter, Rechte) fassen den Datenordner nur noch mit den Rechten des Dienstes an und folgen keinem Symlink (aus N8 Gateway
  0.10.1); dazu der Erweiterungspunkt `n8_keepalive_extra` des Hotspots.
- Doku: *Sicherheit* um „Verbindungen zwischen den N8-Systemen“ mit Übersichtsbild ergänzt (`docs/images/n8-verbindungen.png`).
- Tests: `tests/test_n8_hardening.py`.

## 2.69.0 – 2026-12-02

### ⬇️ Download-Center: eigener Menüpunkt, besser sortiert, offen für Gäste – Dateien mit Benutzerkonto

**Eigener Menüpunkt im Menüband**
- Neuer Menüpunkt **⬇️ Downloads** direkt neben 📰 News – auf der Portal-Seite und im Live-Dashboard (dort führt er zur
  Portal-Domain, `downloads_url` in `/api/info`). Auf `/downloads` ist er der aktive Menüpunkt, der Seitentitel heißt „Downloads – …“,
  die Überschrift „Neueste News“ verschwindet dort.
- Der Menüpunkt ist **für alle sichtbar**, auch ohne Anmeldung.

**Gut sortiert: Projekt → Bereich → Version → Plattform**
- **Alle Dateien einer Version stehen zusammen** (z. B. Windows, macOS und Linux des Image-Builders). Bisher wurde nur die erste Datei
  der neuesten Version als „neueste“ gezeigt, die übrigen rutschten zu den älteren Versionen. Jede Version hat eine Kopfzeile mit Nummer,
  *neueste* und Datum; ältere Versionen liegen gesammelt zum Aufklappen darunter.
- **Plattform je Download**, von selbst erkannt aus Dateiname, Titel und Adresse: 🪟 Windows, 🍎 macOS, 🐧 Linux, 🤖 Android, 📱 iOS,
  🍓 Einplatinenrechner (`.img`, Raspberry Pi, Orange Pi, Tinkerboard, DietPi …), 🧾 Quellcode (GitHub-Archive), 📄 PDF – als Schild
  am Download und in dieser Reihenfolge innerhalb einer Version.
- **🔎 Suche** über Titel, Beschreibung, Version, Dateiname und Plattform, **Sortieren** nach Projekt (Standard), *Neueste zuerst*,
  *A–Z* oder *Am häufigsten geladen* (merkt sich der Browser) und **Plattform-Knöpfe** zum Filtern.
- Jede Projektkarte hat ↗ für die eigene Adresse (`/downloads/gateway` …); die neueste Version zeigt zusätzlich das Datum.

**Gäste sehen alles – Datei-Downloads nur mit Benutzerkonto**
- Ohne Anmeldung ist das ganze Download-Center sichtbar, **Links** (GitHub-Releases, Handbücher …) funktionieren für alle.
- **Dateien, die auf dem Server liegen**, tragen für Gäste **🔒 Anmelden**; oben steht ein Hinweis mit Knopf *Anmelden*. Der Klick
  öffnet das Anmeldefenster, danach startet der Download sofort. Gilt auch für den Kasten ⬇️ Downloads am Rand der News.
- `/dl/<Nummer>` einer Datei leitet Gäste auf `/downloads?login=<Nummer>` (Anmeldefenster öffnet sich von selbst) – die Datei wird
  nicht ausgeliefert und nicht gezählt. Jedes Benutzerkonto genügt.
- Neue Einstellung *Portal-Seite → **Downloads: Dateien nur für angemeldete Benutzer*** (`downloads.login_for_files`, Standard an).
- `GET /api/portal/downloads` liefert zusätzlich `platforms`, `files_locked`, `logged_in`, je Download `platform` und `locked`, je
  Bereich `versions` (Dateien einer Version zusammen). Die flache Liste `items` bleibt für ältere Seiten und MCP erhalten.

**Übersetzungen, Tests, Doku**
- Neue Texte in Deutsch, Englisch, Französisch, Spanisch, Italienisch, Niederländisch, Schwedisch und Ungarisch.
- Tests: Plattform-Erkennung, Versionen zusammen, Gäste (Links frei, Dateien gesperrt, Weiterleitung ohne Zählung), Benutzer ohne
  Adminrechte, Einstellung aus, Menüpunkt in Portal und Dashboard.
- Handbuch [docs/de/portal.md](docs/de/portal.md#auf-der-portal-seite) mit neuen Screenshots (Menüband, Download-Center für Gäste,
  Sortierung, Anmeldefenster, Projekt, Handy).

## 2.68.0 – 2026-12-02

### 📂 N8-Mail: Ordner wie bei Exchange – und 🪟 N8M, der Web-Client im Stil von Outlook im Web

**Ordner auf der obersten Ebene, Unterordner überall**
- Der Webmailer zeigt die Ordner jetzt als **echten Baum** wie Outlook: Posteingang, Entwürfe, Gesendet, Papierkorb, Spam, danach die
  **eigenen Ordner auf der obersten Ebene** (alphabetisch, Umlaute richtig einsortiert), Unterordner eingerückt mit ▾/▸ zum Zuklappen.
  Ordnernamen mit Umlauten werden lesbar angezeigt (bisher IMAP-Kodierung wie `&ANw-bungen`).
- **＋ Neuer Ordner** (unter dem Baum, neben dem Postfachnamen oder per Rechtsklick aufs Postfach) legt Ordner **neben dem Posteingang** an –
  nicht mehr nur darunter. Der Name wird direkt im Baum getippt (Enter speichert, Esc bricht ab).
- **Rechtsklick auf einen Ordner:** *Neuer Unterordner* (unter jedem Ordner), *Umbenennen*, *Verschieben ›* (oberste Ebene oder unter
  einen anderen Ordner, mit Pfad), *Alle als gelesen markieren*, *Ordner leeren*, *Ordner löschen*.
- **Löschen wie bei Exchange:** ein Ordner wandert mit allem Inhalt in den **Papierkorb** (bei gleichem Namen mit „(2)“); dort gelöscht ist
  er endgültig weg. *Ordner leeren* löscht in Papierkorb und Spam endgültig (im Papierkorb auch die Ordner darin), sonst wandern die Mails
  in den Papierkorb.
- **Ziehen & Ablegen:** Ordner auf Ordner = Unterordner, Ordner auf den Postfachnamen = oberste Ebene; Mails (auch mehrere angekreuzte)
  lassen sich auf einen Ordner ziehen.
- **Regeln ziehen mit:** Regeln, die in einen umbenannten oder verschobenen Ordner (oder einen Unterordner davon) verschieben oder kopieren,
  zeigen danach auf den neuen Namen. **ActiveSync-Handys behalten die Ordner-IDs** (auch der Unterordner) – kein doppeltes Laden.
- „Verschieben“ im Menüband, im Rechtsklickmenü der Mails und in den Regeln zeigt die Ordner mit Pfad (*Vereine / DARC*).
- Standardordner bleiben geschützt; Rechte in freigegebenen Postfächern: anlegen mit **Ändern**, umbenennen/verschieben mit **Ändern +
  Löschen**, löschen/leeren mit **Löschen**.
- **Mailserver:** Der Dovecot-Namensraum `inbox` steht jetzt ausdrücklich auf `inbox = yes` und leeres `prefix` (2.3 und 2.4) –
  Mailprogramme, iPhone, ActiveSync und EWS legen Ordner damit auf der obersten Ebene an. Einmal **📮 Mailserver → Anwenden**.
- Neuer Endpunkt `POST /api/mail/folder` (`create`, `rename`, `move`, `delete`, `empty`, `read_all`); `GET /api/mail/me` und
  `/api/mail/folders` liefern je Ordner zusätzlich `label`, `parent`, `depth`, `path`, `children`, `sep`, `noselect`.
- Behoben: Die leere Leiste „Automatische Antworten“ war im Ordnerbereich als graue Fläche zu sehen; der Speicherbalken war im hellen Modus
  unsichtbar.

**🪟 N8M – N8-Mail als eigener Web-Client**
- Neue Seite **`/n8m`** (und **`/owa`** als Weiterleitung): N8-Mail im ganzen Fenster, aufgebaut wie **Outlook im Web** – Kopfleiste in
  N8-Blau mit ▦ App-Starter, N8-Mail-Logo und „N8M“, großer Suche in der Mitte, 🏖️ automatische Antworten, 🌙/☀️ hell/dunkel,
  ⚙️ Einstellungen (Abwesenheit, Regeln, Signaturen, Handy & Outlook, Sicherheit & Anmeldung), Sprache und Kürzel mit Konto-Menü.
- Darunter **App-Leiste, Menüband, Ordnerbaum, Liste und Lesebereich als helle Karten** auf grauem Grund; **dunkler Modus** im
  N8-Nachtlook auf Knopfdruck. Tastatur: **/** Suche, **N** neue Mail.
- **Eigene Domain:** neues Ziel **✉️ N8M Web-Client** unter 🔒 Domains & HTTPS; Namen mit `n8m.`, `webmail.` oder `owa.` zeigen N8M von
  selbst – auch ohne Portal-Seite. Seitenstatistik zählt N8M als Bereich *Mail*.
- **Anmeldung** mit dem N8-Anmeldefenster (Mailadresse oder Benutzername, zweiter Faktor, Passkeys) und N8-Mail-Logo; läuft die Sitzung
  ab, erscheint es wieder, ohne dass N8M neu lädt.
- **Handy:** ☰ öffnet den Ordnerbaum als Schublade, die Suche bleibt in der Kopfleiste.
- Eigenes Manifest `/n8m.webmanifest` („N8M“, N8-Mail-Icon-Set) für *Zum Home-Bildschirm*.
- Im Webmailer des Dashboards öffnet **🪟 N8M** in der App-Leiste den Web-Client.

**Sonstiges**
- Neue Texte auf Deutsch (Ordnerverwaltung, N8M).
- Master → Backup: keine neuen Tabellen oder Einstellungen; die Ordner liegen im Postfach, die Regeln in `mail_rules` (wie bisher abgeglichen).
- Doku: [E-Mail](docs/de/email.md) – neue Abschnitte *Ordner wie bei Exchange* und *N8M – der Web-Client* mit Screenshots;
  [Admin-Portal](docs/de/adminbereich.md) – Ziel *N8M Web-Client* für Domains.
- Tests: `tests/test_mail_folders.py` (Baum und Reihenfolge, Namen, oberste Ebene und Unterordner, umbenennen/verschieben/löschen/leeren,
  Regeln und ActiveSync-IDs ziehen mit, Rechte im freigegebenen Postfach, Dovecot-Namensraum, Seiten `/n8m`, `/owa`, Domain-Ziel).

## 2.67.0 – 2026-12-01

### 🗞️ News-Übersicht wie eine Tageszeitung – und schlankere Grafiken

**Zeitungskopf und Rubriken**
- Über den News steht ein **Zeitungskopf**: heutiges Datum (z. B. *Dienstag, 1. Dezember 2026*), Name des Portals und Zahl der
  Meldungen, darunter groß **Nachrichten** in Serifenschrift.
- Die Kategorien sind jetzt **Rubriken**: eine schlichte Leiste in Großbuchstaben zwischen Doppel- und Einfachlinie, ohne Symbole,
  durch feine Linien getrennt.

**Titelseite**
- **Aufmacher** auf zwei Dritteln der Breite mit **schlanker Grafik** (3:1, höchstens 220 px statt bisher bis zu 380 px), Rubrik,
  Schlagzeile in Serifenschrift, Anreißer, Datum · Autor · Lesezeit und *Weiterlesen*. Bannerlogos bleiben ganz sichtbar.
- Daneben, durch eine **Spaltenlinie** getrennt: **Kurz gemeldet** – die nächsten drei Meldungen ohne Bild, je Rubrik, Schlagzeile,
  zwei Zeilen Text und Datum.
- **Weitere Meldungen** in **drei Spalten mit Spaltenlinien** (bis zu sechs), mit kleinem Bild, Rubrik, Schlagzeile und kurzem Anreißer.
- **Archiv**: alle weiteren Meldungen zweispaltig als Einzeiler – Datum, Rubrik, Titel. *Ältere News* lädt weitere ins Archiv.
- Alles auf **einer ruhigen Zeitungsseite** statt vieler einzelner Kästen; Rubriken als farbige Großbuchstaben (Info blau,
  Wichtig orange, Technik blau, Termin violett, Netz & Räume grün).
- Handy: eine Spalte in derselben Reihenfolge; Rubrikleiste wischbar.
- Standard für *News je Seite* jetzt **13** (Aufmacher + 3 Kurzmeldungen + 6 in Spalten + 3 im Archiv).

**Schlankere Grafiken**
- Aufmacher-Grafik deutlich flacher (siehe oben).
- Im Artikel: Kopfbild als Banner höchstens 240 px hoch; das **Systemlogo oben in Release-News** höchstens 220 px statt über die
  volle Breite – gilt auch für alle bereits veröffentlichten Release-News.

**Sonstiges**
- Neue Texte auf Deutsch: *Nachrichten*, *Kurz gemeldet*, *Archiv*, *Meldung/Meldungen*.
- Doku: [Portal](docs/de/portal.md) – neuer Abschnitt *Aufgebaut wie eine Tageszeitung* mit Screenshots.
- Test: Zeitungsaufbau der Portal-Seite und Standard *News je Seite*.

## 2.66.0 – 2026-12-01

### ⚡ Widgets der anderen N8-Systeme live – die Systeme schicken selbst, bei wenig Verkehr

Die Widgets von HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot und N8 Gateway auf der Portal-Seite waren bisher nur so aktuell wie die
letzte Abfrage (Standard alle 30 s) – und das Portal fragte auch in ruhigen Stunden jedes System 2 880-mal am Tag. Jetzt **schicken die
Systeme ihre Änderungen selbst** (Push), und die Portal-Seite zeigt sie sofort über den Datenstrom aus 2.59.

- **Neuer Endpunkt `POST /api/n8/feed/push`:** nimmt die verschlüsselte Zusammenfassung eines Systems an (Kopf `X-N8-Feed-Widget` =
  Nummer des Widgets, Körper mit dem Sync-Schlüssel des Widgets versiegelt wie der Feed), speichert sie und gibt sie sofort an alle offenen
  Portal-Seiten weiter. Ein Durchgang auf DMR steht damit in etwa einer Sekunde im Widget statt bis zu 30 s später.
- **Wenig Verkehr:** Die Systeme schicken nur bei einer **echten Änderung** (die Uhrzeit zählt nicht), höchstens 1× je Sekunde, sonst alle
  **5 Minuten** ein Lebenszeichen. Systeme mit Push fragt das Portal nur noch **alle 15 Minuten** (statt alle 30 s) – in einer ruhigen
  Stunde etwa 16 statt 120 Nachrichten je System, **rund 85 % weniger**.
- **Automatisch und rückwärtskompatibel:** Das Portal schickt in jeder Feed-Anfrage mit, wohin gepusht werden darf
  (`data["push"]`). Systeme mit neuem `n8feed.py` fangen damit von selbst an, ältere werden wie bisher gefragt. Bleibt das Lebenszeichen
  6 Minuten aus, fragt das Portal wieder im normalen Abstand.
- **Sicherheit:** derselbe Sync-Schlüssel, jede Nachricht nur einmal und höchstens 5 Minuten gültig (Schutz gegen Wiederholung), höchstens
  64 KB und 2 Nachrichten je Sekunde und Widget, nur für eingeschaltete Widgets eines fremden Systems. **N8 Hotspot und N8 Gateway dürfen
  nur aus dem lokalen Netz pushen.** Ist die Portal-Seite aus, gibt es 404.
- **`n8feed.py` (für alle N8-Systeme gleich):** neu `Pusher` (die Seite des Systems: merkt sich das Push-Ziel aus jeder Anfrage des
  Portals, prüft jede Sekunde auf Änderungen, sendet, wartet bei Fehlern länger – 5 s bis 5 min –, hört nach 30 min ohne Anfrage
  des Portals auf und bei 403/404/410 bis zur nächsten Anfrage), `push_target()`/`push_target_from()` (Ziel bauen und prüfen) und
  `open_push()` (die Seite des Portals).
- **Autorensystem → 🧩 Widgets:** Ein System, das pusht, trägt **⚡ Push** neben „✓ Live-Daten“.
- **Datenbank:** neue Spalte `portal_widgets.push_at` (Zeit des letzten Push); im Master-Backup-Abgleich wie `ok_at` als flüchtig
  geführt (jeder Server bekommt seine Pushes selbst; der Backup schickt kein Push-Ziel und fragt wie bisher).
- **Für die anderen Systeme** sind es drei Zeilen (neues `n8feed.py` übernehmen, `Pusher` starten, `pusher.note` im Feed-Endpunkt) –
  beschrieben in `docs/de/portal.md`, Abschnitt „⚡ Die anderen Systeme schicken selbst“.
- Tests: `tests/test_widget_push.py` (Ziel, Prüfungen, Pusher mit Änderung/Lebenszeichen/Rückzug/Wartezeit, Endpunkt, LAN-Regel, seltene
  Abfrage, Pusher → Portal von Ende zu Ende).

## 2.65.0 – 2026-12-01

### 🔗 Impressum & Datenschutz vom Portal übernehmen (N8 Legal 1.1)

Impressum und Datenschutzerklärung mussten bisher auf **jedem** N8-System einzeln eingetragen werden. Jetzt übernehmen alle Systeme die
Angaben **standardmäßig vom N8-Portal** (`https://www.auf-der-nachtschicht.de`) – gepflegt wird nur noch dort, und überall steht dasselbe.

- **Neuer Kasten „🔗 Quelle der Angaben“** unter *⚙️ Admin → 🎨 Darstellung → ⚖️ Impressum & Datenschutz*: **🔗 Vom Portal übernehmen**
  (Standard) oder **✏️ Eigene Angaben**, Adresse des Portals, **🔄 Jetzt abgleichen** und der Stand (übernommen von, geändert am,
  zuletzt geprüft, letzter Fehler). Beim Übernehmen sind die Felder gesperrt und nur zum Ansehen; Speichern und „Standard“ sind ausgeblendet.
- **Synchronisiert wird nur bei Änderung.** Jedes System fragt stündlich (Start nach 1,5–5 Minuten, danach jede Stunde mit etwas Streuung)
  beim Portal nach und schickt dabei den **ETag** des zuletzt übernommenen Stands mit (`If-None-Match`). Ist am Portal nichts geändert,
  antwortet es mit **HTTP 304 ohne Inhalt** – nichts wird übertragen oder gespeichert. Nach einer Änderung am Portal kommen die neuen
  Angaben und werden mit einer **SHA-256-Prüfsumme** geprüft; passt sie nicht, bleibt der alte Stand.
- **Übernommen werden die Angaben, nicht der fertige Text.** Die Vorlage der Datenschutzerklärung wird weiter auf jedem System aus seinen
  **eigenen Funktionen** erzeugt (z. B. Zello bei N8 Crosslink, E-Mail-Postfächer beim Portal). Ein eigener Datenschutztext und die
  Zusatztexte des Portals kommen mit.
- **Das Portal erkennt sich selbst:** Jedes System hat eine eigene Kennung; bekommt es beim Abruf die eigene zurück, ist es die **Quelle**
  („🏠 Dieses System ist die Quelle“) und bleibt änderbar. Das gilt auch für den Backup des Portals und verhindert Kreisläufe, wenn zwei
  Systeme gegenseitig voneinander übernehmen würden.
- **Bestehende Installationen anderer Betreiber bleiben unangetastet:** Wer schon eigene, bestätigte Angaben hat, die vom Portal abweichen,
  wird beim ersten Abgleich auf „Eigene Angaben“ gestellt. Alle anderen übernehmen vom Portal.
- **Fehler** (Portal nicht erreichbar, ungültige Antwort, falsche Prüfsumme): der zuletzt übernommene Stand bleibt, der Fehler steht im
  Kasten und im Hinweisbalken für Admins sowie im Log.
- **Neue Adressen:** `GET /api/legal/export` (öffentlich, die Angaben stehen ohnehin im Impressum; mit `ETag`/304),
  `POST /api/admin/legal/source` und `POST /api/admin/legal/sync` (Admins). Umschalten steht im Admin-Protokoll (`legal_changed`).
- **Master & Backup:** Der Stand der Übernahme liegt in `kv` unter `n8.legal.sync` und wird wie `n8.legal` zum Backup gespiegelt
  (Registry-Test ergänzt).
- **N8 Legal 1.1** (`frnadn/n8_legal.py`, `static/n8-legal.js`) ist abwärtskompatibel: Ohne `sync_load`/`sync_save` verhält sich der
  Baustein wie 1.0. **Für HBlink4-FreeRadioID, N8 Crosslink, N8-HotSpot und N8-Gateway** müssen die beiden Dateien übernommen und
  `sync_load`/`sync_save`, `GET /api/legal/export`, `POST /api/admin/legal/source|sync` und der stündliche Abgleich verdrahtet werden.

Doku: [docs/de/impressum-datenschutz.md](docs/de/impressum-datenschutz.md)

## 2.64.0 – 2026-12-01

### 📏 Widgets behalten ihre Größe – Räume als schlanke Badges

<p align="center"><img src="docs/images/portal-frn-widget.png" alt="Der Kasten FRN mit fester Größe und schlanken Raum-Badges" width="42%"></p>

Nachbesserung zu 2.59 (Kasten FRN und Funkdisplay-Widgets): Beim Live-Aktualisieren haben sich die Widgets bisher manchmal in der Höhe verändert – etwa, wenn
jemand zu sprechen begann oder aufhörte, wenn ein zweiter Raum Sendung hatte, wenn neue Einträge unter *Zuletzt gehört* kamen
oder wenn viele Räume umbrachen. Die Seite darunter rutschte dann mit.

- **Feste Größe:** Jedes Widget hat jetzt in allen Zuständen dieselbe Höhe. Im Kasten **FRN** und bei HBlink4, Crosslink, Hotspot
  und Gateway hat das Display immer genau **zwei Zeilen** für *wer spricht* (RX/QRV und darunter Name, Raum oder *zuletzt: …*).
  Sprechen mehrere gleichzeitig, steht **„+1 RX“** in der zweiten Zeile (Maus darauf zeigt, wer), statt dass weitere Zeilen dazukommen.
- **Zuletzt gehört hat feste Zeilen:** Im Kasten FRN immer 4 Zeilen, bei den anderen Systemen so viele, wie das System schickt
  (höchstens 5). Fehlende Einträge stehen als blasses „–“ da. Lange Namen werden mit „…“ gekürzt, statt umzubrechen.
- Ziffern haben gleiche Breite (Laufzeit, Zahlen, „vor x Min.“), damit nichts zur Seite springt.
- **Räume als schlanke Badges:** eine einzige Zeile mit kleinen Pillen (18 px hoch, Name und Anzahl), in fester Reihenfolge.
  Der Raum mit Sendung leuchtet magenta, leere Räume sind blass. Passen nicht alle hinein, steht „+n“ am Ende (Maus darauf zeigt
  die übrigen), und der Rand blendet weich aus.
- **Fehler behoben:** Leere Räume und leere Zeilen bekamen durch eine allgemeine Regel der Portal-Seite (`.empty`) einen großen
  Innenabstand und machten den Kasten unerwartet hoch.
- Doku `docs/de/portal.md` und Screenshots aktualisiert.

## 2.63.0 – 2026-12-01

### 👁️ News-Übersicht augenfreundlicher und übersichtlicher – und ein 📰 News-Ticker unter der Kopfzeile

**Ruhigere Optik der News-Übersicht**
- Karten, Aufmacher und Liste stehen auf **ruhigen, festen Flächen** mit feiner Linie statt auf Glas mit Leuchten und Farbverläufen.
  Titel in gedämpftem Weiß, Texte in weichem Grau, größerer Zeilenabstand (1,65) – angenehmer zu lesen, besonders abends. Eigene
  Farbwerte für das helle Thema.
- **Kategorie als kleines Etikett mit Farbpunkt** (Info, Wichtig, Technik, Termin, Netz & Räume) – auch auf den Bildern, ohne bunte
  Flächen und ohne Emoji. Die Marke *Neu* ist dezent in der Akzentfarbe.
- **Metazeile als reiner Text** – *Datum · Autor · Lesezeit* statt drei Symbolen.
- **Nichts springt**: Karten heben sich beim Überfahren nur leicht ab, Bilder zoomen nicht mehr; Fokus mit der Tastatur deutlich sichtbar.
- Weichgezeichneter Hintergrund hinter Bannerlogos dunkler und weniger bunt; Platzhalter für News ohne Bild in ruhigen Tönen.

**Mehr Struktur**
- Drei klare Stufen: **Aufmacher** → **Weitere Meldungen** (vier Karten) → **Ältere News** als ruhige Liste (kleines Bild, Etikett,
  Datum, Lesezeit, Titel, eine Zeile Anreißer, Pfeil). *Ältere News* lädt weitere Einträge in diese Liste.
- Kartenbilder im flacheren Rahmen 12:5 (bisher 2:1) – die Seite wird kürzer, Bannerlogos füllen die Breite und bleiben ganz.
- Titel auf den Karten höchstens zwei Zeilen; Aufmacher-Bild höchstens 380 px hoch.
- Handy: Liste mit kleinem Bild und zweizeiligem Titel.

**📰 News-Ticker unter der Kopfzeile**
- Neu im **Live-Dashboard**: eine schmale Leiste direkt unter Kopfzeile und Statusleiste über die ganze Seitenbreite, mit kleinem
  Abstand zu allem – links **📰 News**, in der Mitte die neuesten Schlagzeilen (Symbol, Datum, Titel), rechts **Alle News →**.
- Läuft langsam, **hält unter der Maus** und bei Tastaturfokus an, steht still, wenn alles hineinpasst, und ohne Bewegung bei
  „Bewegung reduzieren“. Angeheftete News vorne, *Wichtig* in Orange. Holt alle 5 Minuten neue Schlagzeilen; ohne News unsichtbar.
- Für **alle N8-Systeme**: Der Ticker steckt in **N8 Kit 1.7.0** (`N8Kit.ticker({ src })`, Aussehen in `n8-header.css`). Andere
  Projekte kopieren die beiden gemeinsamen Dateien und ergänzen eine Zeile – die passende Zeile steht unter ✍️ Autorensystem →
  ⚙️ Portal-Seite.
- Neue öffentliche API `GET /api/portal/ticker` (nur veröffentlichte Titel, `Access-Control-Allow-Origin: *`, 60 s Cache), Links
  zeigen auf die Portal-Domain.
- Neue Einstellungen: *News-Ticker unter der Kopfzeile* (Standard an), *Schlagzeilen im Ticker* (1–15, Standard 6).

**Sonstiges**
- Neue Texte auf Deutsch (Einstellungen, Hinweis im Autorensystem); der Ticker selbst spricht Deutsch und Englisch über das N8 Kit.
- Doku: [Portal](docs/de/portal.md) – Abschnitte *Ruhiger und übersichtlicher* und *News-Ticker* mit Screenshots,
  [Dashboard](docs/de/dashboard.md) – Hinweis unter *Kopfzeile und Menü*.
- Tests: Ticker-API (angeheftete zuerst, keine Entwürfe, CORS, Anzahl, abschaltbar), Dashboard lädt den Ticker, N8 Kit 1.7.0.

## 2.62.0 – 2026-12-01

### 🗂️ Download-Center mit Kategorien: Projekt → Software / Handbuch

Das Download-Center ist jetzt in **zwei Ebenen** sortiert: die **Oberkategorie ist das Projekt** (ADN-FRN-Server, N8 Mail, N8 Crosslink,
HBlink4 DMR … – mit Logo aus dem N8schicht-Logo-Set), darunter die **Unterkategorie (Bereich)**: 💾 **Software**, 📘 **Handbuch**,
dann 🔧 Firmware, 💿 System-Image, ⚙️ Konfiguration, 🖼️ Bilder & Medien, 📦 Sonstiges. Downloads ohne Projekt stehen unter *Allgemein*.

- **Portal-Seite `/downloads`:** oben Projekt-Knöpfe mit Anzahl, darunter je Projekt eine Karte mit den Bereichen nebeneinander. Die
  **neueste Version** steht hervorgehoben vorn (Marke *Neueste*), ältere Versionen klappen darunter auf. Jedes Projekt hat eine eigene
  Adresse **`/downloads/<projekt>`** (z. B. `/downloads/frn`, `/downloads/mail`) – darauf verlinken die Release-News.
- **Release-News sortieren automatisch ein:** `release_announce` (MCP) legt jeden Download der Release im Projekt der News ab, erkennt
  Handbücher (Titel/Adresse mit *Handbuch*, *Anleitung*, *Manual*, `.pdf`, `/docs/`) als 📘 Handbuch, alles andere als 💾 Software.
  Mit einem GitHub-Link legt Claude **Softwarepaket** (Quellpaket des Tags `v<Version>`) und **Handbuch** (`docs/de` des Tags) selbst an,
  wenn die Release keinen eigenen Download dieses Bereichs mitbringt (`auto_downloads`, abschaltbar; `tag` für andere Tag-Namen).
  Dieselbe Release noch einmal erzeugt keine doppelten Einträge. Der Abschnitt *⬇️ Downloads* im Artikel zeigt Symbol je Bereich und
  verlinkt das Projekt im Download-Center.
- **Höchstens 5 Versionen:** je Projekt und Bereich bleiben nur die **neuesten 5 Versionen** (Versionsnummer richtig sortiert, 2.10 nach
  2.9). Ältere werden beim Speichern einer neuen Version **samt Datei** entfernt und im Protokoll vermerkt (`download_pruned`,
  `mcp_download_pruned`). Mehrere Dateien derselben Version zählen als eine Version. Einstellung *Downloads: Versionen je Projekt und
  Bereich behalten* (Portal-Seite, 0 = alle behalten); im Autorensystem direkt über *Ändern* einstellbar.
- **📌 Immer behalten:** einzelne Downloads (z. B. eine allgemeine Kurzanleitung) bleiben dauerhaft und zählen nicht mit.
- **Autorensystem → ⬇️ Downloads:** Filter je Projekt, Tabelle nach Projekt gruppiert (Bereich, Titel, Version, 📌), Formular mit
  *Bereich* und *Projekt* statt *Kategorie* und *System (Logo)*, Hinweis nach dem Speichern, wie viele ältere Versionen entfernt wurden.
- **Bestehende Downloads** werden beim ersten Start einmal einsortiert: das Projekt wird aus Titel/Adresse erkannt (z. B. *ADN-FRN*,
  *HBlink*, *Crosslink*, *N8 Mail*), Handbücher aus *Sonstiges*/*Software* wandern nach 📘 Handbuch. Es wird dabei nichts gelöscht.
- MCP: `download_save` und `release_announce` kennen `keep` (📌), `category` wird erraten, wenn sie fehlt; `downloads_list` filtert nach
  `project` und liefert mit `tree=true` die Projekt-/Bereichs-Struktur. `/api/portal/downloads` liefert zusätzlich `projects` und `keep`
  (und filtert mit `?project=`).

### Technik

- Tabelle `downloads`: neue Spalte `keep` (Migration beim Start). Neue Einstellung `downloads.keep_versions` (Standard 5) – wird wie alle
  Einstellungen auf das Backup übernommen; die Einsortier-Markierung `migr.dl_tree` bleibt je Server lokal. Keine neue Tabelle, der
  Master-Backup-Abgleich der Downloads (Einträge und Dateien) bleibt wie gehabt.
- Artikel dürfen auf `/downloads` und `/downloads/<projekt>` verlinken (`htmlsafe`).

### Tests und Doku

- Neue Tests `tests/test_download_center.py`: Versionsreihenfolge, Erkennen von Projekt und Handbuch, Baum Projekt → Bereich,
  nur die neuesten 5 Versionen (📌 bleibt, Datei wird mit entfernt, gespeicherter Eintrag bleibt immer), Einstellung, Migration,
  Release-News mit automatischem Paket und Handbuch, eigenes PDF-Handbuch, keine Doppelten.
- `docs/de/portal.md`: Abschnitt *Download-Center mit Projekten und Bereichen* mit neuen Bildschirmfotos (erfundene Demo-Daten).

## 2.61.0 – 2026-12-01

### 🔀 Backup im Standby leitet FRN-Stationen an den Master weiter

Seit 2.55 bleibt der FRN-Server des Backups im **💤 Standby** aus, solange der Master läuft. Web-Anfragen wurden schon zum Master
umgeleitet – Stationen, die sich mit ihrem FRN-Client trotzdem noch beim Backup melden (alte Serveradresse im Client, DNS-Cache,
Ausweichadresse nach einem Ausfall), bekamen dort aber **keine Antwort**. Jetzt landen sie automatisch auf dem Master.

- **So funktioniert es:** Im Standby lauscht das Dashboard des Backups selbst auf seinem **FRN-Port** (Standard TCP 10024) und reicht
  jede Verbindung Byte für Byte an den FRN-Server des Masters weiter. Das FRN-Protokoll wird nicht verändert – für die Station ist es,
  als wäre sie direkt mit dem Master verbunden: gleicher Raum, gleiche Durchsagen, gleicher Chat.
- **Nur der FRN-Port.** Alle anderen Ports des Backups (Web, Mail …) bleiben, wie sie sind – Web-Anfragen werden wie bisher per
  HTTP-Umleitung zum Master geschickt.
- **Übernahme hat Vorrang:** Ist der Master 3 Minuten weg, in Wartung oder wird der Standby ausgeschaltet, endet die Weiterleitung
  **sofort**: Der Port wird freigegeben, die weitergeleiteten Verbindungen werden getrennt und erst **danach** startet der eigene
  FRN-Server des Backups. Die Stationen verbinden sich dann neu – jetzt mit dem Backup. Auch jeder andere Start des FRN-Servers
  (Knopf *Starten*, Wiederherstellung, Update) gibt den Port vorher frei; zwei Programme auf demselben Port gibt es nie.
- **Ziel des Masters:** Standard ist die FRN-Adresse und der FRN-Port, die der Master bei jeder Prüfung selbst meldet (sonst der Host
  aus *Dashboard des Partners* und der eigene FRN-Port). Beides lässt sich im Adminpanel fest einstellen.
- **Schutz vor Schleifen:** Zeigt das Ziel auf den Backup selbst (z. B. weil der DNS-Name nach einem Ausfall noch auf den Backup zeigt),
  startet die Weiterleitung nicht und der Kasten sagt warum – dann die IP des Masters als Ziel eintragen.
- **Grenzen gegen Missbrauch:** höchstens 400 Verbindungen gleichzeitig und 12 je Absender-IP; Verbindungen ohne ein Byte in
  30 Minuten werden geschlossen. Der Master muss innerhalb von 10 Sekunden antworten, sonst wird die Station getrennt (ihr Client
  versucht es neu bzw. nimmt seine Ausweichadresse).
- **Anzeige:** Im Kasten *Master & Backup → 💤 Standby des Backups* neue Zeile **FRN-Stationen**: auf dem Backup Ziel, Stationen gerade
  und seit dem Start sowie eine aufklappbare Liste der weitergeleiteten Verbindungen (IP, seit wann); auf dem Master „der Backup leitet
  verirrte Stationen hierher weiter“ mit der Anzahl. Ein- und Ausschalten steht im Protokoll (`cluster_forward`).

**Hinweis:** Der Master sieht weitergeleitete Stationen mit der **IP des Backups**. IP-Sperren auf dem Master greifen für sie daher nicht
(Sperren nach Rufzeichen/E-Mail schon). Das geht bei einer reinen TCP-Weiterleitung nicht anders, auch nicht mit iptables-DNAT.

### Neue Einstellungen (Einstellungen → Master & Backup, nur auf dem Backup wirksam, nie abgeglichen)

| Einstellung | Standard | Bedeutung |
|---|---|---|
| *Standby: FRN-Stationen an den Master weiterleiten* (`cluster.standby_frn_forward`) | an | Weiterleitung im Standby ein/aus |
| *Weiterleitung: Zieladresse des Masters* (`cluster.frn_forward_host`) | leer | leer = was der Master meldet |
| *Weiterleitung: Zielport* (`cluster.frn_forward_port`) | 0 | 0 = was der Master meldet |

Die Schlüssel beginnen mit `cluster.` und bleiben damit laut Registry in `frnadn/cluster.py` auf jedem Server lokal (wie alle
Master-&-Backup-Einstellungen). Neue Tabellen, kv-Schlüssel oder Dateien gibt es nicht.

### Technik

- Neues Modul `frnadn/frnforward.py` (reines asyncio, keine neue Abhängigkeit, kein root nötig).
- `JavaServer.before_start`: wird vor jedem Start/Neustart des FRN-Servers aufgerufen und gibt den Port frei.
- Der Wächter des Standbys (jede Minute) schaltet die Weiterleitung passend ein oder aus; *🔍 Jetzt prüfen* sofort.
- Neue Schnittstelle `GET /api/admin/cluster/forward` (nur Admins); `/api/cluster/hello` meldet dem Partner den Zustand.

### Tests und Doku

- Neue Tests `tests/test_frnforward.py`: Bytes laufen zum Master und zurück, Stopp trennt Stationen und gibt den Port frei, Master
  nicht erreichbar, Port belegt, Grenze je IP, Schleifenschutz, Ziel-Vorgaben, Standby → Weiterleitung an, Einstellung aus → Port frei,
  Master 3 Minuten weg → Weiterleitung aus und danach Start des eigenen FRN-Servers, jeder FRN-Start gibt den Port frei, Status-API.
- `docs/de/master-backup.md`: Abschnitt *FRN-Stationen vom Backup an den Master weiterleiten* mit Bildschirmfotos (erfundene Demo-Daten).

## 2.60.0 – 2026-12-01

### 🛡️ 2FA-Verwaltung im Adminpanel

Neue Seite *Admin → 👥 Benutzer & Zugang → 🛡️ 2FA & Anmeldung*. **Zwei-Faktor-Anmeldung bleibt freiwillig** – die Pflicht steht ab Werk
auf *Niemand* und ändert sich nur, wenn ein Admin sie selbst einschaltet.

- **Übersicht:** Benutzer mit 2FA (Anzahl und Anteil), Admins mit 2FA, Authenticator-Apps, Passkeys, App-Passwörter und
  OAuth-Verbindungen; Hinweise bei gesperrten Codes und bei weniger als 3 übrigen Wiederherstellungscodes.
- **⚙️ Regeln** direkt auf der Seite: *Zwei-Faktor-Anmeldung Pflicht* (Niemand / Admins / Alle) und *Sicherheits-Mails*. Wer eine Pflicht
  einschaltet, sieht vorher, wie viele Benutzer noch keinen zweiten Faktor haben.
- **👥 Benutzer-Tabelle:** zweiter Faktor (📱 App, 🔑 Passkeys), übrige Codes, Mailprogramme (🔐 App-Passwörter, 🔗 OAuth,
  ✉️🔒 Passwort gesperrt), aktive Anmeldungen, letzte Anmeldung. Filter *Mit 2FA*, *Ohne 2FA*, *Admins ohne 2FA*, *Code-Sperre*,
  *Mailprogramme* und Suche.
- **Details je Benutzer – Helpdesk:** einzelnen Passkey entfernen, App-Passwort löschen, OAuth-Verbindung beenden, Code-Sperre aufheben,
  Passwort für Mailprogramme wieder erlauben, überall abmelden, 2FA zurücksetzen. Die eigene Anmeldung des Admins bleibt dabei bestehen.
- **📜 Letzte Ereignisse:** falsche Codes, Sperren, Faktoren an/aus, Passkeys, Wiederherstellungscodes, Admin-Eingriffe.
- **Rechte** wie bei *Benutzer*: Admins ändern normale Benutzer und sich selbst, nur der Superadmin auch Admins. Jeder Eingriff steht im
  Protokoll (`mfa_admin_*`) und schickt – wenn eingeschaltet – eine Sicherheits-Mail an den Benutzer. Geheimnisse zeigt die Seite nie.
- Neue Schnittstellen: `GET /api/admin/mfa`, `DELETE /api/admin/users/{id}/passkeys/{key}`, `…/app-passwords/{id}`, `…/oauth/{id}`,
  `…/sessions`, `POST …/mfa-unlock`, `…/mail-pw-unlock`.
- Keine neuen Tabellen oder Einstellungen – der Master-Backup-Abgleich bleibt unverändert.

### Tests und Doku

- Neue Tests `tests/test_admin_mfa.py`: 2FA ab Werk freiwillig, Übersicht ohne Geheimnisse, App-Passwort/OAuth entfernen,
  Code-Sperre aufheben, überall abmelden (eigene Anmeldung bleibt), Rechte Admin/Superadmin/Benutzer.
- `docs/de/sicherheit.md`: Abschnitt *2FA-Verwaltung im Adminpanel*; `docs/de/anleitungen.md`: neue Anleitung
  *2FA der Benutzer im Adminpanel verwalten*, *Handy verloren* und *2FA vorschreiben* angepasst. Neue Bildschirmfotos (erfundene Demo-Daten).

## 2.59.0 – 2026-12-01

### ⚡ Widgets der Portal-Seite laufen jetzt flüssig live

Bisher hat die Portal-Seite alle 30 Sekunden **alles** neu geladen und neu gezeichnet – Widgets, Kennzahlen und sogar die ganze
News-Liste. Das gab Sprünge, kurzes Flackern, und wer gerade sprach, tauchte im schlechtesten Fall eine halbe Minute zu spät auf.

- **Push statt Abfragen:** Die Seite hält einen Datenstrom offen (Server-Sent Events, `GET /api/portal/live`). Der Server schickt
  zuerst alles und danach **nur die Teile, die sich geändert haben** (`live`, `today`, `graph`, `widgets`, `side`). Ein Durchgang,
  eine Station, die kommt oder geht, neue Daten von HBlink4/Crosslink/Hotspot/Gateway, ein verschobenes Widget oder eine geänderte
  Einstellung stehen nach **etwa 0,4 Sekunden** auf jeder offenen Portal-Seite. Viele Ereignisse kurz hintereinander geben ein Update.
- **Kein Flackern, kein Neuaufbau:** Die Seite vergleicht das Neue mit dem, was sie zeigt, und ändert **nur die Stellen, die anders
  sind** – Kästen, Zeilen und Bilder bleiben stehen. Geänderte Zahlen leuchten kurz auf, neue Zeilen blenden weich ein, die Balken
  der Grafik wachsen weich. Mit *Bewegung reduzieren* im System gibt es keine Animationen.
- **Zählt im Browser weiter:** Die Sprechzeit (`00:42`) läuft jede Sekunde, „vor 3 Min.“ wird ohne Anfrage zu „vor 4 Min.“.
- **Sparsam für Server und Leitung:** Die Daten werden **einmal für alle Besucher** gebaut, nicht je Besucher. Ein Tab im Hintergrund
  gibt seinen Strom nach einer Minute ab. Die News werden nur noch alle 2 Minuten geprüft und nur neu gezeichnet, wenn es etwas Neues gibt.
- **Rückfall:** Höchstens 6 Ströme je Adresse und 2000 insgesamt; darüber oder hinter einem Proxy ohne Ströme fragt die Seite alle
  15 Sekunden `GET /api/portal/live?once=1` (gleiche Daten) und versucht es später wieder mit dem Strom. Für nginx steht
  `X-Accel-Buffering: no` in der Antwort – keine Änderung an der Konfiguration nötig.
- Ein Neustart wartet höchstens 5 Sekunden auf offene Ströme (vorher hätte uvicorn auf offene Verbindungen gewartet).

### 📻 Neuer Kasten „FRN“ – kompakt, mit Statistik und Grafik

<p align="center"><img src="docs/images/portal-frn-widget.png" alt="Der Kasten FRN" width="42%"></p>

Die drei Kästen *Heute*, *Räume* und *Verbinden* sind jetzt **ein** Kasten mit dem Namen **FRN**:

- **Wer gerade spricht:** **RX** und Rufzeichen groß, darunter Name, Ort und Raum, rechts die laufende Zeit. Sprechen in mehreren
  Räumen Stationen, stehen die weiteren darunter. Spricht niemand: **QRV · Ruhe** und *zuletzt: Rufzeichen · vor x Min.*
- **Zahlen von heute:** Durchgänge, Sendezeit, Stationen, Spitze online.
- **Grafik der letzten 24 Stunden:** Balken = Sendezeit je Stunde, magenta Linie = Stationen online; Maus auf einen Balken zeigt
  Uhrzeit, Durchgänge, Sendezeit und Stationen dieser Stunde. Die aktuelle Stunde leuchtet.
- **Zuletzt gehört:** die letzten vier Durchgänge mit Rufzeichen, Name, Raum und „vor x Min.“ (versteckte Räume nie).
- **Räume als Chips** mit Anzahl – der Raum mit Sendung leuchtet magenta; Räume ohne Stationen sind blasser.
- **FRN-Adresse mit ⧉ Kopieren** und der Knopf **▶ Live-Ansicht** zum Live-Dashboard.
- **Beim Update** steht *FRN* an der Stelle von *Heute*, die drei alten Kästen werden ausgeschaltet (nicht gelöscht) – unter
  ✍️ Autorensystem → 🧩 Widgets lassen sie sich wieder einschalten und verschieben. Der Titel ist frei wählbar (leer = „FRN“).

### 🎛️ Alle Widgets im Funkdisplay-Look

<p align="center"><img src="docs/images/portal-widgets.png" alt="Alle Widgets im Funkdisplay-Look" width="34%"></p>

- Jedes Widget (FRN, HBlink4 DMR, N8 Crosslink, N8 Hotspot, N8 Gateway und die alten Einzelkästen) sieht aus wie ein Funkgerät:
  **Kopf** mit Symbol, Name und **LED** (grün läuft · magenta blinkend bei Sendung · gelb/rot Störung · grau keine aktuellen Daten),
  darunter ein **dunkles Display** mit Leuchtschrift in der Akzentfarbe des Themes, feinen Rasterlinien und Monospace-Ziffern.
- Klein und trotzdem alles drauf: **wer gerade spricht** (RX), **Kennzahlen**, **Zuletzt gehört** und der Knopf **▶ Live-Ansicht**.
- **Alle Knöpfe öffnen im selben Tab** (vorher öffneten die Knöpfe der anderen N8-Systeme einen neuen Tab).

### Technik

- Neues Modul `frnadn/portalpush.py` (Hub mit Entprellung, Vergleich je Teil per Hash, Filter je Seite, Grenzen, Neu-Synchronisierung
  für Seiten, die nicht mitlesen). `GET /api/portal` und der Strom nutzen dieselben Daten (`_portal_side`).
- `live` hat neu `last_heard` und beim Sprecher `start` und `city`; neu ist `graph` (24 Stunden: `buckets`, `talks`, `minutes`, `online`).
- Neue Widget-Art `frn` in `portal_widgets` (Migration in `widgets.ensure_builtin`); keine neuen Tabellen oder Einstellungen – der
  Master→Backup-Abgleich nimmt den Kasten wie alle Widgets mit.
- Texte neu auf Deutsch, Englisch, Französisch, Spanisch, Italienisch, Niederländisch, Schwedisch und Ungarisch.
- Tests: `tests/test_portal_live.py` (nur Geändertes wird geschickt, Filter je Seite, Grenzen, Neu-Synchronisierung, Strom-Aufbau,
  `once`, versteckte Live-Daten, zuletzt gehört), `tests/test_widgets.py` (Kasten FRN und Migration von 2.58).
- Doku: `docs/de/portal.md` – *Live und im Funkdisplay-Look*.

## 2.58.0 – 2026-12-01

### 🔒 Sicherheitsprüfung der Anmeldung und von N8 Mail

Die Anmeldung (Passwort, 2FA, Passkeys) und alle Wege ins Postfach (Webmailer, IMAP/SMTP, ActiveSync, EWS, DAV, OAuth) wurden
geprüft – auf Sicherheit, Stabilität und Fehler. Gefunden und behoben:

- **Code-Raten über viele Adressen:** Wer das Passwort kennt, konnte sich immer neue Anmelde-Tickets holen (je 5 Versuche) und von
  wechselnden IP-Adressen Codes raten. Jetzt zählt auch **jedes Konto**: 10 falsche Codes in 15 Minuten sperren die Codes für 15 Minuten
  (Passkeys gehen weiter), Eintrag im Protokoll (`login_2fa_locked`) und eine Sicherheits-Mail an den Benutzer.
- **OAuth-Code oder Refresh-Token doppelt einlösbar:** Zwei gleichzeitige Anfragen konnten beide Tokens bekommen. Das Einlösen ist
  jetzt ein einziger Datenbankschritt – die zweite Anfrage gilt als Wiederverwendung und beendet die Verbindung.
- **Admin „2FA zurücksetzen“** ließ App-Passwörter und OAuth-Verbindungen bestehen, obwohl die Doku es anders sagte – jetzt wird
  alles entfernt, was das verlorene Handy hatte.
- **Abmelden einer OAuth-Verbindung** wirkte bei Programmen, die das Token als Passwort schicken, erst nach bis zu 5 Minuten
  (Zwischenspeicher). Jetzt sofort; der Zwischenspeicher leert sich auch bei jeder Benutzer- oder Passwortänderung.
- **Kaputte Antworten eines Sicherheitsschlüssels** (falsche Typen, CBOR mit Liste als Schlüssel, ungültiger Text) führten zu
  Serverfehler 500 – jetzt eine klare Meldung. **Riesige RSA-Schlüssel** (Rechenlast) werden abgelehnt (2048–4096 Bit).
- **Flut von Passkey-Anfragen** konnte offene Anmeldungen verdrängen: höchstens 30 je Minute und Adresse. Offene OAuth-Anmeldungen
  werden bei zu vielen nicht mehr alle verworfen, sondern nur die ältesten.

### 🛡️ Neu – was zu einer zeitgemäßen Anmeldung noch fehlte

- **Mit Passwort bestätigen („Sudo-Modus“):** Authenticator-App einrichten, Passkey hinzufügen und App-Passwort erzeugen verlangen das
  Passwort erneut, wenn die Anmeldung älter als 10 Minuten ist. Ein gestohlenes Sitzungs-Cookie reicht nicht mehr, um sich einzunisten.
- **Erster zweiter Faktor beendet alle anderen Anmeldungen** des Kontos.
- **💻 Angemeldete Geräte** im Fenster *Sicherheit & Anmeldung*: Browser, System, Adresse, seit wann – einzeln oder *Alle anderen abmelden*.
- **🛡️ Zwei-Faktor-Anmeldung als Pflicht** (Einstellung *Zwei-Faktor-Anmeldung Pflicht*: niemand / Admins / alle). Ohne zweiten Faktor
  bleibt der Adminbereich (bzw. auch der Webmailer) zu, und nach der Anmeldung öffnet sich zuerst die Einrichtung mit Hinweis.
- **🔔 Sicherheits-Mails** ins eigene Postfach bei jeder Änderung an 2FA, Passkeys, Wiederherstellungscodes, App-Passwörtern,
  OAuth-Verbindungen und der Passwort-Sperre, beim Admin-Zurücksetzen und bei vielen falschen Codes (Einstellung *Sicherheits-Mails*, Standard an).
- **🔑 Passkey-Vorschläge im Feld Benutzername** (WebAuthn „Conditional UI“) – im Dashboard, im Webmailer und im Portal.

### ✅ Geprüft

- **Echter Dovecot 2.3.21** mit der erzeugten Konfiguration: IMAP-Anmeldung mit App-Passwort, `XOAUTH2` und `OAUTHBEARER` klappt,
  ungültige Tokens und Tokens anderer Benutzer werden abgelehnt.
- Neue Tests `tests/test_mfa_hardening.py`: Code-Sperre pro Konto, Passwort-Bestätigung, Geräteliste, Pflicht für Admins/alle,
  Sicherheits-Mail, OAuth-Codes nur einmal, Admin-Reset entfernt App-Passwörter und OAuth, kaputte Schlüssel-Antworten.
  Gesamt: 291 Tests bestanden.

### Doku

- `docs/de/sicherheit.md`: Härtung, 2FA-Pflicht, Sicherheits-Mails, was es bewusst nicht gibt (SMS, „Gerät vertrauen“, SCRAM, Leak-Prüfung).
- `docs/de/anleitungen.md`: neue Anleitungen – 2FA einrichten, Passkey, App-Passwort fürs Handy, Handy verloren, 2FA vorschreiben.
- `docs/de/email.md`: Dovecot-Test, OAuth-Einmal-Einlösung. Neue Bildschirmfotos (erfundene Demo-Daten).

## 2.57.0 – 2026-11-30

### 🛡️ Zwei-Faktor-Anmeldung und 🔑 Passkeys (FIDO2/WebAuthn)

Neu im Benutzermenü: **🛡️ Sicherheit & Anmeldung**. Gilt für Dashboard, Portal, N8 Mail (Webmailer) und die OAuth-Anmeldeseiten.

- **📱 Authenticator-App** (TOTP, RFC 6238): Einrichten per **QR-Code** – auf dem Server als SVG erzeugt (eigener QR-Encoder,
  ohne fremden Dienst und ohne neue Abhängigkeit) – oder per Schlüssel zum Abtippen. ±30 s Uhrabweichung, jeder Code nur **einmal** gültig.
- **🔑 Passkeys & Sicherheitsschlüssel** (WebAuthn, reines Python ohne neue Abhängigkeit): YubiKey, Nitrokey, Windows Hello, Touch ID,
  Android, Passwort-Manager. Algorithmen ES256, EdDSA (Ed25519), RS256; Prüfung von Domain, Herkunft, Signatur, Benutzerprüfung und
  Signaturzähler (geklonte Schlüssel). Mit PIN/Fingerabdruck reicht der Passkey **allein** – neuer Knopf **🔑 Mit Passkey anmelden** im
  Anmeldefenster. Schlüssel ohne PIN gelten als zweiter Faktor. Benennen und löschen im Sicherheitsfenster.
- **🧾 Wiederherstellungscodes:** 10 Stück `xxxxx-xxxxx`, einmal gültig, nur als SHA-256 gespeichert, jederzeit neu erzeugbar.
- **Zweiter Schritt der Anmeldung** im gewohnten N8-Anmeldefenster: Code, Wiederherstellungscode oder Sicherheitsschlüssel. 5 Minuten,
  5 Versuche, dann wieder Passwort. Zählt zur Sperre nach Fehlversuchen (N8 Guard) und steht im Protokoll („Anmeldung mit 2FA/Passkey“).
- **Admin → 👥 Benutzer:** Spalte **2FA** (🛡️ 📱 🔑) und **2FA zurücksetzen** für verlorene Handys – setzt Faktoren, Passkeys,
  App-Passwörter und OAuth-Verbindungen zurück. Admins nur durch den Superadmin.
- Auch die **MCP-Anmeldung** für Claude (OAuth 2.1) fragt den 2FA-Code ab, wenn er eingeschaltet ist.

### 🔐 N8 Mail mit OAuth 2.0 – XOAUTH2 / OAUTHBEARER

- **Eigener OAuth-2.0-Server für Mailprogramme** unter `/oauth/mail` (Metadaten nach RFC 8414, Dynamic Client Registration, fester
  öffentlicher Client `n8mail`), Authorization Code mit **PKCE S256 (Pflicht)**, Access-Token 1 h, Refresh-Token mit Rotation und
  Diebstahlerkennung, Freigabe 30/90/365 Tage, Widerruf (RFC 7009).
- **IMAP & SMTP:** Dovecot (und damit Postfix) kann `XOAUTH2` und `OAUTHBEARER`. Tokens prüft Dovecot über eine **Introspection-Adresse nur
  auf 127.0.0.1** (`FRNADN_MAILAUTH_PORT`, Standard 8024). Passende Konfiguration für **Dovecot 2.4** (`oauth2 {}`) und **2.3** (`passdb oauth2`).
- **ActiveSync, EWS, CalDAV/CardDAV, Autodiscover** und die Mail-API nehmen `Authorization: Bearer <token>`; 401-Antworten nennen
  zusätzlich `WWW-Authenticate: Bearer`.
- **Zustimmungsseite** mit Programmname, Rücksprung-Adresse und Laufzeit; Anmelden dort mit Passwort + 2FA oder direkt mit Passkey.
- **OAuth-Verbindungen** im Sicherheitsfenster: zuletzt benutzt, Protokoll, beenden – dazu die Einstellungen für das Mailprogramm.
- **Neue Einstellung** *OAuth für Mailprogramme (XOAUTH2 / OAUTHBEARER)* unter Admin → ✉️ E-Mail (Standard: an).

### 🔑 App-Passwörter und Passwort-Sperre für Mailprogramme

- **App-Passwörter** `abcd-efgh-ijkl-mnop` (bis 10 je Benutzer) für Programme ohne OAuth und Handys – gelten für IMAP, SMTP,
  ActiveSync, EWS und DAV, einzeln löschbar, mit „zuletzt benutzt“. Dovecot bekommt sie als SHA512-CRYPT in eigenen passdb-Dateien
  (`/etc/dovecot/n8mail-app-1` … `-10`), die App selbst prüft SHA-256.
- **🔒 Passwort für Mailprogramme sperren** (nur mit aktiver 2FA): Das Dashboard-Passwort öffnet das Postfach dann nicht mehr in
  Mailprogrammen, nur App-Passwörter und OAuth. Die bisherige Anmeldung mit Passwort bzw. Mailadresse bleibt sonst unverändert.

### 🔁 Master & Backup

- **Neue Tabellen** `auth_mfa`, `auth_recovery`, `auth_passkeys` (Gruppe Benutzer) sowie `mail_app_passwords`, `mail_oauth_clients`,
  `mail_oauth_grants`, `mail_oauth_tokens` (Gruppe Mail) gehen zum Backup (*mirror*) – 2FA, Passkeys, App-Passwörter und OAuth-Verbindungen
  funktionieren nach einer Übernahme weiter. Zähler wie „zuletzt benutzt“ oder der Signaturzähler lösen keinen Abgleich aus.

### Doku & Tests

- `docs/de/sicherheit.md` (2FA, Passkeys, Zurücksetzen), `docs/de/email.md` (OAuth, App-Passwörter, Dovecot), `docs/de/master-backup.md` –
  mit neuen Bildschirmfotos (erfundene Demo-Daten).
- Neue Tests `tests/test_mfa.py`: RFC-Testvektor TOTP, QR-Code gegen die Bibliothek `qrcode`, Signaturprüfung, Anmeldung mit Code und mit
  Software-Passkey, App-Passwörter, Passwort-Sperre, OAuth-Ablauf mit Bearer und Introspection, Widerruf, Admin-Zurücksetzen, `mailctl`-Ausgabe.
- **Hinweis:** Thunderbird, Apple Mail und Outlook nutzen OAuth nur für eingebaute Anbieter – dort App-Passwörter verwenden.

## 2.56.0 – 2026-11-30

### 🧭 Exchange Web Services (EWS) – MailCraft, Outlook für Mac & Co.

Mailprogramme, die ein Exchange-Konto über **EWS** statt ActiveSync einrichten, bekamen bisher
`unexpected server response: Exchange answered HTTP 404` (z. B. MailCraft mit `https://autodiscover.<domain>/EWS/Exchange.asmx`).
Jetzt antwortet N8 Mail unter **`/EWS/Exchange.asmx`** auf jedem Namen des Dashboards wie ein Exchange 2013 SP1:

- **Ordner:** GetFolder, FindFolder, SyncFolderHierarchy, CreateFolder, UpdateFolder (umbenennen), DeleteFolder, EmptyFolder –
  mit Anzahl und Ungelesenen. Kalender/Kontakte bleiben bei ActiveSync und CalDAV/CardDAV.
- **Mails:** FindItem (seitenweise, neueste zuerst, Suche, „nur ungelesen“, „seit Datum“), GetItem (MIME, Text/HTML, Kopfzeilen,
  Anhänge), SyncFolderItems (neu, gelöscht, gelesen, Fähnchen – mit gespeichertem Sync-Stand), UpdateItem, DeleteItem, MoveItem,
  CopyItem, MarkAllItemsAsRead, GetAttachment.
- **Senden & Entwürfe:** CreateItem (SendOnly, SendAndSaveCopy, SaveOnly – mit MIME oder aus Feldern), SendItem, CreateAttachment,
  DeleteAttachment, Entwürfe ändern. Dieselben Regeln wie bei ActiveSync: nur eigene Absender/Aliase/„Senden als“, Bcc wird entfernt,
  200 Empfänger pro Stunde, DKIM über Postfix.
- **🏖️ Automatische Antworten:** GetUserOofSettings/SetUserOofSettings – dieselbe Einstellung wie Webmailer und ActiveSync,
  der Mailserver bekommt sofort das neue Sieve-Skript.
- **📋 Regeln:** GetInboxRules/UpdateInboxRules (anlegen, ändern, löschen, Reihenfolge). Was EWS nicht abbilden kann, zeigt das
  Programm als „nicht unterstützt“; nicht ausführbare EWS-Regeln werden mit Fehlermeldung abgelehnt.
- **🔔 Neue Mails:** Pull-Abos (Subscribe, GetEvents, Unsubscribe). **ResolveNames** aus der Benutzerliste.
- **Anmeldung** wie bei ActiveSync: Mailadresse/Alias/`DOMÄNE\name` oder Benutzername + Dashboard-Passwort (Basic-Auth in TLS),
  Sperre nach 10 Fehlversuchen je IP. Fremdpostfächer (Impersonation) werden abgelehnt. `DOCTYPE`/`ENTITY` in Anfragen: abgelehnt.

### 🔎 Autodiscover nennt EWS

- **Autodiscover v2:** `…/autodiscover.json/v1.0/<adresse>?Protocol=EWS` → `{"Protocol": "EWS", "Url": "https://…/EWS/Exchange.asmx"}`.
- **SOAP-Autodiscover** `/autodiscover/autodiscover.svc` (*GetUserSettings*, mit Anmeldung): `ExternalEwsUrl`, `InternalEwsUrl`,
  `UserDisplayName`, `EwsSupportedSchemas`, `ActiveSyncUrl` u. a. – nur für die eigenen Adressen.
- Die Outlook-Antwort (POX) bleibt bei IMAP/SMTP – Outlook für Windows würde sonst MAPI versuchen.

### Sonst

- **Neue Einstellung** *Exchange Web Services (EWS)* (Standard: an) unter Admin → ✉️ E-Mail → 📱 ActiveSync & Autodiscover;
  die **Adressen**-Tabelle und der Webmailer-Dialog **📱 Geräte** zeigen die EWS-Adresse.
- **Neue Tabelle `ews_state`** (Sync-Stände und Abos der EWS-Programme) – in der Master-Backup-Registry als *lokal* eingetragen,
  wie die Sync-Stände von ActiveSync. Die Einstellung `mail.ews` wird abgeglichen.
- IMAP-Hilfen (für EWS, auch ActiveSync nutzt sie): `append` liefert die neue UID (APPENDUID), neu `copy` (COPYUID), `counts`
  (STATUS) und `headers` (nur Kopfzeilen, Größe, Datum – FindItem lädt keine ganzen Mails).
- Tests: `tests/test_ews.py` (Ordner, Liste, Abruf, Anhänge, Sync, Senden, Entwürfe, Verschieben/Kopieren, Abwesenheit, Regeln,
  Abos, Namen, Autodiscover), zusätzlich gegen einen echten Dovecot 2.3 geprüft.
- Doku: `docs/de/email.md` – neuer Abschnitt *🧭 Exchange Web Services – EWS* mit Screenshots.

## 2.55.0 – 2026-11-30

### 💤 Backup im Standby: FRN- und Mailserver aus, solange der Master läuft

Der Backup prüft **jede Minute** den Master (verschlüsselt, über den Abgleich-Schlüssel). Solange dessen **FRN-Server** läuft und – wenn
dort eingeschaltet – der **Mailserver** antwortet (SMTP 25 und IMAPS 993), bleiben **FRN-Server und Mailserver auf dem Backup aus**.
Der **stündliche Abgleich läuft unverändert weiter** – im Ernstfall ist der Backup also höchstens eine Stunde hinterher.

- **Master 3 Minuten nicht erreichbar** (oder FRN-Server/Mailserver dort aus): der Backup startet seinen FRN- und Mailserver von selbst.
  Danach nur noch **IP bzw. DNS der Namen auf den Backup umstellen**.
- **🛠️ Wartung am Master:** „An das Backup übergeben“ weckt den Backup zuerst (FRN- und Mailserver starten), erst dann stoppt der Master.
- **Master wieder da** (FRN-Server 2 Minuten stabil): der Backup geht von selbst wieder in den Standby. Nie mitten in einer Durchsage –
  wer gerade sendet, wird nicht abgeschnitten, die nächste Prüfung erledigt es.
- **Mailserver im Standby:** neuer Root-Befehl `mailctl standby|wake` (Postfix, Dovecot, rspamd aus/an; fail2ban bleibt an).
  Die Konfiguration bleibt beim Abgleich trotzdem aktuell – „Anwenden“ schreibt sie, startet aber nichts, solange Standby gilt.
  Die sudo-Freigabe wird beim Update von selbst ergänzt.
- **Neuer Kasten** *💤 Standby des Backups* unter Admin → Master & Backup: Zustand, Grund, letzte Prüfung, Fehlversuche, Mailserver,
  Knopf **🔍 Jetzt prüfen**. Zwei neue Einstellungen (nur auf dem jeweiligen Server, nicht abgeglichen):
  *Standby: FRN- und Mailserver aus, solange der Master läuft* (Standard: an) und *Standby: Web-Anfragen an den Master umleiten* (an).

### ↪️ Anfragen an den Backup gehen im Standby zum Master

Im Standby leitet der Backup **jede Web-Anfrage** auf den Master um – z. B. `https://frn-backup.auf-der-nachtschicht.de/portal` →
`https://frn.auf-der-nachtschicht.de/portal` (Pfad und Parameter bleiben; GET mit 302, alles andere mit 307, damit Formulare und
Mailprogramme ihren Inhalt behalten). **Ausgenommen:** der Abgleich (`/api/cluster/…`), Let's Encrypt (`/.well-known/…`) und Anfragen der
Maschine selbst (Keep-Alive). **Admins des Backups** öffnen einmal **`/standby-bypass`** – dann arbeitet dieser Browser 7 Tage lang auf dem
Backup (`/standby-bypass?off=1` hebt das auf). Wird der Backup aktiv, antwortet er sofort wieder selbst.

### 🔑 Anmeldung mit der Mailadresse

- **ActiveSync, CalDAV/CardDAV, Autodiscover und das Dashboard** nehmen als Benutzer jetzt auch die **Mailadresse**, eine Adresse der
  **weiteren Mail-Domains** oder einen **eigenen Alias** – und die Windows-Form `DOMÄNE\name`, die Outlook gern schickt.
- **IMAP und SMTP** ebenso: jede weitere eigene Adresse steht mit demselben Passwort in der Benutzerliste von Dovecot und öffnet das
  richtige Postfach (`user=`). mailctl prüft jede dieser Zeilen (nur eigene Domains, Ziel muss ein Postfach sein).

### 🏖️ Automatische Antworten wie bei Exchange

- **Im Webmailer** neuer Knopf **🏖️ Abwesend**: aus · an · *nur in diesem Zeitraum* (Beginn/Ende), Betreff, eigener Text **innerhalb der
  Organisation** (Absender der eigenen Mail-Domains) und **außerhalb** – an niemanden, **nur an meine Kontakte** (aus den eigenen
  Adressbüchern) oder an alle. Eine Leiste über den Ordnern zeigt „Automatische Antworten sind an“ mit **Ausschalten**.
- **ActiveSync (Handy, Outlook):** `Settings/Oof` liest und setzt jetzt dieselbe Einstellung – Zustand, Zeitraum, intern/bekannt/unbekannt,
  Text oder HTML (HTML wird zu Text). Bisher meldete der Server immer „aus“.
- **Der Mailserver antwortet selbst** (Sieve `vacation`): jedem Absender höchstens **einmal am Tag**, nicht auf Spam, Mailinglisten und
  automatische Mails – auch wenn kein Programm offen ist.

### 📋 E-Mail-Regeln wie in Outlook – vom Server ausgeführt

- **Im Webmailer** neuer Knopf **📋 Regeln**: Liste von oben nach unten, je Regel Name, an/aus, *alle* oder *eine* der Bedingungen,
  ⬆️⬇️ Reihenfolge und **„Keine weiteren Regeln verarbeiten“**.
- **Bedingungen:** Von, An, Cc, An oder Cc, Betreff, beliebige Kopfzeile, Nachrichtentext (enthält / enthält nicht / ist / beginnt mit /
  endet auf) und Größe über X KB.
- **Aktionen:** in Ordner verschieben, in Ordner kopieren, als gelesen markieren, mit Stern markieren, weiterleiten (Kopie bleibt),
  umleiten, löschen (Papierkorb), endgültig löschen. Bis zu 50 Regeln, je 10 Bedingungen und 6 Aktionen.
- **Ausführung auf dem Server:** mailctl prüft jeden Wert noch einmal und schreibt **ein Sieve-Skript**, das Dovecot für jede ankommende
  Mail ausführt – nach dem Spamfilter, also auch ohne offenes Outlook/Handy. Kompiliert das Skript nicht, bleibt der Spamfilter allein
  aktiv und die Meldung erscheint beim Anwenden. Bis zu 4 Weiterleitungen je Mail (`sieve_max_redirects`).
- **API:** `GET/POST /api/mail/oof`, `GET/PUT /api/mail/rules` (Liste als Ganzes).

### 🔁 Master & Backup

- Die neuen Tabellen `mail_oof` und `mail_rules` gehen mit dem Abgleich zum Backup (Gruppe ✉️ N8 Mail). Der Standby-Zustand und die
  zwei Standby-Einstellungen bleiben auf jedem Server eigen.

### 🧪 Tests

- Neue Tests `tests/test_mailrules.py` (Anmeldung mit Adresse, Dovecot-Zeilen, Speichern/Prüfen von Abwesenheit und Regeln, erzeugtes
  Sieve-Skript – mit dem echten `sievec`, wenn installiert –, Abwehr böser Vorgaben, API, Standby-Entscheidung, Umleitung und Bypass)
  und `test_oof_get_and_set` in `tests/test_eas.py`.

## 2.54.0 – 2026-11-30

### 🔁 Master & Backup übernimmt jetzt alles – auch jede künftige Funktion

Bisher holte sich das Backup nur die FRN-Konfiguration, News, Galerie, Download-Einträge und Widgets. Ab jetzt gleicht der stündliche
Abgleich (und **🔄 Jetzt abgleichen**) **alle Funktionen und Daten** ab:

| Bereich | neu abgeglichen |
|---|---|
| 👤 Benutzer | Dashboard-Benutzer mit Rollen und **Postfach-Passwort** – Anmeldung und Mail gehen auf dem Backup mit denselben Zugangsdaten |
| ✉️ N8 Mail | Aliase, Signaturen, **freigegebene Postfächer, Gruppen, Rechte (Senden als / im Auftrag)**, **Kalender und Kontakte** (`dav/`), Kalender-Feeds, BIMI-Logo und die Mail-Richtlinien (Kontingent, Signaturpflicht, ActiveSync, Autodiscover, Zeitzone, Spam, DMARC, MTA-STS …) |
| ⬇️ Downloads | jetzt auch die **Dateien selbst** – Stück für Stück (8 MB), nur was sich geändert hat, mit SHA-256-Prüfung |
| 🎨 Aussehen | Theme, **Logo, Site-Icon, Link-Menü** (`branding/`), Client-Logos |
| ⚖️ Rechtliches | Impressum und Datenschutzerklärung (N8 Legal) |
| 🤖 Claude & MCP | MCP-Zugänge, OAuth-Clients und -Tokens (der Konnektor geht auch auf dem Backup), Zuordnung der Release-News |
| ⚙️ Einstellungen | auch MCP, Datenbank-Wartung, Chat-Aufräumplan |
| 📈 Statistik | **Besucherstatistik** (Portal, je Domain, Bereiche, gelesene Artikel) und das **Stationsverzeichnis** werden **zusammengezählt**: das Backup bekommt die Zahlen des Masters dazu, seine eigenen bleiben (nach dem ersten Abgleich nur noch die letzten Tage) |

**Bleibt auf jedem Server eigen** (mit Grund, sichtbar im Kasten): Serveradresse und FRN-Port, Ausweichserver, FRN-Konto beim
SystemManager, **Konto des Chat-Bots** (zwei Server mit demselben FRN-Konto werfen sich raus), HTTPS und Domains, der Mailserver der
Maschine (an/aus, Versandweg, Relay-Zugang, DKIM-Schlüssel), Anmeldesitzungen, Protokoll, Funkverkehr-Statistik, ActiveSync-Gerätestand,
GeoIP-Datenbank, Datensicherungen und Master & Backup selbst.

**🧩 Damit nichts vergessen wird: eine zentrale Registry**
- In `frnadn/cluster.py` steht **jede Tabelle, jeder kv-Schlüssel, jeder Ordner im Datenverzeichnis und jede Einstellung** mit
  *mirror* (Backup = Master), *merge* (zusammenzählen), *blob* (Dateiinhalt) oder *local* (mit Grund).
- Neue Tests `tests/test_cluster_registry.py` **schlagen fehl**, sobald eine neue Tabelle, ein neuer kv-Schlüssel oder eine neue Datei
  im Datenverzeichnis dort fehlt – und prüfen **generisch für jede abgeglichene Tabelle**, dass sie wirklich auf dem Backup ankommt
  (auch für künftige Tabellen). Neue Einstellungen gehen von selbst mit.

**⚡ Sparsam und sicher**
- Das Backup schickt mit, was es schon hat (Hash je Tabelle) – unveränderte Tabellen kommen ohne Inhalt, Dateien nur, wenn sich ihr
  SHA-256 unterscheidet. Ein Login, ein Download-Zähler oder der Widget-Zwischenspeicher zählen nicht als Änderung.
- Alles in **einer Transaktion**; die Fremdschlüssel werden am Ende geprüft statt kaskadiert – Anmeldungen bleiben erhalten, nur die
  eines Benutzers, den der Master nicht (mehr) kennt, enden.
- **Schutz:** Schickt der Master keinen Superadmin, bleiben Benutzer und Postfächer des Backups unangetastet. Dateipfade werden auf die
  abgeglichenen Ordner beschränkt (`branding/`, `dav/`), Zwischenspeicher von Radicale bleiben draußen.
- Ein älterer Master (2.53) löscht auf dem Backup nichts von den neuen Teilen. Beide Server sollten trotzdem gleich aktualisiert werden.
- Neuer verschlüsselter Endpunkt `POST /api/cluster/item` (Dateien und Download-Dateien stückweise, nur auf dem Master).

**🖥️ Im Kasten Master & Backup**: neuer Bereich **📋 Was zum Backup geht** (aufklappbar) mit allen abgeglichenen Bereichen und dem,
was auf jedem Server bleibt. *Letzter Abgleich* nennt die aktualisierten Teile, Dateien und Download-Dateien; das Protokoll
(`cluster_sync`) nennt die geänderten Teile.

### 🏢 Eigene Subdomain für Exchange (ActiveSync & Autodiscover)
- Neue Einstellung **Eigener Exchange-Host (Subdomain)** unter *✉️ E-Mail → 📱 ActiveSync & Autodiscover*: z. B. `exchange` →
  `https://exchange.<domain>/autodiscover/autodiscover.xml` und `https://exchange.<domain>/Microsoft-Server-ActiveSync` (Port 443),
  oder ein voller Name wie `exchange.example.org`. Leer = wie bisher `mail.<domain>`.
- Der Name kommt **von selbst aufs Zertifikat**, sobald sein DNS hierher zeigt; bis dahin bekommen die Geräte weiter `mail.<domain>`.
- Die **🧾 DNS-Vorlagen** zeigen die A/AAAA-Einträge des Exchange-Hosts, und der SRV-Eintrag `_autodiscover._tcp` zeigt auf ihn.
- Autodiscover (POX und v2), iPhone-Profile und die Adressliste im Adminbereich nennen den Exchange-Host; IMAP/SMTP bleiben auf `mail.<domain>`.
- Die Einstellung wird mit **Master & Backup** abgeglichen.

## 2.53.1 – 2026-11-30

### ⚖️ N8 Legal: Feinschliff (gleicher Stand in allen N8-Systemen)
- `/impressum` und `/datenschutz` zeigen auch ohne Projekt-Stylesheet den N8-Hintergrund (Leuchtfarben des Themes); mit dem Stylesheet
  des Dashboards gewinnt wie bisher dessen Hintergrund.
- Der Hinweisbalken „Impressum & Datenschutz prüfen“ hat einen deutlich sichtbaren Knopf **Jetzt prüfen**.
- Die Anleitung [Impressum & Datenschutz](docs/de/impressum-datenschutz.md) trägt Logo und Familienleiste wie alle Doku-Seiten.
- `n8_legal.py` und `n8-legal.js` sind jetzt in adn-frn-server, HBlink4-FreeRadioID (1.22.0), N8 Crosslink (1.32.0), N8-HotSpot (2.8.0)
  und N8-Gateway (0.6.0) byte-gleich.

## 2.53.0 – 2026-11-30

### ⚖️ Impressum und Datenschutzerklärung – auf jeder Seite, im Adminpanel pflegbar (N8 Legal, gleich in allen N8-Systemen)

**📄 Öffentliche Seiten**
- **`/impressum`** – Angaben nach § 5 DDG (Name, Anschrift, Kontakt), Verantwortlicher nach § 18 Abs. 2 MStV (das Portal hat News),
  Haftung für Inhalte und Links, Hinweis zur Verbraucherschlichtung.
- **`/datenschutz`** – Datenschutzerklärung mit Verantwortlichem, Server-Protokollen, Cookies (nur technisch notwendige: Sitzung, Sprache,
  Anzeige), Benutzerkonten, Funkbetrieb und Live-Anzeige, **News und Besucherstatistik** (ohne Cookies, ohne gespeicherte IP),
  **E-Mail-Postfächer**, Statistiken, Hosting/TLS und den Rechten nach Art. 15–21 und 77 DSGVO.
- Beide Seiten werden **auf dem Server erzeugt** – lesbar ohne Anmeldung und ohne JavaScript, im Theme des Dashboards, auf jeder Domain
  (www…, frn…, mail…).
- In der **Fußzeile** von Live-Dashboard, Portal, News, Downloads und N8 Mail stehen jetzt **„Impressum · Datenschutz“**.

**⚙️ Adminpanel: 🎨 Darstellung → ⚖️ Impressum & Datenschutz**
- Betreiber & Anschrift (Name, Verein/Club/Firma, Straße, PLZ/Ort, Land, Rufzeichen), Kontakt & Verantwortung (E-Mail, Telefon,
  Verantwortlicher nach MStV, Register/USt-IdNr., Hosting-Anbieter), Zusatztext fürs Impressum.
- E-Mail wahlweise **verschleiert** (`info(at)…`, Vorgabe) oder als Mail-Link.
- Datenschutzerklärung als **Vorlage** (aus den Angaben und den Funktionen des ADN FRN Servers erzeugt, mit Ergänzung) oder als
  **eigener Text**; „📋 Vorlage übernehmen“ kopiert die Vorlage zum Anpassen. Texte in Markdown light, sicher umgewandelt (kein HTML/Script).
- **💾 Speichern & bestätigen**, **⟲ Standard**, Vorschau-Knöpfe; jede Änderung steht im Admin-Protokoll (`legal_changed`).
- Gespeichert als ein Wert in der SQLite-Datenbank (`kv` → `n8.legal`) – mit eingeschalteter Datenbank-Verschlüsselung verschlüsselt.

**🔔 Vorbelegung und Hinweisbalken**
- Vorbelegt mit **Dennis Prohl · info(at)auf-der-nachtschicht.de** (Die N8schicht). Wer den Server selbst betreibt, trägt seine eigenen
  Angaben ein.
- Bis die Angaben **bestätigt** sind und Name, E-Mail und **Postanschrift** vorliegen, sehen Admins nach der Anmeldung einen
  **Hinweisbalken** („Jetzt prüfen“) und im Menü ein **!** – auch bestehende Installationen nach diesem Update.

**🧩 Technik**
- Neuer gemeinsamer Baustein **N8 Legal 1.0** (`frnadn/n8_legal.py`, `static/n8-legal.js`) – dieselben Dateien in adn-frn-server,
  HBlink4-FreeRadioID, N8 Crosslink, N8-HotSpot und N8-Gateway.
- Neue Routen: `GET /impressum`, `GET /datenschutz`, `GET /api/legal`, `GET|POST /api/admin/legal`, `POST /api/admin/legal/reset`.
- Neue Tests `tests/test_legal.py`; neue Anleitung [docs/de/impressum-datenschutz.md](docs/de/impressum-datenschutz.md) mit Screenshots;
  `IMPRESSUM.md` im Repository.

## 2.52.0 – 2026-11-30

### 📱 N8 Mail spricht Exchange: ActiveSync für Mail, Kalender und Kontakte – und Autodiscover für Outlook, Handys und Thunderbird

**🔎 Autodiscover und Autoconfig** (neu: `frnadn/autodiscover.py`)
- **Autodiscover (POX)** unter `https://autodiscover.<domain>/Autodiscover/Autodiscover.xml`: Outlook bekommt IMAP 993 und SMTP 465 (SSL/TLS)
  eingetragen, iPhone, Android und Windows Mail (Schema `mobilesync`) die ActiveSync-Adresse.
- **Autodiscover v2 (JSON)** unter `/autodiscover/autodiscover.json` und `/autodiscover/autodiscover.json/v1.0/<adresse>` für Outlook mobil.
- **Autoconfig** für Thunderbird, Thunderbird Android und Evolution unter `https://autoconfig.<domain>/mail/config-v1.1.xml` und
  `/.well-known/autoconfig/mail/config-v1.1.xml`.
- Anmeldung mit dem Dashboard-Passwort (Basic-Auth in TLS), ohne Anmeldung nur `401`; XML mit `DOCTYPE`/`ENTITY` wird abgelehnt (kein XXE).
- `autodiscover.<domain>` und `autoconfig.<domain>` kommen **automatisch aufs Let's-Encrypt-Zertifikat**, sobald ihr DNS auf den Server zeigt
  (bis dahin „⏳ wartet auf DNS“, ohne das Zertifikat aufzuhalten).
- **🧾 DNS-Vorlagen**: neu A/AAAA für `autodiscover.<domain>` und `autoconfig.<domain>` sowie SRV `_autodiscover._tcp.<domain>` → `0 0 443 mail.<domain>.`.

**📱 Exchange ActiveSync** (neu: `frnadn/eas.py`, `frnadn/wbxml.py`, `frnadn/eas_tz.py`) – eigene Umsetzung im Dashboard, ohne Z-Push oder PHP
- Adresse `https://mail.<domain>/Microsoft-Server-ActiveSync`, Protokollversionen **12.1, 14.0 und 14.1**; Anmeldung mit Mailadresse oder
  Dashboard-Benutzername und Dashboard-Passwort.
- **Mail**: alle IMAP-Ordner, **Push** über Ping (lang gehaltene Verbindung), gelesen/ungelesen, Fähnchen, löschen, verschieben, Anhänge,
  Ordner anlegen/umbenennen/löschen (Ordner-IDs bleiben beim Umbenennen gleich), Suche im Postfach.
- **Senden**: neue Mail, **Antworten und Weiterleiten** (SmartReply/SmartForward – der Server hängt Zitat und Anhänge des Originals an),
  Kopie in „Gesendet“.
- **Kalender** beidseitig mit dem N8-Kalender: Termine, ganztägige Termine (Mitternacht in der Zeitzone des Geräts), Serien mit gelöschten
  Einzelterminen, Erinnerungen, Teilnehmer, **Einladungen annehmen/ablehnen** im Handy (MeetingResponse).
- **Kontakte** beidseitig mit dem N8-Adressbuch: Namen, Telefon, Mail, Adressen, Firma, Geburtstag, Notizen. Änderungen werden **zeilenweise
  zusammengeführt** – Felder, die das Handy nicht kennt, bleiben erhalten.
- **Adressbuch-Suche** (GAL) und Empfänger auflösen über die Benutzerliste; **Settings** liefert Name und Adresse.
- Neue Einstellung **Zeitzone für Kalender** (`mail.timezone`, Vorgabe Europe/Berlin).

**🔐 Sicherheit**
- Nur HTTPS mit dem Zertifikat des Dashboards; **10 Fehlversuche je IP in 15 Minuten**, danach Sperre (wie CalDAV).
- **Richtlinie (Provision)** in zwei Schritten: ohne gültigen Richtlinienschlüssel antwortet der Server mit `449` bzw. Status 142/144.
- **Senden** nur mit eigener Adresse, Aliasen oder Postfächern mit *Senden als* (2.49); eine fremde `From:` wird auf die eigene umgeschrieben,
  `Bcc:` entfernt; höchstens **200 Empfänger pro Stunde** zusammen mit dem Webmail; DKIM-Signatur wie gewohnt.
- Geräte lassen sich **sperren** (`403`) und **entfernen**; beim Löschen eines Benutzers verschwinden seine Geräte und Sync-Stände.

**🖥️ Oberfläche**
- **Admin → ✉️ E-Mail → 📱 ActiveSync & Autodiscover**: Ein/Aus, Zeitzone, alle Adressen je Mail-Domain mit Zertifikatsstand, Sicherheitsüberblick
  und die **Geräteliste** aller Benutzer (System, EAS-Version, zuletzt gesehen mit IP und Befehl, Sperren/Erlauben, Entfernen).
- **Webmailer → 📱 Geräte**: Zugangsdaten, Anleitungen für iPhone, Android, Outlook und Thunderbird, die eigenen Geräte (entfernen) und
  **iPhone-Profile** (`.mobileconfig`) zum Herunterladen – „ActiveSync“ oder „IMAP + CalDAV/CardDAV“, ohne Passwort.

**🧰 Technik**
- Neue Tabellen `eas_devices` und `eas_state`; neue Einstellungen `mail.autodiscover`, `mail.activesync`, `mail.timezone` (beide Dienste ab Werk an).
- API: `/Microsoft-Server-ActiveSync`, `/autodiscover/…`, `/mail/config-v1.1.xml`, `/api/mail/devices`, `/api/mail/mobileconfig?type=eas|imap`,
  Admin `/api/admin/mail/devices`. Pfade werden ohne Rücksicht auf Groß-/Kleinschreibung angenommen.
- Tests: `tests/test_eas.py` – ein simuliertes Handy gegen das Dashboard (Provision, FolderSync, Sync mit Mail/Kalender/Kontakten, Ping,
  Senden, Antworten, Einladungen, Autodiscover, Sperren).

**Grenzen**: freigegebene Postfächer erscheinen noch nicht als Ordner im Handy (Senden als geht), keine Abwesenheitsnotiz über ActiveSync,
vom Handy geänderte Einzeltermine einer Serie werden nicht übernommen, kein Fernlöschen. Outlook für Windows nutzt weiter IMAP (MAPI gibt es nicht).

## 2.51.0 – 2026-11-30

### ✍️ Vollzugriff aufs Autorensystem für Claude – und Bilder, die sich kreativ setzen lassen

**🤖 Claude kann alles, was ein Autor kann** (`frnadn/mcp.py`)
- Neue Werkzeuge: **`news_delete`** (News löschen), **`gallery_update`** (Galeriebild umbenennen, Art ändern), **`gallery_delete`**
  (entfernen – abgelehnt, solange eine veröffentlichte News das Bild zeigt) und **`authoring_guide`** (Leitfaden mit Kategorien,
  Titelbild-Layouts, Bildlagen, Größen, Stilen, Galerien, Platzhaltern und Rezepten für kreative Layouts).
- **Titelbild** über MCP vollständig: als Data-URL (`topic_image`) oder aus der Galerie, dazu **Layout** (breit, Banner, 16:9, ganz,
  links/rechts, nur Karte), **Größe**, **Ausschnitt**, **Beschreibung** – und `topic_image_remove`.
- `news_list` filtert nach **Status** (Entwurf/veröffentlicht) und **Kategorie**, sucht auch im Anreißer; `news_get` liefert die
  Titelbild-Einstellungen und die benutzten Galeriebilder mit.
- Neues Recht **`news.delete`** (News und Galeriebilder löschen) – nicht im Standard; veröffentlichte News löschen braucht zusätzlich `news.publish`.
- Die MCP-Anleitung an Claude (`instructions`) verlangt jetzt ausdrücklich **kreativ gesetzte Bilder** in jedem Artikel.

**🎨 Bilder frei im Artikel – über MCP**
- Jedes Bild hat **Lage** (`left`/`right` umflossen, `center`, **`wide`** volle Breite, `blockleft`/`blockright`, `inline`), **Größe**
  (`xs`–`full` oder 5–100 %), **Abstand** (0–48 px), **Stil** (`shadow`, `round`, `frame`) und **Bildunterschrift**.
- **Galerien:** `{"gallery": [...], "columns": 3}` setzt 2–12 Bilder in ein Raster – auch rechts oder links neben dem Text.
- **Platzhalter `[[bild:N]]`** im Text (Markdown oder HTML) setzen Bild N genau an diese Stelle; ein Platzhalter ohne Bild wird abgelehnt.
- **`release_announce`** nutzt das alles (Platzhalter im Changelog, eigenes Titelbild) – ohne Angaben mit kreativem Standard:
  Screenshot 1 **rechts neben „✨ Das Wichtigste“** mit Schatten und runden Ecken, die übrigen als **Galerie „🖼️ Bilder“**.

**🖼️ N8 Editor: Bildunterschrift, Galerie, volle Breite, Bildstil** (`static/n8-editor.js`, `static/extras.css`)
- Dritte Reihe in der Bildleiste und im Rechtsklick: **📝 Bildunterschrift** (Bild im Rahmen `<figure class="n8-fig">`, Text direkt
  tippen), **▦ Galerie** aus den Bildern direkt daneben mit **2/3/4 Spalten** (⊟ löst sie auf), **🌑 Schatten · ◯ runde Ecken · ▢ Rahmen**.
- Neue Lage **⬛ Volle Breite**. Größe, Lage und Abstand gelten bei Unterschrift oder Galerie für den ganzen Block (auch umflossen).
- Auf dem Handy stehen umflossene Bilder, Bildrahmen und Galerien voll breit, Galerien mit 3–4 Spalten zweispaltig.
- Überschriften und Linien im Editor beginnen unter umflossenen Bildern (wie auf der Portal-Seite).
- `htmlsafe` lässt die neuen Klassen (`n8-fig`, `n8-gallery`, `n8-gcap`, `n8-shadow`, `n8-round`, `n8-frame`) und `data-wrap`/`data-gap`
  an `figure`/`div` durch – sonst nichts Neues.

**🔓 Vollzugriff erlauben und Rechte nachträglich ändern** (`frnadn/mcpauth.py`, `static/mcp-admin.js`)
- Freigabeseite beim Verbinden: neuer Knopf **🔓 Vollzugriff erlauben** (alle Rechte des Autorensystems).
- Token-Liste: **✏️ Rechte** je aktiver Verbindung/Token mit **🔓 Vollzugriff Autorensystem** – gilt **sofort**, ohne neu zu verbinden
  (`POST /api/admin/mcp/tokens/{id}/scopes`, Protokoll `mcp_token_scopes`). Auch beim neuen Token gibt es den Vollzugriff-Knopf.
- Weiterhin nie Zugriff auf Benutzer, Einstellungen, Mail, FRN-Server oder System.

**🔗 Korrektur:** Der Link am Ende eines Release-Artikels war doppelt verschachtelt (`<a><a>…</a></a>`) – jetzt ein einfacher Link.

**Tests:** `tests/test_mcp_author.py` (Bildlagen, Galerien, Platzhalter, Titelbild, Filter, Löschen und Rechte, Galerie-Schutz,
Rechte ändern, Leitfaden, kreativer Release-Standard, htmlsafe) und Vollzugriff im OAuth-Ablauf (`tests/test_mcp_oauth.py`).

**Doku:** `docs/de/portal.md` – *Bilder kreativ einsetzen* im Editor, *Bilder im Artikel* über MCP, Vollzugriff und Rechte ändern,
neue Screenshots (erfundene Demo-Daten).

## 2.50.0 – 2026-11-30

### 📰 News-Übersicht neu gestaltet – Aufmacher, klares Raster und Bannerlogos immer ganz

**Bannerlogos werden nicht mehr abgeschnitten**
- Bisher steckte jedes Kopfbild auf der Karte in einem 16:9-Rahmen und wurde passend zugeschnitten. Die breiten N8schicht-Logos
  (1200 × 360) verloren dabei links und rechts ein Stück – „N8 Crossli…“, „N8 Hotspo…“.
- Der Server liest jetzt die echte Größe des Kopfbilds aus dem Bild selbst (PNG, JPEG, WebP – ohne Zusatzbibliothek, einmal pro Änderung
  im Speicher gehalten) und liefert sie als `image_w` / `image_h` in `/api/portal` und `/api/portal/news/<Nummer>`.
- **Aufmacher:** Ein breites Bild (Seitenverhältnis ab 2:1) erscheint in seiner eigenen Form über die ganze Breite, ein Foto im 21:9-Rahmen.
- **Karten:** Gleicher 2:1-Rahmen für alle. Fotos füllen ihn, Logos und Banner (und sehr hohe Bilder) stehen ganz darin – über die volle
  Breite, dahinter eine weichgezeichnete, abgedunkelte Kopie des Bildes statt leerer Balken.
- **Artikel:** Bei den Layouts *Breit oben*, *Flaches Banner* und *Klassisch* wird ein breites Logo nicht mehr beschnitten, sondern ganz
  in seiner eigenen Form gezeigt. Fotos bleiben wie eingestellt.

**Mehr Struktur, professioneller Aufbau**
- **Aufmacher** oben: neueste oder angeheftete Meldung (*Aktuelle Meldung* bzw. *Top-Thema*) mit großem Bild, großem Titel, Anreißer,
  📅 Datum · ✍️ Autor · ⏱️ Lesezeit und dem Knopf **Weiterlesen**.
- Darunter **Weitere Meldungen** mit Anzahl als gleichmäßiges Raster: zwei Spalten, auf breiten Bildschirmen drei, auf dem Handy eine.
- Jede Karte: Kategorie (und 📌 Angeheftet) als Marke auf dem Bild, Titel und Anreißer auf höchstens drei Zeilen begrenzt, Fußzeile mit
  Datum, Autor und Lesezeit – alle Karten sind gleich aufgebaut.
- News **ohne Kopfbild** zeigen ihr Symbol auf der Farbe ihrer Kategorie, damit das Raster keine Lücken hat.
- Marke **Neu** für Meldungen der letzten drei Tage.
- **Lesezeit** (`read_min`, etwa 200 Wörter pro Minute) kommt vom Server mit.
- Ruhigere Bewegung beim Überfahren; wer „Bewegung reduzieren“ eingestellt hat, bekommt keine.
- Anreißer ohne eigenen Text werden am Wortende gekürzt.

**Handy**
- Die Kategorie-Leiste machte die Seite auf schmalen Bildschirmen breiter als das Display (alles ließ sich seitlich verschieben). Sie
  rutscht jetzt seitlich in sich selbst, die Seite bleibt genau so breit wie das Handy.

**Sonstiges**
- Neue Texte auf Deutsch: *Neu*, *Min. Lesezeit*, *Top-Thema*, *Aktuelle Meldung*, *Weitere Meldungen*.
- Doku `docs/de/portal.md`: neuer Abschnitt *News-Übersicht* mit Vorher/Nachher-Screenshots (erfundene Demo-Daten).
- Tests: Bildgröße aus PNG, JPEG und WebP, `image_w`/`image_h`/`read_min` in der öffentlichen API.

## 2.49.0 – 2026-11-30

### ✉️ N8 Mail: Freigaben mit Rechtemanagement, freigegebene Postfächer, „Senden als“ – und der Webmailer in Outlook-Optik

**🔑 Rechtemanagement für Postfächer und Kalender** (neu: `frnadn/mailshare.py`)
- Postfächer und Kalender lassen sich an **Benutzer**, an **Gruppen** oder an **alle Benutzer** freigeben; Rechte mehrerer Freigaben addieren sich.
- Postfach-Rechte: **Lesen**, **Ändern** (gelesen/ungelesen, kennzeichnen), **Löschen** (mit *Ändern* auch verschieben/Spam), **Senden als**,
  **Senden im Auftrag**, **Rechte verwalten**. Kalender-Rechte: **Lesen**, **Ändern**, **Löschen**, **Rechte verwalten**.
- Berechtigungsstufen wie in Outlook: Postfach *Prüfer · Autor · Bearbeiter · Vollzugriff*, Kalender *Prüfer · Bearbeiter · Besitzer*; einzelne
  Häkchen bleiben möglich (*Benutzerdefiniert*).
- Dialog **🔑 Berechtigungen** im Webmailer (Menüband oder Rechtsklick auf das Postfach) und **🔑 Kalender freigeben** im Kalender.
- Wer nur *Lesen* darf, öffnet Mails, ohne dass sie als gelesen markiert werden. Jede Aktion wird auf dem Server geprüft (403 ohne Recht).
- Der Besitzer hat immer alle Rechte; Admins verwalten jede Freigabe, sehen fremde Inhalte aber nicht automatisch.

**👥 Freigegebene (virtuelle) Postfächer** – Admin → ✉️ E-Mail → 👥 Freigegebene Postfächer
- Postfächer **ohne eigene Anmeldung** wie `team@`, `info@`, `qsl@` – echte Postfächer auf dem Mailserver (mit Aliasen auf allen Mail-Domains),
  Dovecot bekommt den Hash eines Zufallsgeheimnisses, das niemand kennt. Geöffnet wird nur über das Dashboard mit den vergebenen Rechten.
- Anlegen, umbenennen, aus-/einschalten, löschen (Berechtigungen gehen mit, Mails bleiben auf der Platte); Prüfung gegen Benutzernamen,
  Rollenadressen und Aliase.
- **👪 Gruppen** für Freigaben: Name, Beschreibung, Mitglieder – Änderungen gelten sofort.
- Jedes freigegebene Postfach hat auch einen **Kalender**, der sich freigeben lässt.

**📤 Senden als und Senden im Auftrag von**
- Das Feld **Von** zeigt alle erlaubten Adressen: eigene, Aliase, *Senden als* und *im Auftrag von*; in einem freigegebenen Postfach ist es vorgewählt.
- *Senden als*: `From:` ist das Postfach. *Im Auftrag*: `From:` das Postfach, `Sender:` der Schreibende (RFC 5322) – Outlook zeigt „X im Auftrag von Y“.
- Die Kopie landet wie bei Exchange in **„Gesendet“ des freigegebenen Postfachs** (mit *Ändern*), sonst im eigenen.
- **Auch in Mailprogrammen**: *Senden als* kommt in `smtpd_sender_login_maps` (mehrere Logins je Adresse, kommagetrennt) – ohne Recht lehnt
  Postfix den Absender ab. Jede Änderung eines *Senden als* stößt das Übernehmen der Mailkonfiguration an.
- Protokoll: `mail_send_as`, `mail_send_behalf`, `mail_share`, `mail_shared_*`, `mail_group_*`.

**📅 Freigegebene Kalender**
- Links **Meine Kalender** und **Freigegebene Kalender** mit Farbe und Häkchen; angehakte Kalender erscheinen gemeinsam in der Monatsansicht
  (Auswahl bleibt im Browser gespeichert). Neuer Termin fragt nach dem Kalender; im fremden Kalender ist dessen Besitzer Organisator,
  Einladungen gehen *im Auftrag* hinaus.
- **CalDAV-Programme** sehen freigegebene Kalender unter `/dav/<besitzer>/calendar/` – lesend oder schreibend je nach Recht. Radicale nutzt
  dafür statt `owner_only` den neuen Baustein `frnadn/davrights.py`; Kontakte bleiben privat.

**🪟 Webmailer in Outlook-Optik** (unter der ADN-FRN-Kopfzeile)
- **App-Leiste** links (N8-Mail-Logo, ✉️ Mail, 📅 Kalender, 👤 Kontakte, ✍️ Signaturen), **Menüband „Start“** mit den Gruppen *Löschen*,
  *Antworten*, *Markierungen*, *Postfach* und Suche – nicht erlaubte Aktionen sind ausgegraut.
- **Ordnerbaum** mit dem eigenen und allen freigegebenen Postfächern (aufklappbar, ungelesene Nachrichten, Rechtsklickmenü).
- **Nachrichtenliste** nach *Heute · Gestern · Diese Woche · Letzte Woche · Früher in diesem Monat · Älter*, farbige Absender-Kürzel
  (werden beim Darüberfahren zum Auswahlkästchen), Filter *Alle · Ungelesen · ⭐*, Tastatur: Enter öffnet, Entf löscht.
- **Lesebereich** mit Absender-Kürzel, Prüfergebnissen, Anhang-Kacheln und ↩ ↩↩ ↪ ⋯; leer zeigt er das N8-Mail-Logobanner.
- Kalender und Kontakte mit eigenem Menüband; Handy: App-Leiste oben, Menüband nur mit Symbolen. Hell- und Dunkelmodus.

**✉️ N8 Mail mit eigenem Logo und Icon-Set**
- `https://<domain>/mail` öffnet N8 Mail als eigene App: Name und **N8-Mail-Logo** in der Kopfzeile, eigenes **Icon-Set**
  (`static/n8logos/icons/mail/`: Favicon 16/32/ICO, Apple-Touch-Icon, 192/512) und **Web-App-Manifest** `/mail.webmanifest`
  (*Zum Home-Bildschirm* → „N8 Mail“).
- Im Dashboard zeigt der Browser-Tab im Menüpunkt ✉️ Mail das N8-Mail-Symbol; die Doku-Seite E-Mail trägt das N8-Mail-Logobanner.

**Für Entwickler / ActiveSync**
- `mailshare.boxes_for`, `box_rights`, `cal_rights`, `calendars_for`, `send_options` – die gleiche Rechteprüfung für Webmailer, CalDAV und ActiveSync.
- API: `/api/mail/shares` (GET/POST), `/api/mail/folders`, `/api/mail/calendars`, `box` bei `/api/mail/list|msg|html|att|act`,
  `cal` beim Kalender, Admin `/api/admin/mail/shared` und `/api/admin/mail/groups`.
- Neue Tabellen `mail_shared`, `mail_groups`, `mail_group_members`, `mail_perms` (werden beim Start angelegt).
- Tests: Rechte, Gruppen, freigegebene Postfächer im Mailserver-Vorgabe und in Postfix, Lesen ohne Gelesen-Markierung, Senden als und im Auftrag,
  Kalenderfreigabe über API und CalDAV (`tests/test_mailshare.py`, `tests/test_dav.py`).
- Doku: [E-Mail](docs/de/email.md) – neue Abschnitte *Outlook-Optik* und *Freigaben, freigegebene Postfächer und „Senden als“* mit Screenshots.

## 2.48.0 – 2026-11-30

### 💓 Keep-Alive: noch robuster – und echte Fehler stehen nicht mehr zwischen hundert harmlosen Zeilen

Baut auf 2.47.2 auf (Kernel statt Logzeile, Port-Prüfung ohne Verbindung).

**Erkennung des laufenden Java-FRN-Servers**
- Beim Start des Dashboards werden jetzt auch die **stündlich rotierten** `server.log_JJJJ-MM-TT-HH.log` gelesen (neueste zuerst, höchstens
  48) bis zum letzten Start des Java-Servers – Ports, Startzeit und Version sind dann sofort wieder bekannt.
- `/api/n8/health` fragt den Kernel **bei jeder Abfrage** durch den Keep-Alive (bisher nur alle 10 s im Hintergrund) und liefert
  `listen` und die Quelle (`log` oder `socket`). Der Zustand nennt sie ebenfalls (`listen_src`).
- Genauerer Grund im Befund: *„FRN-Server active – kein LISTEN-Socket auf Port 10024“* statt „nimmt keine Verbindungen an“ – dann lauscht
  der Server wirklich nicht.

**Harmloses Rauschen von echten Fehlern getrennt**
- **Befunde (💥 Abstürze):** Das Journal im Befund zeigt nur noch die übrigen Zeilen, darunter *„Ausgeblendet (harmlos)“* mit Anzahl:
  Verbindungen ohne FRN-Anmeldung (`no input` – Portscanner, Prüfungen von außen), Stationen, die die Verbindung beenden
  (`main loop, IOException msg='end of stream'`), `Connection reset`, `Broken pipe`, `Socket closed`. Bisher verdeckten hundert solcher
  Zeilen den eigentlichen Fehler.
- Muster für alle N8-Systeme: `N8_JOURNAL_NOISE` in `scripts/n8-admin.conf` („Unit|regulärer Ausdruck|Bezeichnung“; der Ausdruck darf `|`
  enthalten).
- **Admin → 📋 Protokoll:** Schalter **„Harmlose Zeilen ausblenden“** (Standard an) für Journal `frn-server`, `frnadn` und `server.log`;
  oben steht, was ausgeblendet wurde. API: `?quiet=1` bei `/api/admin/journal` und `/api/admin/frnlog`.
- Demo: Das Journal von `frn-server` zeigt erfundene Beispielzeilen; Befunde im Demo-Datenordner werden vollständig angezeigt.
- Tests: LISTEN-Socket (IPv4/IPv6), rotierte Logs beim Start, Socket-Rückfall, `ka_listen` mit `ss`-Attrappe, Rauschfilter im Befund und
  im Journal.
- Doku: [Betrieb → Keep-Alive](docs/de/betrieb.md#-keep-alive) mit zwei neuen Screenshots.

## 2.47.2 – 2026-11-30

### 💓 Keep-Alive startet einen gesunden FRN-Server nicht mehr neu

**Der Fehler:** Der Keep-Alive hat den Java-FRN-Server mehrmals mit *„FRN-Server active – nimmt keine Verbindungen an (seit 3 min)
– neu gestartet“* neu gestartet (27.11. 01:18, 29.11. 15:28 und 17:00) – alle Stationen flogen dabei heraus. Im Journal stand
außerdem etwa jede Minute `Client behaviour not FRN protocol compliant (no input)! The connection to the client will be terminated.`
Der Verdacht fiel auf den N8-Client; die Ursachen lagen im Portal:

- **Falsche Diagnose „nimmt keine Verbindungen an“:** Ob der Java-Server lauscht, las das Dashboard nur aus der Zeile
  `server listening on port …` in `logs/server.log`. Die schreibt der Java-Server **einmal beim Start**, und `server.log` rollt
  **stündlich**. Wurde das Dashboard später neu gestartet (Update, Neustart des Dienstes), fand es die Zeile nicht mehr,
  `/api/n8/health` meldete den FRN-Server als krank, und der Keep-Alive startete ihn nach 3 Minuten neu – obwohl er lief.
  Die Zeitpunkte passen zu den Portal-Updates.
- **„no input“ jede Minute:** Die Keep-Alive-Prüfung *FRN-Port (Stationen)* hat jede Minute eine TCP-Verbindung zum FRN-Port
  geöffnet und ohne Anmeldung wieder geschlossen. Der Java-Server wertet das als Protokollfehler und protokolliert es.

**Neu**
- Das Dashboard fragt den **Kernel** (`/proc/net/tcp`, `tcp6`), ob auf dem FRN-Port ein Socket im Zustand LISTEN ist, wenn die
  Startzeile im aktuellen Log fehlt – ohne Verbindung. Eine Neustart-Zeile im Log setzt die gemerkten Ports zurück.
- Keep-Alive: neue Prüfart **`listen`** in `n8-admin.sh` (`ss -Hltn`, sonst `/proc/net/tcp*`); die Prüfung des FRN-Ports nutzt sie
  statt `tcp`. Kein „no input“ mehr im Journal. Ist der Port wirklich zu, wird wie bisher nach 3 Minuten neu gestartet.
- Tests: Kernel-Tabelle lesen, Dashboard-Neustart nach rotiertem Log meldet den Server als laufend, Keep-Alive-Konfiguration.
- Hinweis: Die Fehlermeldungen `main loop, IOException msg='end of stream (i=0)'` bei einzelnen Stationen bedeuten nur, dass die
  Verbindung von der Gegenseite geschlossen wurde (Client beendet, Netzwechsel) – kein Fehler des Servers.
- Gegenstück: **N8-Client 1.23.2** (keine Probe-Verbindung mehr aus dem Prüfbericht, solange er verbunden ist).

## 2.47.1 – 2026-11-29

### 🌙 N8-Client wird wieder erkannt – und man sieht, warum nicht

**Der Fehler:** Nach 2.46/2.47 zeigte weder das Portal noch der N8-Client, wer den N8-Client nutzt.

- **Falsche Adresse je Anmeldung:** Das Portal merkte sich jede Zeile `socket connect from ip …` des Java-Logs und gab bei der
  nächsten Anmeldung die **älteste** wartende Adresse aus. Verbindungen, die sich nie anmelden (Keep-alive-Prüfung von
  `n8-admin.sh` jede Minute, Port-Scanner, SystemManager), stauten sich – jede Station bekam die Adresse von jemand anderem.
  `/api/n8/hello` lehnte die Meldung dann als „andere Adresse“ (403) ab, und die Adresse in Live-Liste und Ereignisprotokoll war falsch.
  Jetzt zählt die **letzte** Verbindung höchstens 30 Sekunden vor der Anmeldung; die übrigen werden verworfen.
- **Kennung ist der Beweis:** Passt die `ID` aus der FRN-Anmeldung, nimmt das Portal die Meldung an – auch wenn die HTTPS-Anfrage über
  eine andere Adresse kommt (Proxy, IPv6, Mobilfunk). Den Adressvergleich gibt es nur noch für Stationen, deren Kennung das Portal
  nicht kennt. Kennung mit/ohne `~` und in beliebiger Schreibweise; Rufzeichen ohne Rücksicht auf Groß-/Kleinschreibung.
- **Raum:** Findet das Portal die Station nicht im genannten Raum, sucht es in allen Räumen (Raumwechsel, andere Schreibweise).
- **Port 80 → HTTPS:** POST-Anfragen werden mit **308** statt 301 umgeleitet, die Methode bleibt POST.

### 🔎 Fehlersuche

- Abgelehnte Meldungen im **Ereignisprotokoll**: *„N8-Client 1.23.1 of DL1ABC not recognised (404: …) · Adresse“* – je Station und Grund
  höchstens einmal in 10 Minuten.
- **`GET /api/admin/n8hello`** (Admins): die letzten 50 Meldungen mit Zeit, Adresse, Rufzeichen, Raum, Version, Status und Grund.
- **`GET /api/n8/hello`** (ohne Login): `{"ok": true, "n8hello": 1, "version": …}` – zeigt, ob unter einer Adresse das Portal läuft.
- Tests: Adresszuordnung mit liegengebliebenen Verbindungen, Kennung als Beweis, Suche in allen Räumen, Umleitung 308, Protokoll.
- Gegenstück: **N8-Client 1.23.1** (folgt Umleitungen, probiert weitere Adressen, zeigt den Status in den Einstellungen).

## 2.47.0 – 2026-11-29

### 🛡️ Vergebene Admin-Rechte und Stummschaltungen sofort sichtbar

- Der Java-FRN-Server teilt einer Station ihre neue Rolle (`AL=`) erst bei der nächsten Anmeldung mit. Bisher blieb ein frisch
  ernannter Admin deshalb im Portal und im N8-Client ohne 🛡️, bis er sich neu verbunden hatte.
- Neu: Das Portal wertet die Moderationsbefehle im Java-Log aus (`AARequest`, `DARequest`, `MCRequest`, `UMRequest`, Kennung = Client-`ID`
  laut FRN-Protokoll) und ändert Rolle bzw. Stumm-Zustand der Station sofort – Live-Liste, Detailansicht, 📇 Stations
  (`stations.role`) und die Antwort von `/api/n8/hello` zeigen das neue Abzeichen ohne Neuanmeldung.
- Nur glaubwürdige Befehle zählen: Admin-Rechte vergeben oder entziehen (AA/DA) nur vom **Server-Owner** (`AL=OWNER`), wie es das
  FRN-Protokoll vorsieht; Stummschalten von Owner, Raum-Owner oder Admin. Owner und Raum-Owner werden nie herabgestuft.
- Ereignisprotokoll: *„DL3CCC (Carla) is admin now in Test“*, *„… is no longer admin …“*, *„… muted …“*, *„… unmuted …“*.
- Gegenstück: N8-Client 1.23.0 sendet die Moderationsbefehle jetzt im Protokollformat (`<ID>` statt `<IP>`).

## 2.46.0 – 2026-11-29

### 👑 Owner, Admin und 🌙 N8-Client sichtbar – in Stationsliste, Detailansicht und Stationsverzeichnis

**Rollen** (aus der Antwort des Java-FRN-Servers bei der Anmeldung, `AL=OWNER|NETOWNER|ADMIN`)
- Live-Stationsliste: 👑 *Owner*, 👑 *Room owner* (neu unterschieden, vorher beide „Owner“), 🛡️ *Admin* vor dem Rufzeichen.
- **Detailansicht** einer Station: Rolle als Pill neben „online in …“ – bisher fehlte sie dort.
- **📇 Stations**: Rolle bei der letzten Anmeldung vor dem Rufzeichen (neue Spalte `stations.role`).
- API: `/api/live`, `/api/station/{call}` und `/api/stations` liefern `role` (`owner`, `netowner`, `admin` oder leer).

**N8-Client erkennen – ohne das FRN-Protokoll anzufassen** (`frnadn/n8hello.py`)
- Die FRN-Anmeldung bleibt unverändert (`VX`, `CL`, `DS` wie bei jedem Client); eine Kennung dort hätte ältere Server bzw. die Anzeige
  in allen anderen Clients verändert.
- Neu: **`POST /api/n8/hello`** (Header `X-N8: 1`, ohne Portal-Login). Der N8-Client (ab 1.22.0) meldet nach dem Verbinden Rufzeichen,
  die **Kennung aus der FRN-Anmeldung** (`ID`), Raum, Name, Version, System und Betriebsart – danach einmal pro Minute.
- **Geprüft:** Die Station muss mit genau dieser Kennung gerade in diesem Raum online sein (404), die Anfrage muss von der Adresse der
  FRN-Verbindung kommen, wenn beide vergleichbar sind (gleiche IP-Familie, nicht lokal – sonst 403), höchstens 20 Meldungen pro Minute
  und Adresse (429). Name, Version, System und Betriebsart werden streng geprüft (400).
- **Antwort:** Rolle und N8-Kennung aller Stationen im Raum – der Client zeigt so dieselben Abzeichen, auch wenn das Dashboard nicht
  öffentlich ist (nur der eigene Raum, keine E-Mail- oder IP-Adressen).
- **Anzeige:** N8-Abzeichen hinter dem Rufzeichen in der Live-Liste und im Stationsverzeichnis (Tooltip mit Version und System), Pill
  *„N8-Client 1.22.0 · Windows“* in der Detailansicht – offline mit dem zuletzt gemeldeten Stand und Zeit. Ereignisprotokoll:
  *„DL1ABC uses N8-Client 1.22.0 (windows, client) in Nachtschicht“* bei der ersten Meldung bzw. neuer Version.
- Gespeichert: `stations.app` (JSON: Name, Version, System, Betriebsart) und `stations.app_ts` – Spalten werden beim Start ergänzt.
- `tools/demo_live.py --n8 URL` meldet vier Demo-Stationen als N8-Client (Screenshots).

**Behoben (seit 2.44 rot im Validate-Lauf):** Die Datenbank-Wartung gab mit Python 3.11 / SQLite 3.45 bei `incremental_vacuum`
nur **eine** freie Seite zurück (`execute().fetchall()` führt den Befehl dort nur einen Schritt aus). Jetzt per `executescript()`
bis zum Ende – mit allen SQLite-Modulen, auch `sqlcipher3`.

**Tests:** `tests/test_n8hello.py` (Rollen, Adressvergleich inkl. Dual-Stack und IPv4-mapped, Annahme und Ablehnung, Ratenbegrenzung,
Anzeige in Live, Detailansicht und Verzeichnis). **Doku:** [Dashboard → Rollen und N8-Client](docs/de/dashboard.md#-rollen-und--n8-client-seit-246)
mit neuen Screenshots (Live, Detailansicht, Stationsverzeichnis).

## 2.45.0 – 2026-11-29

### 🌐 Besucherstatistik repariert – jetzt für alle Domains und Subdomains, je Bereich und Land, und gesamt

**Warum die Statistik nicht funktionierte**
- Gezählt wurde **nur über ein kleines Skript der Portal-Seite** (`navigator.sendBeacon` an `/portal/beacon`). Alles andere kam nie an:
  **frn.…** (Live-Dashboard), **frn-backup.…**, **mail.…** (Webmail) und die Tabs des Dashboards (Statistik, Stationen, Chat, Mail).
- Auch auf der Portal-Seite fehlten Besucher: mit **Skript- oder Tracking-Blockern**, ohne JavaScript, bei sehr kurzem Besuch (das
  Skript meldet sich erst nach dem Laden) – und **angemeldete Admins** zählen absichtlich nicht. Wer als Admin nachsah, ob es zählt,
  wurde selbst nie gezählt und sah oft **0**.

**So wird jetzt gezählt**
- **Der Server zählt selbst**, wenn er eine Seite ausliefert – für **jede Domain** (`www.`, `frn.`, `mail.`, die Hauptdomain und
  alle Subdomains der eingetragenen Domains). Funktioniert **ohne JavaScript** und lässt sich nicht wegblocken.
- **Bereiche:** 📰 Portal-Seite (News) · 📄 Artikel · ⬇️ Downloads · 🎙️ Live-Dashboard · 📊 Statistik · 📻 Stationen · 💬 Chat ·
  ✉️ Webmail · ✍️ Autorensystem · ⚙️ Admin-Bereich · 📁 Andere Seiten. Die Tabs des Dashboards meldet die Seite selbst (Beacon `tab`),
  die Verweildauer kommt wie bisher alle 30 s und beim Verlassen – jetzt je Bereich.
- Nicht gezählt werden: Bots (nach Browserkennung), **Vorab-Laden** des Browsers (`Sec-Purpose: prefetch`), API-Aufrufe, Dateien unter
  `/static/` und – wie bisher, abschaltbar – angemeldete Admins. Ein erfundener `Host`-Header füllt die Tabelle nicht: fremde Namen
  stehen als *andere Namen*, IP-Adressen als *IP-Adresse*.
- Datenschutz unverändert: **keine Cookies, keine IP-Adressen** in der Datenbank, Besucher-Nummer mit täglich neuem Salz. Dieselbe
  Nummer auf mehreren Domains eines Servers → in der Gesamtzahl **ein** Besucher.

**Neu in der Autorensystem-Zentrale: 🌐 Alle Domains & Subdomains**
- Kennzahlen **gesamt**: Besucher (alle Domains), Zahl der Domains, Seitenaufrufe (Ø je Besucher), Ø Verweildauer.
- **Tabelle je Domain:** Besucher, Aufrufe, Ø Zeit, die häufigsten Länder und Bereiche, dazu die Zeile **∑ Alle Domains**.
- **🧭 Von wo in welchen Bereich:** je Domain eine Tabelle *Bereich × Land* (die sechs häufigsten Länder, Rest als *andere*) mit
  Besuchern, Aufrufen und Ø Zeit je Bereich.
- **∑ Bereiche aller Domains** als Balken.
- **🌍 Weltkarte, Länder und Regionen** zeigen jetzt alle Domains; über die Auswahl neben der Überschrift (oder einen Klick auf eine
  Domain in der Tabelle) **eine einzelne Domain**.
- **Master & Backup:** der Master holt die Zahlen des Partners über die verschlüsselte Sync-Verbindung (`POST /api/cluster/visits`,
  nur Zahlen – keine Besucher-Nummern) und zeigt dessen Domains mit Abzeichen *Backup-Server*. Die Besucher beider Server werden in der
  Gesamtzahl addiert (jeder Server hat sein eigenes Salz). Ist der Partner nicht erreichbar, steht ein Hinweis da.

**Technik**
- Neue Tabellen `site_visits` (Tag, Domain, Besucher, Land, Region, Aufrufe, Dauer, Herkunft) und `site_areas` (Bereich je Besucher);
  `portal_visits`/`portal_reads` (Artikel, Leser) bleiben und werden jetzt ebenfalls vom Server gefüllt. Aufräumen nach
  *Tage aufbewahren* und in der wöchentlichen Datenbank-Wartung für alle vier Tabellen.
- `frnadn/pstats.py`: `Tracker.hit()` (Seite vom Server), `area_of()`, `sites_report()`, `merge_peer()`; `frnadn/app.py`:
  `stats_host()`, Zählen in der Middleware im Hintergrund (die Antwort wartet nicht).
- Seiten vor 2.45 (noch im Browser-Cache) schicken weiter `view` – das zählt nur, wenn der Server die Seite nicht schon gezählt hat.
- Einstellung heißt jetzt **Besucher zählen (alle Domains)** (`stats.portal`, Standard an).
- `tools/seed_visitors.py`: erfundene Besucher für Demo und Screenshots.
- Tests: `tests/test_sites.py` (Domains, Bereiche, Länder, Gesamt, fremde Namen, Bots, Vorab-Laden, Partner-Server, Aufräumen),
  `tests/test_author.py` angepasst.

## 2.44.0 – 2026-11-29

### 🧹 Datenbank pflegt sich selbst – einmal pro Woche optimieren und verkleinern · Prüfung auf Sicherheit und Stabilität

**Neu: N8 DB-Wartung** (`frnadn/n8_dbmaint.py`) – Vorlage für **alle N8-Systeme mit SQLite**, nur Standardbibliothek, läuft mit
`sqlite3` und mit der verschlüsselten Datenbank (`sqlcipher3`, N8 DB-Crypt; der Schlüssel bleibt, die Datei bleibt verschlüsselt).
- **Einmal pro Woche automatisch**, standardmäßig Sonntag 04:00 Ortszeit; geprüft wird stündlich. War der Server zur geplanten Zeit aus,
  wird die Wartung nachgeholt, sobald 8 Tage seit dem letzten Lauf vergangen sind.
- Ablauf: **Aufräumen** (alte Durchgänge, Anmeldungen, Chat, Minutenwerte, abgelaufene Sitzungen und OAuth-Tokens, Besucherstatistik)
  → **Prüfen** (`PRAGMA quick_check`; bei einem Fehler wird nichts verkleinert, Meldung im Ereignisprotokoll und Journal)
  → **Verkleinern** (erster Lauf: einmal auf `auto_vacuum = INCREMENTAL` umstellen per `VACUUM`, nur mit genug freiem Plattenplatz;
  danach `PRAGMA incremental_vacuum`) → **Optimieren** (`ANALYZE` mit `analysis_limit`, `PRAGMA optimize`)
  → **WAL-Checkpoint** (`wal_checkpoint(TRUNCATE)`, die `-wal`-Datei geht auf 0 Byte).
- Bei **jedem Start**: `journal_size_limit` 64 MB (die `-wal`-Datei bleibt nicht auf ihrer größten Größe stehen) und `PRAGMA optimize=0x10002`.
- **Admin → System → 🖥️ Server & Daten:** neue Kachel **🧹 Datenbank-Wartung** mit Plan, nächstem und letztem Lauf (Art, frei gewordener
  Platz, Dauer), Prüfergebnis, Dateigröße, WAL, freiem Platz in der Datei, `auto_vacuum`, früheren Läufen (die letzten 12);
  Knöpfe **🧹 Jetzt optimieren** und **🗜️ Vollständiges VACUUM** (mit Rückfrage, defragmentiert). Protokolleintrag `db_maintenance`.
- **Admin → ⚙️ Einstellungen → 🗄️ Daten:** *Datenbank einmal pro Woche optimieren und verkleinern* (an), *Wartungstag*, *Wartungsstunde*.
  Gilt je Server, wird bei Master & Backup nicht abgeglichen (`dbmaint.*`).
- API: `GET /api/admin/dbmaint`, `POST /api/admin/dbmaint/run` (`{"vacuum": true}` für ein vollständiges VACUUM), nur Admins.

**Stabilität**
- Das stündliche Aufräumen löscht jetzt in **Stapeln zu 5000 Zeilen** (`DB.purge`). Vorher lief ein einziges großes `DELETE` unter der
  Datenbank-Sperre – nach dem Verkürzen einer Aufbewahrungszeit konnte das die Live-Daten und das Webinterface sekundenlang anhalten
  (der Hänger-Wächter hätte die Event-Loop als „Datenbank ← Live-Daten“ gemeldet).
- Abgelaufene Sitzungen und OAuth-Tokens werden auch ohne neue Anmeldung stündlich entfernt.

**Sicherheit – N8 Guard 1.1** (`frnadn/n8_guard.py`, gleiche Datei in allen N8-Systemen)
- Die Grenze von **64 MB je Anfrage** galt nur, wenn der Client `Content-Length` mitschickte. Eine Anfrage mit
  `Transfer-Encoding: chunked` konnte beliebig groß werden und an Stellen, die den ganzen Body lesen (auch ohne Anmeldung, z. B.
  `/oauth/register`, Besucher-Beacon), den Arbeitsspeicher füllen. Jetzt wird der Body beim Empfang gezählt und bei 64 MB mit
  **413** abgeschnitten.

**Geprüft und in Ordnung** – Anmeldung (scrypt, Sperre nach Fehlversuchen, Cookie `HttpOnly`/`SameSite=Strict`/`Secure` hinter dem
Proxy), CSRF-Schutz über `X-N8`, Sicherheits-Header, Backup-Downloads (Name per Regex, nur Superadmin), Größenprüfungen der Uploads,
`X-Forwarded-For` nur vom eigenen Rechner, keine `shell=True`/`eval`, SQL mit Platzhaltern.

**Tests:** `tests/test_dbmaint.py` (unverschlüsselt und mit SQLCipher, Zeitplan, fehlender Plattenplatz, API), `tests/test_n8_guard.py`
(chunked Body). **Doku:** [Betrieb → Datenbank-Wartung](docs/de/betrieb.md#-datenbank-wartung-seit-244) mit Screenshots, Sicherheit, Adminbereich.

## 2.43.0 – 2026-11-29

### 🔐 Claude verbindet sich jetzt per OAuth 2.1 – nur mit der Portal-Adresse · Sicherheitsprüfung des MCP-Servers

**Warum die Verbindung nicht ging**
- claude.ai (auch Desktop, App und Cowork) verbindet eigene Konnektoren per **OAuth**. Die Anmeldung mit festem **Request-Header**, auf
  die 2.40 setzte, ist dort noch eine **Beta für wenige Organisationen** – ohne sie bekam Claude auf `/mcp` nur ein 401 ohne Hinweis, wo
  es sich anmelden soll, und brach mit „Couldn't reach the MCP server“ ab.

**Neu: OAuth 2.1 im Portal** (`frnadn/mcpauth.py`)
- `/.well-known/oauth-protected-resource[/mcp]` (RFC 9728), `/.well-known/oauth-authorization-server` (RFC 8414),
  `POST /oauth/register` (Dynamic Client Registration, RFC 7591), `GET/POST /oauth/authorize` (Code + **PKCE S256**),
  `POST /oauth/token` (Code-Tausch und Erneuern, `application/x-www-form-urlencoded`), `POST /oauth/revoke` (RFC 7009).
- `/mcp` antwortet ohne Token mit **401** und `WWW-Authenticate: Bearer resource_metadata="https://<portal>/.well-known/oauth-protected-resource/mcp"`
  – so findet Claude die Anmeldung. Abgelaufene Zugangstokens ebenfalls 401 (`error="invalid_token"`), dann erneuert Claude selbst.
- **Freigabeseite im N8-Design:** zeigt, wer sich verbinden will und **wohin** es zurückgeht; Anmeldung als **Superadmin**, Rechte
  ankreuzen (*Veröffentlichen* aus), Gültigkeit 30/90/365 Tage, Erlauben oder Ablehnen.
- Jede Verbindung ist ein Eintrag in der Token-Liste (**🔐 OAuth · <Admin>**), widerrufbar wie ein Token; neue Protokolleinträge
  `mcp_oauth_client`, `mcp_oauth_allowed`, `mcp_oauth_denied`, `mcp_oauth_connected`.
- Neue Tabellen `mcp_clients` und `mcp_oauth`. MCP-Protokollversion **2025-11-25** wird zusätzlich angenommen.
- Claude Code: `claude mcp add --transport http n8-portal https://<portal>/mcp`, dann `/mcp` → *Authenticate*. Eigene Tokens
  (`n8mcp_…`) bleiben für Skripte und Tests.

**Die Adresse ist die des Portals**
- *✍️ Autorensystem → 🤖 Claude & MCP* zeigt als Adresse jetzt immer die **Portal-Domain** (`https://<erste Portal-Domain>/mcp`), groß
  mit **📋 Kopieren**, statt der Adresse des Live-Dashboards. Metadaten und Freigabe nehmen die aufgerufene Domain nur, wenn sie eine
  der eigenen ist (kein Host-Header-Trick).
- Die Anleitung in der Kachel *Claude verbinden* ist neu: claude.ai/Desktop/App nur mit Adresse, Claude Code mit `/mcp`, Token nur für Skripte.

**Sicherheitsprüfung – was verschärft wurde**
- **Nur Claudes Rückkehradressen** werden registriert (`https://claude.ai/api/mcp/auth_callback`, claude.com, Claude Code auf
  `localhost`/`127.0.0.1` mit beliebigem Port, festem Pfad); höchstens 10 Registrierungen je IP und Stunde, höchstens 100 Clients.
- **Codes** 2 Minuten, nur einmal; ein zweites Mal beendet die Verbindung. **Zugangstokens** 1 Stunde. **Erneuerungstokens** werden bei
  jeder Benutzung getauscht; ein wieder auftauchendes altes beendet die Verbindung (Diebstahl-Erkennung). Gespeichert wird nur der SHA-256.
- Freigabeseite mit **CSRF-Schutz**, nicht einbettbar (`frame-ancestors 'none'`, `X-Frame-Options: DENY`), `form-action` nur zu Claude,
  kein Referrer, Passwortsperre wie beim Login; nur der Superadmin darf freigeben, Verbindungen enden mit seinen Admin-Rechten.
- **Reverse-Proxy (Fehler behoben):** Hinter nginx kam jede Anfrage von 127.0.0.1 – `/mcp` hielt sie für „lokal“ (HTTPS-Pflicht
  ausgehebelt) und die Sperre nach 10 falschen Tokens traf alle gleichzeitig. Jetzt gilt bei Weiterleitung vom eigenen Rechner die echte
  Client-IP (letzter `X-Forwarded-For`-Eintrag) und `X-Forwarded-Proto`; **von außen** werden diese Kopfzeilen nie geglaubt.
- Origin-Prüfung vergleicht mit der Portal-Adresse; GET ohne Token antwortet jetzt mit 401 statt 405.
- Tests: `tests/test_mcp_oauth.py` – der ganze Ablauf wie bei claude.ai (Entdecken → Registrieren → Freigabe → Code → Token → MCP →
  Erneuern), falsches PKCE, Code doppelt, Erneuerungstoken doppelt, fremde Rückkehradresse, falsches Passwort, Portal-Adresse in der
  Verwaltung, vorgetäuschte Proxy-Kopfzeilen.

### 🛠️ Behoben

- **Doku `docs/de/portal.md`:** In 2.42 hatte das Logo-Werkzeug einen großen Teil der Seite entfernt (Downloads, Claude & MCP, Startseite,
  Domains, Widgets), weil es seine Markierungen auch im Fließtext fand. Seite wiederhergestellt; `tools/n8logos/brand.py` erkennt seine
  Markierungen nur noch allein in einer Zeile am Seitenanfang bzw. -ende.

### 📖 Doku

- `docs/de/portal.md`: *Claude & MCP* neu geschrieben – Einrichten mit OAuth (Schritt für Schritt), Sicherheit in drei Teilen
  (Grundregeln, OAuth, Transport und Netz); neue Bilder `mcp-oauth-freigabe.png` und `admin-mcp.png`.

## 2.42.0 – 2026-11-29

### 🌙 Das N8schicht-Logo-Set in Anwendung, Handbüchern, Doku und Anleitungen

**Anwendung**
- Ohne eigenes Logo zeigt die Kopfzeile (und der Login-Dialog) jetzt das **FRN-Icon aus dem Logo-Set** statt des alten Motivs; der
  Vorschau-Knopf *Use default …* im Theme-Tab zeigt es ebenfalls.
- **Vollständiges Site-Icon-Set** ab Werk: `/favicon.ico` (16/32/48), `/branding/icon-16.png` und `/branding/icon-32.png` aus dem
  **Mini-Badge** (auch im Browser-Tab lesbar), `/branding/icon-180.png` (Apple-Touch), `/branding/icon-192.png` und `-512.png` (volles Icon),
  dazu **`/site.webmanifest`** mit dem Titel des Dashboards – Dashboard und Portal-Seite verlinken alle Größen. Ein eigenes Site-Icon
  (PNG, *Admin → Darstellung → Theme*) ersetzt weiterhin alle Größen; ein eigenes ICO wird für `/favicon.ico` genommen.
- Die Dateien liegen unter `static/n8logos/icons/frn/`.

**Handbücher, Doku und Anleitungen**
- Jede Seite unter `docs/de/` und jede Anleitung (`docs/anleitung/<Sprache>/`, alle neun Sprachen) beginnt mit dem **breiten Logo**
  des ADN-FRN-Servers und endet mit der Leiste **„Teil der N8schicht-Familie“** – Mini-Badges von ADN-FRN-Server, HBlink4 DMR,
  N8 Crosslink, N8 Hotspot und N8 Client, verlinkt auf die Repositorys, in der Sprache der Seite. Auch unter `readme.md`.
- Die Bilder liegen unter `docs/images/n8logos/`.
- Neues Werkzeug **`tools/n8logos/brand.py`** – dasselbe in allen N8schicht-Projekten: `icons` erzeugt das Site-Icon-Set eines Systems,
  `docs` setzt Logo und Familienleiste (wiederholbar, zwischen den Markierungen `<!-- n8logo -->` und `<!-- n8family -->`).
- Doku: *Admin-Portal → Logo & site icon* (Standard aus dem Set, alle Größen, neues Bild `n8-app-icons.png`), *Portal-Seite → Logo-Set*
  (wo es überall eingesetzt ist). Neue Screenshots: Kopfzeile, Live-Dashboard (Desktop und Handy), Portal-Seite, Autorensystem.
- Test: `tests/test_brand.py` (alle Icon-Größen, Manifest, Verweise in Dashboard und Portal).

## 2.41.0 – 2026-11-29

### ✍️ Autorensystem-Zentrale: eigener Menüpunkt für Admins mit Besucherstatistik und Weltkarte

**Menü**
- Wer als Admin angemeldet ist, sieht in der Kopfzeile – im Dashboard und auf der Portal-Seite – **✍️ Autorensystem**. Der Punkt öffnet
  die Zentrale: links nur der Baum des Autorensystems (📊 Übersicht · 📝 News · 🗂️ Galerie · ⬇️ Downloads · ⚙️ Portal-Seite · 🧩 Widgets ·
  🤖 Claude & MCP), rechts die Übersicht. Direkt verlinkbar über `#author/<Bereich>`.
- Die Gruppe heißt jetzt auch unter ⚙️ Admin **✍️ Autorensystem** (vorher 📰 Portal); dort bleibt sie als Zweig im Baum.
- 📊 **Übersicht:** Schnellknöpfe (＋ Neue News, Galerie, Downloads, Claude, Portal-Seite öffnen) und Eckdaten (veröffentlicht/Entwürfe,
  Bilder in der Galerie, Downloads und Klicks, MCP-Tokens).

**📈 Besucherstatistik der Portal-Seite**
- Zeitraum 7 / 30 / 90 Tage oder 1 Jahr. Kennzahlen: **Besucher heute**, **Besucher im Zeitraum** (Ø je Tag), **Artikel geöffnet**
  (Besucher mit mindestens einem Artikel, Anteil in %, gelesene Artikel) und **durchschnittliche Verweildauer** (mit Seitenaufrufen).
- **Verlauf je Tag:** Balken *Besucher* und *haben einen Artikel geöffnet*, gelbe Linie *Ø Verweildauer* (Höchstwert oben rechts).
- **🌍 Weltkarte:** Länder je nach Besucherzahl eingefärbt, Hinweis mit Besuchern und Lesern beim Überfahren; darunter die **Regionen**
  in zwei Spalten. Karte aus Natural Earth (*world-atlas* 110m) in Equal-Earth-Projektion, 174 Länder, 117 KB
  (`static/worldmap.json`, erzeugt mit `tools/worldmap/make.py`; ohne Antarktis, Länder über die Datumsgrenze sauber geteilt).
- **🏳️ Länder** mit den Spalten *Besucher* und *Leser*, eigenes Netz als 🏠 *Lokales Netz*; **🏆 Meistgelesene Artikel** (Leser, Aufrufe,
  Ø Zeit), **🕒 Tageszeit**, **🔗 Kamen von** (nur Rechnername der verweisenden Seite).
- **Datenschutz:** keine Cookies, keine IP-Adressen in der Datenbank. Besucher = `SHA-256(Tages-Salz + IP + Browser)`, das Salz liegt nur
  im Speicher und wechselt täglich. Bots und Admins zählen nicht (*Admins mitzählen* einstellbar), höchstens 240 Meldungen je Besucher und
  Stunde, höchstens 120 s je Meldung. Aufbewahrung Standard 400 Tage, danach löscht der Server selbst.
- **Herkunft aus einer lokalen Datenbank:** DB-IP *IP to Country/City Lite* (CC BY 4.0, Quellenangabe in der Karte) unter `<data>/geoip/`,
  wird **einmal im Monat** vom Server geladen, **🔄 Jetzt laden** sofort; eigene MaxMind-GeoLite2-Dateien werden bevorzugt. Keine Abfrage
  bei fremden Diensten.
- Neue Einstellungen unter *⚙️ Portal-Seite*: **Besucher der Portal-Seite zählen**, **Herkunft** (Land · Land und Region · Gar nicht),
  **Tage aufbewahren** (30–1000), **Admins mitzählen**.
- Die Portal-Seite meldet sich per **Beacon** (`POST /portal/beacon`, `text/plain`): beim Öffnen (mit Verweis), alle 30 s solange sichtbar
  und beim Verlassen.
- Neue Module `frnadn/pstats.py` und `frnadn/geoip.py` (Python-Paket **`maxminddb`**), Tabellen `portal_visits` und `portal_reads`,
  Endpunkte `GET /api/admin/author/stats?days=` und `POST /api/admin/author/geoip`; tägliche Aufräumarbeit im Hintergrund.

### ⬇️ Download-Datenbank – als Link (Standard) oder Datei, auch von Claude befüllbar

- **✍️ Autorensystem → ⬇️ Downloads:** Titel, Version, Kategorie (💾 Software · 🔧 Firmware · 💿 System-Image · 📘 Handbuch & Doku ·
  ⚙️ Konfiguration · 🖼️ Bilder & Medien · 📦 Sonstiges), System (Logo aus dem N8schicht-Logo-Set), Beschreibung, veröffentlicht.
- **Art: 🔗 Link (Standard)** – nur die Adresse wird gespeichert – oder **📄 Datei** bis **50 MB** in der Datenbank, mit Größe, Typ und
  **SHA-256** (auf der Seite und im Header `X-SHA256`). Ein Datei-Eintrag ohne Datei wird nie veröffentlicht.
- Feste Adresse **`/dl/<Nummer>`**: Link → Weiterleitung, Datei → Anhang mit `Content-Security-Policy: sandbox` und `nosniff`; Klicks werden
  gezählt (nicht von Admins); Entwürfe nur für Admins.
- Auf der **Portal-Seite**: Kasten **⬇️ Downloads** am Rand (die neuesten fünf; als eingebautes Widget unter 🧩 Widgets in der Reihenfolge
  verschiebbar und abschaltbar) und die Seite **`/downloads`**, nach Kategorie gruppiert. `/dl/<Nummer>` lässt sich in News verlinken.
- **Claude & MCP:** neue Rechte `downloads.read` und `downloads.write` (im Standard dabei) und neue Werkzeuge **`downloads_list`** und
  **`download_save`** (Link als Standard, Datei als Base64); veröffentlichen nur mit `news.publish`. **`release_announce`** nimmt jetzt
  `downloads` mit, legt sie an und schreibt einen Abschnitt **⬇️ Downloads** mit Links in den Release-Artikel.
- Master & Backup: Einträge werden abgeglichen, **Dateien bleiben auf dem Master**.
- Neues Modul `frnadn/downloads.py`, Tabellen `downloads` und `download_files`, Endpunkte `/api/portal/downloads`, `/api/admin/downloads`
  (GET/POST/DELETE), `POST /api/admin/downloads/<id>/file` (roh, Dateiname im Header `X-Filename`).

### 🎨 Optik

- Portal-Kopfzeile wie im Dashboard: Rolle als kleines graues **[Standalone]** / grünes [Master] / gelbes [Backup], Menüpunkte etwas
  schmaler, damit **✍️ Autorensystem** und **⚙️ Admin** in eine Zeile passen.
- Eingabefelder vom Typ Adresse, Suche und E-Mail sehen jetzt aus wie alle anderen.

### 🛠️ Installer & Update

- `maxminddb` in `requirements.txt`; Installer legt `<data>/geoip` mit 750 an.
- *Admin → System → Berechtigungen*: neue Prüfungen **maxminddb installiert** und **`<data>/geoip`: 750, Dienstbenutzer** – *Korrigieren*
  installiert bzw. setzt sie; das Update macht das ebenfalls.

### 📖 Doku

- `docs/de/portal.md`: neue Abschnitte **✍️ Autorensystem-Zentrale mit Besucherstatistik** (Datenschutz, GeoIP) und **⬇️ Downloads**;
  MCP-Werkzeugtabelle um `downloads_list`/`download_save` ergänzt; Menüpfade auf *✍️ Autorensystem* umgestellt.
- `docs/de/master-backup.md`: was vom Autorensystem abgeglichen wird. Neue Bilder in der Übersicht (`readme.md`).
- Tests: `tests/test_author.py` (Zählen, Datenschutz, Bericht, Downloads und `/dl/`), MCP-Tests für Downloads, Widget-Reihenfolge mit dem
  neuen Download-Kasten.

## 2.40.0 – 2026-11-29

### 🤖 Claude & MCP: Claude stellt Releases im Autorensystem vor – mit Changelog, Logo und Screenshots, nach strengen Regeln

**Was es kann**
- Neuer **MCP-Server** (Model Context Protocol 2025-06-18, Transport *Streamable HTTP*) unter **`https://<domain>/mcp`** – für
  claude.ai und Claude Desktop (benutzerdefinierter Konnektor mit Request-Header), Claude Code (`claude mcp add --transport http … --header`)
  und Skripte (curl).
- Werkzeuge: `news_list`, `news_get`, `news_create_draft`, `news_update`, `news_publish`, **`release_announce`**, `gallery_list`,
  `gallery_upload`, `logo_set`.
- **`release_announce`** baut den ganzen Artikel: breites Logo des Systems aus dem N8schicht-Logo-Set als Kopf (und als Kartenbild), Titel
  „<Produkt> <Version> ist da“, Einleitung als Anreißer, „✨ Das Wichtigste“, Screenshots (in die Galerie, rechts/links mit Textumfluss oder
  zentriert, mit Bildunterschrift), „📋 Alle Änderungen“ aus dem Changelog in Markdown (Überschriften eine Stufe tiefer, Listen, Code, Links;
  relative Links wie `docs/x.md` zeigen aufs GitHub-Repository), Link zum Release. Dieselbe Version noch einmal aktualisiert denselben Artikel.
- Neues Modul `frnadn/mdlite.py`: kleines Markdown → HTML (maskiert alles zuerst, danach noch einmal durch `htmlsafe`).

**Sicherheit**
- **Aus**, bis der Superadmin es einschaltet (*Admin → 📰 Portal → 🤖 Claude & MCP*); sonst antwortet `/mcp` mit 404.
- **Eigene Tokens** (`n8mcp_…`, 32 Zufallsbytes): nur einmal angezeigt, gespeichert nur SHA-256; je Token **Rechte** (`news.read`,
  `news.write`, `news.publish`, `gallery.read`, `gallery.write`), **Ablauf** (30/90/365 Tage oder ohne), **IP-Liste**; sofort widerrufbar.
  Token nur im `Authorization`-Header, nie in der Adresse.
- Ein Token **handelt als der Admin, der es angelegt hat**, und geht nicht mehr, sobald dieser kein Admin mehr ist (oder gesperrt ist).
- **Standard nur Entwürfe**; veröffentlichen, zurückziehen und veröffentlichte News ändern nur mit `news.publish`. Nur News und Galerie –
  keine Benutzer, Einstellungen, Mails, Räume, kein System.
- Dieselben Prüfungen wie im Editor (HTML-Säuberung, Galerie-Prüfung der Bilder samt SVG, nur `https://`-Links).
- **Nur HTTPS** (außer von 127.0.0.1), **Origin-Prüfung** gegen DNS-Rebinding, 64 Aufrufe je Minute und Token, 12 MB je Anfrage,
  10 falsche Tokens je IP → 15 Minuten Sperre.
- **Protokoll** jeder Änderung und Abweisung (`mcp_news_saved`, `mcp_release`, `mcp_news_published`, `mcp_gallery_added`, `mcp_refused`,
  `mcp_token_created`, `mcp_token_revoked`, `mcp_settings`) mit Admin, Token-Name und IP; je Token zuletzt benutzt, IP, Aufrufe.
- Neue Tabelle `mcp_tokens`; Einstellung `mcp.enabled` (wird bei Master & Backup nicht abgeglichen).

**Oberfläche:** *Admin → 📰 Portal → 🤖 Claude & MCP* – Schalter, Adresse, „So ist es geschützt“, Anleitung für claude.ai/Desktop, Claude
Code und curl, Token-Liste (Rechte, gültig bis, zuletzt benutzt, Widerrufen/Löschen), neues Token mit Rechten, Ablauf und IP-Liste (Token einmal
anzeigen und kopieren), Werkzeuge, „📜 Was Claude getan hat“. Komplett auf Deutsch.

**Doku & Tests**
- [`docs/de/portal.md`](docs/de/portal.md): *🤖 Claude & MCP* (Einrichten, Werkzeuge, Sicherheit) mit 4 neuen Bildern; readme.
- Neue Tests `tests/test_mcp.py`: aus per Standard, Token nötig, Protokoll (initialize, Notification 202, tools/list nur mit Rechten, GET 405),
  nur HTTPS, Origin, Token nie in der Adresse, Entwurf mit Bild und Säuberung (kein Skript, kein `javascript:`-Link), Rechte fürs
  Veröffentlichen, Audit, Release-Artikel (Aufbau, Logo, erneuter Aufruf aktualisiert), IP-Liste, Widerruf, Token stirbt mit den
  Admin-Rechten, Markdown.

## 2.39.0 – 2026-11-29

### 🌙 N8schicht-Logo-Set · 🗂️ Galerie im Autorensystem · ⚡ Updates starten nur geänderte Dienste neu · 🔗 N8-Systeme über Kreuz in der Link-Liste

**🌙 N8schicht-Logo-Set**
- Ein einheitliches Set für alle N8schicht-Projekte im bekannten Stil (Nachthimmel, Mondsichel, Antenne, „N8“, Symbol, farbige Pille) für
  **Die N8schicht, ADN-FRN-Server, HBlink4 DMR, N8 Crosslink, N8 Hotspot, N8 Gateway, N8 Mail, N8 Portal, N8 Client, N8 WalkiTalki,
  N8 APRS, N8 Statistik**.
- Je System: **Icon** 512×512 (SVG + PNG), **breites Logo** 1200×360 (SVG + PNG), **Symbol** ohne Hintergrund und **Mini-Badge** 128×128
  (bis 16 px lesbar) – unter `static/n8logos/`, dazu `set.json`. Erzeugt mit `tools/n8logos/make.py` (PNG über `rsvg-convert`).
- Die SVGs liegen auch in HBlink4-FreeRadioID 1.20.0, N8 Crosslink 1.31.0 und N8 Hotspot 1.14.0.

**🗂️ Galerie im Autorensystem (Admin → 📰 Portal → 🗂️ Galerie)**
- Bilder, Icons und Logos für die News hinterlegen und **entfernen**: Hochladen (mehrere, Hineinziehen, Strg+V), Art wählen
  (Bild · Icon · Logo), Filter mit Anzahl, Suche, Anzeigen, Adresse kopieren, Herunterladen, Umbenennen – auch per Rechtsklick.
- **Das Logo-Set ist von Anfang an drin** (48 Einträge, beim Start ergänzt und aktualisiert). Entfernte Logos des Sets werden nur
  ausgeblendet; **♻️ Logo-Set wiederherstellen** holt sie zurück.
- JPEG, PNG, WebP, GIF und **SVG** (höchstens 2 MB). SVG wird geprüft: keine Skripte, Ereignis-Attribute, externen Verweise,
  `foreignObject` oder Entities; Dateiinhalt muss zum Typ passen. Auslieferung unter `/api/portal/media/<n>` mit
  `Content-Security-Policy: default-src 'none'; …; sandbox` und `nosniff`.
- **Im N8 Editor:** 🗂️ *Aus der Galerie wählen* (Werkzeugleiste und Rechtsklick) – eigene Ebene über dem News-Editor mit Filter, Suche und
  Hochladen. Auch das **Themenbild** kann aus der Galerie kommen. Im **Webmail** (Admins) als PNG, weil Mailprogramme kein SVG zeigen.
- Neue Tabelle `media` (base64 wie `news_images`), geht mit **Master & Backup** beim Abgleich mit. HTML-Säuberung der News erlaubt
  `/api/portal/media/<n>` als Bildquelle. API: `GET/POST /api/admin/gallery`, `POST /api/admin/gallery/<id>` (umbenennen, Art),
  `DELETE /api/admin/gallery/<id>`, `POST /api/admin/gallery/restore`. Protokoll `gallery_added|removed|restored`.

**⚡ Updates: nur geänderte Dienste neu starten – in allen N8schicht-Projekten (N8 Admin-Kit)**
- `scripts/n8-admin.sh update` startet nicht mehr alles neu, sondern nur Dienste, für die sich etwas geändert hat:
  - **frnadn** bei Änderungen an `frnadn/`, `static/`, `requirements.txt` oder seiner Unit;
  - **frn-server** (Java) nur, wenn sich `FRN_Server.jar`, `server.properties`, `log4j.xml`, `acl/FRNPasswd.xml` oder seine Unit ändern –
    **ein Dashboard-Update trennt keine Station mehr**;
  - Doku, Tests, Skripte, Werkzeuge: kein Neustart; ein aktivierter, aber stehender Dienst wird gestartet.
- Technik: `git diff` alter → neuer Stand gegen `N8_RESTART_PATHS`, Prüfsummen der Units (samt Drop-ins) und von `N8_RESTART_WATCH`
  vor und nach dem Update, `n8_need_restart` für Nacharbeiten. Grund je Dienst im Update-Protokoll; beim Rollback starten genau die eben
  neu gestarteten Dienste wieder. Neu: **`n8-admin.sh restart-plan [ALT NEU]`** zeigt vorab, was neu starten würde.
- Gleich ausgerollt in HBlink4-FreeRadioID 1.20.0 (DMR-Server bleibt bei Dashboard-Updates verbunden), N8 Hotspot 1.14.0
  (Weboberfläche, DMRGateway, MMDVMHost einzeln) und N8 Crosslink 1.31.0 (kein Neustart, wenn sich am Programm nichts geändert hat).

**🔗 Die N8-Systeme über Kreuz in der Link-Liste**
- Wie Master und Backup stehen jetzt alle Systeme mit Widget **oben in der Link-Liste** – mit ihrem **Mini-Badge** aus dem Logo-Set
  (N8 Hotspot und N8 Gateway nur für Besucher im LAN). Gilt für Dashboard und Portal-Seite.
- **Reihenfolge:** Master & Backup immer auf Platz 1, danach die Systeme in der Reihenfolge der Widgets (Verschieben ändert auch die Links).
- **Und zurück:** Bei jedem Feed-Abruf schickt das Portal die Liste mit (sich selbst – Portal-Domain bzw. Dashboard-Adresse –, bei Master &
  Backup auch den Backup, und alle anderen Systeme, nie das gefragte selbst). HBlink4-FreeRadioID, N8 Crosslink und N8 Hotspot zeigen sie oben
  in ihrer Link-Liste; nach 24 h ohne Abruf verschwinden sie. Der Backup fragt mit ab, schickt aber keine Liste.
- `n8feed.py` (in allen N8-Systemen gleich): `fetch(…, data)`, `answer_request(…, on_data)`, `links_from()` (prüft: bekannte Systeme, nur
  http/https, höchstens 8), `NetLinks` (Datei `n8net.json`, 24 h).

**🔧 Behoben**
- **News speichern im Autorensystem (2.38.0):** Beim Umbau auf den N8 Editor gingen die Knöpfe fürs Themenbild verloren – *Bild wählen* tat
  nichts, und **Speichern brach mit einem Skriptfehler ab**. Themenbild wählen, entfernen (und neu: aus der Galerie) funktionieren wieder.

**Doku & Tests**
- [`docs/de/portal.md`](docs/de/portal.md): *Galerie*, *Das N8schicht-Logo-Set*, *Über Kreuz in der Link-Liste*;
  [`docs/de/updates.md`](docs/de/updates.md): *Nur geänderte Dienste starten neu*. 7 neue Bilder.
- Neue Tests `tests/test_gallery.py` (Logo-Set vorhanden, Ausblenden/Wiederherstellen, Hochladen/Umbenennen/Löschen, sechs bösartige SVGs
  abgelehnt, falsche Dateien, Rechte, News mit Galerie-Bild), `tests/test_restart_plan.py` (Neustart-Entscheidung gegen ein echtes
  git-Repository mit nachgebautem systemctl), `tests/test_widgets.py::test_network_links_across`.

## 2.38.0 – 2026-11-29

### ✉️ N8 Mail: 📅 Kalender & 👤 Kontakte (CalDAV/CardDAV, Outlook-kompatible Einladungen) · ✍️ N8 Editor im Webmail und Autorensystem · Signaturen auf dem Server · freie Aliase je Benutzer · Rechtsklickmenü

**📅 Kalender & 👤 Kontakte**
- Jedes Postfach hat jetzt einen **Kalender** und ein **Adressbuch**. Im Webmail oben in der Seitenleiste: **✉️ Mail · 📅 Kalender · 👤 Kontakte**.
- Server: **[Radicale](https://radicale.org)** (reines Python) läuft **im Dashboard-Prozess** als WSGI-Anwendung unter **`/dav/`** – kein
  eigener Dienst, kein eigener Port. Neues Modul `frnadn/dav.py`. Das Dashboard prüft die Anmeldung (Benutzername **oder** Mailadresse +
  Dashboard-Passwort, 10 Fehlversuche je IP in 15 min, Protokoll `dav_login_failed`), Radicale vertraut dem übergebenen Namen
  (`http_x_remote_user`) und lässt jeden nur an die eigenen Sammlungen (`owner_only`). Daten in `<daten>/dav/` (700, im Backup).
  `/.well-known/caldav` und `/.well-known/carddav` leiten auf `/dav/`.
- **Thunderbird, iPhone/iPad/Mac, Android (DAVx⁵), Evolution** verbinden sich direkt per CalDAV/CardDAV; **🔗 Abgleich** im Webmail zeigt
  Adressen und eine Anleitung je Programm.
- **Kalender im Webmail:** Monatsansicht mit „Nächste Termine“, Klick zeigt die Termine eines Tages, Doppelklick/Rechtsklick legt einen an.
  Termin mit Titel, ganztägig, von/bis, Ort, **Wiederholung** (täglich/wöchentlich/monatlich/jährlich, optional bis Datum),
  **Erinnerung** (VALARM, 5 min bis 1 Woche), **Teilnehmern** (Vorschläge aus den Kontakten) und Beschreibung; Export als `.ics`.
- **Einladungen Outlook-kompatibel (iTIP/iMIP, RFC 5546/6047):** Mit Teilnehmern geht eine Mail mit `text/calendar; method=REQUEST` als
  Alternative plus `invite.ics` hinaus – wie bei Outlook. Outlook, Gmail, Apple Mail und Thunderbird zeigen *Zusagen / Vorläufig / Ablehnen*.
  Änderungen erhöhen `SEQUENCE` und laden neu ein, entfernte Teilnehmer und gelöschte Termine bekommen eine **Absage** (`CANCEL`).
- **Einladungen empfangen:** Das Webmail erkennt `text/calendar`-Teile und zeigt eine Karte mit **✅ Zusagen · ❔ Vorläufig · ❌ Ablehnen**
  – die Antwort geht als `REPLY` an den Organisator, der Termin kommt in den Kalender. **Antworten** auf eigene Einladungen trägt
  *📅 Im Kalender zeigen* ein (✅ ❔ ❌ ⏳ je Teilnehmer), **Absagen** bieten *Aus dem Kalender entfernen*. Fremde Einladungen ändert nur der Organisator.
- **Kontakte:** Liste mit Suche (Name, Adresse, Rufzeichen, Organisation, Telefon), Karte mit **✉️ Mail schreiben** und **📅 Einladen**;
  Felder inkl. mehrerer Adressen/Nummern, **Rufzeichen** (`X-CALLSIGN`), Adresse, Geburtstag, Webseite, Notiz; **Import/Export vCard**
  (`.vcf`). **Adressvorschläge** beim Tippen in An/Cc/Bcc und bei Teilnehmern; *Absender zu den Kontakten* per Rechtsklick.
- **Outlook ohne Exchange:** Einladungen funktionieren direkt; für den ganzen Kalender das Add-in *CalDav Synchronizer* (beidseitig) oder der
  neue **ICS-Link** (`/dav-feed/<geheim>.ics`, nur lesen, erneuer- und abschaltbar) – auch für Google Kalender oder Webseiten.
- **Warum kein MAPI?** MAPI-over-HTTP/Exchange ActiveSync sind proprietär bzw. lizenzpflichtig, einen freien Server dafür gibt es nicht in
  brauchbarer Form. N8 Mail setzt auf die offenen Standards, die Outlook trotzdem versteht (iMIP, ICS, CalDAV/CardDAV) – erklärt in der Doku.
- Einstellung **Admin → 📮 Mailserver → Kalender und Kontakte (CalDAV/CardDAV)** (Standard an). API: `/api/mail/contacts` (+ `/import`,
  `/export`), `/api/mail/calendar` (+ `/export`), `/api/mail/invite`, `/api/mail/dav`, `/api/mail/dav/feed`.

**✍️ N8 Editor – im Webmail und im Autorensystem**
- Neuer gemeinsamer Editor `static/n8-editor.js`: **Schriftart, Größe (px), Fett, Kursiv, Unterstrichen, Durchgestrichen, Textfarbe,
  Hervorheben, linksbündig, zentriert, rechtsbündig, Blocksatz**, Listen, Einzug, Zitat, Überschrift, Link, Bild, Linie, Formatierung
  entfernen, Rückgängig/Wiederholen.
- **Bilder einfügen** über 🖼️, durch Hineinziehen oder **Strg+V** – in **beiden** (Mail und News). Eingefügtes HTML wird gesäubert.
- **Bilder frei skalierbar und positionierbar:** Bildleiste und Anfasser: Breite 5–100 %, **Abstand zum Text 0–48 px**, Lage links/rechts mit
  Textumfluss (Text daneben), eigene Zeile links/zentriert/rechts (Text darüber und darunter) oder in der Textzeile.
- **Rechtsklickmenü** (`N8Ctx`, mit Untermenüs) im Editor und in der Nachrichtenliste (Öffnen, Antworten, gelesen/ungelesen, Stern,
  Verschieben, Spam, Absender zu den Kontakten, Löschen – auch für mehrere Nachrichten).
- **Webmail:** Mails gehen als `multipart/alternative` (Text + HTML), eingefügte Bilder als eingebettete Teile (`cid:`). Der Server
  säubert jedes HTML mit einer festen Liste erlaubter Auszeichnungen und Stile (neues Modul `frnadn/htmlsafe.py`).
- **Autorensystem:** News werden jetzt als HTML gespeichert (`news.body_format`, Grenze 300 kB ohne Bilder), Bilder bleiben in SQLite
  (`news_images`, nur `/api/portal/images/<n>` erlaubt). Ältere Markdown-News werden weiter angezeigt und beim Öffnen umgewandelt;
  RSS und Teaser nutzen den reinen Text.

**✍️ Signaturen – serverseitig**
- **✍️ Signaturen** im Webmail: bis zu 20 je Benutzer, formatiert im N8 Editor (auch mit Logo), getrennt **Standard für neue Mails** und
  **für Antworten/Weiterleitungen**. Gespeichert in SQLite (`mail_signatures`) – auf jedem Gerät dieselben. Beim Schreiben umschaltbar.
- **Server-Signatur** (Admin → 📮 Mailserver) mit Platzhaltern `{name} {username} {address} {domain} {title}`; optional **unter jede
  Webmail-Mail erzwingen** (z. B. Impressum).

**✏️ Mail-Aliase je Benutzer – frei bearbeitbar**
- Postfächer → **✏️ Aliase**: beliebige Adressen auf allen Mail-Domains hinzufügen/löschen (geprüft: Zeichen, Domain, Rollen-Adressen,
  Kollisionen, höchstens 50). Neue Tabelle `mail_aliases`; der Mailserver bekommt sie nach 3 Sekunden.
- Im Webmail ist jeder Alias als **Absender (Von)** wählbar; der Server prüft, dass die Adresse dem Benutzer gehört.

**🔧 Installation & Berechtigungen**
- `requirements.txt`: neu `radicale>=3.2` (bringt `vobject` mit). Update und *System → Berechtigungen & sudo → Korrigieren* installieren
  Radicale nach und setzen `<daten>/dav` auf 700/Dienstbenutzer; die Prüfung zeigt beides an.

**Doku & Tests**
- [`docs/de/email.md`](docs/de/email.md): neue Abschnitte *Aliase je Benutzer*, *Schreiben mit dem N8 Editor*, *Signaturen*,
  *Rechtsklickmenü*, *📅 Kalender & 👤 Kontakte* (Einladungen, Abgleich-Tabelle für Thunderbird/iPhone/Android/Outlook, ICS-Link,
  „Warum kein MAPI“), Technik. [`docs/de/portal.md`](docs/de/portal.md): *N8 Editor* im Autorensystem. 12 neue Bilder.
- Neue Tests `tests/test_editor_mail.py` (HTML-Säuberung, HTML-Mail mit eingebettetem Bild, Aliase, Signaturen, HTML-News) und
  `tests/test_dav.py` (Kontakte-API inkl. Import/Export, Kalender mit Wiederholung, Einladung `REQUEST` mit `invite.ics`, ICS-Abo,
  Absage `CANCEL`, Einladung beantworten → `REPLY`, Schutz fremder Einladungen, CalDAV/CardDAV-Zugang mit Basic-Auth, Fremdzugriff 403,
  `.well-known`).

## 2.37.0 – 2026-11-29

### 💬 Als Admin im Raum-Chat schreiben · 🧹 geplante Bereinigung des Chat-Verlaufs

**✍️ Schreiben im Serverchat**
- Im Reiter **💬 Chat** haben angemeldete **Admins** jetzt eine Eingabezeile: Raum wählen, Text eingeben, **📤 Senden**. Die Nachricht geht
  an alle im Raum – in jedem FRN-Client – und erscheint auch sofort im Dashboard.
- Der Java-FRN-Server nimmt Textnachrichten nur von FRN-Clients an. Neues Modul `frnadn/frn/chatclient.py`: Das Dashboard meldet sich mit
  einem **eigenen FRN-Konto** als kleiner PC-Client (`CL 2`, „PC Only“, Beschreibung „ADN-FRN Dashboard“) im gewählten Raum an, sendet
  `TM:<ID></ID><MS>…</MS>` an alle, hält die Verbindung mit `P` am Leben und bleibt eine einstellbare Zeit im Raum (Vorgabe 10 min,
  oder dauerhaft) – danach meldet es sich ab. Bricht die Verbindung ab (Neustart des FRN-Servers), baut die nächste Nachricht sie neu auf.
- Absender = eingestelltes Rufzeichen und Name; wahlweise mit dem Admin davor: `[dennis] Hallo Runde`. Eine Zeile, höchstens 400 Zeichen,
  `<`/`>` werden ersetzt, höchstens 20 Nachrichten pro Minute je Admin. Klare Meldungen bei falschem Passwort, gesperrtem Konto oder
  nicht erreichbarem FRN-Server.
- **✕** an jeder Nachricht löscht sie aus dem Dashboard, **🧹 Bereinigen** leert den Chat des gewählten Raums oder ganz (mit Rückfrage).
  Nur Admins; Benutzer und Besucher lesen nur.

**⚙️ Einstellungen → 💬 Raum-Chat (neuer Zweig)**
- Admins dürfen schreiben (an/aus) · Absender (Rufzeichen) · Name · **FRN-Konto E-Mail/Passwort** (eigenes Konto: am SystemManager über
  📧 FRN-Passwort anfordern, Stand-alone unter 🔑 FRN-Konten) · Name des Admins vor dem Text · Im Raum bleiben (2–60 min oder immer).
- Die Einstellungen `chat.*` werden bei Master & Backup **nicht** abgeglichen – jeder Server braucht sein eigenes Chat-Konto.

**🧹 Geplante Bereinigung**
- **Chat-Verlauf bereinigen:** nur nach den Tagen unter 🗄️ Daten (wie bisher) · **jeden Tag um …** · **jede Woche am …** (Wochentag) ·
  **jeden Monat am 1. um …**; dazu *Letzte Stunden behalten* (0 = ganz leeren). Geprüft jede Minute; eine fällige Bereinigung läuft
  genau einmal – nicht schon im Moment, in dem der Plan eingeschaltet wird. Über der Eingabezeile: nächste Bereinigung und Anzahl der Nachrichten.
- Protokoll: `chat_sent`, `chat_deleted`, `chat_cleaned` (auch für die geplanten Läufe). Live-Aktualisierung aller offenen Dashboards.

**Doku & Tests**
- [`docs/de/dashboard.md`](docs/de/dashboard.md): „✍️ Als Admin schreiben“ und „🧹 Geplante Bereinigung“ mit Bildern.
- Neue Tests `tests/test_chat_send.py`: Anmeldung und Senden gegen einen nachgebauten FRN-Server (Login-Zeile, `RX0`, `TM`, im Raum bleiben,
  Abmelden nach der Wartezeit, falsches Passwort), Zeitplan (täglich, wöchentlich, monatlich), API (Schreiben, Löschen, Bereinigen, Plan, Rechte).

## 2.36.1 – 2026-11-29

### 📮 MX-Test: Zustellung zu Gmail, Outlook, Yahoo, iCloud, T-Online, GMX, WEB.DE und Posteo prüfen

- **🩺 Direktversand prüfen** hat jetzt einen **MX-Test**: Der Server schlägt für jede Domain den MX nach (niedrigste Priorität) und
  verbindet sich auf **Port 25** wie bei einer echten Zustellung – Begrüßung lesen, `EHLO mail.<hauptdomain>`, prüfen ob **STARTTLS**
  angeboten wird, `QUIT`. **Es wird keine Mail gesendet.**
- Immer geprüft: **gmail.com, outlook.com, yahoo.com, icloud.com, t-online.de, gmx.net, web.de, posteo.de**; dazu eigene Domains im Feld
  *MX-Test: weitere Domains* (z. B. arcor.de, mailbox.org – wird gespeichert, höchstens 20 insgesamt).
- Alle Domains gleichzeitig (Threads), je Zeile: MX, IP, Begrüßung, EHLO ✓, STARTTLS ✓, Antwortzeit. Lehnt ein Anbieter ab (z. B.
  `554 IP=… A problem occurred` bei T-Online), steht die Antwort da und dazu, was meist dahintersteckt: fehlender oder falscher
  Reverse-DNS (PTR), Sperrliste, bei T-Online zusätzlich ein Impressum unter der Domain des PTR. Keine Verbindung = Port 25 gesperrt.
- Kopfzeile „📮 MX-Test · 7/8 nehmen die Verbindung an“. API: `POST /api/admin/mail/direct-check` mit `{"domains": "…"}`.
- Doku [`docs/de/email.md`](docs/de/email.md) und Bild aktualisiert, Tests für den MX-Test (Annahme, 554-Ablehnung, keine Verbindung, kein MX).

## 2.36.0 – 2026-11-28

### 📰 Autorensystem: Bild- und Schriftgrößen, einstellbares Kopfbild · 🧭 Menü und Anmeldung komplett über www

**🖼️ Kopfbild einstellbar (Größe und Layout)**
- Im News-Editor unter dem Themenbild drei neue Auswahlen:
  - **Layout**: Breit oben (21:9) · Flaches Banner (4:1) · Klassisch (16:9) · Ganzes Bild, ohne Zuschnitt · Links neben dem Text ·
    Rechts neben dem Text (Text fließt daneben) · Nur auf der Karte (nicht im Artikel)
  - **Größe**: Klein · Mittel · Groß · Sehr groß – Höhe bei breiten Layouts (z. B. Banner 140–340 px, breit 220–640 px), Breite 26–62 %
    neben dem Text; auf dem Handy passt sich alles an
  - **Ausschnitt beim Zuschnitt**: Oben · Mitte · Unten (`object-position`, gilt auch für die Karte)
- Gespeichert je News in SQLite (neue Spalten `image_layout`, `image_size`, `image_focus`; bestehende News: breit, mittel, Mitte).

**📏 Unterschiedliche Größen im Text**
- **Bilder**: hinter der Nummer Größe `klein` · `mittel` · `groß` · `voll` oder ein Prozentwert (`40%`) und Lage `links` · `rechts` · `mitte`,
  z. B. `![Shack](bild:13 mittel rechts)`. Im Editor je Bild zwei Auswahlen (Größe, Lage) vor **＋ Einfügen**. Ältere Angaben
  (`links`, `rechts`, `klein`) funktionieren weiter.
- **Schrift**: `{klein}…{/klein}`, `{groß}…{/groß}`, `{riesig}…{/riesig}`.
- **Werkzeugleiste** über dem Text: B · I · H2 · H3 · A− · A+ · A++ · Liste · 1. · Zitat · Link · Linie – setzt die Zeichen um die
  Markierung bzw. an die Cursor-Stelle; die Vorschau zeigt sofort das Ergebnis.

**🧭 Menü und Anmeldung über www (kein Mix mehr)**
- Die Portal-Seite hat jetzt **dasselbe Menü wie das Dashboard** (📰 News · 🎙️ Live · 📈 Statistik · 📇 Stationen · 💬 Chat · ✉️ Mail ·
  ⚙️ Admin) – alle Punkte bleiben auf **derselben Adresse** (`www…/dashboard`), statt auf die FRN-Domain zu springen.
- **Anmelden direkt auf der Portal-Seite** mit dem Anmeldefenster des N8 Kit; danach dasselbe Konto-Menü wie im Dashboard
  (🔑 Mein Konto · ✉️ Webmail · ⚙️ Admin · ⏻ Abmelden). Die Sitzung gilt für Portal und Dashboard dieser Adresse.
- Im Dashboard unter `www…/dashboard` führt 📰 News zurück zu `www…/`; „Zurück zu allen News“ ebenso. `/dashboard#account` öffnet
  „Mein Konto“ direkt. Auf `frn.…` bleibt das Live-Dashboard unter `/`.
- `/api/portal` liefert dazu Rolle, Chat-/Mail-Freigabe und die News-Adresse; `/api/info` nennt die News-Adresse passend zur Adresse.

**Doku & Tests**
- [`docs/de/portal.md`](docs/de/portal.md): Kopfbild, Werkzeugleiste und Schriftgrößen, Bildgrößen, „🧭 Menü und Anmeldung über www“
  mit neuen Bildern. Tests für Kopfbild-Einstellungen, Portal-Anmeldung und Adressen.

## 2.35.1 – 2026-11-28

### ✉️ Ports für den Versand: 587 · 465 · 2525 für den Upstream, Port 25 für den Direktversand – übersichtlich und geprüft

- **Klarstellung:** Mailserver sprechen untereinander **nur Port 25** – Gmail, Outlook & Co. nehmen Mails von anderen Servern ausschließlich
  dort an. 465 und 587 sind für Mailprogramme und Smarthosts (mit Anmeldung). Einen anderen Port für den Direktversand gibt es nicht; ist
  Port 25 gesperrt, geht der Versand über einen Upstream.
- **Upstream-Port als Auswahl:** **587** (Submission, STARTTLS), **465** (SMTPS, TLS) und neu **2525** (STARTTLS, Ausweich-Port vieler
  Relay-Dienste wie SMTP2GO, Mailjet oder Brevo – wenn auch 587 gesperrt ist). Ein anderer Wert bleibt als „eigener Wert“ wählbar.
- **🩺 Direktversand prüfen:** Ist Port 25 gesperrt, prüft der Server zusätzlich, welche der Ports **587, 465 und 2525** ausgehend offen
  sind („Ausgehend für einen Upstream: offen: 587, 2525“), und schlägt vor, auf „🔁 Über den Upstream“ umzustellen.
- **🌐 Netz, Ports & Domains → 🔌 Ports:** Die Gruppe ✉️ E-Mail zeigt die **ausgehenden** Ports passend zur Versandart – direkt: **25**,
  Upstream: dessen Port (587/465/2525) mit Host und Verschlüsselung – dazu **DNS 53** (UDP/TCP) und **HTTPS 443**.
- Doku [`docs/de/email.md`](docs/de/email.md): „Welche Ports braucht der Versand?“ mit Tabelle und Bild; Tests für Ports-Seite und Prüfung.

## 2.35.0 – 2026-11-28

### ✉️ Mailserver: Versand wahlweise direkt oder über den Upstream – auch an Gmail · 🩺 Direktversand prüfen

**Versand wählbar (✉️ E-Mail → 📮 Mailserver → 📤 Versand, TLS & Grenzen)**
- Neue Einstellung **Versand**: **📤 Direkt** – der Server liefert selbst beim Mailserver des Empfängers ab (Gmail, Outlook, GMX …) –
  oder **🔁 Über den Upstream** (Smarthost des Anbieters) wie bisher. Die Upstream-Felder erscheinen nur bei „Über den Upstream“ und bleiben
  beim Umschalten gespeichert. Wirkt sofort beim Speichern (der Mailserver übernimmt automatisch).
- **Bestehende Installationen**: wer einen Upstream eingetragen hatte, behält „Über den Upstream“; ohne Upstream steht „Direkt“ (einmalige
  Umstellung beim Start, Protokoll „update 2.35.0“).
- **Direkt: senden über** – *Nur IPv4 (empfohlen)*, *zuerst IPv4, bei Bedarf IPv6* oder *IPv4 und IPv6*. Gmail lehnt IPv6-Mails ohne
  passenden Reverse-DNS ab, deshalb ist IPv4 die Vorgabe.
- **Postfix im Direktbetrieb**: kein `relayhost`, STARTTLS sobald die Gegenseite es anbietet (`smtp_tls_security_level=may`, TLS 1.2+),
  HELO = `mail.<hauptdomain>` (= PTR), `smtp_address_preference=ipv4`; bei „Nur IPv4“ `inet_protocols=ipv4` nur für den SMTP-Client
  (`master.cf`) – der Empfang bleibt auf IPv4 und IPv6. DKIM-Signatur wie bisher für jede Domain.

**🩺 Direktversand prüfen (neue Kachel)**
- Ein Knopf prüft alles, was Gmail & Co. vor der Annahme prüfen, und sagt je Punkt, was zu tun ist:
  **Port 25 ausgehend** (verbindet sich mit dem MX von gmail.com, sendet nichts), **Reverse-DNS (PTR)** der sendenden Adresse – vorwärts
  bestätigt und am besten `mail.<hauptdomain>`, **HELO-Name**, **SPF**, **DKIM** (passt der veröffentlichte Schlüssel?) und **DMARC** jeder
  Mail-Domain, **Spamhaus-Sperrliste** (⚪ wenn der DNS-Resolver keine Antwort bekommt).
- Die öffentliche Adresse ermittelt der Server selbst (hinter NAT über ipify). Ergebnis bleibt gespeichert; oben im Mailserver steht ein
  Hinweis, solange etwas fehlt oder noch nicht geprüft wurde. Protokoll: `mail_direct_check`.

**DNS-Vorlagen**
- SPF im Direktbetrieb mit den **eigenen Adressen** (`v=spf1 mx ip4:… -all`, bei IPv6-Versand auch `ip6:…`) statt des Upstreams;
  PTR-Vorlage auch für IPv6, wenn darüber gesendet wird. Die Vorlagen nehmen jetzt die **öffentliche** Adresse (auch hinter NAT).

**Sonst**
- Doku [`docs/de/email.md`](docs/de/email.md): Abschnitt „📤 Direktversand – auch an Gmail“ mit Tabelle aller Prüfungen und neuem Bild.
- Tests: Direktbetrieb (Postfix, Spec-Prüfung, SPF, IPv4/IPv6) und alle Prüfungen mit nachgestelltem DNS.

## 2.34.1 – 2026-11-28

### 🔐 Fix: Assistent für die Datenbank-Verschlüsselung nach dem Update auf 2.34.0

**Was nicht ging**
- Nach „Update jetzt“ auf 2.34.0 meldete der Assistent *Bibliothek fehlt* und ließ sich nicht starten: Das Update-Skript
  (`scripts/n8-admin.sh`) hatte die Projektdaten `n8-admin.conf` noch **vor** dem Vorspulen gelesen – also die alten Nacharbeiten ohne
  „SQLCipher installieren“. SQLCipher wäre erst beim **übernächsten** Update gekommen.
- Wer danach *Korrigieren* drückte, bekam SQLCipher zwar installiert, das laufende Dashboard sah es aber erst nach einem Neustart.

**Was jetzt passiert**
- **Dieses Update (2.34.1) installiert SQLCipher** (das Update-Skript von 2.34.0 hat die Nacharbeit schon). Danach geht der Assistent
  sofort.
- `n8-admin.sh update` liest nach dem Vorspulen die `n8-admin.conf` der **neuen** Version ein – neue Nacharbeiten laufen künftig gleich
  beim ersten Update (gilt für alle N8-Systeme mit dem N8 Admin-Kit).
- **Im Assistenten neu: 🔧 SQLCipher jetzt installieren** – führt *Korrigieren* aus, zeigt den Fortschritt und bei einem Fehler die
  passenden Zeilen des Protokolls. **Kein Neustart nötig:** `n8_dbcrypt` sucht das Paket erneut, sobald es fehlt.
- *Korrigieren* aus dem Webinterface darf jetzt bis zu 25 Minuten laufen (auf dem Raspberry Pi wird SQLCipher gebaut).
- Hinweisbalken: „SQLCipher wird zuerst installiert – ein Klick im Assistenten“.
- Doku [`docs/de/sicherheit.md`](docs/de/sicherheit.md) ergänzt (mit Bild), Test für das Nachladen ohne Neustart.

## 2.34.0 – 2026-11-28

### 🏠 Portal-Seite ist die Startseite · 🖼️ Bilder im News-Text · 🔐 verschlüsselte SQLite-Datenbank mit Assistent

**🏠 Die Portal-Seite ist die Startseite (www → Portal, frn → Live)**
- Was eine Adresse unter `/` zeigt, entscheidet jetzt in dieser Reihenfolge:
  1. ein **eigener Eintrag** unter *🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS* („Zeigt“) – unverändert, hat Vorrang;
  2. **der Name**: `www.…` und die **Hauptdomain** (z. B. `auf-der-nachtschicht.de`) → 📰 Portal; alles, was mit **`frn`** beginnt
     (`frn.auf-der-nachtschicht.de`, `frn-backup.…`) → 🎙️ Live-Dashboard – der FRN-Name bleibt also beim eigentlichen Server;
  3. **sonst** (IP-Adresse, andere Namen) die neue Einstellung **Startseite** unter *📰 Portal → ⚙️ Portal-Seite* – Vorgabe
     **📰 Portal-Seite**, umstellbar auf 🎙️ Live-Dashboard.
- Das Live-Dashboard gibt es auf jeder Adresse immer auch unter **`/dashboard`**, das Portal unter `/portal`.
- Auf der Portal-Seite führen 🎙️ Live, 📈 Statistik und Anmelden von `www.…` zur ersten Live-Domain (`https://frn.…/`), auf einer
  IP-Adresse zu `/dashboard` derselben Adresse.
- **➕ Domain hinzufügen** schlägt das Ziel nach dem Namen vor (www → Portal, frn → Live). Ist die Portal-Seite aus, zeigt jede Adresse
  wie bisher das Dashboard. `/api/info` meldet zusätzlich `start` (`portal` / `live`).

**🖼️ Bilder im Text der News (Autorensystem)**
- Im Editor neu: **🖼️ Bilder im Text** – **📤 Bilder hinzufügen** (mehrere auf einmal), Bilder **in den Text ziehen** oder mit
  **Strg+V einfügen**. Jedes Bild wird im Browser verkleinert (max. 1600 × 1200 px), sofort in **SQLite** gespeichert (neue Tabelle
  `news_images`) und an der Cursor-Stelle eingefügt: `![Beschreibung](bild:12)`. **＋ Einfügen** und **🗑** je Bild, ✓ = steht im Text.
- Darstellung: allein in einer Zeile über die ganze Breite mit Bildunterschrift · `bild:12 rechts` / `links` mit Textumfluss ·
  `bild:12 klein` · **mehrere Bilder in einer Zeile = Galerie** (2–4 nebeneinander) · im Satz als kleines Bild. Vorschau im Editor live.
- Auf der Portal-Seite öffnet ein Klick das Bild **groß** (◀ ▶ und Pfeiltasten blättern, Esc schließt).
- Sicher wie das Themenbild: nur JPEG/PNG/WebP, höchstens 1,5 MB, Inhalt geprüft; höchstens 40 Bilder je News. Bilder eines
  **Entwurfs** sehen nur Admins (`/api/portal/images/<Nummer>`), Besucher nur Bilder veröffentlichter News (mit Browser-Cache).
- Beim Speichern werden Bilder entfernt, die nicht mehr im Text stehen; Löschen einer News löscht ihre Bilder; Bilder einer fremden
  News werden nicht übernommen; nie gespeicherte Uploads verschwinden nach einem Tag.
- In der News-Liste zeigt 🖼️ *n* die Zahl der Bilder. **Master & Backup** gleicht die Bilder mit ab; im 💾 Backup sind sie ohnehin.
- Protokoll: `news_image_added`, `news_image_deleted`.

**🔐 Verschlüsselte SQLite-Datenbank (N8 DB-Crypt) – mit Assistent Schritt für Schritt**
- Die Datenbank `frnadn.db` (Einstellungen, Benutzer, FRN-Konten und -Passwörter, Listen, Statistik, Chat, News) kann jetzt mit
  **SQLCipher** verschlüsselt werden (AES-256 je Seite, HMAC-SHA512). Neues Modul `frnadn/n8_dbcrypt.py` – dasselbe Modul kommt in
  alle N8schicht-Systeme.
- **Salz statt Passwort**: Du wählst ein **Salz** – erzeugt (40 Zeichen in 8 Gruppen, ~200 Bit, ohne 0/O und 1/I) oder eine eigene Phrase
  (mind. 20 Zeichen). Daraus wird der 256-Bit-Schlüssel abgeleitet (scrypt N=2¹⁵, r=8, p=1, mit einem Etikett je System – dasselbe Salz
  ergibt in jedem N8-System einen anderen Schlüssel). Gespeichert wird **nur der Schlüssel** (`<Daten>/.dbkey`, 600), damit der Dienst
  von selbst startet; **das Salz steht nirgends** – es ist der Wiederherstellungsschlüssel.
- **Neue Installationen: verschlüsselt ist die Vorgabe.** `install.sh` hat den neuen **Schritt 5 „Datenbank verschlüsseln“** (jetzt 9
  Schritte): SQLCipher installieren, Salz erzeugen und groß anzeigen → aufschreiben → zur Kontrolle abtippen (oder eigene Phrase
  zweimal); die Datenbank wird gleich verschlüsselt angelegt. `FRNADN_DB_ENCRYPT=0` schaltet es ab, `FRNADN_DBSALT_FILE` liefert ein
  Salz; mit `FRNADN_YES=1` liegt das erzeugte Salz nur für root in `/root/adn-frn-server-salz.txt`.
- **Bestehende Installationen: nach dem Update ein Hinweisbalken** für Admins – „🔐 Die Datenbank ist noch nicht verschlüsselt“ mit
  **🧭 Assistent starten** (nur Superadmin) und **Später (7 Tage)**; im Menü steht bis dahin ein „!“ an
  *System → 🔐 Datenbank-Verschlüsselung*.
- **Der Assistent** (*Admin → System → 🔐 Datenbank-Verschlüsselung*): 1 Was passiert (mit Hinweis auf ein Backup) · 2 Salz (🎲 erzeugen,
  📋 kopieren, ⬇️ als Textdatei, oder ✍️ eigene Phrase mit Längenanzeige) · 3 Aufschreiben (mit **Fingerabdruck** des Schlüssels und
  Bestätigung) · 4 Erneut eingeben (von der Notiz – Einfügen gesperrt, Groß/klein, Leerzeichen und Striche egal) · 5 **🔐 Jetzt
  verschlüsseln**. Das Dashboard startet neu und verschlüsselt die Datenbank **bevor es sie öffnet**: Export in eine verschlüsselte Kopie,
  Prüfung (Integrität, Zeilenzahl **jeder** Tabelle), Tausch, die unverschlüsselte Datei wird überschrieben und gelöscht. Geht etwas schief,
  bleibt alles, wie es war, und der Grund steht im Assistenten. Der Java-FRN-Server läuft weiter.
- Danach: Status mit Bibliothek, Fingerabdruck, seit wann und von wem; **🔁 Salz wechseln (neuer Schlüssel)** über denselben Assistenten
  (SQLCipher-Rekey). *🖥️ Server & Daten* zeigt die Verschlüsselung mit Fingerabdruck.
- **Konsole**: `frnadn db-status` · `frnadn db-salt` · `frnadn db-encrypt` · **`frnadn db-key-recover`** (Schlüsseldatei verloren → aus dem
  Salz neu anlegen; ein falsches Salz passt nicht).
- **Backups bleiben überall einspielbar**: im `.frnbak` liegt die Datenbank wie bisher unverschlüsselt im Inneren (das Backup ist mit seinem
  Passwort verschlüsselt); beim Einspielen wird sie sofort mit dem Schlüssel der Maschine verschlüsselt. `.dbkey` ist nie im Backup.
  **Master & Backup**: jeder Server hat seinen eigenen Schlüssel, der Abgleich bleibt mit dem Sync-Schlüssel verschlüsselt.
- **SQLCipher** installieren Installer, `update.sh`, „Update jetzt“ und *🔐 Berechtigungen & sudo → Korrigieren*: erst das fertige Paket
  `sqlcipher3-binary` (x86_64), sonst Bau von `sqlcipher3` gegen `libsqlcipher-dev` (Raspberry Pi/ARM). Die **Berechtigungsprüfung** meldet
  fehlendes SQLCipher, eine unverschlüsselte Datenbank und eine verschlüsselte ohne `.dbkey`; `.dbkey` wird auf 600 geprüft und korrigiert.
- Protokoll: `dbcrypt_encrypt`, `dbcrypt_rekey`, `dbcrypt_later`.

**Doku & Tests**
- [`docs/de/portal.md`](docs/de/portal.md): Abschnitte „🏠 Startseite“ und „🖼️ Bilder im Text“; [`docs/de/sicherheit.md`](docs/de/sicherheit.md):
  „🔐 Verschlüsselte Datenbank“ mit allen Schritten; [`docs/de/installation.md`](docs/de/installation.md): Schritt 5; Admin-Portal und README
  ergänzt, neue Bilder.
- Neue Tests `tests/test_dbcrypt.py` (Salz, Verschlüsseln beim Start, Rekey, Wiederherstellen, Backups, Assistent, Hinweisbalken) sowie
  Startseite und Bilder im Text in `tests/test_portal.py`.

## 2.33.0 – 2026-11-27

### 🧩 Portal-Seite: Widgets am Rand mit den Live-Daten von HBlink4, N8 Crosslink, N8 Hotspot und N8 Gateway

**Widgets am Rand der Portal-Seite**
- Neben den News stehen jetzt **Widgets** – die drei Kästen des eigenen FRN-Servers (📊 Heute, 🎙️ Räume, 📻 Verbinden) und neu die
  **Live-Daten der anderen N8-Systeme**: 📡 HBlink4-FreeRadioID, 🔀 N8 Crosslink, 📶 N8 Hotspot und 🛰️ N8 Gateway.
- Jedes Widget zeigt Status (🟢/🟡/🔴, ⚪ = keine aktuellen Daten mit „Stand …“), bis zu vier Kennzahlen (z. B. Repeater & Hotspots,
  Netze online, Durchgänge, Sprechzeit, Stationen heute), **wer gerade spricht** (magenta hervorgehoben) und **zuletzt gehört**
  (Rufzeichen, Name, TG bzw. Raum, vor wie viel Minuten) – auf Wunsch mit Knopf „… öffnen“ zum Dashboard des Systems.
- **Reihenfolge einstellbar** (▲ ▼), jedes Widget ein-/ausschaltbar, Titel frei wählbar, „Zuletzt gehört“ an/aus mit 3–8 Einträgen.
  Die eigenen Kästen lassen sich verschieben und ausschalten. Unter ⚙️ Portal-Seite: Widgets **rechts oder links** der News.

**Abruf und Zwischenspeicher**
- Das Portal fragt jedes eingeschaltete System alle **30 Sekunden** (einstellbar 15–600 s) und **speichert die Antwort in SQLite**
  (neue Tabelle `portal_widgets`). Besucher bekommen immer die gespeicherte Kopie – ein langsames oder ausgefallenes System bremst
  die Portal-Seite nie; die letzten Daten bleiben mit „Stand …“ stehen.
- **Verschlüsselt mit dem Sync-Schlüssel** des jeweiligen Systems (neues Modul `frnadn/n8feed.py`, gleiche Bausteine wie Master &
  Backup: scrypt, SHAKE-256, HMAC-SHA-256; jede Anfrage nur einmal und höchstens 5 Minuten gültig). Der Schlüssel wird nie übertragen
  und nach dem Speichern nie wieder angezeigt.
- **N8 Hotspot und N8 Gateway nur lokal:** Für sie nimmt das Portal nur LAN-Adressen an (auch über DNS geprüft), und die beiden
  antworten nur ins lokale Netz.
- Die Systeme liefern nur, was ihre öffentliche Live-Seite zeigt – keine IP-Adressen, keine Ports, keine Konten.

**Admin → 📰 Portal → 🧩 Widgets (neu)**
- Liste in Anzeigereihenfolge mit Status je System (✓ Live-Daten mit Zeit und Version, ✕ Grund), **＋ HBlink4 DMR / N8 Crosslink /
  N8 Hotspot / N8 Gateway**, ✏️ Bearbeiten, 🔄 Jetzt abrufen, 🗑 Löschen.
- Im Editor **🎲 Neuer Schlüssel** und 📋 Kopieren, dazu je System der genaue Weg, wo der Schlüssel dort eingetragen wird. Beim
  Speichern ruft das Portal sofort ab und meldet „✅ Live-Daten empfangen“ oder den Grund.
- Protokoll: `widget_saved`, `widget_order`, `widget_deleted`.

**Gegenstücke in den anderen N8-Systemen** (jeweils Einstellung „Live-Daten für die Portal-Seite“ + Sync-Schlüssel, Endpunkt
`POST /api/n8/feed`): **HBlink4-FreeRadioID 1.19.0**, **N8 Crosslink 1.28.0**, **N8 Hotspot 1.13.0**. Für **N8 Gateway** (Repository noch
leer) ist die Schnittstelle in der Doku beschrieben – sobald es den Feed anbietet, funktioniert das Widget.

**Sonstiges**
- Master & Backup: die Widgets gehen beim Abgleich mit auf das Backup; die zwischengespeicherten Live-Daten zählen nicht als Änderung.
- Doku [`docs/de/portal.md`](docs/de/portal.md): Abschnitt „🧩 Widgets am Rand“ mit Einrichtung, Datenfluss und Schnittstelle, neue Bilder.
- Tests: Widgets, Reihenfolge, Abruf mit echter Verschlüsselung, falscher Schlüssel, Cache, nur LAN für Hotspot/Gateway.

## 2.32.0 – 2026-11-27

### ⏱️ Client-Zeitlimit als Auswahl (Standard 5 Minuten) · 📌 MAIN und BACKUP beim Verbinden an die Clients

**Client-Zeitlimit (`client_sotimeout`)**
- Unter *FRN-Server* jetzt eine **Auswahlliste**: 8 s, 15 s, 30 s, 1, 2, 3, **5 (Standard)**, 10, 15, 30 und 60 Minuten. Erlaubt sind
  2000 ms bis 3 600 000 ms (bisher höchstens 120 000 ms); ein von Hand gesetzter anderer Wert bleibt als „eigener Wert“ wählbar.
- **Neuer Standard: 300 000 ms (5 Minuten)** statt 8000 ms. Wer noch den alten Standard 8000 hatte, wird beim Update **einmalig**
  auf 300 000 umgestellt (Protokoll: „update 2.32.0“); wer danach wieder 8 s wählt, behält das. Wird – wie alle FRN-Einstellungen –
  vom Master auf das Backup abgeglichen. Der Java-Server übernimmt es beim nächsten Neustart.

**MAIN und BACKUP an die Clients geben**
- Geprüft: Das FRN-Protokoll gibt jedem Client in der Login-Antwort **genau eine** Ausweichadresse mit (`BN`/`BP`) – keine URL, kein
  zweites Feld. Genau das nutzt adn-frn-server jetzt sauber für beide Richtungen: **Am MAIN bekommt jeder Client beim Verbinden den
  BACKUP, am BACKUP den MAIN.**
- Neu: Mitgeschickt wird die **echte FRN-Adresse und der FRN-Port des Partners**, die er über die verschlüsselte Verbindung meldet.
  Bisher waren es der Host aus „Dashboard des Partners“ und der **eigene** Port – falsch, wenn der Partner einen anderen FRN-Port hat
  oder sein Dashboard unter einem anderen Namen läuft. Ändert sich die Adresse, wird `server.properties` neu geschrieben (Hinweis
  „Jetzt neu starten“).
- Im Kasten *Master & Backup* zeigt die neue Zeile **An die Clients gegeben** Adresse und Port (statt „Clients weichen aus auf“).
- `/api/info` (`cluster.master` / `cluster.backup`, gelesen z. B. von N8 Crosslink) nennt jetzt dieselbe, echte Adresse.
- Eine Adresse unter *FRN-Server → Ausweichserver* hat weiterhin Vorrang.
- Doku: [`docs/de/master-backup.md`](docs/de/master-backup.md) Abschnitt „📌 MAIN und BACKUP an die Clients geben“,
  [`docs/de/konfiguration.md`](docs/de/konfiguration.md) aktualisiert; Tests für Adresse, Auswahl und Umstellung.

## 2.31.1 – 2026-11-27

### 👑 MAIN / 🛟 BACKUP im Stationsfenster – mit „Zum MAIN zwingen“

- Im Stationsfenster (Klick auf eine Station in Live, Last Heard, Stationen oder Statistik) gibt es bei Master & Backup direkt unter
  dem Kopf die Leiste **SERVER** mit zwei Knöpfen **👑 MAIN** und **🛟 BACKUP**. Sie öffnen das Dashboard des jeweiligen Servers
  (der Partner in einem neuen Tab).
- Der Server, mit dem die Station gerade verbunden ist, ist grün markiert (●); daneben „mit dem MAIN verbunden“ bzw. gelb
  „mit dem BACKUP verbunden – gehört auf den MAIN“. Für Admins wird auch der Partner gefragt (neu: `/api/admin/cluster/where`,
  der Partner meldet über die verschlüsselte Verbindung die bei ihm verbundenen Rufzeichen).
- Ist die Station auf dem BACKUP, haben Admins dort den Knopf **🧲 Zum MAIN zwingen**. Da FRN keine einzelne Station umziehen kann,
  wechseln dabei **alle** Stationen des BACKUP zum MAIN (stoppen – Pause – starten, wie *Stationen zum Master zwingen*); die
  Rückfrage weist darauf hin. In der Wartung erscheint der Knopf nicht.
- `/api/info` nennt unter `cluster` zusätzlich die Dashboard-Adresse des Partners (`peer_url`, steht ohnehin im Link-Menü).
- Doku [`docs/de/master-backup.md`](docs/de/master-backup.md) mit neuem Abschnitt und Bildschirmfoto, Test ergänzt, Texte auf Deutsch.

## 2.31.0 – 2026-11-27

### 🔁 Master & Backup: verirrte Stationen zum Master zwingen, Updates beider Server aus einem Kasten

**🧲 Stationen zum Master zwingen**
- Neuer Bereich **📡 Stationen** im Kasten *Master & Backup*: wie viele Stationen gerade auf dem Master und auf dem Backup verbunden
  sind. Sind welche auf dem Backup, obwohl keine Wartung ist, steht dort „⚠️ verirrt – sie gehören auf den Master“.
- Knopf **🧲 Stationen zum Master zwingen** – auf **Master und Backup**, jederzeit (bisher kamen Stationen nur am Ende einer Wartung
  zurück). Ablauf: Prüfung, dass der Master erreichbar ist, sein FRN-Server läuft und er nicht in Wartung ist; dann stoppt der
  FRN-Server des Backups, die Stationen gehen zu ihrer Ausweichadresse (= Master), und nach einer **Pause** startet er wieder.
- Neue Einstellungen (nur auf diesem Server, werden nicht abgeglichen):
  - **Pause beim Zurückschicken (Sekunden)** – Standard 20, 5–120.
  - **Verirrte Stationen selbst zurückschicken** – das Backup prüft alle 5 Minuten und schickt Stationen zurück, wenn der Master seit
    mindestens 10 Minuten läuft, nicht in Wartung ist und auf dem Backup gerade niemand sendet. Standard: aus.
- Sicher auch bei einem Neustart dazwischen: Der ausstehende Start des FRN-Servers wird gespeichert und nach einem Neustart des
  Dashboards nachgeholt. Ein zweiter Knopfdruck während der Pause stoppt nichts erneut.
- **↩️ Vom Backup zurückholen** (Ende der Wartung) nutzt jetzt denselben Ablauf (stoppen – Pause – starten) statt eines schnellen
  Neustarts, nach dem einzelne Stationen gleich wieder auf dem Backup landen konnten.
- Anzeige **Zuletzt zurückgeschickt** (wann, von wem, Ergebnis) und Protokolleintrag `cluster_return`.

**⬆️ Updates beider Server**
- Neuer Bereich **⬆️ Updates beider Server**: Master und Backup als zwei gleich hohe Blöcke nebeneinander, jeweils mit Version von
  Dashboard (mit Commit) und Java-FRN-Server, Hinweis auf Neues (mit den neuen Commits), Zeit der Prüfung und letztem Update-Ergebnis.
- Je Server ein eigener Knopf **🔍 Prüfen** (sofort bei GitHub bzw. freeradionetwork.de nachsehen) und **⬆️ Jetzt aktualisieren**.
- Funktioniert von **beiden** Servern aus: Der Partner wird über die mit dem Sync-Schlüssel verschlüsselte Verbindung angesprochen
  (neuer Partner-Aufruf `/api/cluster/update`).
- Das Dashboard-Update läuft wie unter *System → Update* als root über `scripts/n8-admin.sh update --auto` – mit Prüfung und Korrektur
  der Berechtigungen, Neustart, Prüfung und Rückkehr zur vorigen Version bei Problemen; ohne Passwort.
- **Java-Update auf dem Master:** Seine Stationen wechseln beim Neustart kurz zum Backup – das Backup schickt sie danach
  **von selbst zurück**, sobald der Master wieder läuft.
- Nach „Jetzt aktualisieren“ zeigt der Block „⏳ Update läuft“, fragt alle 8 Sekunden nach und meldet die neue Version; beim eigenen
  Server lädt die Seite danach neu. Protokolleintrag `cluster_update` bzw. `upgrade_java` / `upgrade_github`.
- Ein Partner mit älterer Version wird erkannt („kennt Fern-Updates noch nicht“) – einmal dort selbst aktualisieren, danach geht es
  von hier aus.

**Sonstiges**
- `/api/cluster/hello` meldet zusätzlich, seit wann der FRN-Server läuft, ob gerade jemand sendet und ob Stationen zurückgeschickt werden.
- Alle neuen Texte auf Deutsch übersetzt (andere Sprachen zeigen sie vorerst auf Englisch).
- Doku [`docs/de/master-backup.md`](docs/de/master-backup.md): neue Abschnitte „🧲 Verirrte Stationen zum Master zwingen“ und
  „⬆️ Updates beider Server“, neue Bildschirmfotos, Fehlersuche ergänzt.
- Tests für Zurückschicken (Backup und Master, Wartung, Master aus, Partner-Aufruf) und für die Updates beider Server.

> **Wichtig beim ersten Mal:** Die Fern-Funktionen brauchen 2.31.0 auf **beiden** Servern. Also einmal beide Server wie gewohnt
> aktualisieren – danach geht alles aus dem Kasten Master & Backup.

## 2.30.1 – 2026-11-26

### 📘 Neue Schritt-für-Schritt-Anleitung in neun Sprachen, bereinigte Doku

**Neu: [`docs/anleitung/`](docs/anleitung/README.md) – bebilderte Anleitung in neun Sprachen**
- Eine Anleitung mit Bildern für die ersten Schritte mit dem ADN FRN Server, jeweils in **Deutsch, English, Français, Français (Belgique),
  Magyar, Svenska, Nederlands, Italiano und Español**. Die Texte sind mit den Fachbegriffen des Funkbetriebs übersetzt und
  verwenden genau die Menünamen, die die Oberfläche in der jeweiligen Sprache zeigt.
- Jede Sprache hat **eigene Bildschirmfotos**: die Oberfläche ist darauf in dieser Sprache zu sehen. Gelbe Rahmen mit Ziffern
  zeigen, wo man klickt: ① ist der Punkt im Menübaum links, ② der Bereich, um den es geht. Die Ziffern im Text gehören dazu.
- Schritte: Installieren · Anmelden · Sprache wählen · FRN-Server einrichten · Räume anlegen · eigene Domain mit HTTPS · Benutzer hinzufügen · Aktualisieren · Sichern.
- Oben in jeder Anleitung wechselt eine Sprachleiste zwischen den neun Sprachen; unten steht der Link zur ausführlichen
  deutschen Beschreibung. Die Übersicht [`docs/anleitung/README.md`](docs/anleitung/README.md) listet alle Sprachen.
- Die Bilder sind WebP-Dateien (rund 50 KB pro Bild), damit das Repository klein bleibt.
- Verlinkt in der readme oben in der Doku-Leiste und unter „Schnellstart“.

**Übersetzungen vollständiger**
- Jede Sprachdatei (`n8-i18n-*.js`) enthält jetzt alle Texte aller vier N8-Systeme, nicht nur die des eigenen Systems.
  Damit sind auch Texte übersetzt, die mehrere Systeme gemeinsam nutzen und die bisher nur in einem System gefunden wurden
  (z. B. in Meldungen des Keep-Alive, der Updates oder der Dienste). Die Dateien werden weiter erst geladen, wenn die Sprache
  gewählt ist – Deutsch und Englisch laden nichts zusätzlich.

**Doku bereinigt**
- Alle Stellen, die noch den alten Knopf **🔐 Login** und das Abmelden mit **⏻** neben dem Namen beschrieben, zeigen jetzt das
  neue **Anmeldefenster** und das Benutzermenü **Avatar + Name ▾** (Rolle, Passwort, Adminbereich, Abmelden).
- Alle Links und Bilder der Doku geprüft: keine toten Verweise.

## 2.30.0 – 2026-11-26

### 🌐 Neun Sprachen, neue Kopfleiste und ein Anmeldefenster für alle N8-Systeme (N8 Kit 1.6.0)

**Sprachmenü mit neun Sprachen**
- Statt des Umschalters **DE | EN** gibt es das Sprachmenü **🌐 DE ▾** mit **Deutsch, English, Français, Français (Belgique), Magyar, Svenska,
  Nederlands, Italiano und Español** – in der Kopfleiste und unten im Anmeldefenster. Bedienbar auch mit der Tastatur (↓ ↑, Esc).
- Übersetzt sind über **2200 Texte** der vier N8-Systeme mit den Fachbegriffen des Funkbetriebs (Rufzeichen → *indicatif*, *hívójel*,
  *anropssignal*, *roepnaam*, *nominativo*, *indicativo*; Talkgroup, Time Slot und Color Code bleiben wie im DMR-Alltag), dazu Regeln für
  Zahlen und Zeitangaben („vor 5 Min.“ → „il y a 5 min“, „5 perce“ …). **Français (Belgique)** nutzt das Französische mit belgischen
  Abweichungen (z. B. „GSM“) und dem belgischen Datumsformat.
- **Beim ersten Besuch gilt die Sprache des Browsers**, wenn es eine der neun ist, sonst Deutsch. Die Wahl gilt sofort und per Cookie für alle
  N8-Oberflächen auf demselben Server; `?lang=fr` (bzw. `hu`, `sv`, `nl`, `it`, `es`, `fr-BE`) im Link wählt die Sprache direkt.
- **Datum, Uhrzeit und Zahlen** folgen der Sprache (bisher immer deutsches Format).
- Jede weitere Sprache liegt in einer eigenen Datei `static/n8-i18n-<sprache>.js` (rund 80 KB) und wird **nur geladen, wenn sie gewählt ist** –
  beim ersten Aufruf noch vor dem Anzeigen der Seite, damit nichts auf Deutsch aufblitzt.
- Mit einem Sprach-Scan aller Seiten wurden außerdem Texte gefunden, denen bisher die deutsche oder englische Übersetzung fehlte; sie sind ergänzt.

**Einheitliches Anmeldefenster**
- In allen N8-Systemen dasselbe Fenster: Logo und Titel, Benutzername und Passwort mit **👁** zum Anzeigen, Hinweis bei eingeschalteter
  **Feststelltaste**, Schalter **„Angemeldet bleiben“**, Sprachmenü und ein Hinweis, ob die Verbindung verschlüsselt ist (🔒 HTTPS / HTTP).
- Fehler und Sperren (Login-Sperre des N8 Guard) erscheinen direkt im Fenster, das Fenster wackelt kurz; während der Anmeldung dreht ein
  Ladekreis im Knopf. Esc oder ✕ schließt (außer, wenn das Dashboard privat ist und die Anmeldung verlangt).

**Benutzermenü ▾ in der Kopfleiste**
- Angemeldet zeigt die Kopfleiste **Avatar + Name ▾**. Das Menü darunter: Name, Rolle (Superadmin, Admin, …) und die passenden Einträge –
  Konto bzw. Passwort, Adminbereich und **⏻ Abmelden**. Vorher waren es zwei lose Knöpfe.

**Kopfleiste auf Handy und Tablet**
- Unter 900 px Breite ist die Kopfleiste überall gleich aufgebaut: oben Logo, Titel und rechts Sprache · Links · Anmeldung als kompakte
  Knöpfe, darunter die Reiter als wischbare Leiste. Bisher sah jedes System auf dem Handy anders aus.

**Im ADN-FRN-Server**
- Benutzermenü mit 🔑 Mein Konto, ✉️ Webmail (wenn der Mailserver an ist), ⚙️ Admin und Abmelden; das alte Klappmenü im Code ist entfernt.
- Bisher unübersetzt: „Log in to manage the FRN server.“, „Stay logged in (30 days)“, „Nobody in this room“, „Parrot echo test is on“,
  „Top stations“ u. a. – jetzt auf Deutsch und in allen Sprachen.
- Webmail, Portal und Statistik zeigen Datum und Uhrzeit im Format der gewählten Sprache.
- `tools/i18n/`: die Übersetzungstabellen und das Skript, das die Sprachdateien aller vier N8-Systeme erzeugt.
- Doku: [Sicherheit & N8 Kit](docs/de/sicherheit.md) – Sprachen, Anmeldefenster, Benutzermenü, neue Bilder; Kopfleisten-Bilder erneuert.

## 2.29.0 – 2026-11-26

### 🔐 Sicherheits-Update: Flooding, Brute-Force, Mail
Prüfung aller N8-Portale auf Sicherheitslücken, Fehler, Flooding, Brute-Force und Hintertüren. Hintertüren wurden keine gefunden; Pfade beim
Einspielen von Backups und Dateien, Ausgabe von Benutzerdaten (XSS) und die CSRF-Prüfung waren in Ordnung. Verbessert wurde:

- **N8 Guard gegen Flooding** – neuer, in allen N8-Systemen gleicher Wächter vor dem Dashboard (`n8_guard.py`, Version 1.0.0):
  Anfragen-Budget je IP-Adresse (API 1200/min, Seiten 600/min, Anmeldung 30/min, WebSocket 60 neue/min und höchstens 24 gleichzeitig),
  darüber `429 Too Many Requests` mit `Retry-After`; zu große Anfragen werden mit `413` abgewiesen, bevor sie gelesen werden (Grenze 64 MB).
  Statische Dateien und die Let's-Encrypt-Prüfung zählen nicht mit. Der Speicher für die Zähler ist begrenzt (höchstens 20 000 IPs),
  damit ein Angriff mit vielen Adressen den Server nicht vollschreibt.
- **Login-Sperre** über den N8 Guard: 5 Fehlversuche für denselben Benutzernamen oder 10 von derselben IP in 15 Minuten sperren
  15 Minuten – auch für Benutzernamen, die es nicht gibt. Gilt für Dashboard und Webmail.
- **Mailserver gegen Passwort-Raten:** fail2ban wird mitinstalliert (Jails für Dovecot, Postfix-SASL und Postfix; 10 Fehlversuche → 1 Stunde
  Sperre, bei Wiederholung länger); Dovecot wartet nach falschem Passwort 2 Sekunden (`auth_failure_delay`, passend für Dovecot 2.3 und 2.4).
- **Postfix-Grenzen je Client** (Anvil): Verbindungen, gleichzeitige Verbindungen, Nachrichten, Empfänger und Anmeldungen pro Minute,
  Pause nach Fehlern, höchstens 100 Empfänger je Mail. Normaler Mailverkehr merkt davon nichts.
- **Webmail-Sendegrenze:** höchstens 200 Empfänger pro Stunde und Benutzer – ein übernommenes Konto kann keine Spam-Welle über den
  Upstream-Relay schicken.
- Begrüßung des Mailservers nur noch `<Hostname> ESMTP` ohne Programmnamen (MXToolbox-Hinweis „Banner“).
- Doku: [Sicherheit](docs/de/sicherheit.md) und [E-Mail](docs/de/email.md) um die neuen Schutzmaßnahmen ergänzt.

## 2.28.0 – 2026-11-26

### 🖼️ Themenbild für die News im Portal
- Jede News kann ein **Themenbild** haben: im News-Editor **📤 Bild wählen** (JPEG, PNG oder WebP), Vorschau im Format 16:9,
  **🗑 Bild entfernen** und eine **Bildbeschreibung** für Screenreader. Beim Bearbeiten ohne neues Bild bleibt das alte.
- Das Bild wird **im Browser verkleinert** (höchstens 1600 × 1200 px, WebP bzw. JPEG 85 %) und erst dann hochgeladen; der Server nimmt nur
  echte JPEG/PNG/WebP-Dateien bis 1,5 MB an (Dateikopf wird geprüft – keine SVG, kein HTML).
- **Portal:** Karten mit Bild oben (16:9, leichter Zoom beim Überfahren), die **angeheftete News mit Bild links neben dem Text**; im
  **Artikel** ein breites Titelbild (21:9). Auf dem Handy immer Bild über Text.
- Bilder kommen über `/api/portal/news/<id>/image` mit Cache (Entwürfe nur für Admins), im **RSS** als `enclosure`; die News-Liste im
  Admin zeigt ein Vorschaubild. Mit Master & Backup gehen die Bilder beim Abgleich mit.
- Tests: Bild hochladen, falsche/zu große/gefälschte Dateien abgewiesen, Bild bleibt beim Bearbeiten, öffentlich erst nach dem Veröffentlichen, RSS.
- Doku: [Portal-Seite](docs/de/portal.md#schreiben), Screenshots neu.

## 2.27.1 – 2026-11-26

### ✉️ Mailserver: Hinweise aus dem MXToolbox-Test
- **Reverse-DNS (PTR) wird geprüft:** Zeigt der PTR der öffentlichen IPv4 nicht auf `mail.<hauptdomain>` (z. B. noch auf den Namen
  des Hosters wie `vps….fastwebserver.de`), steht unter 📮 Mailserver ein Hinweis mit dem richtigen Wert – sonst meldet die Gegenstelle
  „Reverse DNS does not match SMTP Banner“ und Mails landen eher im Spam. Den PTR setzt man im Kundenmenü des Hosters.
- **SMTP-Begrüßung ohne Software und Distribution:** `220 mail.<domain> ESMTP` statt `… ESMTP Postfix (Debian)`.
- **Port 25 mit TLS-Pflicht:** Hinweis, dass dann Absender und Prüftools ohne STARTTLS mit „530 Must issue a STARTTLS command first“
  abgewiesen werden (RFC 3207 rät bei öffentlichen MX davon ab); Hilfetext entsprechend ergänzt.

## 2.27.0 – 2026-11-26

### ✉️ Mail-Domains und Zertifikate automatisch
- **Mail-Domains werden automatisch ergänzt** (neu: *Mail-Domains automatisch ergänzen*, Standard an): jede Domain unter 🔒 Domains &
  HTTPS bringt ihre Hauptdomain als Mail-Domain mit – `news.example.org` → `example.org`, `frn.auf-der-nachtschicht.de` →
  `auf-der-nachtschicht.de` (auch bei Endungen wie `.co.uk`). Die erste Mail-Domain bleibt die Hauptdomain.
- **Let's-Encrypt-Zertifikate automatisch:** `mail.<domain>` (und `mta-sts.<domain>`) kommen aufs Zertifikat, **sobald ihr DNS auf diesen
  Server zeigt** – vorher nicht, damit ein fehlender DNS-Eintrag nie das ganze Zertifikat blockiert. Geprüft wird **alle 30 Minuten**, sofort
  nach jeder Änderung und auf Knopfdruck (**🔄 Jetzt prüfen**).
- **Ohne Neustart:** Das Zertifikat wird im laufenden Betrieb erweitert (oder verkleinert) und neu geladen – auch beim Hinzufügen und
  Entfernen von Web-Domains. Danach übernimmt der Mailserver neue Domains und das neue Zertifikat von selbst (Postfächer, Aliase,
  DKIM-Schlüssel der neuen Domain).
- In 🔒 Domains & HTTPS und ✉️ Mail-Domains steht bei noch fehlendem DNS **⏳ wartet auf DNS**.
- **Von Hand entfernte Mail-Domains** werden nicht wieder automatisch ergänzt (die Liste steht unter ✉️ Mail-Domains); trägt man sie wieder
  ein, gilt das wieder.
- Jeder automatische Schritt steht im 📜 Protokoll (*mail_domains_auto*, *certificate_extended*, *mail_applied*).
- Tests: Hauptdomain-Ableitung, automatisches Ergänzen, Zertifikat erst nach DNS, nichts tun wenn nichts neu ist, von Hand entfernte bleiben weg.
- Doku: [E-Mail](docs/de/email.md#-automatisch-mail-domains-und-zertifikate), neuer Screenshot.

## 2.26.0 – 2026-11-26

### 🌐 Domains: je Domain wählen, ob sie Live oder das Portal zeigt
- Unter *🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS* hat jede Domain und Subdomain jetzt die Spalte **„Zeigt“** mit einem
  Auswahlfeld: **🎙️ Live-Dashboard** oder **📰 Portal (News)**. Umstellen wirkt **sofort, ohne Neustart**.
- **Beliebig viele Domains**, jede mit eigener Zuordnung – z. B. `frn.example.org` → Live, `news.example.org` und `www.example.org` →
  Portal. Beim Hinzufügen wird das Ziel gleich mit gewählt; alle Domains kommen auf **ein Let's-Encrypt-Zertifikat** (die erste ist der
  🔒 Hauptname, das Zertifikat wird beim Hinzufügen erweitert).
- Wird der Hauptname entfernt, rückt die nächste Domain nach; Mail-Namen (`mail.…`, `mta-sts.…`) stehen weiter mit ✉️ in der Liste.
- Die Portal-Seite verlinkt „Live“ auf die erste Live-Domain, der Menüpunkt 📰 News auf die erste Portal-Domain. Ist die Portal-Seite
  aus, zeigen Portal-Domains das Dashboard (mit Hinweis in der Liste).
- Bisherige Einstellungen werden übernommen (Dashboard-Domain → Live, Portal-Domain → Portal). Die Zuordnung gilt je Server
  (Master & Backup gleichen sie nicht ab).
- **N8 Kit 1.5.0** (gemeinsam für alle N8-Systeme): Domains-Ansicht mit optionalem Ziel je Domain und im Formular „Domain hinzufügen“.
- Tests: Zuordnung, Umstellen ohne Neustart, mehrere Domains je Ziel, Nachrücken des Hauptnamens, Portal aus.
- Doku: [Portal-Seite](docs/de/portal.md#-domains-live-oder-portal) und Admin-Portal ergänzt, neuer Screenshot.

## 2.25.0 – 2026-11-26

### ✉️ Neu: N8 Mail – Postfachsystem mit Upstream, nur TLS, DKIM/DMARC/BIMI und DNS-Vorlagen
- **Jeder Dashboard-Benutzer hat ein Postfach** `benutzername@hauptdomain` mit **demselben Passwort** wie im Dashboard. Dafür speichert
  das Dashboard zusätzlich einen SHA512-CRYPT-Hash (eigene Umsetzung, gegen `openssl passwd -6` geprüft); Benutzer von vor 2.25 bekommen
  ihn bei der nächsten Anmeldung. Neue Benutzer, Passwörter, Sperren und Löschen erreichen den Mailserver von selbst.
- **Postfix + Dovecot + Rspamd** auf demselben Rechner, eingerichtet aus dem Admin-Portal: **⚙️ Mailserver installieren** (apt),
  **✅ Übernehmen**, **⏻ Ausschalten** (zurück zur Postfix-Konfiguration von vorher).
- **Anpassbare Mail-Domains** unter *🌐 Netz, Ports & Domains → ✉️ Mail-Domains*: erste = Hauptdomain, weitere = Aliase.
  `mail.<domain>` (und `mta-sts.<domain>`) kommen **auf das Let's-Encrypt-Zertifikat** des Dashboards; nach jeder Erneuerung bekommen
  Postfix und Dovecot das neue Zertifikat automatisch. In *🔒 Domains & HTTPS* stehen die Namen mit dem Etikett ✉️ Mail.
- **Ausschließlich TLS:** IMAPS 993 (IMAP 143 aus), SMTPS 465, Submission 587 mit STARTTLS-Pflicht, Anmeldung nur nach TLS, TLS 1.2+;
  Port 25 mit STARTTLS (wahlweise Pflicht). **Upstream (Smarthost)** für den Versand ins Internet – immer verschlüsselt (STARTTLS oder
  TLS, Zertifikat geprüft), mit Benutzer/Passwort.
- **Empfang direkt per MX** (Port 25), kein offenes Relay, Absender nur die eigene Adresse/Aliase, Systembenutzer können sich nicht
  anmelden, Rollenadressen postmaster@, abuse@, hostmaster@, dmarc@, tls-reports@ an den Postmaster.
- **Rspamd:** DKIM-Signatur je Domain (RSA 2048, Schlüssel bleiben), SPF/DKIM/DMARC-Prüfung eingehender Mails, Spam ab Wert 6 in den
  Ordner „Spam“ (Sieve), ab 15 abgelehnt – beide Werte einstellbar.
- **DMARC & BIMI** automatisch vorbereitet: DMARC-Richtlinie (Standard quarantine), Abgleich, Berichtsadresse; **BIMI-Logo** wird als
  SVG Tiny PS **automatisch erzeugt** (oder hochgeladen und streng geprüft) und unter `/.well-known/bimi/<domain>.svg` ausgeliefert,
  VMC/CMC optional; **MTA-STS** (testing/enforce) mit Richtlinie unter `mta-sts.<domain>` und **TLS-RPT**.
- **🧾 DNS-Vorlagen** je Domain: A/AAAA, MX, SPF (mit dem SPF des Upstreams), DKIM, DMARC, BIMI, MTA-STS, TLS-RPT, SRV für
  Mailprogramme und PTR-Hinweis – mit 📋 Kopieren, ⬇ Zonendatei (BIND) und **🔎 DNS jetzt prüfen** (eigener kleiner DNS-Client, kein
  zusätzliches Paket): gesetzt / weicht ab / fehlt.
- **✉️ Webmail** als Menüpunkt für jeden angemeldeten Benutzer: Ordner mit Ungelesenen, Speicherbalken, Suche, Lesen als Text oder HTML
  in einem abgeschotteten Rahmen (keine Skripte, entfernte Bilder erst auf Knopfdruck), Anhänge, SPF/DKIM/DMARC-Abzeichen, Schreiben,
  Antworten, Allen antworten, Weiterleiten mit Anhängen, Markieren, Spam/kein Spam, Löschen; Gesendetes in „Gesendet“. Das Webmail nutzt
  einen eigenen Master-Zugang am Dovecot – nie das Passwort des Benutzers. Auf dem Handy einspaltig.
- **Sicher eingebaut:** Das Dashboard schreibt nur eine Vorgabe (`<daten>/mail/spec.json`); der Root-Helfer `frnadn/mailctl.py`
  (nur stdlib, feste sudo-Regeln für status/apply/certs/install/disable) prüft jeden Wert, sichert alle Dateien, prüft mit
  `postfix check`, `doveconf -n`, `rspamadm configtest` und stellt bei Fehlern alles wieder her. **Dovecot 2.3 und 2.4** werden erkannt;
  geprüft mit Postfix 3.8/3.10, Dovecot 2.3.21/2.4.1 (Debian 13) und Rspamd 3.8/3.12 – Empfang, Alias, IMAPS, Submission, DKIM-Signatur,
  Quota und abgewiesene Fremdabsender im echten Durchlauf.
- **Ports**-Seite zeigt 25/465/587/993 und den Upstream, **Keep-Alive** prüft SMTP, IMAPS und den Rspamd-Milter, **🧩 Dienste** zeigt
  Postfix, Dovecot und Rspamd, sobald N8 Mail eingerichtet ist.
- Neue Admin-Rubrik **✉️ E-Mail** (📮 Mailserver · 📬 Postfächer · 🛡️ DMARC & BIMI · 🧾 DNS-Vorlagen), deutsche Texte für alles Neue.
- Tests `tests/test_mail.py` (SHA512-CRYPT, Vorgabe, Abwehr manipulierter Vorgaben, Konfiguration 2.3/2.4, DNS-Vorlagen, DNS-Client,
  BIMI, API). Alle 101 Tests grün. Doku: neue Seite [E-Mail](docs/de/email.md), neue Screenshots.

## 2.24.0 – 2026-11-26

### 📰 Neu: Portal-Seite mit News – nur Admins sind Autoren
- **Öffentliche Portal-Seite** unter `/portal` im Design des Dashboards: gleiche Kopfzeile (Titel mit [Master]/[Backup]/[Standalone],
  📰 News · 🎙️ Live · 📈 Statistik, Links-Menü, DE | EN, Anmelden) und Statuszeile, über die ganze Breite.
  - Begrüßung mit Titel, Untertitel, Begrüßungstext und Kennzahlen (jetzt online, Durchgänge heute).
  - **News als Karten:** angeheftete oben über die volle Breite, Kategorien ℹ️ Info · ⚠️ Wichtig · 🛠️ Technik · 📅 Termin · 📻 Netz & Räume
    mit Filter, Datum, Autor, Symbol, Anreißer, „Ältere News“; Artikel-Seite `/news/<id>`.
  - **Seitenkästen:** Zahlen von heute, Räume mit Stationen und wer gerade sendet (nur bei öffentlichem Dashboard, versteckte Räume nie),
    *Verbinden* (FRN-Server, Betreiber, Webseite).
  - **RSS-Feed** `/portal/rss.xml`; auf dem Handy einspaltig; lädt alle 30 s neu.
- **Eigene Rubrik im Admin-Menü: 📰 Portal** mit **📝 News** und **⚙️ Portal-Seite**.
  - **Nur Admins** (Admin, Superadmin) schreiben, bearbeiten, veröffentlichen, ziehen zurück und löschen – Benutzer und Besucher
    lesen nur (Server prüft, 403). Jede Änderung im 📜 Protokoll.
  - Editor mit **Live-Vorschau**, Symbol, Kategorie, Anreißer, 📌 Anheften, **Entwurf** oder **Veröffentlichen**.
  - Kleines Markdown (fett, kursiv, Code, Links, Überschriften, Listen, Zitat, Trennlinie). Alles wird erst maskiert, dann formatiert:
    kein HTML oder Skript eines Autors erreicht einen Besucher.
  - Einstellungen: Portal an/aus, Titel, Untertitel, Begrüßungstext, Räume zeigen, Zahlen zeigen, News je Seite.
- **Eigene Domain mit Let's-Encrypt-Zertifikat** – wie immer unter 🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS:
  Hat das Dashboard seine Domain, folgt **Portal-Domain eintragen & Zertifikat holen**. Das Zertifikat wird um die Portal-Domain
  **erweitert** (ein Zertifikat, beide Namen, certbot `--expand`) und im laufenden Betrieb neu geladen; die Portal-Domain zeigt direkt
  die News, `/dashboard` darunter das Dashboard. Die HTTP→HTTPS-Weiterleitung behält die aufgerufene Domain.
  Entfernen nimmt nur die Portal-Domain weg.
- **📰 News** als Menüpunkt in der Kopfzeile des Dashboards, sobald die Portal-Seite an ist.
- **Master & Backup:** News und Portal-Einstellungen gehen beim Abgleich mit zum Backup (ältere Partner ohne News stören nicht, der
  FRN-Server startet dafür nicht neu); die Portal-Domain bleibt je Server eigen.
- Neue Tabelle `news` (SQLite, auch im Backup), neue Einstellungen `portal.*`, deutsche Texte für alles Neue.
- Tests `tests/test_portal.py`: nur Admins sind Autoren, Entwürfe unsichtbar, Anheften, RSS ohne HTML, Portal aus, Portal-Domain zeigt
  das Portal, Zertifikat mit beiden Namen, Weiterleitung je Domain. Alle 91 Tests grün.
- Doku: neue Seite [Portal-Seite](docs/de/portal.md), Admin-Portal und Übersicht ergänzt, neue Screenshots.

## 2.23.0 – 2026-11-25

### 🔤 Schriftauswahl mit Vorschau – in allen N8-Systemen (N8 Theme 2.1)
- Unter *Darstellung → 🎨 Aussehen* neue **Schriftauswahl mit Vorschau** (Rufzeichen, TG, Frequenz, Umlaute, Ziffern in jeder Schrift):
  **IBM Plex Sans** (neuer Standard, technisch und sehr gut lesbar), Inter, Barlow, Exo 2, Rajdhani oder die Systemschrift. Ein Klick wirkt
  sofort, gespeichert wird mit dem Aussehen.
- Zahlen, Anzeigen und Code stehen jetzt überall in **JetBrains Mono** (`--n8-mono`, auch `--mono`).
- Alle Schriften **selbst gehostet** (`fonts/` neben `n8-theme.js`, Fontsource 5.3.0, Schnitte 400/600/700, Latin + Latin-Extended, SIL OFL 1.1,
  Lizenz je Ordner) – keine Anfrage an Google Fonts oder andere fremde Server; die Sicherheitsregeln (`font-src 'self'`) bleiben unverändert.
- Gemeinsame Dateien `n8-theme.js`/`n8-theme.css` (N8 Theme 2.1) und die Prüfung des Themes um `font` erweitert; Doku um „Schrift“ ergänzt.

## 2.22.0 – 2026-11-25

### 📋 FRN-Fehlerprotokoll im Hintergrund – wie in N8 Crosslink
- **Sofort nach einem Problem:** Meldet der FRN-Server eine Ablehnung durch den SystemManager, beendet er sich oder startet er neu,
  schaut das Dashboard ein paar Sekunden später ins öffentliche FRN-Fehlerprotokoll (höchstens einmal pro Minute) und schreibt den
  Grund ins Ereignisprotokoll. Dazu wie bisher alle 2 Minuten bei einem Fehler, sonst alle 10 Minuten.
- **Mit Master & Backup** wird auch die Adresse des Partners beobachtet – Probleme des anderen Servers (z. B. dasselbe FRN-Konto)
  stehen auf beiden.
- **Direkt unter *Einstellungen → 🌐 SystemManager*** steht jetzt das Fehlerprotokoll (Einträge zu diesem Server, Neu laden, komplett
  öffnen) – wie auf der FRN-Seite von N8 Crosslink; der bisherige Hinweiskasten dort entfällt.
- Neue Erklärung für **„unknown owner“** (Besitzer-E-Mail des Servers ist kein bekanntes FRN-Konto).
- Behoben: lange deutsche Texte mit „… of …“ wurden von einer Übersetzungsregel verschluckt; Test `test_errorlog_checked_right_after_a_problem`.

## 2.21.0 – 2026-11-25

### 🔁 Master & Backup für FRN-Clients erkennbar (z. B. N8 Crosslink)
- Das öffentliche `/api/info` sagt jetzt unter `cluster`, welcher Server **Master** und welcher **Backup** ist (Host und FRN-Port,
  dazu ob der Master gerade in Wartung ist) – dieselben Angaben, die jeder FRN-Client ohnehin als `backup_server_addr` bekommt.
- Damit erkennt N8 Crosslink (ab 1.21.0) das Paar, behandelt den Master immer als Priorität 1 und kehrt nach einem Ausfall von
  selbst vom Backup zum Master zurück, sobald dieser wieder sauber läuft. Test `test_public_cluster_info_for_frn_clients`.

## 2.20.0 – 2026-11-25

### 🔑 FRN-Konten von Master und Backup im Kasten Master & Backup
- Neuer Abschnitt **🔑 FRN-Konten beim SystemManager**: für Master **und** Backup die E-Mail des FRN-Kontos, ob ein Passwort gesetzt
  ist, und die Serveradresse – das eigene direkt, das des Partners über die verschlüsselte Verbindung (bei jedem Abgleich und
  Statusabruf aktualisiert). Gleiche E-Mail auf beiden wird rot markiert.
- **Eigenes FRN-Konto direkt hier einstellen:** E-Mail und Passwort dieses Servers mit **💾 Konto speichern** (dasselbe wie unter
  *Einstellungen → SystemManager*, mit derselben Prüfung: die E-Mail des Partners wird abgelehnt). So lässt es sich vor dem ersten
  Abgleich einrichten.
- Klar gekennzeichnet: **Der Abgleich fasst die FRN-Konten nie an** – `sysman.email` und `sysman.password` gehören zu den Werten,
  die jeder Server für sich behält (Test sichert das ab).
- Doku: Einrichtung um „eigenes FRN-Konto auf beiden“ ergänzt, neuer Abschnitt „FRN-Konten von Master und Backup“, Screenshots.

## 2.19.0 – 2026-11-25

### 🔒 Schutz: Master und Backup nie wieder mit demselben FRN-Konto
- **Anlass:** frn und frn-backup liefen mit demselben FRN-Konto. Der SystemManager lässt ein Konto nur auf einem Server online –
  sie warfen sich gegenseitig raus, zuletzt waren **beide** abgewiesen („wrong FRN password“) und ihre FRN-Server beendeten sich
  dauernd.
- **Kennung bei jeder Verbindung:** Abgleich, Statusabruf, Übergabe und Antworten tragen die Kennung des FRN-Kontos (Hash der
  E-Mail, Ende-zu-Ende verschlüsselt). Beide Server merken sich die des Partners.
- **Das Backup sperrt sich selbst:** Bei gleichem Konto stoppt es seinen FRN-Server und hält ihn gesperrt – Keep-Alive, „▶ Start“,
  Neustart nach einem Abgleich, „Vom Backup zurückholen“ und der Start beim Hochfahren lassen ihn aus. Der Master bleibt online.
- **Speichern wird verweigert:** Die E-Mail des Partners lässt sich unter *SystemManager* nicht eintragen (auf Master und Backup).
- **Freigabe von selbst**, sobald das Backup ein eigenes Konto hat – dann startet sein FRN-Server wieder.
- Anzeige im Kasten *Master & Backup* (⛔ gleiches Konto, 🔒 gestoppt und gesperrt seit …), Protokoll-Einträge `cluster_guard`.
- Doku docs/de/master-backup.md („Schutz: nie zwei Server mit demselben FRN-Konto“); Tests für Sperre, Ablehnung und Freigabe.

## 2.18.2 – 2026-11-25

### ⛔ Warnung: Master und Backup mit demselben FRN-Konto
- **Ursache eines Ausfalls auf frn.auf-der-nachtschicht.de:** Master und Backup meldeten sich mit **demselben FRN-Konto** beim
  SystemManager an. Er lässt nur einen online. Als der Master für das Update neu startete, kam das Backup zuerst durch, der Master
  bekam „SystemManager: wrong credentials“, sein Java-FRN-Server beendete sich immer wieder (Exit 0, Keep-Alive-Neustarts) – und die
  Stationen landeten auf dem Backup.
- Jetzt vergleicht *🔁 Master & Backup* das FRN-Konto beider Server (über die verschlüsselte Verbindung, nur als Hash der E-Mail)
  und zeigt bei Gleichheit oben einen **roten Hinweis** mit der Lösung (eigenes Konto fürs Backup über **📧 FRN-Passwort Backup**).
  Stand-alone-Server (ohne SystemManager) sind ausgenommen.
- Fehlersuche in docs/de/master-backup.md ergänzt; Test `test_same_fRN_account_warning`.

## 2.18.1 – 2026-11-25

### 🔗 Master & Backup über Kreuz im Link-Menü
- Mit gesetzter Rolle steht der Partner automatisch als **erster Eintrag** im Link-Menü der Kopfzeile: auf dem Master
  **🔁 FRN Backup**, auf dem Backup **🔁 FRN Master** – mit der *Dashboard-Adresse des Partners*, seinem Site-Icon und in neuem Tab.
- Wird nicht in `links.json` gespeichert (taucht unter *Darstellung → 🔗 Links* nicht auf), folgt Rolle und Partner-Adresse sofort
  (alle offenen Seiten laden das Menü neu), erscheint auch bei ausgeschaltetem Link-Menü, und eine gleiche Adresse in den eigenen
  Links wird nicht doppelt gezeigt. Einzelserver: keine Änderung.
- Test `test_partner_first_in_link_menu`; Doku *Master & Backup* und *Admin-Portal → Links* mit Screenshot.

## 2.18.0 – 2026-11-25

### 🏷️ Rolle im Kopfbereich: [Master] · [Backup] · [Standalone]
- Hinter dem Titel steht jetzt die Rolle des Servers aus *Einstellungen → 🔁 Master & Backup*, z. B. **Auf der NachtSchicht
  [Master]** (grün), **[Backup]** (gelb) oder **[Standalone]** (grau, Einzelserver) – auch im Browser-Tab, damit man Master und
  Backup nicht verwechselt. `/api/info` liefert dafür `role`.

### 🗑 Abstürze bereinigen – in allen N8-Systemen
- **Admin → System → 💥 Abstürze**: jeder aufgeklappte Befund hat **🗑 Diesen Befund löschen**, unten gibt es **🗑 Alle löschen**
  (bzw. **🗑 Angezeigte löschen**, wenn nach einem Dienst gefiltert ist) – jeweils mit Rückfrage. Gelöscht werden der Eintrag in
  `crashes.jsonl` und das Protokoll `crash/<id>.log`; bei „Alle“ auch Reste und der Gelesen-Stand. Die laufende
  Faulthandler-Datei bleibt. Neue Befunde danach zählen wieder als neu.
- Neue Adresse `POST /api/admin/crashes/delete` (`{"all": true}` oder `{"ids": [...]}`), Konsole `n8-admin.sh crashes-clear`.
- Gemeinsame Bausteine `n8_admin.py`, N8 Kit 1.4.2 (`n8-kit.js`) und `n8-admin.sh` – gleich in allen N8-Systemen; Test `tests/test_crash_delete.py`.

## 2.17.3 – 2026-11-25

### 🐛 Update-Fenster: „Nicht aktualisiert“ statt fälschlich „zurückgenommen“
- Brach ein Update ab, bevor es irgendetwas geändert hatte (z. B. „von Hand geänderte Dateien“), meldete das Update-Fenster trotzdem
  „Das Update wurde zurückgenommen“ und hakte „Dienst startet neu“ ab – irreführend. Jetzt liest es das Ergebnis des Updates
  (`/api/admin/update-log`) und zeigt **„Nicht aktualisiert – es läuft unverändert die bisherige Version“** mit dem Grund. Nur ein
  echter Rückbau heißt weiter „zurückgenommen“ (mit Grund). N8 Kit 1.4.1, gleich in allen N8-Systemen.

## 2.17.2 – 2026-11-25

### 🛠️ Update: fehlende Programmdateien werden wiederhergestellt statt das Update abzubrechen
- „Update jetzt“ (`scripts/n8-admin.sh update`) brach ab mit „Im Programmverzeichnis wurden Dateien von Hand geändert – nichts
  aktualisiert“, wenn im Programmordner nur Dateien **fehlten** (z. B. Doku, LICENSE, `.github` – etwa nach einer Installation, die
  nicht alles kopiert hat). Jetzt stellt das Update **fehlende** Dateien aus git wieder her (`git checkout -- <Datei>`, im Protokoll:
  „N fehlende Programmdatei(en) aus git wiederhergestellt“) und läuft weiter. Wirklich **geänderte** Dateien sind weiterhin ein
  Grund zum Abbruch – nichts von Hand Geändertes geht verloren.
- Gemeinsames N8 Admin-Kit (`scripts/n8-admin.sh`), gleich in allen N8-Systemen.

### 📦 Installer kopiert jetzt das ganze Repository
- **Ursache des Abbruchs:** `install.sh` kopierte nur `frnadn`, `static`, `scripts`, `systemd` und `requirements.txt` nach
  `/opt/adn-frn-server`, aber das **komplette** `.git`. Für git fehlten damit Doku, LICENSE, `.github` usw. – „Update jetzt“ hielt das
  für von Hand gelöschte Dateien und aktualisierte nichts (so auf frn-backup.auf-der-nachtschicht.de).
- Jetzt kommt das ganze Repository (ohne `venv`, `data`, `__pycache__`) nach `/opt/adn-frn-server`, danach `git checkout -- .`.
  Bestehende Installationen heilt das Update selbst (siehe oben); einmalig von Hand siehe docs/de/updates.md.

## 2.17.1 – 2026-11-25

### 🌐 Web-Port bei der Installation: HTTP 8080
- Das Dashboard lauscht bei einer **neuen Installation** auf **HTTP-Port 8080** (bisher 80). So bleiben 80/443 frei für das
  eigene HTTPS mit Let's Encrypt (Port 80 nur für die Prüfung und die Weiterleitung) oder einen Reverse-Proxy.
- Der Installer **fragt** den Web-Port (Vorgabe 8080), prüft die Portnummer und warnt, wenn der Port schon belegt ist
  (mit Programmname). `FRNADN_PORT=…` setzt ihn ohne Frage.
- **Vorhandene Installationen behalten ihren Port**: Der Installer liest ihn aus `frnadn.service`, Updates ändern ihn nie.
  Behoben dabei: Das Ersetzen des Ports in der Dienst-Vorlage war nicht verankert (`FRNADN_PORT=80` hätte in `…=8080` gepasst).
- Vorgaben im Programm, in der Dienst-Vorlage und im Keep-Alive/Health-Check auf 8080; ufw gibt Dashboard-Port, FRN-Port und 80/443 frei.

### 📦 Systempakete werden bei jedem Update geprüft und nachinstalliert
- `n8-admin.sh update` (auch „⬆️ Update jetzt“) prüft vor allem anderen, ob alles da ist, was der Installer einrichtet:
  **certbot** (HTTPS mit Let's Encrypt), **Java** (`default-jre-headless`, falls kein `java`), `python3`, `python3-venv`,
  `python3-pip`, `sudo`, `curl`, `unzip`, `ca-certificates`. Fehlendes wird per apt nachinstalliert (wartet höchstens 2 Minuten
  auf eine laufende Paketinstallation, bricht das Update bei einem Fehler nicht ab, nennt dann den Befehl im Update-Protokoll).
  Ist alles da, steht im Protokoll eine Zeile mit den Versionen von certbot, Java und Python.
- **Admin → System → 🔐 Berechtigungen & sudo** zeigt fehlende Pakete unter *📦 Programm* („certbot fehlt – HTTPS mit
  Let's Encrypt geht nicht“), **Korrigieren** installiert sie nach.
- Der Installer bricht jetzt mit einer klaren Meldung ab, wenn apt die Pakete nicht installieren kann, und zeigt die
  certbot-Version an.
- Doku: Installation (Web-Port 8080), Updates (Paketprüfung).

## 2.17.0 – 2026-11-25

### 🔁 Neu: Master & Backup – zweiter FRN-Server mit derselben Konfiguration
- **Einstellungen → 🔁 Master & Backup**: Rolle *Einzelserver / Master / Backup*, *Dashboard des Partners*, *Sync-Schlüssel*,
  *Jede volle Stunde abgleichen*. Darüber ein Statuskasten: Partner erreichbar (Name, Rolle, Version, Stationen), letzter
  Abgleich mit Ergebnis, nächster Abgleich, wann das Backup zuletzt abgeholt hat, wohin die Clients ausweichen.
- **Abgleich**: Das Backup holt zu **jeder vollen Stunde** die Konfiguration des Masters, der Unterschied ist also höchstens eine
  Stunde. **🔄 Jetzt abgleichen** auf beiden Servern (auf dem Master bittet es das Backup). Übernommen werden Räume
  (mit fester `netNN`), Zugangs-, Admin-, Stumm- und Sperrlisten samt ACL-Dateien des Java-Servers, FRN-Konten und die
  gemeinsamen Einstellungen. Jeder Server behält Adresse, Port, Ausweichserver, **sein FRN-Konto beim SystemManager**,
  HTTPS, Benutzer, Statistik und Darstellung. Geschrieben wird nur bei Unterschieden; Anmeldezeiten zählen nicht.
- **Java-Server nur neu starten, wenn nötig**: nur wenn sich Räume, Listen oder Konten geändert haben **und keine Station
  verbunden ist**; sonst Hinweis „Jetzt neu starten“. Kommen vom Master keine Räume, übernimmt das Backup nichts. Alte
  ACL-Dateien landen in `acl/backups/*.sync.bak`.
- **Ausfall erledigt FRN selbst**: Mit gesetzter Rolle ist `backup_server_addr` automatisch der Partner (wenn unter
  *FRN-Server → Ausweichserver* nichts steht). Die Clients wechseln also von selbst.
- **🛠️ Wartung von Hand** (auf dem Master): **An das Backup übergeben** gleicht ab, prüft, dass der FRN-Server auf dem Backup
  läuft, und stoppt erst dann den eigenen FRN-Server (Keep-Alive hält still). Die Stationen wechseln zum Backup. **Vom
  Backup zurückholen** startet den Master und lässt danach das Backup seinen FRN-Server neu starten, sodass die Stationen
  zurückkommen. Jeder Schritt wird angezeigt.
- **🔐 Ende-zu-Ende verschlüsselt mit dem Sync-Schlüssel**, zusätzlich zu HTTPS: Jede Anfrage und Antwort ist
  verschlüsselt und signiert (scrypt + SHAKE-256 + HMAC-SHA-256, dieselben Bausteine wie `*.frnbak`). Der Schlüssel wird nie
  übertragen. Anfragen gelten nur für ihre Adresse, höchstens 5 Minuten und nur einmal (kein Wiedereinspielen), und
  Antworten müssen zur Anfrage gehören. Falsche Versuche werden gebremst. **🎲 Neuer Schlüssel** erzeugt einen (32 Byte).
- **📧 FRN-Passwort Master / Backup**: zwei Knöpfe, die das Formular „FRN-Passwort anfordern“ für den jeweiligen Server
  vorausfüllen (Name + „Master“/„Backup“). Jeder Server braucht sein eigenes FRN-Konto.
- Neue Adressen: `POST /api/cluster/{hello,export,pull,handback}` (nur verschlüsselt, zwischen den Servern),
  `GET /api/admin/cluster`, `POST /api/admin/cluster/{sync,key,maintenance}`. Protokoll-Einträge `cluster_sync`,
  `cluster_maintenance`, `cluster_key`, `cluster_handback`.
- Doku [docs/de/master-backup.md](docs/de/master-backup.md) mit Einrichtung, Wartung und Fehlersuche; Tests
  `tests/test_cluster.py` (Abgleich, Schutz, Verschlüsselung, Wiedereinspielen, Endpunkte).

## 2.16.0 – 2026-11-25

### 🌐 Neue Rubrik „Netz, Ports & Domains“ – wie in N8 Crosslink
- HTTPS, Domain und Ports stehen jetzt **nur noch** unter **🌐 Netz, Ports & Domains** (gleich in allen N8-Systemen); der Abschnitt
  *Einstellungen → HTTPS & web* ist weg.
  - **🔌 Ports**: Web-Port (aus dem systemd-Dienst), HTTP- und HTTPS-Port, FRN-Port der Clients, Port des Ausweichservers, SystemManager –
    mit *eingehend/ausgehend* und Protokoll, ein Knopf zum Speichern, Hinweis auf Neustarts, **♻️ Dashboard neu starten**.
  - **🔒 Domains & HTTPS**: Domain + E-Mail eintragen → HTTPS an, Dashboard startet neu und holt das Zertifikat; Tabelle mit DNS,
    Zertifikat (gültig/Test/abgelaufen, bis wann), **🔄 Erneuern**, **Entfernen**, Schalter *HTTPS mit Let's Encrypt*.
- Neue Adressen (gleich in allen N8-Systemen): `GET/POST /api/admin/ports`, `GET/POST /api/admin/domains`,
  `POST /api/admin/domains/<domain>/renew`, `DELETE /api/admin/domains/<domain>`, `POST /api/admin/domains/options`.
- Eine leere Domain ist jetzt erlaubt (Domain entfernen).

### 👥 Benutzer & Zugang wie in HBlink4-FreeRadioID
- **👥 Benutzer**, **🔑 Sitzungen** und **📜 Protokoll** sind jetzt drei eigene Einträge mit der gemeinsamen Ansicht des N8 Kit 1.4
  (Vorlage HBlink4): Benutzerzeile mit Kürzel, Rolle, letzter Anmeldung, „＋ Benutzer anlegen“ in einer Zeile, Bearbeiten mit
  Anzeigename, Passwort, Rolle, gesperrt, Löschen; Sitzungen mit Rolle, IP, Browser, Ablauf und **Abmelden**.

### 🛡️ Absturz-Wächter: Neustart-Knopf ist kein „Absturz“ mehr
- „Dashboard neu starten“ beendet den Prozess absichtlich – der Absturz-Wächter wird jetzt vorher informiert und hält das nicht mehr
  als Absturz fest (`n8_crash.mark_planned`, gleich in allen N8-Systemen).

## 2.15.1 – 2026-11-25

### 🐛 Behoben: „Fehler -15“ beim Neustart des eigenen Dienstes (Admin → System → Dienste)
- **Ursache:** Startet man die Weboberfläche über *Dienste* neu (oder stoppt sie), beendet systemd **alle** Prozesse des Dienstes – auch das
  gerade laufende `sudo systemctl …`. Das meldete sich mit Rückgabewert −15 (SIGTERM) zurück, die Oberfläche zeigte „Fehler -15“, obwohl
  der Neustart geklappt hatte; im Ereignisprotokoll stand „restart … – Fehler -15“.
- **Jetzt:** Der eigene Dienst wird erkannt (`/proc/self/cgroup`), die Antwort geht zuerst raus, eine Sekunde später wird der Neustart
  ausgelöst. Die Ansicht zeigt „Die Weboberfläche startet neu – einen Moment …“ und lädt sich von selbst neu, sobald sie wieder antwortet.
  Gemeinsamer Baustein (`n8_admin.py`, `n8-kit.js`), gleich in allen N8-Systemen.

### 🖥️ Ganze Browser-Breite: überall genau wie N8 Crosslink
- **Gleicher Seitenrand** in allen N8-Systemen: 12 px links und rechts, Kopfzeile und Inhalt stehen auf den Pixel genau wie in N8 Crosslink
  (vorher je nach System 12–16 px; `n8-kit.css`).

## 2.15.0 – 2026-11-25

### 💥 Neu: Absturz-Erkennung – jeder Absturz wird mit Ursache und Protokoll festgehalten, gemeldet und der Dienst neu gestartet
Gleiche Grundlage in allen N8-Systemen (N8 Kit 1.3, `scripts/n8-admin.sh`, `n8_crash.py`) – ausgelöst durch häufige Abstürze von N8 Crosslink,
bei denen nicht erkennbar war, welcher Teil schuld ist. Überwacht werden hier: Dashboard (`frnadn.service`) und der Java-FRN-Server (`frn-server.service`).
- **Absturz-Wächter (systemd, als root):** jeder Dienst bekommt ein Drop-in `n8-crashwatch-<id>.conf` mit `ExecStopPost=+… crash-hook`.
  Nach **jedem** Ende prüft er, ob es geplant war (Stoppen/Neustart von Hand, Update, Keep-Alive, Herunterfahren); alles andere wird
  festgehalten – **Absturz durch ein Signal**, **Fehlercode**, **systemd-Watchdog**, **Speicher voll (OOM)**, **Zeitüberschreitung**,
  **unerwartetes Ende** – mit den letzten 200 Journal-Zeilen, Coredump-Kurzinfo und Python-Stack. systemd startet den Dienst sofort neu
  (Dienste ohne `Restart=` bekommen `Restart=on-failure`); bleibt er ausgefallen (`failed`), startet ihn der Keep-Alive neu (`reset-failed`,
  höchstens 4× je Stunde). Neustarts durch den Keep-Alive werden mit Grund festgehalten.
- **Welcher Teil war es?** Die Python-Dienste melden selbst: **faulthandler** (Stack aller Threads beim harten Ende, auch beim Watchdog),
  **Hänger-Wächter** (Event-Loop steht > 8 s → Stack und Teil, z. B. „Datenbank ← Live-Daten“), abgestürzte Tasks und Threads.
  Teile: FRN-Protokoll · Live-Daten · System Manager · FRN-Fehlerprotokoll · Statistik · Datenbank · Backup · Update-Prüfung · HTTPS · Anmeldung · Einstellungen & System · Webinterface.
- **⚙️ Admin → 🖥️ System → 💥 Abstürze:** alle Befunde mit Zeit, Art, Teil, Ursache und vollständigem Protokoll zum Aufklappen, Zähler je Teil
  (7 Tage, als Filter) und die überwachten Dienste.
- **Hinweisfenster nach der Anmeldung:** neue Befunde erscheinen direkt nach dem Admin-Login als Fenster („Gelesen“, „Später“, „Alle Abstürze
  ansehen“) und als roter Zähler im Admin-Menü, bis sie als gelesen markiert sind.
- Konsole: `sudo /opt/adn-frn-server/scripts/n8-admin.sh crashes`; einrichten von Hand: `sudo /opt/adn-frn-server/scripts/n8-admin.sh setup-crashwatch` (macht sonst „Update jetzt“, die
  Berechtigungsprüfung oder spätestens der Keep-Alive). Dateien im Datenordner: `crashes.jsonl`, `crash/<id>.log`.
- Neue Adressen (gleich in allen N8-Systemen): `GET /api/admin/crashes`, `GET /api/admin/crashes/<id>`, `POST /api/admin/crashes/ack`.

## 2.14.4 – 2026-11-25

### 🖥️ Ganze Browser-Breite und dieselbe Menüleiste in allen N8-Systemen
- **Volle Breite:** Seiten, Fußzeile nutzen jetzt die **ganze Breite des Browserfensters** (vorher höchstens 1400–1600 Pixel);
  der Rand passt sich der Fensterbreite an (10–24 Pixel).
- **Einheitliche Menüleiste nach dem Vorbild des ADN-FRN-Servers:** gleiche Höhe (64 px), gleiche Glas-Kachel, Logo 46 px, Titel 19 px mit
  Farbverlauf, Untertitel 12 px, das Hauptmenü als Pille in der Mitte (gleiche Knöpfe, gleiche Hervorhebung der aktiven Seite), rechts Links,
  DE | EN und Anmelden/Benutzer in gleicher Größe, darunter die schmale Statusleiste. Das gilt in HobbyRadioPortal, ADN-FRN-Server,
  HBlink4-FreeRadioID, N8 Hotspot und N8 Crosslink gleich (N8 Kit 1.2 „N8 Frame“, gemeinsam in `n8-kit.css`). Auf dem Handy bleibt die
  jeweilige kompakte Kopfzeile.

## 2.14.3 – 2026-11-25

### 🧭 Baum-Menü: anfangs zugeklappt, überall gleich
- Alle Gruppen des Admin-Menüs sind jetzt **standardmäßig zugeklappt** – offen ist nur die Gruppe der gerade gewählten Seite.
  Eine Gruppe, die du aufklappst, bleibt offen, bis du den Browser-Tab schließt (vorher wurde der Zustand dauerhaft gespeichert).
- Das gilt in allen fünf N8-Systemen gleich: HobbyRadioPortal, ADN-FRN-Server, HBlink4-FreeRadioID, N8 Hotspot und N8 Crosslink
  nutzen denselben Baum aus dem N8 Kit, mit denselben Gruppen in derselben Reihenfolge.
- Status-Punkte im Menü (z. B. ● online) stehen schlank rechts statt als Plakette.

## 2.14.2 – 2026-11-25

### 🧭 Frühere Unter-Menüs im Baum-Menü
- **⚙️ Einstellungen** hat jetzt Zweige im Baum: FRN-Server · SystemManager · Operator · Dashboard · Daten · HTTPS & Web.
  Ein Klick auf einen Zweig zeigt nur diesen Abschnitt in voller Breite, „Einstellungen“ selbst zeigt wie bisher alle (mit der Java-Kachel oben).
- **💾 Backup** hat wie in den anderen N8-Systemen einen eigenen Eintrag unter **System** (nur für den Superadmin); „Server & Daten“ zeigt
  nur noch FRN-Server, Rechner und Datenbank.
- N8 Kit: Einträge im Baum können Zweige haben (`children`); sie klappen mit ihrem Eintrag auf und zu.

## 2.14.1 – 2026-11-25

### 🐛 Fix: Keep-Alive startete einen gesunden Dienst neu („Antwort ist kein JSON“)
- **Ursache:** Macht die Anwendung HTTPS selbst (Let's Encrypt im Dashboard), leitet Port 80 nur noch auf `https://<domain>/` weiter.
  Der Keep-Alive fragte `http://127.0.0.1/api/n8/health`, bekam die Weiterleitung statt der Antwort, meldete „Antwort ist kein JSON“ –
  und startete deswegen den Java-FRN-Server (alle Stationen flogen raus) alle paar Minuten neu (bis zur Grenze von 4× je Stunde). Die Prüfung der Weboberfläche hielt die
  Weiterleitung dagegen fälschlich für „gesund“.
- **Weiterleitungen werden jetzt verfolgt – aber immer zurück auf 127.0.0.1** (gleiches Schema, gleicher Port, gleicher Pfad). So wird
  stets die Anwendung auf diesem Rechner gefragt, nie die öffentliche Adresse (kein Hairpin-NAT, kein Zertifikatsproblem, und
  `/api/n8/health` bleibt „nur lokal“). Eine Weiterleitung ins Leere zählt nicht mehr als „Weboberfläche antwortet“.
- **„Zustand unbekannt“ führt nie mehr zu einem Neustart.** Startet ein Dienst neu, dann nur, wenn die Anwendung ihn ausdrücklich als
  gestört meldet (oder wenn er nicht läuft / sein Port nichts annimmt). Keine oder eine fremde Antwort von `/api/n8/health` wird mit
  ❔ angezeigt und einmal ins Protokoll geschrieben – ob die Weboberfläche selbst lebt, prüft weiterhin ihre eigene Prüfung.
- Gilt für alle fünf N8-Systeme (gemeinsames `scripts/n8-admin.sh`).

> Auf bestehenden Servern genügt „Update jetzt“; danach den Keep-Alive unter *System → 💓 Keep-Alive* wieder fortsetzen, falls er pausiert ist.

## 2.14.0 – 2026-11-25

### 🧭 Neu: Admin-Menü als Baum – in allen fünf N8-Systemen gleich
- Die Reiterleiste im Adminbereich ist einem **Baum-Menü links** gewichen, wie im HobbyRadioPortal. Alle N8-Systeme
  (HobbyRadioPortal, ADN-FRN-Server, HBlink4-FreeRadioID, N8 Hotspot, N8 Crosslink) nutzen jetzt **dieselben Gruppen in derselben
  Reihenfolge**: 📡 Betrieb · 👥 Benutzer & Zugang · 🎨 Darstellung · 🌐 Netz & Domains · 🖥️ System.
- Gruppen lassen sich auf- und zuklappen (der Zustand wird im Browser gemerkt); auf dem Handy wird das Menü zu einer
  aufklappbaren Leiste „☰ <aktueller Bereich>“.
- ADN: Einstellungen, Räume, Server-Listen, FRN-Konten, Import und Protokolle unter **Betrieb**; „🖥️ Server & Daten“
  (FRN-Server, Rechner, Datenbank, Backup) unter **System**.

### 🖥️ Neu: Derselbe Bereich „System“ überall
- **⬆️ Update · 🧩 Dienste · 🔐 Berechtigungen & sudo · 💓 Keep-Alive** sind gemeinsame Ansichten des N8 Kit 1.1.0 und sehen in
  allen N8-Systemen gleich aus – mit denselben Texten, Knöpfen und Adressen (`/api/admin/services`, `/api/admin/perms`,
  `/api/admin/perms/fix`, `/api/admin/keepalive`, `/api/admin/update-log`).
- **Update:** Stand, GitHub, „Jetzt prüfen“, „Update jetzt installieren“ und daneben das **Update-Protokoll** mit dem Ergebnis des
  letzten Updates (erfolgreich / zurückgenommen).
  Unter dem Update steht wie bisher der **☕ Java-FRN-Server** von freeradionetwork.de mit eigenem Aktualisieren-Knopf.
- **Dienste:** Zustand, Autostart-Schalter und Starten · Stoppen · Neu starten – nur, was die sudo-Regeln freigeben.
- **Berechtigungen & sudo:** zeigt zuerst nur, was nicht stimmt; die bestandenen Prüfungen klappen auf. **🛠️ Korrigieren**
  repariert und prüft erneut.
- **Keep-Alive:** Zustand je Dienst, Internet, Heartbeat, Einstellungen und Protokoll.

### 🔓 Update ohne Passwort
- „Update jetzt installieren“ braucht kein Passwort (war beim ADN schon so) – eine Admin-Sitzung genügt.

### 📐 Symmetrische Blöcke
- Kacheln einer Reihe sind im Adminbereich jetzt **gleich hoch**, die Knöpfe stehen unten bündig; eine einzelne letzte Kachel
  nimmt die volle Breite ein.

### 🧰 Kleinigkeiten
- N8 Kit: Schriften im Menü und auf den Knöpfen werden jetzt richtig gesetzt (die `font`-Kurzform mit `inherit` war ungültig und
  wurde vom Browser verworfen).

### 💓 Neu: Keep-Alive – hohe Verfügbarkeit ohne Zutun
- **Dienste-Wächter:** Ein systemd-Timer (`frnadn-keepalive.timer`) prüft **jede Minute als root**, ob jeder Dienst wirklich arbeitet –
  nicht nur „läuft“, sondern das Dashboard antwortet, der Java-FRN-Server läuft **und** nimmt Stationen auf seinem FRN-Port an. Bleibt ein Dienst 3 Minuten krank (oder steht er auf `failed`), wird er neu gestartet,
  **höchstens 4× je Stunde** – danach meldet der Keep-Alive „aufgegeben“ statt endlos neu zu starten.
- **Netz-Wiederverbindung:** Fällt das Internet aus (1.1.1.1, 9.9.9.9 und github.com auf Port 443 nicht erreichbar), startet der
  Keep-Alive **nicht** sinnlos neu. Ist das Netz nach mindestens 60 s wieder da, startet er die Netzdienste einmal neu, damit
  alle Verbindungen sofort wieder stehen (abschaltbar).
- **Externer Ping (Heartbeat):** Optional eine Adresse für Uptime Kuma („Push“) oder Healthchecks.io – jede Minute ein Ping,
  wenn alles gesund ist, sonst die Fehler-Adresse. So merkst du auch, wenn der ganze Server weg ist.
- **Von Hand gestoppt bleibt gestoppt:** Wer einen Dienst im Webinterface stoppt, wird vom Keep-Alive nicht übergangen; erst
  „Starten“ gibt ihn wieder frei. Für Wartungen gibt es **⏸ 1 h pausieren**.
- Neue lokale Adresse `/api/n8/health` (nur von 127.0.0.1, nie über einen Proxy) liefert dem Keep-Alive den echten Zustand.
- Eingerichtet von `install`, `update` und `fix-perms`; `check-perms` prüft den Timer mit.

> Auf bestehenden Servern genügt „Update jetzt“ im Webinterface; der Keep-Alive richtet sich dabei selbst ein.

## 2.13.2 – 2026-11-25

### 🐛 Fix: „sudo verweigert“ und „Installiert vX · ?“ nach dem Umstellen auf das N8 Admin-Kit
- **git `safe.directory`:** Seit der Programmordner root gehört, lehnte git ihn für den Dienst-Benutzer ab („dubious ownership“) –
  das Webinterface sah keinen Commit (`?`) und bot kein „Update jetzt“ an. `fix-perms` trägt den Ordner jetzt systemweit ein
  (`git config --system`), `check-perms` prüft es.
- **Webinterface noch mit NoNewPrivileges gestartet:** Die Unit war korrigiert, der laufende Prozess aber noch alt – sudo wurde
  abgelehnt. `check-perms` prüft jetzt den **laufenden** Prozess (`/proc/<pid>/status`), `fix-perms` startet das Webinterface dann
  nach 5 Sekunden selbst neu (auch wenn „Korrigieren“ im Browser gedrückt wurde).
- Die Meldung „sudo verweigert“ zeigt jetzt auch den Grund (letzte Zeile von sudo).

> Einmal auf der Konsole: `sudo git -c safe.directory=/opt/adn-frn-server -C /opt/adn-frn-server pull --ff-only && sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms`

## 2.13.1 – 2026-11-25

### 🐛 Fix: `n8-admin.sh fix-perms` brach nach „korrigiere …“ ohne Meldung ab
- Im gemeinsamen N8 Admin-Kit endete die Hilfsfunktion für die Ausschlüsse im Programmordner (`prune_args`) mit dem Status des
  letzten Vergleichs. Unter `set -e` beendete das das ganze Skript – **ohne Fehlermeldung**, direkt nach „korrigiere …“.
  Betroffen waren `fix-perms`, „Korrigieren“ im Webinterface und **jedes Update** (Abbruch nach der Zeile „Version: …“, also vor
  Rechten, sudo, Neustart und Prüfung). Die Funktion gibt jetzt immer 0 zurück; im Test korrigiert `fix-perms` alle Fehler und prüft erneut.
- `n8-admin.conf`: Werte aus der Unit (`grep … | cut`) brechen nicht mehr ab, wenn die Zeile fehlt (z. B. kein eigener Port eingetragen).

> **Auf bestehenden Servern einmalig** (das laufende alte Skript kann sich nicht selbst reparieren):
> `sudo git -c safe.directory=/opt/adn-frn-server -C /opt/adn-frn-server pull --ff-only && sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms`

## 2.13.0 – 2026-11-25

**🧩 Gleiches Update-System wie N8 Crosslink – mit Berechtigungsprüfer, sudo-Einrichtung und schlanker Dienste-Übersicht. HobbyRadioPortal-Anbindung entfernt.**

### ⬆️ Update über den Root-Helfer `scripts/n8-admin.sh`
- Neuer gemeinsamer Helfer der N8schicht-Projekte (dieselbe Datei in allen Repositorys, Projektdaten in `scripts/n8-admin.conf`).
- **Update jetzt installieren** legt nur `update.request` im Datenordner an; die Path-Unit `frnadn-update.path` startet
  `frnadn-update.service` als root → `n8-admin.sh update --auto`: nur vorspulen (nie über von Hand geänderte Dateien oder eigene Commits),
  Python-Pakete, FRN-Konfiguration, Berechtigungen und sudo prüfen/korrigieren, FRN-Server und Dashboard neu starten, Weboberfläche prüfen –
  antwortet sie 90 s nicht, **zurück auf den alten Stand**. Ergebnis unter *Letztes Update*, Protokoll per **📜 Update log**.
- `scripts/update.sh` macht von der Konsole genau dasselbe. Der alte *N8 update guard* (`n8-update-guard.sh`, `ExecStartPre` in der Unit,
  `n8_update_guard.py`) entfällt; das Update entfernt die Zeile aus der installierten Unit.
- **Das Programmverzeichnis gehört jetzt root** und ist für den Dienst schreibgeschützt (vorher gehörte es `frnadn`, damit das Dashboard sich
  selbst per git aktualisieren konnte). Nur Datenordner und der Ordner des Java-Servers gehören `frnadn`.

### 🔐 Berechtigungen & sudo (Admin → System)
- Prüfliste mit Abzeichen und **🛠️ Korrigieren** (prüfen → korrigieren → erneut prüfen): Dienstbenutzer und Gruppen (`systemd-journal`, `adm`),
  Programm root-eigen und nicht beschreibbar, Skripte 755, venv, Datenordner 750, Datenbank und Backups 600, systemd-Units root 644,
  Update-Auslöser aktiv, sudo installiert/eingebunden/gültig/aktuell/wirksam, `n8-admin.json` aktuell. Konsole:
  `sudo scripts/n8-admin.sh check-perms` bzw. `fix-perms`. Root-Aufgaben verlassen dabei die Dienst-Sandbox per `systemd-run`.
- sudo-Freigaben jetzt in `/etc/sudoers.d/frnadn-n8admin` (die alte `/etc/sudoers.d/frnadn` wird beim Update entfernt), alles exakte Befehle.

### 🧩 Dienste (Admin → System)
- Schlanke Liste von `frnadn.service`, `frn-server.service` und dem Update-Auslöser: Status, **Autostart**-Schalter, **▶ / 🔄 / ⏹**.
  Stoppen und Autostart aus fragen nach. API: `GET /api/admin/services`, `POST /api/admin/services/{unit}/{action}`, `GET /api/admin/perms`,
  `POST /api/admin/perms/fix`, `GET /api/admin/update-log`. Alles im Audit-Log.

### 🧹 HobbyRadioPortal entfernt
- Keine lokale Portal-Schnittstelle mehr (`X-HobbyRadioPortal`, `FRNADN_PORTAL_LOCAL`, Pseudo-Benutzer „portal“); alle Admin-Adressen brauchen
  eine Anmeldung. Installer ohne `FRNADN_SETUP_FILE`; Portal-Hinweise in Benutzer-, Backup- und SystemManager-Bereich und in der Doku entfernt.
  `FRNADN_RESTORE` (Backup ohne Fragen) und `FRNADN_BEHIND_PROXY` bleiben.

### ⚠️ Einmalig nach dem Update
- Wer von 2.12 oder älter kommt: einmal `sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms` – richtet Besitzer, sudo und „Update jetzt“ ein.

### Doku & Tests
- updates.md (neuer Ablauf), betrieb.md (Dienste & Berechtigungen), installation.md, sicherheit.md, adminbereich.md, README; Screenshots
  `admin-services.png`, `admin-system.png`. Tests für die neue API, die Verdrahtung und ohne die Portal-Tests.

## 2.12.0 – 2026-11-25

**📋 Öffentliches FRN-Fehlerprotokoll eingebaut.** Der FRN-SystemManager von freeradionetwork.de schreibt jede abgelehnte Anmeldung in ein
öffentliches Fehlerprotokoll (<http://log.freeradionetwork.de:60080/error_log.php>, auf der Website unter *Hilfe → Fehlerprotokoll*). adn-frn-server nutzt es jetzt zur Fehlersuche.
Ausführlich: [docs/de/betrieb.md](docs/de/betrieb.md#-bei-problemen-immer-zuerst-das-öffentliche-frn-fehlerprotokoll).

### Neu
- **Admin → 📜 Logs → 📋 Öffentliches FRN-Fehlerprotokoll:** Einträge zu dieser Server-Adresse (`frn.address`), dem Rufzeichen des Betreibers
  und zu Stationen, die hier in der letzten Stunde abgewiesen wurden. Gleiche Meldungen zusammengefasst („6× seit 09:58“), mit Erklärung und
  Abhilfe (Deutsch/Englisch), Abzeichen „nichts zu diesem Server“ / „7 Einträge zu diesem Server“ / „nicht erreichbar“, andere Stationen im
  Protokoll als Hinweis. **🔄 Neu laden**, **📋 Komplettes Fehlerprotokoll öffnen**.
- **Automatische Prüfung:** alle 10 Minuten, bei einem SystemManager-Fehler alle 2 Minuten; neue Einträge kommen als Ereignis `frnlog` ins
  Live-Log (jede Meldung einmal). Nicht im eigenständigen Betrieb und nicht in der Demo.
- **Hinweise mit Link** unter *Settings → SystemManager* und im Fehlerkasten des Java-Servers.
- Bekannte Meldungen mit Abhilfe: *wrong FRN password*, *multiple connections at the same time with the same connection data …*,
  *not listening on specified port*; weitere per Stichwort (gesperrt, unbekannt, Version, E-Mail); Unbekanntes mit dem englischen Hinweis
  des SystemManagers.
- API `GET /api/admin/frn-errorlog[?force=1]` – auch für das HobbyRadioPortal auf demselben Rechner. Modul `frnadn/frn_errorlog.py`
  (JSON `?action=getLog`, 60 s Zwischenspeicher).
- Demo: Beispielprotokoll ohne Internet. Tests: `tests/test_frn_errorlog.py`.
- Doku: Betrieb (neuer Abschnitt „Bei Problemen immer zuerst …“ mit Tabelle), Adminbereich (Logs, SystemManager), README; Screenshots
  `admin-frn-errorlog.png` und `admin-sysman.png` neu.

## 2.11.0 – 2026-11-25

**🔌 HobbyRadioPortal ohne Token.** Läuft das Portal auf demselben Rechner, verwaltet es diesen Server direkt – kein Token anlegen,
kopieren und eintragen mehr. Ausführlich: [docs/de/adminbereich.md](docs/de/adminbereich.md#-hobbyradioportal-auf-diesem-server).

### Was sich ändert
- **API-Tokens sind weg:** Kachel *Portal-Zugang (API-Token)* unter Users, die Adressen `/api/admin/api-tokens` und
  `python -m frnadn api-token` gibt es nicht mehr; die Tabelle `api_tokens` wird beim Start gelöscht. Unter Users steht stattdessen ein
  kurzer Hinweis, was das Portal darf.
- **Als Portal gilt nur ein direkter Aufruf auf diesem Rechner:** Absender und `Host` Loopback (`127.0.0.1`, `::1`, `localhost`),
  Kopfzeile `X-HobbyRadioPortal: 1` und **keine** Proxy-Kopfzeile (`X-Forwarded-For`, `X-Real-IP`, `Forwarded`, `X-Forwarded-Host/-Proto`,
  `Via`, `CF-Connecting-IP`, `True-Client-IP`, `X-Client-IP`). Anfragen über nginx/Caddy – die auch von 127.0.0.1 kommen – und von anderen
  Rechnern sind damit nie „das Portal“. nginx des Portals setzt `X-Forwarded-For`, uvicorn meldet dann sogar die echte Adresse.
- **Was das Portal darf, bleibt gleich:** Einstellungen (ohne `https.*`), Räume, Zugriffslisten, Start/Stopp/Neustart des Java-Servers,
  FRN-Passwort anfordern, Protokoll – nie Benutzer, Sitzungen, FRN-Konten, Updates, System, Theme, Links, Import, Logs oder HTTPS. Der
  CSRF-Kopf `X-N8` bleibt Pflicht.
- Im Protokoll steht das Portal als `portal (<Portal-Benutzer>)` (vorher `api:<Token-Name> (…)`).
- **Abschalten:** `FRNADN_PORTAL_LOCAL=0` in der Umgebung des Dienstes (dann zeigt das Portal nur Live-Daten).

### ⚠️ Eigener Reverse-Proxy
- Steht vor dem Dashboard ein eigener Proxy, muss er `X-Forwarded-For` setzen (`proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;`) –
  die Vorlagen der N8schicht-Projekte und des Portals tun das. Jedes Programm auf diesem Rechner könnte sich als Portal ausgeben; wer
  das nicht will, schaltet es ab (siehe oben).

### Doku und Tests
- [Admin-Portal](docs/de/adminbereich.md), [Betrieb](docs/de/betrieb.md), [Sicherheit](docs/de/sicherheit.md) umgestellt; Screenshot
  *Users* neu, *admin-api-tokens.png* entfernt.
- `tests/test_portal_local.py`: erlaubte und gesperrte Adressen, Proxy-Kopfzeilen und öffentlicher Host werden abgelehnt, ohne Kennung oder
  von einem anderen Rechner kein Zugriff, CSRF bleibt, Abschalten.

## 2.10.0 – 2026-11-25

**📧 FRN-Passwort anfordern – direkt beim Server.** Wie *„Get Password“* im FRN-Client, nur im Dashboard: Ein neues FRN-Konto für
diesen Server beantragen, das Passwort kommt per E-Mail. Ausführlich: [docs/de/adminbereich.md](docs/de/adminbereich.md#-frn-passwort-anfordern).

### Warum
- Jeder FRN-Server braucht ein **eigenes** FRN-Konto. Mit derselben E-Mail und demselben Passwort auf zwei Servern (z. B. Live und Test)
  lehnt der SystemManager den zweiten ab – *„the same credentials are already online on another server“* – und der Server bleibt offline.

### 📧 Settings → 🌐 SystemManager → FRN-Passwort anfordern
- Hinweis mit Knopf im Abschnitt SystemManager; der Dialog ist mit Rufzeichen und Name des Besitzers, der Konto-E-Mail, `PC Only` und
  dem Titel vorbelegt.
- Die Anfrage geht an den eingestellten SystemManager (`sysman.host`, TCP 10025) – im selben Format wie SvxLinks `frn-register`:
  `IG:<ON>Rufzeichen, Name</ON><EA>…</EA><BC>…</BC><DS>…</DS><NN>…</NN><CT>Ort - Ortsteil</CT>`.
- Antworten: **OK** (Passwort kommt per E-Mail), **NU** (Rufzeichen + Name gibt es schon – mit Tipp für einen zweiten Server), sonst der Code.
- Eingaben werden geprüft (Rufzeichen, E-Mail, Band/Kanal wie im FRN-Client, *Ort - Ortsteil*); `<`, `>` und Zeilenumbrüche werden
  entfernt, damit niemand weitere Felder in die Anfrage schmuggeln kann.
- Höchstens eine Anfrage pro Minute und SystemManager; jede Anfrage steht im Protokoll (*📧 FRN-Passwort angefordert*).

### 🔌 API
- `GET /api/admin/frn-password` (Vorbelegung) und `POST /api/admin/frn-password` – für Admins und den **API-Token des HobbyRadioPortals**,
  damit das Portal den Knopf in seiner FRN-Verwaltung anbieten kann.

### 🧪 Tests
- `tests/test_sysman.py`: Format der Anfrage, Prüfungen, Schutz gegen eingeschmuggelte Felder, Antworten OK/NU/Fehler gegen einen
  nachgebauten SystemManager, Begrenzung auf eine Anfrage pro Minute, Freigabe für den Portal-Token.

## 2.9.0 – 2026-11-25

**Installer: komplett ohne Fragen neu einrichten – mit `FRNADN_SETUP_FILE`.** Damit kann der Web-Installer des HobbyRadioPortals
(ab 0.11.0, Schritt *FRN → ✨ FRN-Server neu installieren*) einen FRN-Server samt Superadmin, Räumen und SystemManager-Konto aufsetzen,
ohne dass jemand in der Konsole antwortet. Ausführlich: [docs/de/installation.md](docs/de/installation.md#ohne-fragen).

### ⌨️ `FRNADN_SETUP_FILE=/pfad/setup.json`
- Ersetzt die Fragen in Schritt 5 (Superadmin) und 6 (FRN-Server). Inhalt ist genau das JSON, das sonst aus den Antworten entsteht und
  `frnadn apply-setup` liest: `settings` (z. B. `frn.standalone`, `sysman.email`, `sysman.password`, `frn.address`, `frn.port`,
  `frn.owner_callsign`, `dashboard.title`, `dashboard.public`), `test_room` (wird `net00`, Parrot), `rooms` und `superadmin`.
- Die Datei wird mit Rechten 600 an den Dienstbenutzer übergeben und danach gelöscht; das Passwort landet nur als scrypt-Hash in SQLite.
- Kombinierbar mit `FRNADN_YES=1`, `FRNADN_PORT=8090` und `FRNADN_BEHIND_PROXY=1` (hinter dem Portal).

### 🧪 Tests
- `tests/test_setup_file.py`: `apply-setup` aus einer Datei legt Räume (Test als net00), Einstellungen und den Superadmin an und schreibt
  `server.properties`; `install.sh` kennt den neuen Zweig und ist syntaktisch in Ordnung.

## 2.8.1 – 2026-11-25

**Installer: `FRNADN_BEHIND_PROXY=1`** – schaltet direkt nach dem Einspielen eines Backups (oder einer Einrichtung) das eigene HTTPS aus,
bevor die Dienste starten. So kollidiert ein neu aufgesetztes Dashboard nicht mit nginx des HobbyRadioPortals auf Port 80/443 – der
Web-Installer des Portals (ab 0.10.0, *FRN → 📦 aus einem Backup*) nutzt das zusammen mit `FRNADN_RESTORE`. Die Domain und das
Zertifikat übernimmt danach das Portal.

```bash
sudo FRNADN_YES=1 FRNADN_PORT=8090 FRNADN_RESTORE=/root/frn-backup-….frnbak FRNADN_RESTORE_PASSWORD_FILE=/root/frn.pw \
     FRNADN_BEHIND_PROXY=1 ./scripts/install.sh
```

## 2.8.0 – 2026-11-25

**💾 Backup & Wiederherstellen – im Dashboard, auf der Konsole, beim Installieren und im HobbyRadioPortal.** Eine einzige,
passwortverschlüsselte Datei (`.frnbak`) enthält alles, was den Server ausmacht; damit zieht er auf eine neue Maschine oder ins Portal um.
Ausführlich: [docs/de/adminbereich.md](docs/de/adminbereich.md#-backup--wiederherstellen-nur-superadmin).

### 💾 Admin → System → Backup (nur Superadmin)
- Passwort zweimal eingeben (mind. 10 Zeichen) → **Backup erstellen** → der Browser lädt `frn-backup-<host>-<datum>.frnbak` herunter.
- Die letzten **5** Backups bleiben in `/var/lib/frnadn/backups/` (700/600) und lassen sich erneut herunterladen oder löschen.
- **Inhalt:** die komplette Datenbank (konsistent über die SQLite-Backup-API, auch im laufenden Betrieb) – Einstellungen, Benutzer,
  Räume, FRN-Konten, Stationen, Statistik, Chat, Protokoll, Client-Logos, API-Tokens –, `branding/` (Logo, Site-Icons, Links) und vom
  FRN-Server `server.properties`, `log4j.xml` und die Zugriffslisten `acl/`, dazu ein `manifest.json` mit Host, Version, Titel und Zählern.
- **Nicht drin:** Sitzungen, Let's-Encrypt-Zertifikate (werden neu geholt), Logdateien, ältere Backups.
- **Verschlüsselung:** Format `N8MIG1` – scrypt-Schlüssel, SHAKE-256-Schlüsselstrom, HMAC-SHA256 über alles (encrypt-then-MAC), nur
  Python-Standardbibliothek. Dasselbe Format nutzt der Umzug von HBlink4 ins HobbyRadioPortal, das Portal kann die Datei also selbst prüfen.

### ♻️ Admin → System → Wiederherstellen
- `.frnbak` wählen, Passwort, **🔍 Prüfen**: Hochladen (gestreamt, bis 4 GiB), Probe-Entschlüsselung und eine Vorschau mit Host, Datum,
  Version, Räumen, Benutzern, FRN-Konten, Stationen und Durchgängen. Falsches Passwort oder eine fremde Datei wird hier abgewiesen.
- `RESTORE` eintippen → **Jetzt wiederherstellen**: Das Dashboard startet neu und spielt das Backup **vor** dem Öffnen der Datenbank ein.
  Der bisherige Stand wandert nach `before-restore-<datum>/`; schlägt etwas fehl (z. B. Integritätsprüfung der Datenbank), kommt er
  automatisch zurück. Danach schreibt es `server.properties` neu und **startet den FRN-Server neu**.
- Alle melden sich mit den Konten aus dem Backup neu an. Die Kachel zeigt *Letzte Wiederherstellung* (Zeit, Host, Version oder Fehler).
- Protokoll: *💾 Backup created / downloaded / deleted*, *♻️ Restore started*, *♻️ Backup restored*.

### ⌨️ Konsole und Installer
- `python -m frnadn backup [ORDNER]` – Passwort aus `FRNADN_PASSWORD` oder per Abfrage (für Cronjobs).
- `python -m frnadn restore DATEI` – spielt ein Backup bei gestopptem Dienst ein und nennt den Ordner mit dem alten Stand.
- `install.sh` mit `FRNADN_RESTORE=/pfad/…frnbak` und `FRNADN_RESTORE_PASSWORD_FILE=/pfad/pw` richtet einen neuen Server direkt
  aus einem Backup ein (statt der Fragen zu Server und Admin-Konto). Das nutzt auch der Web-Installer des **HobbyRadioPortals**
  (ab 0.10.0: *FRN → 📦 aus einem Backup*).

### 🔐 Sicherheit
- Nur der Superadmin – kein Admin, kein API-Token – kann Backups anlegen, laden, löschen oder einspielen.
- Beim Einspielen nur Einträge unter `data/` und `frn/`, keine absoluten Pfade, kein `..`, keine Links, höchstens 20 000 Dateien / 4 GiB;
  Downloads mit `Cache-Control: no-store`.

### 🛠️ Rechte
- `install.sh` und `update.sh` prüfen und korrigieren jetzt auch die Rechte der Daten: `backups/` und `before-restore-*` 700,
  Backup-Dateien und Datenbank 600, alles im Besitz des Dienstbenutzers.

### 🧪 Tests
- `tests/test_backup.py`: Backup → falsches Passwort → Prüfen → Einspielen samt Sicherung des alten Stands, Sitzungen gelöscht,
  Logs bleiben; unsicheres Archiv abgewiesen; Einspielen beim Start (`restore.pending.tar`). Zusätzlich Ende-zu-Ende gegen ein laufendes
  Demo-Dashboard (Anlegen, Herunterladen, Hochladen, Prüfen, Einspielen nach Neustart).

## 2.7.1 – 2026-11-24

**Für den Installer des HobbyRadioPortals: das Portal kann jetzt auf diesem FRN-Server installiert werden und stellt das Dashboard
dabei selbst hinter sich.** Ausführlich: [docs/de/betrieb.md](docs/de/betrieb.md#im-hobbyradioportal) und die
[Umzugsanleitung des Portals](https://github.com/dhartmann1979/HobbyRadioPortal/blob/main/docs/UMZUG.md).

### ⌨️ Zwei neue Befehle
- `python -m frnadn behind-proxy` – schaltet das eigene HTTPS (Let's Encrypt auf Port 80/443) aus und gibt Domain, E-Mail und Titel als
  JSON aus. Der Portal-Installer übernimmt damit Domain und Zertifikat in sein nginx.
- `python -m frnadn api-token NAME` – legt einen API-Token für das Portal an und gibt ihn einmal aus (wie *Admin → Users → Portal-Zugang*).

### 🔀 Was der Portal-Installer damit macht
- Er fragt einmal: *FRN-Dashboard hinter das Portal stellen?* – dann lauscht das Dashboard nur noch auf **127.0.0.1:8090**
  (Drop-in `/etc/systemd/system/frnadn.service.d/hobbyradioportal.conf` mit `FRNADN_BIND`/`FRNADN_PORT`, übersteht Updates),
  nginx des Portals übernimmt **Port 80/443**, die Domain (z. B. `frn.auf-der-nachtschicht.de`) und holt das Zertifikat neu.
- Der **FRN-Server selbst (Port 10024)** und alle Einstellungen, Räume, Listen und Statistiken bleiben unverändert. Das Dashboard
  bleibt unter seiner Domain erreichbar – jetzt über das Portal.
- Zurück: Drop-in löschen, `systemctl daemon-reload && systemctl restart frnadn`, HTTPS unter *Admin → Settings → HTTPS & web* wieder an.

### 🧪 Tests
- `tests/test_api_tokens.py`: `behind-proxy` schaltet HTTPS aus und meldet Domain/E-Mail, `api-token` gibt einen `frn_…`-Token aus.

## 2.7.0 – 2026-11-24

**Portal-Zugang per API-Token:** Das **HobbyRadioPortal** (Plugin *FRN*, ab Portal 0.8.0) kann den FRN-Server jetzt aus seinem eigenen
Admin-Bereich verwalten – Einstellungen, Räume, Zugriffslisten und Start/Stopp des Java-Servers. Dafür gibt es eigene Tokens statt
eines Admin-Passworts im Portal. Ausführlich: [docs/de/adminbereich.md](docs/de/adminbereich.md#-portal-zugang-api-token) und
[docs/de/sicherheit.md](docs/de/sicherheit.md#portal-zugang-api-token).

### 🔌 Admin → Users → Portal-Zugang (API-Token)
- Neue Kachel unter den Benutzern: **Name** eingeben, **➕ Token anlegen**. Der Token (`frn_…`) wird **nur einmal** angezeigt
  (mit **📋 Kopieren**); gespeichert wird nur sein SHA-256-Hash.
- Liste mit Name, Token-Ende, angelegt (wann/von wem), zuletzt benutzt (wann/von welcher IP) und **Widerrufen** – sofort wirksam.
- Anlegen und Widerrufen stehen im Protokoll (*Sessions & log*: „API-Token angelegt/widerrufen“).

### 🛡️ Was ein Token darf – und was nicht
- Er wirkt wie ein **Admin**, aber nur auf einer festen Liste von Adressen: `/api/admin/settings`, `/api/admin/rooms` (inkl. Reihenfolge
  und einzelne Räume), `/api/admin/acl`, `/api/admin/audit`, `/api/admin/server/start|stop|restart` und die öffentlichen Lese-APIs
  (Live, Statistik, Stationen, Client-Logos).
- **Nie:** Benutzer, Sitzungen, Tokens selbst, FRN-Konten, Updates, System, Theme, Links, Import, Logs, Anmeldung. **HTTPS-Einstellungen**
  (`https.*`) lehnt der Server für Tokens mit 403 ab.
- Im Protokoll erscheint der Portal-Benutzer mit: `api:HobbyRadioPortal (lutz)` – man sieht also, wer im Portal geklickt hat.
- Tokens gehen nur als `Authorization: Bearer …`, nie per Cookie oder Adresse; die CSRF-Regel (`X-N8`) gilt auch für sie.

### 🌐 Sprache
- Deutsche Texte für die Token-Kachel und die neuen Protokoll-Einträge (`static/i18n-app.js`).

### 🧪 Tests
- `tests/test_api_tokens.py`: erlaubte und gesperrte Adressen, HTTPS-Sperre, Widerruf, Token-Verwaltung nur für Menschen.

### ⬆️ Update
- Wie immer über **Admin → System → ⬆️ Updates** oder `sudo ./update.sh`. Nichts zu tun, wenn du das Portal nicht nutzt – ohne Token
  ändert sich nichts.

## 2.6.1 – 2026-11-24

### 🌐 N8 Kit 1.0.1
- Absätze, die im Quelltext über mehrere Zeilen gehen, werden beim Umschalten **DE | EN** als Ganzes übersetzt (vorher Zeile für Zeile,
  deshalb blieben längere Hilfetexte manchmal in der Originalsprache). `n8-kit.js` ist wieder in allen vier N8schicht-Projekten gleich
  (HBlink4-FreeRadioID 1.6.0, adn-frn-server, N8-HotSpot, N8 Crosslink).

## 2.6.0 – 2026-11-24

Sprache **DE | EN**, ein Update-System wie in N8 Crosslink und strengere Sicherheits-Header – mit dem **N8 Kit**, das jetzt in
adn-frn-server, HBlink4-FreeRadioID, N8-HotSpot und N8 Crosslink gleich ist. Wechselst du zwischen den Oberflächen, sehen Sprache,
Update-Hinweis, Updates-Kachel und Fortschritt überall gleich aus. Ausführlich: [docs/de/sicherheit.md](docs/de/sicherheit.md).

### 🌐 Sprache DE | EN
- Umschalter **DE | EN** in der Kopfzeile zwischen 🔗 Links und Anmeldung, **Standard Deutsch**. Umschalten ohne Neuladen; die Wahl
  gilt per Cookie (`n8_lang`) für alle N8schicht-Oberflächen auf dem Server. `?lang=en` für Links.
- Deutsche Texte für Kopfzeile, Statusleiste, Live, Statistik, Stationen, Chat und das ganze Admin-Portal (Settings, Rooms, ACL-Listen,
  FRN-Konten, Benutzer, System, Theme, Client-Logos, Links, Import, Logs) in `static/i18n-app.js`. Rückfragen folgen der Sprache.

### ⬆️ Updates wie in N8 Crosslink
- **Neuer Hinweis** unter der Statusleiste für angemeldete Admins: *Update verfügbar: alt → neu* mit **Was ist neu?**, **Jetzt aktualisieren**,
  **Details** und **Später** (einen Tag). Geprüft wird weiter jede volle Stunde; die Seite holt das Ergebnis alle 10 Minuten.
- **Admin → System → ⬆️ Updates** im N8-Kit-Stil: installiert, GitHub, zuletzt geprüft, automatische Prüfung, letztes Update, Repository,
  Neuerungen, **↻ Jetzt prüfen**, **⬆️ Update jetzt installieren**. Der Java-FRN-Server bleibt darunter mit eigenem Knopf.
- **Fortschritt:** Fenster mit Neuerungen, dann *geladen und eingespielt → Dienst startet neu → Weboberfläche wird geprüft*; die Seite
  lädt danach neu (ersetzt das bisherige Overlay „restarting …“).
- **Rollback:** Vor dem Neustart wird der alte Stand gemerkt (`update.pending` im Datenverzeichnis). Die neue Version prüft ihre eigene
  Weboberfläche; antwortet sie nicht, setzt `scripts/n8-update-guard.sh` (neu als `ExecStartPre` in `frnadn.service`) nach drei Starts
  auf den alten Commit zurück. Ergebnis unter *Letztes Update*. `scripts/update.sh` trägt die Zeile in bestehende Units ein und setzt
  die Rechte der Skripte.

### 🔐 Sicherheit
- Neue Header: `Content-Security-Policy` (nur eigene Skripte, Styles, Schriften und Verbindungen; `object-src 'none'`, `base-uri`,
  `form-action`, `frame-ancestors`), `Strict-Transport-Security` über HTTPS (auch hinter einem Proxy), `Permissions-Policy`,
  `Cross-Origin-Opener-Policy`/`-Resource-Policy`. Kein `server: uvicorn` mehr. Die API-Doku war schon aus; zum Entwickeln jetzt `N8_API_DOCS=1`.
- Doku mit Beispielen für **Caddy** und **nginx** als Reverse-Proxy.

### 🧪 Tests
- `tests/test_security.py`: API-Doku aus, alle Header, HSTS hinter Proxy, kein `server`-Header, Rollback nach drei Starts, Bestätigung
  nach erfolgreichem Start, Unit und `update.sh` mit Guard, Kit-Dateien eingebunden.

## 2.5.0 – 2026-11-22

Neue Kopfzeile: **ein Menü** statt Status-Chips plus Reiter, darunter eine schmale **Statusleiste** – derselbe Aufbau wie in
HBlink4-FreeRadioID und N8-HotSpot.

### 🧭 Ein Menü in der Kopfzeile
- Die Kopfzeile enthält nur noch Logo/Titel, die Reiter (**🎙️ Live · 📈 Statistics · 📇 Stations · 💬 Chat**) und rechts Links + Anmeldung.
- **⚙️ Admin** ist nach dem Login ein eigener, gestrichelt umrandeter Menüpunkt; der Weg über das Benutzermenü entfällt.
- **🔐 Login** steht ganz rechts. Angemeldet zeigt der Platz **👤 Name** (Klick öffnet das eigene Konto mit Passwortwechsel) und **⏻ Abmelden**
  daneben – kein Aufklappmenü mehr.

### 🟢 Statusleiste
- Neue, 22 px niedrige Leiste direkt unter dem Menü: **Live data**, **FRN server**, **n online** und rechts **On air: Rufzeichen** bzw. **💤 Quiet**.
- Der Zustand steht als farbiger Punkt vor dem Text (grün ok, gelb wartet, rot Problem, blau Info); die Texte sind kurz und ohne ✓/✕.
- Am Smartphone bleibt sie eine Zeile; die Statuspunkte in der Kopfzeile entfallen, die Reiter stehen in voller Breite darunter.

### 🛠️ Technik
- Neue gemeinsame Datei `static/n8-header.css` (`.n8-topbar`, `.n8-strip`, `.n8-ss ok/warn/bad/info/idle/plain`, `.n8-user`,
  `.n8-logout`, `.n8-menu-admin`, helles Theme, Smartphone) – identisch mit N8-HotSpot.
- `renderUser()` baut Name + ⏻ statt des Benutzermenüs; `renderChips()` schreibt in die Statusleiste. IDs der Elemente bleiben gleich.

### 📚 Doku
- *Dashboard → Kopfzeile und Menü* neu geschrieben (Menü- und Statusleisten-Tabelle, Smartphone).
- Screenshots neu: Kopfzeile Desktop/Smartphone, Live (öffentlich, angemeldet, Smartphone), Stations, Statistik und alle Admin-Seiten.
- Adminbereich und Betrieb verweisen auf den Menüpunkt **⚙️ Admin** bzw. die Statusleiste.

## 2.4.1 – 2026-11-22

### Geändert
- Link-Site-Icons werden zusätzlich zu **Save & refresh site icons** jede Nacht um Mitternacht neu abgerufen.
- Der automatische Updatecheck wird auf die volle Stunde ausgerichtet.

## 2.4.0 – 2026-11-22

### Geändert
- **Live-Seite ohne Scrollen:** *On air* steht jetzt direkt unter den Tageskacheln über die ganze Breite (still: eine schmale Zeile).
  Darunter **Last heard** und **Rooms nebeneinander und gleich hoch**; beide füllen den Rest des Fensters und rollen in sich.
  Die Höhe passt sich automatisch an, wenn On air wächst oder das Fenster sich ändert. Last heard zeigt am Desktop alle 20 letzten
  Durchgänge (zwischen 1100 und 1400 px ohne Spalte *Band*).
- **Comings & goings** ist in den Tab **Statistics** umgezogen (ganz unten, die letzten 40 Logins/Logouts, live).
- Tablet/Handy (unter 1100 px): einspaltig in der Reihenfolge Kacheln, On air, Räume, Last heard; die Raumfilter von Last heard
  brechen am Handy sauber um.

## 2.3.0 – 2026-11-22

Neues Aussehen wie bei **DMR Die N8schicht**: Startseite, Farben und Kopfzeile folgen jetzt dem Dashboard von
HBlink4-FreeRadioID; Stationen zeigen ihre Client-Software als Avatar.

### Neu
- **Startseite wie das DMR-Dashboard:** Tageskacheln oben (Online now, Talks today, Airtime today, Stations heard, Peak online),
  darunter zwei Spalten – links *On air* und *Comings & goings*, rechts die Räume – und die kompakte *Last heard*-Liste über die volle Breite.
  Am Desktop passt die Seite meist ohne Scrollen auf einen Bildschirm.
- **Last heard kompakt:** eine Zeile pro Durchgang mit Avatar, Rufzeichen, Flagge, Raum, Dauer und Band; die ersten 8 (Handy: 5) Einträge,
  **Show all** zeigt alle.
- **Räume:** Raum-Chips mit Stationszahl und ● ON AIR; geöffnet ist automatisch der Raum, in dem gesprochen wird, sonst der vollste.
- **Avatar = Client-Software:** DMR, Zello, SvxLink, EchoLink, AllStar, C4FM/YSF, D-STAR, M17, TeamSpeak/Mumble, Crosslink,
  Funk-Gateway, PC/App und Parrot – erkannt an Band, Beschreibung und Client-Art (`frnadn/clientsw.py`). Die Bilder sind
  eigene Abzeichen (keine geschützten Hersteller-Logos); unter **Admin → Theme → Client logos** lässt sich jedes durch ein
  eigenes Bild ersetzen (PNG, JPEG, WebP, GIF, ICO oder SVG ohne Skripte, max. 512 KB, gespeichert in SQLite).
- **Rollen-Symbole** 👑 Owner und 🛡️ Admin stehen in der Raumliste jetzt **nach dem Avatar und vor dem Rufzeichen**.
- **N8 Theme:** dieselbe Farb-Engine wie HBlink4-FreeRadioID und N8-Hotspot. 7 Profile (N8 Night, Ocean, Aurora, Ember, Violet,
  Graphite und das helle **Daylight**), jede Farbe einzeln wählbar (Akzent, Akzent 2, Hintergrund, drei Leuchtfarben, Text, Kartentönung),
  Regler für Leuchten, Kartenhelligkeit, Rundung und Glas-Unschärfe, Live-Vorschau mit Lesbarkeitsprüfung.
  Gespeicherte Schemata aus 2.2 (Midnight, Forest, Sunset, Light …) werden automatisch übernommen.
- **Heller Modus** für alle Seiten und Dialoge (`static/n8-light.css`).
- **Kopfzeile am Handy in einer Zeile:** *Live data* und *FRN server* als Statuspunkte, Zahl der Stationen, Links und Benutzer als Symbole;
  Kacheln als 3+2-Raster.
- **Fußzeile** mit © Die N8schicht, Version, Commit und Datum (`/api/info` liefert dafür `build`).
- `tools/demo_live.py` schreibt Demo-Stationen in die FRN-Logs (für Tests und Screenshots).

### Behoben
- **Software updates (Admin → System) blieb bei „Not checked yet.“** Die Seite hatte zwei Elemente mit derselben ID `updInfo`
  (Java-Hinweis unter *Settings* und die Update-Karte unter *System*); das Prüfergebnis landete im unsichtbaren Element.
  Die Karte zeigt jetzt wieder Dashboard- und Java-Stand mit Commits und Vergleichslink.
- Beim Öffnen von *System* wird der zwischengespeicherte Stand (max. 10 Minuten alt) verwendet, statt GitHub jedes Mal neu zu fragen
  (schont das Abfragelimit). **↻ Check now** fragt weiterhin sofort nach; nach einem Upgrade wird neu geprüft.
- Link-Liste: *site icon* gilt nur noch für Web-Links, *new tab* nur für Web- und `mailto:`-Links (vorher auch für `#tab`/`/pfad`); 4 Tests angepasst.
- Datei-Auswahl (Logo, Site-Icon, Client-Logos, Import) im N8-Stil statt Browser-Standard.
- Benutzer-Menü und Aufklapp-Menüs nutzen die Theme-Farbe statt eines festen Dunkelblaus (lesbar im hellen Modus).

### Doku
- Alle Screenshots neu (Desktop und Smartphone, Daylight, Theme, Client-Logos, HTTPS, Import, Server-Listen);
  die schematischen SVG-Vorschauen sind durch echte Screenshots ersetzt.
- Dashboard: neuer Abschnitt *Startseite wie beim DMR-Dashboard* mit Avataren und Rollen; Admin-Portal: Theme, Client-Logos
  mit Erkennungsregeln, Import.

## 2.2.3 – 2026-11-22

### Behoben
- Der Icon-Endpunkt füllt den SQLite-Cache bei Bedarf, falls das Menü das Bild vor dem Hintergrundabruf anfordert.

## 2.2.2 – 2026-11-22

### Behoben
- Link-Site-Icons werden zusätzlich anhand der `rel=icon`-Angaben der Zielseite gefunden (auch bei nicht standardmäßigen Icon-Pfaden) und in SQLite gecacht. Alte negative Cache-Einträge werden einmalig erneut geprüft.

## 2.2.1 – 2026-11-22

### Behoben
- Dashboard-Updates starten nun auch den FRN-Server neu, damit der Live-Site-Status nach der Aktualisierung wieder stimmt. `scripts/update.sh` startet ebenfalls beide Dienste neu.

## 2.2.0 – 2026-11-22

### Neu
- **Theme-Tab im Admin-Portal**: Farbschemata Midnight, Ocean, Forest, Sunset, Violet und Light sowie einzelne Farben für Akzent, Hintergrund, Karten und Text; Dashboard-Logo und Site-Icon (PNG/ICO) sind separat verwaltbar. Link-Site-Icons werden sicher abgerufen und in SQLite gecacht.

## 2.1.0 – 2026-11-22

### Behoben
- **Update aus dem Admin-Portal**: „Upgrade Dashboard“ meldete praktisch nie ein Update. Das Dashboard läuft als Dienstbenutzer `frnadn`, das Programmverzeichnis gehört aber root. Git verweigerte dort die Arbeit („dubious ownership“), der lokale Stand blieb leer und das Ergebnis war immer „aktuell“. Jetzt wird `safe.directory` bei jedem Git-Aufruf gesetzt, ein unbekannter Stand wird als Fehler mit Hinweis angezeigt.
- Fehlende Schreibrechte im Programmverzeichnis werden vor dem Upgrade erkannt und erklärt (statt eines rohen Git-Fehlers). `scripts/update.sh` stellt die Rechte jetzt ein.
- Das Upgrade installiert geänderte Python-Pakete (`requirements.txt`) und startet das Dashboard nur dann selbst neu, wenn systemd es wieder startet; sonst steht ein Hinweis da.
- Das Upgrade ist an den Stand gebunden, den der Administrator gesehen hat (kein Update auf einen neueren, ungeprüften Commit).
- Der Update-Check läuft nun 30 Sekunden nach dem Start und danach zu jeder vollen Stunde (vorher erst nach der ersten vollen Stunde). GitHub-Abfragelimit, Netzfehler und unbekannter Branch werden verständlich gemeldet.
- Java-Update: Fehler werden als Meldung angezeigt statt als HTTP 500 ohne Text.
- Nach einem Dashboard-Upgrade wartet die Seite, bis das Dashboard wieder antwortet, und lädt sich dann neu.

### Neu
- ACL-Verwaltung im Admin-Portal: vorhandene FRN-Admin-, Mute-, Block- und Access-Listen werden in SQLite importiert und können dort formularbasiert gepflegt werden. Vor dem Zurückschreiben der FRN-XML-Datei entsteht ein Backup; die Admin-Dokumentation enthält eine schematische Screenshot-Vorschau.
- Live-Dashboard: mehr Abstand zwischen Kopfzeile und Inhalt; Stationen je Raum in der Reihenfolge Crosslinks, Admins/Owner, QRV, QRL, übrige Stationen und PC Only zuletzt.
- **Link-Liste wie bei HBlink4-FreeRadioID**: Symbol, Name, Adresse, „neuer Tab“ je Eintrag, Reihenfolge per ↑/↓, Schnellstart-Knöpfe, Schalter „Link-Menü anzeigen“, eigener Knopftext und Darstellung als Aufklapp-Menü oder als Knopfreihe. Erlaubt sind `https://`, `http://`, `mailto:`, `#tab` und `/pfad`.
- **Menü und Kopfzeile wie bei HBlink4**: Reiter mittig in der Kopfzeile, Links-Knopf, Status-Chips und Anmeldung in einer Zeile; schmal auf dem Smartphone.
- Anzeige im Update-Bereich: installierte und neue Version, Commits seit dem eigenen Stand, Link zum Vergleich.
- Dokumentation im Stil von HBlink4-FreeRadioID: Übersicht mit Screenshots, Update-Anleitung (`docs/de/updates.md`) und Anleitungen (`docs/de/anleitungen.md`).
- Tests für das Update-Modul und die Link-Liste.

## 2.0.0

Neuer Aufbau: Dashboard und Admin-Portal für den Java-FRN-Server, Einstellungen in SQLite, stündlicher Update-Check, getrennte Aktionen „Upgrade Dashboard“ und „Upgrade Java“.
