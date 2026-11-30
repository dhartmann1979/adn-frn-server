<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 🩺 Betrieb & Fehlersuche

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Dashboard](dashboard.md) · [Admin-Portal](adminbereich.md) · [Konfiguration](konfiguration.md) · **Betrieb & Fehlersuche** · [Updates](updates.md) · [Anleitungen](anleitungen.md)

## Dienste

**Admin → System → 🧩 Dienste** zeigt `frnadn`, `frn-server` und den Update-Auslöser schlank mit Status, **Autostart**-Schalter
und **▶ Starten / ↻ Neu starten / ■ Stoppen**. Der eigene Eintrag **🔐 Berechtigungen & sudo** zeigt alle Prüfungen von `scripts/n8-admin.sh`, mit
**🛠️ Korrigieren** (prüfen → korrigieren → erneut prüfen). Konsole: `sudo /opt/adn-frn-server/scripts/n8-admin.sh check-perms` bzw. `fix-perms`.

<p align="center">
  <img src="../images/admin-services.png" alt="Dienste" width="48%">
  <img src="../images/admin-perms.png" alt="Berechtigungen & sudo" width="48%">
</p>

```bash
systemctl status frn-server frnadn     # laufen sie?
journalctl -u frn-server -f            # Java-FRN-Server
journalctl -u frnadn -f                # Dashboard
tail -f /var/lib/frnadn/frn/logs/server.log
```

Beide Dienste laufen als Benutzer `frnadn` ohne Root-Rechte. frn_adn darf per sudoers-Regel (`/etc/sudoers.d/frnadn`) genau `frn-server` starten, stoppen, neu starten sowie *Reboot* und *Shut down* auslösen – sonst nichts.

`frn-server` startet nach einem Absturz nach **60 Sekunden** neu. Der Java-Server beendet sich bei schweren SystemManager-Fehlern selbst; die Wartezeit verhindert, dass er den SystemManager mit Anmeldeversuchen überflutet.


## 💓 Keep-Alive

<p align="center"><img src="../images/admin-keepalive.png" alt="System → Keep-Alive" width="95%"></p>

Seit **2.14.0** wacht ein Keep-Alive über das Dashboard und den Java-FRN-Server. `frnadn-keepalive.timer` startet **jede Minute
als root** `scripts/n8-admin.sh keepalive`:

| Was | Wie |
|---|---|
| **Dashboard** | antwortet es auf `/api/info`? |
| **Java-FRN-Server** | läuft er (`/api/n8/health`, nur lokal erreichbar) **und** lauscht er auf seinem FRN-Port? Seit **2.47.2** fragt der Keep-Alive dafür nur den Kernel (`ss`, sonst `/proc/net/tcp`) und baut **keine** Verbindung mehr auf – eine Verbindung ohne Anmeldung protokolliert der Java-Server als *„Client behaviour not FRN protocol compliant (no input)“*. Das Dashboard erkennt den lauschenden Port ebenfalls über den Kernel, nicht nur über die Startzeile in `server.log` (die rollt stündlich) |
| **Neustart** | nach **3 Minuten** krank (sofort bei `failed`), **höchstens 4× je Stunde** – danach „aufgegeben“ im Protokoll |
| **Internet-Ausfall** | 1.1.1.1, 9.9.9.9 und github.com (Port 443) nicht erreichbar → keine sinnlosen Neustarts; ist das Netz nach mindestens 60 s wieder da, wird der FRN-Server einmal neu gestartet, damit er sich sofort wieder am SystemManager meldet |
| **Heartbeat** | optional jede Minute ein Ping an Uptime Kuma („Push“) oder Healthchecks.io, bei Fehlern an die Fehler-Adresse |
| **Wartung** | **⏸ 1 h pausieren**; ein unter *Dienste* gestoppter Dienst bleibt gestoppt, bis du ihn dort startest |

### Wann gilt der Java-FRN-Server als „läuft“?

