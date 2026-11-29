<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# ⬆️ Updates

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Dashboard](dashboard.md) · [Admin-Portal](adminbereich.md) · [Konfiguration](konfiguration.md) · [Betrieb & Fehlersuche](betrieb.md) · **Updates**

Zwei Programme werden aktualisiert, jedes mit eigenem Knopf. **Nichts wird automatisch installiert** – das Dashboard prüft nur und zeigt an.

| | Quelle | Knopf |
|---|---|---|
| 🖥️ **Dashboard** (frn_adn) | GitHub: `dhartmann1979/adn-frn-server`, Branch `main` | **⬆️ Update jetzt installieren** (Kachel) bzw. **Jetzt aktualisieren** (Hinweis) |
| ☕ **Java-FRN-Server** | `freeradionetwork.de` (FRN_Server.zip) | **Upgrade Java now** |

<p align="center"><img src="../images/admin-updates.png" alt="Software-Updates im Admin-Portal" width="70%"></p>

Zu finden unter **⚙️ Admin → 🖥️ System → ⬆️ Update** (seit 2.14.0 ein eigener Eintrag im Baum-Menü; „Update jetzt“ braucht kein Passwort). Hinweis, Kachel und Fortschritt kommen aus dem **N8 Kit** und sehen in adn-frn-server, HBlink4-FreeRadioID, N8-HotSpot und N8 Crosslink gleich aus.

<p align="center"><img src="../images/update-banner.png" alt="Update-Hinweis unter der Statusleiste" width="90%"></p>

Gibt es ein neues Dashboard, sehen **angemeldete Admins** direkt unter der Statusleiste den Hinweis *Update verfügbar: v2.6.0 · … → v2.7.0 · …* mit **Was ist neu?** (Commit-Liste), **Jetzt aktualisieren**, **Details** (öffnet Admin → System → Update) und **Später** (blendet den Hinweis für diese Version einen Tag aus). Besucher ohne Anmeldung sehen ihn nie.

## Wie das Update läuft (N8 Admin)

Seit 2.13.0 läuft das Update wie in N8 Crosslink und den anderen N8schicht-Projekten über den Root-Helfer
**`scripts/n8-admin.sh`**. Das Programmverzeichnis gehört **root** und ist für den Dienst `frnadn` schreibgeschützt; nur die Daten
(`/var/lib/frnadn`) und der Ordner des Java-Servers gehören `frnadn`.

1. **⬆️ Update jetzt installieren** legt nur die Datei `/var/lib/frnadn/update.request` an.
2. Die systemd-Path-Unit `frnadn-update.path` sieht sie und startet `frnadn-update.service` als root:
   `n8-admin.sh update --auto`.
3. Der Helfer spult nur vor (nie über von Hand geänderte Dateien oder eigene Commits), **prüft die Systempakete und installiert
   fehlende nach** (seit 2.17.1: `certbot` für Let's Encrypt, Java, `python3-venv`, `python3-pip`, `curl`, `unzip`, `sudo`,
   `ca-certificates` – apt wartet höchstens 2 Minuten auf eine laufende Paketinstallation; klappt es nicht, steht der Befehl
   im Update-Protokoll), installiert die Python-Pakete, schreibt die
   Konfiguration des FRN-Servers, **prüft und korrigiert Berechtigungen und sudo**, startet **nur die Dienste neu, für die sich etwas
   geändert hat** (siehe unten) und ruft die Weboberfläche auf.
4. Antwortet sie nicht innerhalb von 90 Sekunden, setzt er auf den alten Stand zurück und startet erneut. Das Ergebnis steht unter
   *Letztes Update*, das Protokoll unter **📜 Update-Protokoll** (`/var/lib/frnadn/update.log`).

### ⚡ Nur geänderte Dienste starten neu (seit 2.39)

Ein Update startet nicht mehr pauschal alles neu. Der Helfer vergleicht für jeden Dienst den alten mit dem neuen Stand:

| Dienst | startet neu, wenn sich ändert … | sonst |
|---|---|---|
| **frnadn** (Dashboard, Portal, Webmail) | `frnadn/`, `static/`, `requirements.txt` oder seine systemd-Unit | läuft weiter |
| **frn-server** (Java-FRN-Server) | `FRN_Server.jar`, `server.properties`, `log4j.xml`, `acl/FRNPasswd.xml` (nach `frnadn write-config`) oder seine Unit | **läuft weiter – alle Stationen bleiben verbunden** |

