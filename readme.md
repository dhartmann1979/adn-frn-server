<p align="center">
  <img src="docs/images/adn-banner.png" alt="ADN FRN Server – Dashboard und Admin-Portal für den Java-FreeRadioNetwork-Server" width="100%">
</p>

<p align="center">
  <b>Dashboard · Admin-Portal · Updates</b> für den Java-Server des <a href="https://freeradionetwork.de/">FreeRadioNetwork</a><br>
  Gestaltet wie <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID">HBlink4-FreeRadioID</a> – zum Nachbauen für den eigenen FRN-Server.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img alt="Version" src="https://img.shields.io/badge/Version-2.5.0-4f8cff"></a>
  <a href="CHANGELOG.md"><img alt="Änderungen" src="https://img.shields.io/badge/Änderungen-CHANGELOG-7c5cff"></a>
  <a href="LICENSE"><img alt="Lizenz" src="https://img.shields.io/badge/Lizenz-GPLv3-30d158"></a>
</p>

<p align="center">
  <a href="#schnellstart">Schnellstart</a> ·
  🌍 <a href="docs/anleitung/README.md"><b>Schritt für Schritt</b> (9 Sprachen)</a> · 
  <a href="docs/de/installation.md">Installation</a> ·
  <a href="docs/de/dashboard.md">Dashboard</a> ·
  <a href="docs/de/adminbereich.md">Admin-Portal</a> ·
  <a href="docs/de/portal.md">Portal-Seite</a> ·
  <a href="docs/de/software.md">📦 N8-Software</a> ·
  <a href="docs/de/email.md">E-Mail</a> ·
  <a href="docs/de/master-backup.md">Master &amp; Backup</a> ·
  <a href="docs/de/updates.md">Updates</a> ·
  <a href="docs/de/anleitungen.md">Anleitungen</a> ·
  <a href="docs/de/konfiguration.md">Konfiguration</a> ·
  <a href="docs/de/betrieb.md">Betrieb &amp; Fehlersuche</a> ·
  <a href="docs/de/sicherheit.md">Sicherheit</a> ·
  <a href="CHANGELOG.md">Änderungen</a>
</p>

---

## Was ist das?

ADN FRN Server ist eine **frische Oberfläche für den Java-FRN-Server** von freeradionetwork.de (FRN_Server.jar). Der Java-Server bleibt, wie er ist; frn_adn liest seine Logdateien, zeigt live, wer gerade spricht, und ersetzt das Bearbeiten von `server.properties` durch ein Admin-Portal im Browser.