Der Dienst muss `active` sein **und** auf dem FRN-Port (Standard TCP 10024) muss ein Socket lauschen. Das Dashboard erkennt das so:

1. an der Zeile `server listening on port …` in `server.log` – seit **2.48.0** auch in den **stündlich rotierten** Dateien
   `server.log_JJJJ-MM-TT-HH.log`, wenn das Dashboard neu startet (Update) und der Java-Server schon länger läuft;
2. sonst (seit **2.47.2**) am **LISTEN-Socket** in `/proc/net/tcp` bzw. `tcp6` – ohne Verbindung zum Server, seit 2.48.0 bei jeder
   Abfrage durch den Keep-Alive.

Bis 2.47.1 zählte nur die Zeile aus der *aktuellen* `server.log`. Startete das Dashboard (etwa nach einem Update) in einer Stunde, in der der
Java-Server nicht neu gestartet worden war, fehlte die Zeile: `/api/n8/health` meldete „FRN-Server active – nimmt keine Verbindungen an“,
und nach 3 Minuten startete der Keep-Alive einen gesunden Server neu – alle Stationen flogen raus. Meldet der Keep-Alive jetzt
*„kein LISTEN-Socket auf Port 10024“*, lauscht der Server wirklich nicht.

Die **Port-Prüfung** des Keep-Alive (Prüfart `listen`) fragt mit `ss -ltn` bzw. `/proc/net/tcp`, ob ein Socket lauscht, statt sich jede
Minute zu verbinden. Die Verbindung ohne FRN-Anmeldung hatte im Journal jede Minute *„Client behaviour not FRN protocol compliant
(no input)“* hinterlassen.

### Harmlose Meldungen von echten Fehlern trennen

<p align="center"><img src="../images/admin-journal-ruhig.png" alt="Journal frn-server mit ausgeblendeten harmlosen Zeilen" width="95%"></p>

Diese Zeilen des Java-Servers sind **kein Fehler** und werden nur gezählt:

| Zeile im Journal | Bedeutung |
|---|---|
| `WARN - Client behaviour not FRN protocol compliant (no input)!` | Verbindung ohne FRN-Anmeldung: Portscanner, Prüfungen von außen, ältere Keep-Alive-Prüfung |
| `ERROR - {Raum [Rufzeichen, Name]}: main loop, IOException msg='end of stream (i=0)'` | Die Station hat die Verbindung beendet (Client geschlossen, Internet weg) |
| `IOException msg='Connection reset…'`, `'Broken pipe'`, `'Socket closed'` | Verbindung von der Gegenseite zurückgesetzt bzw. schon geschlossen |

- **Admin → 📋 Protokoll**: Unter Journal und `server.log` blendet **„Harmlose Zeilen ausblenden“** (Standard: an) diese Zeilen aus; oben
  steht, wie viele es waren. API: `/api/admin/journal?unit=frn-server&quiet=1`, `/api/admin/frnlog?quiet=1`.
- **Befunde** (💥 Abstürze): Das Journal im Befund enthält nur noch die übrigen Zeilen, darunter *„Ausgeblendet (harmlos)“* mit der Anzahl.
  Die Muster stehen in `scripts/n8-admin.conf` (`N8_JOURNAL_NOISE`, „Unit|regulärer Ausdruck|Bezeichnung“) – so können alle N8-Systeme
  ihre eigenen harmlosen Zeilen eintragen.

<p align="center"><img src="../images/absturz-befund-ruhig.png" alt="Befund mit ausgeblendeten harmlosen Journal-Zeilen" width="95%"></p>

Dateien im Datenordner (`/var/lib/frnadn`): `keepalive.conf`, `keepalive.json`, `keepalive.log` (höchstens 400 Zeilen).
Eingerichtet wird der Timer von Installer, Update und `fix-perms`; `check-perms` prüft ihn mit.