- Doku, Tests, Skripte und Werkzeuge (`docs/`, `tests/`, `scripts/`, `tools/`, `*.md`) starten nichts neu.
- Ein Dienst, der nicht läuft (aber aktiviert ist), wird gestartet; die Weboberfläche immer, wenn sie steht.
- Im Update-Protokoll steht je Dienst „↻ Neustart frnadn.service – Programm geändert: frnadn/app.py“ oder „✔ frn-server.service unverändert –
  läuft weiter“.
- **Rollback:** Antwortet die Weboberfläche nicht, geht es zurück auf den alten Stand – und genau die Dienste, die eben neu gestartet
  wurden, starten mit dem alten Stand wieder.
- Vorab ansehen, was ein Update neu starten würde (ändert nichts):

```bash
sudo /opt/adn-frn-server/scripts/n8-admin.sh restart-plan
```

Das gilt in **allen N8schicht-Projekten** gleich (N8 Admin-Kit): Bei HBlink4-FreeRadioID bleibt der DMR-Server verbunden, wenn sich nur
das Dashboard ändert; beim N8 Hotspot bleiben MMDVMHost und DMRGateway offen; N8 Crosslink startet nicht neu, wenn sich am Programm nichts
geändert hat. Jedes Projekt beschreibt seine Dienste in `scripts/n8-admin.conf` (`N8_RESTART_PATHS`, `N8_RESTART_WATCH`).

Einmalig nach dem Update von 2.12 oder älter (dort gehörte das Programm noch dem Dienst):

```bash
sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms
```

Das richtet Besitzer und Rechte, die sudo-Freigaben und den Update-Auslöser ein. Danach geht alles im Adminbereich.

