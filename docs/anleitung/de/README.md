<!-- n8logo -->
<p align="center"><img src="../../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 📘 ADN-FRN-Server – Schritt für Schritt

<sub>Sprache: **🇩🇪 Deutsch** · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

Der ADN-FRN-Server ist ein FreeRadioNetwork-Server mit Dashboard, Adminbereich, News-Portal und Mailserver. Diese Anleitung führt durch die ersten Schritte.

> 💡 Die gelben Ziffern im Bild gehören zu den Ziffern im Text.

## Inhalt

1. [Installieren](#1-installieren)
2. [Anmelden](#2-anmelden)
3. [Sprache wählen](#3-sprache-wählen)
4. [FRN-Server einrichten](#4-frn-server-einrichten)
5. [Räume anlegen](#5-räume-anlegen)
6. [Eigene Domain mit HTTPS](#6-eigene-domain-mit-https)
7. [Benutzer anlegen](#7-benutzer-anlegen)
8. [Aktualisieren](#8-aktualisieren)
9. [Sichern](#9-sichern)
10. [Rollen und N8-Client erkennen](#10-rollen-und-n8-client-erkennen)

## 1. Installieren

Auf einem Debian- oder Ubuntu-Server als Benutzer mit sudo-Rechten:

```bash
git clone https://github.com/dhartmann1979/adn-frn-server
cd adn-frn-server
sudo ./scripts/install.sh
```

Der Installer richtet Java, den FRN-Server, das Dashboard, die Dienste und die Rechte ein und fragt nach dem Superadmin. Danach ist das Dashboard unter `http://<server>:8080` erreichbar.

## 2. Anmelden

<p align="center"><img src="../img/de/login.webp" alt="Anmelden" width="70%"></p>

Oben rechts auf **🔐 Anmelden** klicken. Im Anmeldefenster ① Benutzername und Passwort eingeben; 👁 zeigt das Passwort, „Angemeldet bleiben“ spart die Anmeldung beim nächsten Mal. Nach fünf falschen Versuchen ist der Name für 15 Minuten gesperrt. Angemeldet erscheinen Avatar und Name ▾ mit Konto, Adminbereich und Abmelden.

## 3. Sprache wählen

<p align="center"><img src="../img/de/lang.webp" alt="Sprache wählen" width="70%"></p>

Oben rechts öffnet **🌐 DE ▾** ① das Sprachmenü ② mit neun Sprachen. Die Wahl gilt sofort und für alle N8-Oberflächen auf diesem Server. Beim ersten Besuch gilt die Sprache des Browsers.

## 4. FRN-Server einrichten

<p align="center"><img src="../img/de/frn.webp" alt="FRN-Server einrichten" width="100%"></p>

Im Adminbereich unter **📡 Betrieb → ⚙️ Einstellungen → 🛰️ FRN-Server** ① stehen Adresse, Port und Zeitgrenzen des FRN-Servers ②. Unter **🌐 SystemManager** wählst du, ob der Server beim SystemManager angemeldet ist oder eigenständig läuft. Nach dem Speichern den FRN-Server neu starten.

## 5. Räume anlegen

<p align="center"><img src="../img/de/rooms.webp" alt="Räume anlegen" width="100%"></p>

Unter **🏠 Räume** ① legst du die Räume (Nets) an ②: Name, Emoji, Besitzer, wer senden darf und den Papagei-Echotest. Die Reihenfolge im Dashboard bestimmst du mit ▲ ▼. Der FRN-Server übernimmt Änderungen nach einem Neustart.

## 6. Eigene Domain mit HTTPS

<p align="center"><img src="../img/de/domains.webp" alt="Eigene Domain mit HTTPS" width="100%"></p>

Unter **🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS** ① trägst du eine Domain ein, die per DNS auf den Server zeigt, dazu eine E-Mail-Adresse für Let’s Encrypt ②. Das Zertifikat wird geholt und automatisch erneuert. Ports 80 und 443 müssen aus dem Internet erreichbar sein.

## 7. Benutzer anlegen

<p align="center"><img src="../img/de/users.webp" alt="Benutzer anlegen" width="100%"></p>

Unter **👥 Benutzer & Zugang → Benutzer** ① legst du weitere Konten an und vergibst die Rolle ②. Admins sehen IP-Adressen und ändern Einstellungen, Benutzer sehen nur das Dashboard. Unter **Sitzungen** beendest du Anmeldungen, das **Protokoll** zeigt jede Änderung.

## 8. Aktualisieren

<p align="center"><img src="../img/de/update.webp" alt="Aktualisieren" width="100%"></p>

Unter **🖥️ System → ⬆️ Update** ① siehst du die installierte Version und ob GitHub eine neuere hat ②. **⬆️ Update jetzt installieren** lädt sie, prüft danach die Weboberfläche und stellt bei einem Fehler automatisch die vorherige Version wieder her. Ein Passwort ist dafür nicht nötig.

## 9. Sichern

<p align="center"><img src="../img/de/backup.webp" alt="Sichern" width="100%"></p>

Unter **🖥️ System → 💾 Backup** ① erstellst du eine verschlüsselte Sicherung aller Daten ② und spielst sie bei Bedarf wieder ein – auch auf einem neuen Server. Bewahre das Passwort der Sicherung gut auf: ohne es lässt sie sich nicht öffnen.

## 10. Rollen und N8-Client erkennen

<p align="center"><img src="../../images/station-n8.png" alt="Stationsfenster mit Rolle und N8-Client" width="70%"></p>

In der Stationsliste von **🎙️ Live** steht vor dem Rufzeichen die Rolle: 👑 *Owner* (Besitzer des Servers), 👑 *Room owner* (Besitzer des Raums) oder 🛡️ *Admin*. Ein Klick auf die Station zeigt sie auch in der Detailansicht. Vergibt der Owner Admin-Rechte (z. B. im N8-Client unter *Verwalten*), erscheint 🛡️ sofort – die Station muss sich nicht neu anmelden. Stationen mit dem **N8-Client** (ab 1.22.0) tragen hinter dem Rufzeichen das N8-Abzeichen; die Detailansicht nennt Version, System und Betriebsart. Der Client meldet sich dafür selbst beim Portal – an der FRN-Anmeldung ändert sich nichts, einstellen musst du nichts.

**Fehlt das N8-Abzeichen?** (seit 2.47.1 / Client 1.23.1) Im N8-Client steht unter *Konto & Server → Am Server als N8-Client erkennbar sein*, was das Portal geantwortet hat. Läuft das Portal unter einer anderen Adresse als der FRN-Server, trägt man sie dort unter **N8-Portal-Adresse** ein. Als Admin siehst du abgelehnte Meldungen im Ereignisprotokoll und die letzten Meldungen unter `/api/admin/n8hello`.

---

📖 Ausführliche Beschreibung (Deutsch): [docs/de/installation.md](../../../docs/de/installation.md)

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