```bash
systemctl status frnadn-keepalive.timer
sudo /opt/adn-frn-server/scripts/n8-admin.sh keepalive    # eine Runde von Hand
tail -f /var/lib/frnadn/keepalive.log
```


## 💥 Abstürze erkennen und aufklären

<img src="../images/admin-abstuerze.png" alt="System → Abstürze" width="49%"> <img src="../images/absturz-hinweis.png" alt="Hinweis nach der Anmeldung" width="49%">

Seit **ADN-FRN-Server 2.15.0** wird jedes unerwartete Ende festgehalten – in allen N8-Systemen gleich (N8 Kit 1.3). Überwacht werden
Dashboard (`frnadn.service`) und der Java-FRN-Server (`frn-server.service`).

| Ebene | Was festgehalten wird |
|---|---|
| **Absturz-Wächter** (systemd, als root) | Drop-in `/etc/systemd/system/<dienst>.d/n8-crashwatch-<id>.conf` mit `ExecStopPost=+… crash-hook`. Nach jedem nicht geplanten Ende: Art (Signal, Fehlercode, Watchdog, OOM, Zeitüberschreitung), letzte 200 Journal-Zeilen, Coredump-Kurzinfo, Python-Stack. systemd startet den Dienst sofort neu |
| **Python-Dienste** | faulthandler (`crash/fault-<dienst>.log`), Hänger-Wächter der Event-Loop (> 8 s, mit Stack und Teil), abgestürzte Tasks und Threads. Teile: FRN-Protokoll · Live-Daten · System Manager · FRN-Fehlerprotokoll · Statistik · Datenbank · Backup · Update-Prüfung · HTTPS · Anmeldung · Einstellungen & System · Webinterface. Zwei Teile bedeuten „wartet auf“, z. B. *Datenbank ← Live-Daten* |
| **Keep-Alive** | jeder Neustart durch den Keep-Alive (mit Grund); Dienste im Zustand `failed` werden mit `reset-failed` neu gestartet; Neustarts durch systemd ohne Absturz-Wächter werden erkannt; fehlt der Wächter, richtet der Keep-Alive ihn ein |

**Anzeigen:** ⚙️ Admin → 🖥️ System → **💥 Abstürze** (Liste mit Art, Teil, Ursache, vollständigem Protokoll, Zähler je Teil). Neue Befunde
erscheinen **nach der Anmeldung als Hinweisfenster** und als roter Zähler im Menü, bis sie als gelesen markiert sind.
Konsole: `sudo /opt/adn-frn-server/scripts/n8-admin.sh crashes`. Dateien: `crashes.jsonl` (letzte 300), `crash/<id>.log`, `crash/ack.json`, `crashwatch.json`.

**Bereinigen:** In jedem aufgeklappten Befund löscht **🗑 Diesen Befund löschen** ihn samt Protokoll, unten **🗑 Alle löschen**
(mit Rückfrage) alle – ist oben nach einem Dienst gefiltert, heißt der Knopf **🗑 Angezeigte löschen** und löscht nur diese.
Auf der Konsole: `sudo …/scripts/n8-admin.sh crashes-clear`. Die laufende Faulthandler-Datei (`crash/fault-*.log`) bleibt.

## 📋 Bei Problemen immer zuerst: das öffentliche FRN-Fehlerprotokoll

Der FRN-SystemManager von freeradionetwork.de schreibt **jede abgelehnte Anmeldung** von Servern und Clients in ein öffentliches
Fehlerprotokoll – auf freeradionetwork.de im Seitenmenü unter *Hilfe → Fehlerprotokoll*, direkt: <http://log.freeradionetwork.de:60080/error_log.php>.
Dort steht der Grund, den der Java-Server oft nur als Nummer oder gar nicht meldet, z. B. *wrong FRN password*, *multiple connections at the
same time with the same connection data are not permitted* oder *not listening on specified port*.

adn-frn-server nutzt es ab 2.12.0 selbst:

* **Admin → 📜 Logs → 📋 Öffentliches FRN-Fehlerprotokoll:** Einträge zu **dieser Server-Adresse**, dem **Rufzeichen des Betreibers** und zu
  **hier abgelehnten Stationen** (letzte Stunde) – gleiche Meldungen zusammengefasst („6× seit 09:58“), mit Erklärung und Abhilfe.
  **🔄 Neu laden** und **📋 Komplettes Fehlerprotokoll öffnen**.
* **Im Hintergrund (wie in N8 Crosslink):** **sofort nach einem Problem** des FRN-Servers (Ablehnung durch den SystemManager, Ende,
  Neustart – ein paar Sekunden später, höchstens einmal pro Minute), solange der SystemManager einen Fehler meldet alle 2 Minuten, sonst alle
  10 Minuten. Neue Gründe erscheinen als Ereignis im Log (`FRN error log: server frn.example.org:10024 – wrong FRN password …`), jede
  Meldung einmal. Nicht im eigenständigen Betrieb.
* **Mit Master & Backup** gehört auch die Adresse des Partners dazu – Probleme des anderen Servers (z. B. dasselbe FRN-Konto) sieht man
  auf beiden.
* **Auch direkt unter *Einstellungen → 🌐 SystemManager*** steht das Fehlerprotokoll (wie auf der FRN-Seite von N8 Crosslink), dazu im
  Fehlerkasten des Java-Servers ein Link dorthin.
* **„unknown owner“** (Server): Die Besitzer-E-Mail (`server_owner`, *Einstellungen → Operator*, leer = das FRN-Konto) ist beim
  SystemManager kein bekanntes FRN-Konto – die E-Mail eines bestehenden FRN-Kontos eintragen.

<p align="center"><img src="../images/admin-frn-errorlog.png" alt="Öffentliches FRN-Fehlerprotokoll" width="90%"></p>

| Meldung im Protokoll | Bedeutung / Lösung |
|---|---|
| `wrong FRN password` | Falsches FRN-Passwort – *📧 FRN-Passwort anfordern* und genau das zugeteilte Passwort mit derselben E-Mail eintragen |
| `multiple connections at the same time with the same connection data are not permitted` | Mit denselben Zugangsdaten ist schon eine Verbindung aktiv – zweite Instanz (alter Server, Test- oder Backup-Server mit demselben Konto) beenden; jeder Server braucht ein eigenes Konto |
| `not listening on specified port` | Der SystemManager erreicht `server_addr:Port` nicht – Portweiterleitung TCP, Firewall, Adresse |

Das Protokoll enthält nur die letzten etwa 100 Fehler des ganzen FRN-Netzes. Ist es nicht erreichbar (ausgehend Port 60080 gesperrt), steht
das in der Kachel.

## Fehlermeldungen des SystemManagers