| | |
|---|---|
| 🎙️ **Live-Dashboard** | Aufgebaut wie die Startseite von DMR Die N8schicht: oben ein Kasten über die ganze Breite mit dem **📟 Funkdisplay** (wie die Mini-Ansicht des N8-Clients auf PoC-Geräten – wer spricht, steht nur dort) und den Tageskacheln, darüber **eine Raum-Leiste**, die alle Bereiche auf einen Raum umschaltet, darunter Last heard und Räume nebeneinander in gleicher Höhe – am Desktop ohne Scrollen. Stationslisten sortiert (Crosslinks, Admins, QRV, QRL; PC Only zuletzt). Comings & goings im Statistik-Tab. Für Smartphone und Desktop gebaut, Änderungen kommen per WebSocket sofort. |
| 📡 **Avatar = Client-Software** | Jede Station zeigt, woher sie kommt: DMR, Zello, SvxLink, EchoLink, AllStar, YSF, D-STAR, M17, TeamSpeak, Crosslink, Funk-Gateway, PC. 👑 Owner und 🛡️ Admin stehen direkt vor dem Rufzeichen. Eigene Bilder je Art hochladbar. |
| 📈 **Statistik** | Sprechzeit und Durchgänge je Raum und Station, heute bis ein Jahr, Aktivität nach Wochentag und Uhrzeit, Spitzenwert der Stationen online. |
| 📇 **Stationen** | Alle gehörten Stationen mit Suche, Avatar, Land und Ort; Detailansicht je Station mit Rolle (👑 Owner, 👑 Raum-Owner, 🛡️ Admin). |
| 🌙 **N8-Client erkennen** | Stationen mit dem N8-Client melden sich ohne Änderung am FRN-Protokoll beim Portal (`/api/n8/hello`, 🔒 nur über HTTPS, geprüft gegen Rufzeichen, Login-ID, Raum und Adresse) – N8-Abzeichen mit Version und System in Live-Liste, Detailansicht und Stationsverzeichnis; der Client bekommt dafür die Rollen aller Stationen im Raum. |
| ⚙️ **Admin-Portal statt Config-Dateien** | Alle Einstellungen, Räume und FRN-Konten liegen in SQLite; frn_adn schreibt daraus `server.properties`. Server starten, stoppen und neu starten per Knopf. |
| 👥 **Benutzer & Rechte** | Superadmin, Admins und Benutzer. **E-Mail- und IP-Adressen der Stationen sehen nur Admins.** Dazu **🔑 Sitzungen** (abmelden) und ein **📜 Protokoll** aller Änderungen – gleiche Ansicht wie in HBlink4 und allen N8-Systemen. |
| 🧩 **Dienste & Berechtigungen** | Dienste schlank aktivieren, deaktivieren, starten, stoppen, neu starten; Berechtigungsprüfer mit Korrektur und sudo-Einrichtung (`scripts/n8-admin.sh`) – wie in N8 Crosslink |
| 🧭 **Ein Menü + Statusleiste** | Kopfzeile mit Logo, Reitern, Links und Login ganz rechts (ohne Aufklappmenü, **⚙️ Admin** nach dem Login als Menüpunkt); darunter eine schmale Statusleiste für Live-Daten, FRN-Server, Stationen online und On air |
| ⚖️ **Impressum & Datenschutz** | `/impressum` und `/datenschutz` auf jeder Domain, in jeder Fußzeile verlinkt; im Adminpanel unter 🎨 Darstellung pflegbar (Vorlage oder eigener Text), Hinweisbalken solange nicht bestätigt – [Anleitung](docs/de/impressum-datenschutz.md) |
| 🔗 **Link-Menü** | Eigene Links (Webseite, Chat, Kontakt …) als Aufklapp-Menü oder Knopfreihe in der Kopfzeile, mit den **Favicons der verlinkten Seiten** (in SQLite zwischengespeichert), „neuer Tab“, Reihenfolge und Schnellstart-Knöpfen – wie bei HBlink4-FreeRadioID. |
| ⬆️ **Updates mit Vorschau** | Zu jeder vollen Stunde und auf Knopfdruck: neue Commits für das Dashboard (GitHub) und neue Versionen des Java-Servers. Zwei getrennte Knöpfe, nie automatisch. |
| 🎨 **Eigenes Aussehen** | N8 Theme wie bei HBlink4-FreeRadioID und N8-Hotspot: 7 Profile inkl. hellem *Daylight*, jede Farbe frei wählbar, dazu Dashboard-Logo, Site-Icon und Client-Logos. |
| 🔐 **Verschlüsselte Datenbank** | Seit 2.34: SQLite mit **SQLCipher** (AES-256). Neue Installationen verschlüsselt als Vorgabe, bestehende per **Assistent Schritt für Schritt** (Hinweisbalken nach dem Update) – mit einem **Salz**, das nur du kennst und das nirgends gespeichert wird. |
| 💾 **Backup & Wiederherstellen** | Alles in einer passwortverschlüsselten `.frnbak` – Datenbank, Branding, Konfiguration und Zugriffslisten des FRN-Servers. Einspielen per Knopf (mit Vorschau und automatischem Rückweg), per `frnadn restore` oder beim Installieren. Nur Superadmin. |
| 📥 **Import** | Eine alte `server.properties` nach der Neuinstallation übernehmen; nichts anderes wird kopiert. |
| 🔒 **HTTPS & Ports** | Let's-Encrypt-Zertifikat, automatisch geholt und erneuert – alles unter **🌐 Netz, Ports & Domains** (Ports, Domains & HTTPS), wie in allen N8-Systemen. |
| 🧭 **Geführte Installation** | `scripts/install.sh` fragt alles ab, richtet beide Dienste ein und prüft am Ende das Ergebnis. |

<p align="center">
  <img src="docs/images/header-desktop.png" alt="Kopfzeile mit Menü und Statusleiste" width="95%">
</p>

<p align="center">
  <img src="docs/images/live.png" alt="Live-Dashboard am Desktop" width="68%">
  &nbsp;
  <img src="docs/images/live-mobile.png" alt="Live-Dashboard am Smartphone" width="24%">