Fehlende Systempakete zeigt auch **Admin → System → 🔐 Berechtigungen & sudo** unter *📦 Programm* (z. B. „certbot fehlt – HTTPS
mit Let's Encrypt geht nicht“); **Korrigieren** installiert sie nach.

## Wann wird geprüft?

- 30 Sekunden nach dem Start des Dashboards,
- danach zu **jeder vollen Stunde**,
- und jederzeit mit **↻ Jetzt prüfen**.

Die Abfrage an GitHub braucht keinen Zugang (zwei Anfragen pro Prüfung). Das Ergebnis zeigt je Programm: installierte Version, neue Version, bei GitHub zusätzlich die Zahl der neuen Commits samt Liste und einen Vergleichslink.

<p align="center"><img src="../images/admin-updates.png" alt="System → Update" width="70%"></p>

Beim Öffnen von **Admin → System → Update** zeigt die Karte das letzte Ergebnis (höchstens 10 Minuten alt), damit GitHub nicht bei jedem
Klick gefragt wird – ohne Anmeldung erlaubt GitHub 60 Abfragen pro Stunde. **↻ Jetzt prüfen** fragt immer sofort neu, nach einem Upgrade
wird automatisch neu geprüft. Die Uhrzeit der letzten Prüfung steht unten in der Karte.

## Dashboard aktualisieren

### Im Admin-Portal

<p align="center">
  <img src="../images/update-dialog.png" alt="Update bestätigen" width="42%">
  <img src="../images/update-dialog-done.png" alt="Update läuft" width="42%">
</p>

1. **↻ Jetzt prüfen** – steht dort **Update verfügbar**, zeigt die Kachel unter *Was ist neu* die neuen Commits.
2. **⬆️ Update jetzt installieren** (oder **Jetzt aktualisieren** im Hinweis). Das Fenster zeigt die Neuerungen; **⬆️ Jetzt aktualisieren** startet.
3. Drei Schritte mit Fortschritt: **Update wird geladen und eingespielt** (genau der Stand, den du gesehen hast, per Fast-Forward, dazu geänderte Python-Pakete) → **Dienst startet neu** (erst der FRN-Server für einen frischen Live-Status, dann das Dashboard) → **Weboberfläche wird geprüft**. Danach lädt die Seite von selbst neu. Einstellungen, Benutzer und Datenbank bleiben unberührt.

**Automatisch zurück:** Antwortet die Weboberfläche nach dem Neustart nicht, setzt `n8-admin.sh` auf den alten Stand zurück (siehe oben).

Der Knopf ist grau, wenn das Upgrade so nicht möglich ist; die Kachel nennt den Grund (siehe unten).

### Auf der Konsole

```bash
cd /opt/adn-frn-server
sudo ./scripts/update.sh
```

`update.sh` ruft `scripts/n8-admin.sh update` auf – genau dasselbe wie der Knopf, mit Ausgabe auf der Konsole. Verbundene Stationen verbinden sich automatisch wieder.

## Java-FRN-Server aktualisieren

**Upgrade Java now** lädt `FRN_Server.zip` von freeradionetwork.de, ersetzt `FRN_Server.jar` (und `releasenotes.txt`) und startet den Java-Server neu. Alle Stationen verbinden sich danach selbst wieder. Dieselbe Prüfung gibt es auch unter **Settings → ⬆️ Check for update**.

## Wenn etwas nicht klappt

**„Im Programmverzeichnis wurden Dateien von Hand geändert – nichts aktualisiert“** mit lauter `D …`-Zeilen (Doku, LICENSE,
`.github`): Die Dateien **fehlen** nur (Installer bis 2.17.1 hat nicht alles kopiert). Ab 2.17.2 stellt das Update sie selbst wieder
her. Einmalig, um von einer älteren Version aus zu aktualisieren:

```bash
cd /opt/adn-frn-server && sudo git ls-files -z --deleted | sudo xargs -0 -r git checkout --
sudo ./scripts/n8-admin.sh update
```

Stehen dort `M …`-Zeilen, wurden Dateien wirklich geändert: mit `sudo git diff` ansehen, sichern, dann `sudo git checkout -- <datei>`.

| Anzeige | Ursache | Lösung |
|---|---|---|
| **Update jetzt installieren** ist grau, Hinweis „Run once as root …“ | Update-Auslöser oder sudo noch nicht eingerichtet | `sudo /opt/adn-frn-server/scripts/n8-admin.sh fix-perms` |
| **unknown state** · „No git checkout …“ | Das Dashboard wurde ohne `.git`-Ordner kopiert | neu von GitHub klonen oder den Stand von Hand einspielen und `update.sh` ausführen |
| **update available**, aber „own commits“ | Im Programmverzeichnis gibt es eigene Commits | von Hand aktualisieren: `git pull --rebase` oder neu klonen |
| Protokoll: „von Hand geänderte Dateien“ | Dateien im Programmverzeichnis wurden verändert | Änderungen sichern, `git -C /opt/adn-frn-server stash`, dann erneut |
| **check failed** · „rate limit“ | GitHub begrenzt anonyme Abfragen | später noch einmal prüfen |
| **check failed** · „not reachable“ | Der Server erreicht github.com nicht | Netz, DNS und Proxy prüfen |
| „The code is updated, but the Python packages are not …“ | `pip install` ist gescheitert (z. B. kein Netz) | `sudo ./scripts/update.sh` |
| Fortschritt endet mit „Der Dienst antwortet noch nicht“ | Dashboard startet nicht | 📜 Update-Protokoll ansehen, `sudo journalctl -u frnadn -n 80 --no-pager`; der Helfer setzt nach 90 s automatisch zurück |
| **Letztes Update: zurückgenommen** | Die neue Version kam nicht hoch, der alte Stand läuft wieder | Log ansehen (`journalctl -u frnadn`), Fehler melden; der Hinweis bietet das Update weiter an |


## Eigenes Repository oder anderer Branch

Wer eine eigene öffentliche Kopie pflegt, stellt Repository und Branch in der Unit `frnadn.service` per Umgebungsvariable ein:

```ini
Environment=FRNADN_GITHUB_REPO=meinname/adn-frn-server
Environment=FRNADN_GITHUB_BRANCH=main
```

Danach `sudo systemctl daemon-reload && sudo systemctl restart frnadn`. Das Upgrade holt immer vom konfigurierten `origin` des Verzeichnisses, nie von einer Adresse aus dem Browser.

## Versionen und Releases

Die Versionsnummer steht in `frnadn/__init__.py` (`__version__`), alle Änderungen stehen in [CHANGELOG.md](../../CHANGELOG.md),
die neueste Version oben (`## 2.3.0 – 2026-11-22`). Die Zählung folgt [Semantic Versioning](https://semver.org/lang/de/):
MAJOR für Änderungen, nach denen man etwas von Hand anpassen muss, MINOR für neue Funktionen, PATCH für Fehlerbehebungen.

Für eine neue Version: Abschnitt oben in `CHANGELOG.md` ausführlich schreiben, `__version__` erhöhen, committen und pushen.
Der Workflow `.github/workflows/release.yml` legt daraufhin auf GitHub den Tag `vX.Y.Z` und das Release mit genau dem Text aus
dem Changelog an. Wird der Text später verbessert, passt der Workflow das Release automatisch an.

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