Sie stehen im Admin-Portal oben unter *Settings* und im Log – den ausführlichen Grund liefert das [FRN-Fehlerprotokoll](#-bei-problemen-immer-zuerst-das-öffentliche-frn-fehlerprotokoll):

| Fehler | Bedeutung | Lösung |
|---|---|---|
| **−4** wrong credentials | E-Mail oder Passwort des FRN-Kontos falsch | Settings → SystemManager |
| **−5** not accessible | Der SystemManager erreicht den Server nicht | `server_addr` richtig? Portweiterleitung TCP 10024? Firewall? Test von außen: `nc -vz frn.example.org 10024` |
| **−6** version too old | FRN_Server.jar zu alt | Settings → Check for update |
| **−7** access denied | Zugang verweigert | beim Betreiber von freeradionetwork.de nachfragen |
| **−8** address occupied | Adresse und Port nutzt schon ein anderer Server | anderen Port wählen |
| **−9** same credentials online | Dieses FRN-Konto ist schon mit einem anderen Server online | anderen Server abmelden |

## Weitere Probleme

| Problem | Ursache / Lösung |
|---|---|
| **FRN server** mit rotem Punkt in der Statusleiste | Dienst gestoppt oder Fehler: Admin-Portal → Settings zeigt den Grund; Logs → *server.log* |
| Port belegt | `sudo ss -ltnp \| grep 10024` – läuft noch ein anderer FRN-Server? |
| Dashboard zeigt keine Stationen, obwohl Clients verbunden sind | `server_clients.log` fehlt? `sudo frnadn write-config` schreibt `log4j.xml` neu, danach FRN-Server neu starten |
| Änderungen wirken nicht | Der Java-Server liest `server.properties` nur beim Start: oben *Restart now* |
| Client meldet „wrong password“ | am SystemManager: Konto des Benutzers prüfen; stand-alone: *FRN accounts* |
| Dashboard zeigt „No superadmin yet“ | `sudo frnadn set-superadmin NAME` |
| Passwort vergessen | `sudo frnadn reset-password NAME` |
| Java fehlt nach Systemupdate | `sudo apt install default-jre-headless` |
| **Update jetzt installieren** ist grau oder meldet keine Updates | Update-Auslöser/sudo nicht eingerichtet oder fehlender Git-Stand: einmal `sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms` – alt: `cd /opt/adn-frn-server && sudo ./scripts/update.sh`, siehe [Updates](updates.md#wenn-etwas-nicht-klappt) |
| Update-Prüfung: „rate limit“ oder „not reachable“ | GitHub begrenzt anonyme Abfragen bzw. der Server erreicht github.com nicht – später prüfen, Netz und DNS testen |
| Link-Menü fehlt in der Kopfzeile | *Show the link menu* aus oder keine Links eingetragen: Admin → 🔗 Links |

## 🧹 Datenbank-Wartung (seit 2.44)

Die SQLite-Datenbank pflegt sich selbst – **einmal pro Woche**, standardmäßig in der Nacht auf **Sonntag um 04:00** (Ortszeit des Servers).
Das ist die Vorlage für alle N8-Systeme mit SQLite (Modul `frnadn/n8_dbmaint.py`, *N8 DB-Wartung*, nur Standardbibliothek) und
klappt genauso mit der **verschlüsselten Datenbank** (SQLCipher, [N8 DB-Crypt](sicherheit.md#-verschlüsselte-datenbank-n8-db-crypt-seit-234)):
VACUUM und ANALYZE laufen innerhalb der verschlüsselten Datei, der Schlüssel bleibt derselbe.

![Datenbank-Wartung unter Admin → System → Server & Daten](../images/datenbank-wartung.png)

| Schritt | Was passiert |
|---|---|
| 1. Aufräumen | Alte Durchgänge, Anmeldungen, Chat, Minutenwerte, abgelaufene Sitzungen und OAuth-Tokens sowie die Besucherstatistik des Portals werden nach den eingestellten Tagen gelöscht – in Stapeln zu 5000 Zeilen, damit die Live-Daten nie warten (das läuft außerdem jede Stunde) |
| 2. Prüfen | `PRAGMA quick_check`. Ist die Datenbank beschädigt, wird **nichts** verkleinert; der Fehler steht im Ergebnis, im Ereignisprotokoll und im Journal |
| 3. Verkleinern | Beim ersten Lauf wird die Datenbank einmal auf `auto_vacuum = INCREMENTAL` umgestellt (ein vollständiges `VACUUM`, nur wenn auf der Platte genug Platz für eine zweite Kopie ist). Danach gibt `PRAGMA incremental_vacuum` jede Woche den frei gewordenen Platz an die Festplatte zurück |
| 4. Optimieren | `ANALYZE` (mit `analysis_limit`, auch bei großen Tabellen schnell) und `PRAGMA optimize` – der Abfrageplaner kennt die aktuellen Datenmengen |
| 5. WAL-Checkpoint | `PRAGMA wal_checkpoint(TRUNCATE)` – alles aus der `-wal`-Datei in die Datenbank, die `-wal`-Datei wieder auf 0 Byte |

Zusätzlich bei **jedem Start**: Die `-wal`-Datei wird nach einem Checkpoint auf höchstens 64 MB gekürzt (`journal_size_limit`), statt auf
ihrer größten Größe stehen zu bleiben, und der Abfrageplaner prüft seine Statistik (`PRAGMA optimize=0x10002`).

War der Server zur geplanten Zeit aus, holt er die Wartung nach, sobald 8 Tage seit dem letzten Lauf vergangen sind.

**Einstellen** unter *Admin → ⚙️ Einstellungen → 🗄️ Daten* – an/aus, Wochentag und Stunde. Seit 2.54 wird die Einstellung
bei Master & Backup abgeglichen; gewartet wird trotzdem jede Datenbank auf ihrem eigenen Server.

![Einstellungen der Datenbank-Wartung](../images/datenbank-wartung-einstellungen.png)

**Von Hand:** *🧹 Jetzt optimieren* macht dieselben Schritte sofort. *🗜️ Vollständiges VACUUM* schreibt die Datenbank komplett neu
und defragmentiert sie – dabei wartet das Dashboard kurz (Sekunden bis Minuten, je nach Größe); deshalb mit Rückfrage. Beides steht
im Protokoll (`db_maintenance`). Über die API: `GET /api/admin/dbmaint`, `POST /api/admin/dbmaint/run` mit `{"vacuum": false}` (Header `X-N8: 1`).

## Sicherung

Am einfachsten im Dashboard: *Admin → System → 💾 Backup* – siehe [Backup & Wiederherstellen](adminbereich.md#-backup--wiederherstellen-nur-superadmin).
Dasselbe auf der Konsole (z. B. für einen Cronjob):

```bash
# Backup – Passwort aus der Umgebung oder interaktiv; landet in /var/lib/frnadn/backups/
sudo -u frnadn FRNADN_PASSWORD='…' /opt/adn-frn-server/.venv/bin/python -m frnadn backup
sudo -u frnadn /opt/adn-frn-server/.venv/bin/python -m frnadn backup /var/lib/frnadn/backups   # fragt nach dem Passwort

# Wiederherstellen – Dienste stoppen, einspielen, starten
sudo systemctl stop frnadn
sudo -u frnadn /opt/adn-frn-server/.venv/bin/python -m frnadn restore /pfad/frn-backup-….frnbak
sudo systemctl start frnadn && sudo systemctl restart frn-server
```

`restore` legt den alten Stand nach `/var/lib/frnadn/before-restore-<datum>/` und nennt den Ordner.

**Neuer Server aus einem Backup** – der Installer spielt es gleich mit ein:

```bash
echo 'Backup-Passwort' > /root/frn.pw && chmod 600 /root/frn.pw
sudo FRNADN_RESTORE=/root/frn-backup-….frnbak FRNADN_RESTORE_PASSWORD_FILE=/root/frn.pw ./scripts/install.sh
rm /root/frn.pw
```

Mit `FRNADN_BEHIND_PROXY=1` bleibt das eigene HTTPS dabei aus (für einen Reverse-Proxy wie nginx).
Sonst danach HTTPS unter *Admin → 🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS* neu einschalten (Zertifikate sind nicht im Backup) – oder das Ganze gleich

## Testen ohne Funk

```bash
python3 tools/sim_clients.py --port 10024 --stations 10 --minutes 5   # simulierte Stationen (nur stand-alone!)
FRNADN_DATA=/tmp/demo python3 tools/seed_demo.py --days 60           # erfundene Statistik – nie auf einem echten Server
FRN_TEST_JAR=/opt/frn-server/FRN_Server.jar python3 -m pytest tests  # Tests, auch gegen den echten Java-Server
```

Zum Ausprobieren ohne systemd: `FRNADN_DATA=/tmp/test FRNADN_FRN_DIRECT=1 FRNADN_PORT=8080 python3 -m frnadn` – frn_adn startet den Java-Server dann selbst.

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