</p>

> Die Screenshots zeigen erfundene Demo-Daten.

## Schnellstart

Auf einem Debian-, Ubuntu- oder Raspberry-Pi-OS-Rechner, als root bzw. mit `sudo`:

```bash
git clone https://github.com/dhartmann1979/adn-frn-server.git
cd adn-frn-server
chmod +x scripts/install.sh scripts/update.sh
sudo ./scripts/install.sh
```

Jede Frage hat eine Vorgabe, die du mit Enter übernimmst. Danach öffnest du das Dashboard, meldest dich oben rechts an und stellst alles Weitere im **Admin-Portal** ein.

<p align="center">
  <img src="docs/images/install-1.png" alt="Geführte Installation" width="49%">
  <img src="docs/images/install-2.png" alt="Geführte Installation – Abschluss" width="49%">
</p>

Der Installer ist für eine **saubere Neuinstallation** gedacht und bricht ab, wenn er schon eine FRN-Datenbank, eine `server.properties` oder einen laufenden FRN-Dienst findet.


➡️ Ausführlich: **[Installation](docs/de/installation.md)** · 🌍 **[Schritt für Schritt (9 Sprachen)](docs/anleitung/README.md)**

## So sieht es aus

<table>
<tr>
<td width="50%"><img src="docs/images/webmail.png" alt="Webmail"><br><b>✉️ Webmail</b>: jeder Benutzer hat ein Postfach, HTML-Mails abgeschottet, SPF/DKIM/DMARC sichtbar.</td>
<td width="50%"><img src="docs/images/admin-dns-vorlagen.png" alt="DNS-Vorlagen"><br><b>🧾 DNS-Vorlagen</b> für MX, SPF, DKIM, DMARC, BIMI, MTA-STS mit Live-Prüfung.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/webmail-kalender.png" alt="Kalender"><br><b>📅 Kalender & 👤 Kontakte</b> (CalDAV/CardDAV) für Webmail, Thunderbird, Handy und Outlook – Einladungen Outlook-kompatibel.</td>
<td width="50%"><img src="docs/images/webmail-editor.png" alt="N8 Editor"><br><b>✍️ N8 Editor</b> im Webmail und Autorensystem: Schriften, Größen, Ausrichtung, Bilder frei skalieren und platzieren, Signaturen.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/admin-galerie.png" alt="Galerie"><br><b>🗂️ Galerie</b> im Autorensystem: Bilder, Icons und Logos für die News – mit dem N8schicht-Logo-Set.</td>
<td width="50%"><img src="docs/images/n8-logo-set.png" alt="N8schicht-Logo-Set"><br><b>🌙 N8schicht-Logo-Set</b>: Icon, Logo, Symbol und Mini-Badge für alle N8schicht-Systeme (<code>static/n8logos/</code>).</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/admin-mcp.png" alt="Claude & MCP"><br><b>🤖 Claude & MCP</b>: Claude schreibt Release-Artikel mit Changelog, Logo und Screenshots – als Entwurf, mit eigenen Tokens und Rechten.</td>
<td width="50%"><img src="docs/images/portal-release-artikel.png" alt="Release-Artikel"><br><b>🚀 Release-Artikel</b> auf der Portal-Seite – von Claude über MCP geschrieben.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/autorensystem.png" alt="Autorensystem"><br><b>✍️ Autorensystem-Zentrale</b> für Admins: News, Galerie, Downloads, Portal-Seite, Widgets und Claude an einem Ort – mit <b>Besucherstatistik für alle Domains und Subdomains</b> (www, frn, mail …: Besucher je Land und Bereich, Artikel, Verweildauer, gesamt) ohne Cookies.</td>
<td width="50%"><img src="docs/images/autorensystem-weltkarte.png" alt="Weltkarte"><br><b>🌍 Woher die Besucher kommen</b>: Weltkarte, Länder und Regionen aus einer lokalen GeoIP-Datenbank (DB-IP lite, monatlich).</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/autorensystem-downloads.png" alt="Downloads"><br><b>⬇️ Download-Center</b>: nach Projekt (ADN-FRN-Server, N8 Mail …) und Bereich (💾 Software, 📘 Handbuch …) sortiert, je Bereich die letzten 5 Versionen – als Link (Standard) oder Datei bis 50 MB mit SHA-256; Releases von Claude (MCP) sortieren sich selbst ein.</td>
<td width="50%"><img src="docs/images/portal-downloadcenter-projekt.png" alt="Download-Center auf der Portal-Seite"><br><b>⬇️ Download-Center auf der Portal-Seite</b>: Kasten am Rand, <code>/downloads</code> mit allen Projekten und <code>/downloads/&lt;projekt&gt;</code> – neueste Version vorn, ältere zum Aufklappen.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/software-uebersicht.png" alt="N8-Software"><br><b>📦 N8-Software</b> (seit 2.73): N8 Client, N8 Hotspot, N8 Gateway und N8 WalkiTalki mit bebilderter Schritt-für-Schritt-Anleitung je System – 🟠 DEB, 🔴 RPM, 🔵 Arch, 📦 TAR.GZ, Windows, macOS, Android – und Download-Knopf direkt zum passenden Paket.</td>
<td width="50%"><img src="docs/images/software-paketquelle-deb.png" alt="N8-Paketquelle"><br><b>🔁 N8-Paketquelle</b>: signierte Repositories für apt, dnf/zypper und pacman auf GitHub Pages – einmal einbinden, N8 Client und Image-Builder kommen mit den System-Updates. Dazu die <b>Image-Builder</b> von Hotspot und Gateway Schritt für Schritt.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/portal.png" alt="Portal-Seite"><br><b>📰 Portal-Seite</b>: News der Betreiber, eigene Domain mit Let's Encrypt, RSS – nur Admins sind Autoren. Am Rand 🧩 Widgets mit den Live-Daten von HBlink4, N8 Crosslink, N8 Hotspot und N8 Gateway.</td>
<td width="50%"><img src="docs/images/admin-news-editor.png" alt="News-Editor"><br><b>📝 News-Editor</b> mit Vorschau, Kategorien, Anheften, Entwurf/Veröffentlichen.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/links-menu.png" alt="Link-Menü"><br><b>🔗 Link-Menü</b>: eigene Links in der Kopfzeile, mit Symbol und Aufklapp-Liste.</td>
<td width="50%"><img src="docs/images/admin-links-siteicons.png" alt="Link-Editor mit Site-Icons"><br><b>Link-Editor</b> mit Site-Icon-Vorschau, Fallback-Emoji, Sortierung und SQLite-Cache.</td>
</tr>
<tr>
<td><img src="docs/images/admin-updates.png" alt="Update"><br><b>⬆️ Update</b>: Baum-Menü wie in allen N8-Systemen, Dashboard und Java-FRN-Server, Update-Protokoll.</td>
<td><img src="docs/images/admin-keepalive.png" alt="Keep-Alive"><br><b>💓 Keep-Alive</b>: prüft jede Minute Dashboard und FRN-Server, startet neu, Internet-Ausfall, Heartbeat.</td>
</tr>
<tr>
<td><img src="docs/images/admin-abstuerze.png" alt="Abstürze"><br><b>💥 Abstürze</b>: jeder Absturz mit Teil, Ursache und Protokoll, automatischer Neustart, Zähler je Teil.</td>
<td><img src="docs/images/absturz-hinweis.png" alt="Hinweis nach der Anmeldung"><br><b>Hinweis nach der Anmeldung</b>: neue Abstürze erscheinen sofort, bis sie als gelesen markiert sind.</td>
</tr>
<tr>
<td><img src="docs/images/rooms-avatars.png" alt="Räume mit Client-Avataren"><br><b>📡 Räume</b>: Avatar = Client-Software, 👑/🛡️ vor dem Rufzeichen.</td>
<td><img src="docs/images/admin-client-logos.png" alt="Client-Logos"><br><b>Client logos</b>: eingebaute Abzeichen, je Art durch ein eigenes Bild ersetzbar.</td>
</tr>
<tr>
<td><img src="docs/images/admin-theme.png" alt="Theme-Verwaltung"><br><b>🎨 Theme</b>: N8 Theme mit 7 Profilen (auch hell), jede Farbe frei wählbar, Dashboard-Logo, Site-Icon und Client-Logos.</td>
<td><img src="docs/images/theme-daylight.png" alt="Daylight"><br><b>☀️ Daylight</b>: das helle Profil.</td>
</tr>
<tr>
<td><img src="docs/images/links-bar.png" alt="Link-Leiste"><br><b>Knopfreihe</b>: dieselben Links als Leiste unter der Kopfzeile.</td>
<td><img src="docs/images/links-menu-mobile.png" alt="Link-Menü am Smartphone" width="60%"><br><b>Am Smartphone</b>: Kopfzeile in einer Zeile, Menü klappt unter dem Knopf auf.</td>
</tr>
<tr>
<td><img src="docs/images/stats-30d.png" alt="Statistik"><br><b>📈 Statistics</b>: Sprechzeit je Raum und Station, Verlauf, Spitzenwerte.</td>
<td><img src="docs/images/stations.png" alt="Stationen"><br><b>📇 Stations</b>: alle gehörten Stationen mit Suche und Filtern, Rolle und N8-Abzeichen.</td>
</tr>
<tr>
<td><img src="docs/images/admin-rooms.png" alt="Räume"><br><b>🏠 Rooms</b>: Räume net00 … net63 mit allen Parametern.</td>
<td><img src="docs/images/admin-settings.png" alt="Einstellungen"><br><b>⚙️ Settings</b>: Server, SystemManager, Operator, Dashboard und Daten.</td>
</tr>
<tr>
<td colspan="2"><img src="docs/images/admin-backup.png" alt="Backup und Wiederherstellen"><br><b>💾 Backup & ♻️ Wiederherstellen</b>: verschlüsselte <code>.frnbak</code> anlegen und herunterladen; ein Backup prüfen (Inhalt vorab sehen) und mit <code>RESTORE</code> einspielen.</td>
</tr>
</table>

## Dokumentation

| Anleitung | Inhalt |
|---|---|
| 📦 [Installation](docs/de/installation.md) | Voraussetzungen, geführte Installation, HTTPS, Router und Firewall, Aktualisieren, Deinstallieren |
| 🎙️ [Dashboard](docs/de/dashboard.md) | Kopfzeile und Menü, Link-Menü, Tabs Live / Statistics / Stations / Chat, Login |
| 🔐 [Sicherheit & N8 Kit](docs/de/sicherheit.md) | **Verschlüsselte Datenbank (SQLCipher) mit Assistent**, Sicherheits-Header, API-Doku aus, Reverse-Proxy (Caddy/nginx), neun Sprachen, Anmeldefenster, Updates mit Prüfung und Rollback |
| ✉️ [E-Mail](docs/de/email.md) | Postfach für jeden Benutzer (gleiches Passwort), eigene Mail-Domains, nur TLS mit Let's Encrypt, **Versand direkt (auch an Gmail, mit 🩺 Prüfung) oder über Upstream-Relay**, Empfang per MX, DKIM/DMARC/BIMI/MTA-STS mit DNS-Vorlagen, Webmail **N8 Mail in Outlook-Optik** (eigene App unter `/mail`), **🪟 N8M als eigener Web-Client wie Outlook im Web** (`/n8m`, `/owa` oder eigene Domain), **📂 Ordner wie bei Exchange** (oberste Ebene, Unterordner, Ziehen & Ablegen) mit **N8 Editor, Signaturen, Aliasen, 📅 Kalender & 👤 Kontakten (CalDAV/CardDAV, Outlook-Einladungen)**, **🔑 Postfach- und Kalenderfreigaben, 👥 freigegebenen Postfächern, Senden als / im Auftrag von** |
| 📰 [Portal-Seite](docs/de/portal.md) | **Startseite** (www → Portal, frn → Live), öffentliche News-Seite mit **Bildern im Text** und Galerien – nur Admins sind Autoren, Kategorien, Anheften, Entwürfe, RSS, eigene Domain mit Let's-Encrypt-Zertifikat; **🧩 Widgets am Rand** mit Live-Daten von HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot und N8 Gateway (verschlüsselt mit Sync-Schlüssel, in SQLite zwischengespeichert, Reihenfolge wählbar); **🗂️ Galerie** mit dem N8schicht-Logo-Set; **🤖 Claude & MCP** schreibt Release-Artikel (Entwurf, eigene Tokens) |
| 🔁 [Master & Backup](docs/de/master-backup.md) | Zweiter FRN-Server mit derselben Konfiguration: Abgleich jede volle Stunde und auf Knopfdruck, **verschlüsselt mit dem Sync-Schlüssel**, Wartungs-Übergabe von Hand, **verirrte Stationen zum Master zwingen** (per Knopf, automatisch oder direkt im Stationsfenster mit **MAIN / BACKUP**), **Updates beider Server** (Prüfen / Jetzt aktualisieren) aus einem Kasten, FRN-Passwort für beide Server, **Backup im Standby leitet FRN-Stationen an den Master weiter** (nur FRN-Port) |
| ⚖️ [Impressum & Datenschutz](docs/de/impressum-datenschutz.md) | Angaben des Betreibers pflegen, Vorlage der Datenschutzerklärung, Hinweisbalken |
| ⚙️ [Admin-Portal](docs/de/adminbereich.md) | Baum-Menü, Rollen, Settings, HTTPS, Rooms, ACL-Listen, FRN-Konten, Benutzer, Portal-Token, System, Theme, Updates, Links, Import, Logs |
| ⬆️ [Updates](docs/de/updates.md) | Dashboard und Java-Server aktualisieren, Fehlermeldungen und Lösungen |
| 🧭 [Anleitungen](docs/de/anleitungen.md) | Schritt für Schritt: Link-Menü einrichten, Dashboard aktualisieren, Logo und Farbe, Umzug, 2FA und Passkeys, App-Passwörter, Handy verloren, 2FA im Adminpanel verwalten, weitere Admins |
| 🧾 [Konfiguration](docs/de/konfiguration.md) | Was in den Dateien steht und was in SQLite, alle Einstellungen im Überblick, Räume |
| 🩺 [Betrieb & Fehlersuche](docs/de/betrieb.md) | **💥 Abstürze** mit Teil, Ursache und Protokoll (Hinweis nach der Anmeldung). **Bei Problemen zuerst das [öffentliche FRN-Fehlerprotokoll](http://log.freeradionetwork.de:60080/error_log.php)** (im Adminbereich unter Logs eingebaut), Dienste, Keep-Alive, SystemManager-Fehler, typische Probleme, Backup & Wiederherstellen, Testen ohne Funk |
| 🏷️ [Änderungen](CHANGELOG.md) | Was sich in welcher Version geändert hat |

## Aktualisieren

Am einfachsten im Admin-Portal: der Hinweis **Update verfügbar → Jetzt aktualisieren** unter der Statusleiste, oder **⚙️ Admin → 🖥️ System → ⬆️ Update → ⬆️ Update jetzt installieren** (ohne Passwort). Antwortet das Dashboard danach nicht, wird automatisch auf den alten Stand zurückgesetzt. Oder auf der Konsole:

```bash
cd /opt/adn-frn-server
sudo ./scripts/update.sh
```

Dashboard und FRN-Server starten danach neu; verbundene Stationen verbinden sich automatisch wieder. Datenbank, Benutzer und Einstellungen bleiben erhalten. Mehr dazu: **[Updates](docs/de/updates.md)**.

## Entwicklung

```bash
python3 -m venv venv && . venv/bin/activate
pip install -r requirements.txt pytest httpx2
python3 -m pytest -q                       # Tests (Dashboard, FRN-Protokoll, Import, Updates, Links)
FRNADN_DATA=/tmp/test FRNADN_FRN_DIRECT=1 FRNADN_PORT=8080 python3 -m frnadn
```

Die Oberfläche kommt ohne Build-Schritt und ohne externe Bibliotheken aus: `static/index.html`, `app.css`, `app.js` sowie `extras.css` / `extras.js` (Kopfzeile, Link-Liste, Update-Anzeige).

## Danksagung & Lizenz

- **FreeRadioNetwork** und der Java-FRN-Server: [freeradionetwork.de](https://freeradionetwork.de/) (Dirk Rasmussen). Dieses Projekt ist eine unabhängige Oberfläche dafür.
- Gestaltung und Bedienung: [HBlink4-FreeRadioID](https://github.com/dhartmann1979/HBlink4-FreeRadioID) – *DMR Die N8schicht*.
- Design und Logo: **Auf der NachtSchicht**.

Lizenz: GNU GPLv3, siehe [LICENSE](LICENSE). Support über die Issues dieses Repositorys.

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="docs/images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="docs/images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="docs/images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="docs/images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="docs/images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->

---

⚖️ [Impressum](IMPRESSUM.md)
