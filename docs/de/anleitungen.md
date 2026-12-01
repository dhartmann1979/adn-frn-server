<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 🧭 Anleitungen

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Dashboard](dashboard.md) · [Admin-Portal](adminbereich.md) · [Konfiguration](konfiguration.md) · [Betrieb & Fehlersuche](betrieb.md) · [Updates](updates.md) · **Anleitungen**

Kurze Schritt-für-Schritt-Anleitungen für die häufigsten Aufgaben.

## 🔗 Link-Menü einrichten

Eigene Links (Webseite, Chat-Gruppe, Kontakt …) erscheinen in der Kopfzeile, für alle sichtbar, auch ohne Login.

<p align="center"><img src="../images/links-menu.png" alt="Link-Menü in der Kopfzeile" width="70%"></p>

1. Als Admin anmelden → **⚙️ Admin → 🔗 Links**.
2. Auf **＋ Add link** klicken oder einen **Quick start**-Knopf (🌐 Website, 💬 Chat, ✉️ E-mail, 📇 Stations tab) wählen.
3. Je Link: Name, Adresse, Fallback-Emoji, **Site icon** und ob er in einem **neuen Tab** öffnet. Site-Icons werden in SQLite gecacht; wenn kein Icon verfügbar ist, bleibt das Emoji sichtbar. Mit **↑ / ↓** ändert sich die Reihenfolge, **×** entfernt den Eintrag.
4. Oben bei Bedarf **Menu button text** ändern und **Display** wählen:
   - *Button with drop-down menu* – ein Knopf „🔗 Links“, die Einträge klappen darunter auf.
   - *Row of buttons below the header* – alle Links als Knopfreihe unter der Kopfzeile.
5. **Save links**. Die Kopfzeile aktualisiert sich sofort. Mit **Save & refresh site icons** werden die Favicons zusätzlich neu abgerufen.

<p align="center"><img src="../images/admin-links-siteicons.png" alt="Link-Editor im Admin-Portal mit gecachten Site-Icons" width="85%"></p>

Erlaubte Adressen: `https://…`, `http://…`, `mailto:…`, `#stats` bzw. `#stations` (wechselt zu diesem Tab, ohne die Seite zu verlassen) und `/pfad` auf diesem Server. Alles andere – etwa `javascript:` – lehnt das Dashboard ab. Bis zu 20 Links sind möglich. Mit dem Schalter **Show the link menu** blendest du das Menü aus, ohne die Liste zu löschen.

Als Knopfreihe:

<p align="center"><img src="../images/links-bar.png" alt="Links als Knopfreihe" width="85%"></p>

Auf dem Smartphone klappt das Menü unter dem Knopf auf:

<p align="center"><img src="../images/links-menu-mobile.png" alt="Link-Menü am Smartphone" width="38%"></p>

## ⬆️ Dashboard aktualisieren

1. **⚙️ Admin → 🖥️ System → ⬆️ Updates → ↻ Jetzt prüfen** (oder der Hinweis *Update verfügbar* unter der Statusleiste).
2. Steht dort *Update verfügbar*: **⬆️ Update jetzt installieren** und im Fenster **Jetzt aktualisieren**.
3. Warten, bis sich die Seite neu lädt.

Ist der Knopf grau, steht der Grund auf der Karte. Meist hilft einmalig `sudo ./scripts/update.sh` – Einzelheiten und alle Meldungen: **[Updates](updates.md)**.

## 🎨 Theme, Logo und Site-Icon ändern

**⚙️ Admin → 🎨 Theme**: Farbschema wählen oder Akzent-, Hintergrund-, Karten- und Textfarbe individuell festlegen. Du kannst ein Dashboard-Logo als PNG und ein Site-Icon als PNG oder ICO hochladen (jeweils bis 2 MB). **Save theme & assets** speichert die Theme-Farben global in SQLite. Logo und Site-Icon liegen im Datenverzeichnis und überstehen Programmupdates. Über **Use default logo/site icon** setzt du ein Bild zurück.

<p align="center"><img src="../images/admin-theme.png" alt="Theme-Tab mit Farbschemata, Logo und Site-Icon" width="90%"></p>

## 📥 Umzug von einer alten FRN-Installation

Nach der frischen Installation: **⚙️ Admin → 📥 Import** und nur die alte `server.properties` auswählen. Übernommen werden die erkannten Einstellungen und Raumdefinitionen; Datenbank, JAR, ACL-Dateien und Passwort-XML nicht. Danach den Java-FRN-Server neu starten. Details: [Installation → Alte Konfiguration übernehmen](installation.md#alte-konfiguration-optional-übernehmen).

## 👑 Rollen und 🌙 N8-Client erkennen

Owner, Raum-Owner und Admins erkennst du in **🎙️ Live** am Abzeichen vor dem Rufzeichen (👑 bzw. 🛡️), Stationen mit dem
**N8-Client** am N8-Abzeichen dahinter. Ein Klick auf die Station zeigt beides in der Detailansicht – beim N8-Client mit Version,
System und Betriebsart, z. B. ein Gateway unter Linux:

<p align="center"><img src="../images/station-n8-gateway.png" alt="Detailansicht: N8-Client 1.22.0 · Linux · Gateway" width="55%"></p>

Einzurichten ist nichts: Die Rolle meldet der Java-FRN-Server bei der Anmeldung, der N8-Client (ab 1.22.0) meldet sich selbst
beim Portal (`POST /api/n8/hello`), ohne dass sich an der FRN-Anmeldung etwas ändert. Im N8-Client lässt sich das unter
*Konto & Server → Profile & Server → Am Server als N8-Client erkennbar sein* abschalten. Technik und Prüfungen:
[Dashboard → Rollen und N8-Client](dashboard.md#-rollen-und--n8-client-seit-246).

## 🛡️ Konto mit Zwei-Faktor-Anmeldung schützen

1. Oben rechts auf **Avatar ▾ → 🛡️ Sicherheit & Anmeldung**.
2. **📱 Authenticator-App → Einrichten.** Liegt die Anmeldung länger als 10 Minuten zurück, fragt das Fenster zuerst nach dem Passwort.
3. QR-Code mit der App scannen (Aegis, 2FAS, Google/Microsoft Authenticator, Bitwarden …), den 6-stelligen Code eingeben, **Einschalten**.
4. Die **10 Wiederherstellungscodes** kopieren oder als Datei sichern – sie erscheinen nur einmal. Andere Browser-Anmeldungen enden jetzt.
5. Ab sofort fragt die Anmeldung nach dem Passwort nach dem Code.

<p align="center"><img src="../images/sicherheit-totp-qr.png" alt="QR-Code scannen" width="45%"> <img src="../images/sicherheit-wiederherstellung.png" alt="Wiederherstellungscodes sichern" width="45%"></p>

## 🔑 Mit Passkey anmelden (ohne Passwort)

1. **🛡️ Sicherheit & Anmeldung → Passkeys & Sicherheitsschlüssel**, einen Namen eingeben („iPhone“, „YubiKey“), **➕ Hinzufügen**.
2. Der Browser fragt nach Fingerabdruck, Gesicht, PIN oder dem Schlüssel – bestätigen.
3. Beim nächsten Mal im Anmeldefenster **🔑 Mit Passkey anmelden** – oder einfach ins Feld *Benutzername* tippen und den
   vorgeschlagenen Passkey wählen. Name und Passwort braucht es dann nicht.

Passkeys gelten für die Domain (z. B. `example.org` mit `www.` und `mail.`) und gehen nur über HTTPS.

## 📨 Handy oder Mailprogramm mit App-Passwort einrichten

1. **🛡️ Sicherheit & Anmeldung → App-Passwörter**, Namen eingeben („iPhone Mail“), **➕ Erzeugen** (ggf. vorher mit dem Passwort bestätigen).
2. Das angezeigte Passwort `abcd-efgh-ijkl-mnop` im Mailprogramm als **Passwort** eintragen, Benutzername ist die Mailadresse.
   Server und Ports wie unter [E-Mail → Mailprogramme](email.md#-mailprogramme).
3. Gerät weg? Das App-Passwort in der Liste löschen – nur dieses Gerät verliert den Zugang.
4. Tipp: Mit eingeschalteter 2FA **Passwort für Mailprogramme sperren** – dann reicht ein gestohlenes Passwort nicht mehr fürs Postfach.

<p align="center"><img src="../images/sicherheit-bestaetigen.png" alt="Mit Passwort bestätigen" width="45%"> <img src="../images/sicherheit-app-passwort.png" alt="Neues App-Passwort" width="45%"></p>

## 📵 Handy verloren – was tun?

- **Selbst:** Mit einem **Wiederherstellungscode** (statt des App-Codes) oder einem **Passkey** anmelden, dann unter
  *Sicherheit & Anmeldung* die App aus- und neu einschalten, betroffene App-Passwörter und OAuth-Verbindungen löschen und unter
  *💻 Angemeldete Geräte* **Alle anderen abmelden**.
- **Kein Code mehr da:** Ein Admin öffnet *Admin → 👥 Benutzer & Zugang → 🛡️ 2FA & Anmeldung*, klickt beim Benutzer **Details** und dann **2FA zurücksetzen**. Das entfernt Faktoren, Passkeys,
  App-Passwörter und OAuth-Verbindungen und beendet alle Anmeldungen; danach reicht wieder das Passwort. Der Benutzer bekommt eine Sicherheits-Mail.

<p align="center"><img src="../images/admin-2fa-details.png" alt="Details mit 2FA zurücksetzen" width="70%"></p>

## 🛡️ Zwei-Faktor-Anmeldung für Admins vorschreiben

Ab Werk ist 2FA **freiwillig** (*Niemand*). Nur wenn du es willst:

1. *Admin → 🛡️ 2FA & Anmeldung → ⚙️ Regeln → Zwei-Faktor-Anmeldung Pflicht* auf **Admins** (oder **Alle**) stellen, **Speichern**.
   Die Seite sagt vorher, wie viele Benutzer noch keinen zweiten Faktor haben.
2. Wer noch keinen zweiten Faktor hat, sieht beim nächsten Öffnen zuerst *Sicherheit & Anmeldung* mit einem Hinweis. Der
   Adminbereich (bei *Alle* auch der Webmailer) öffnet sich erst danach.

<p align="center"><img src="../images/admin-2fa-pflicht.png" alt="Einstellung" width="60%"></p>

## 🛡️ 2FA der Benutzer im Adminpanel verwalten

1. *⚙️ Admin → 👥 Benutzer & Zugang → 🛡️ 2FA & Anmeldung* öffnen. Oben steht, wie viele Benutzer (und Admins) 2FA nutzen.
2. Mit den Filtern oben in der Tabelle eingrenzen, z. B. **Ohne 2FA** oder **Admins ohne 2FA** – oder nach Namen suchen.

<p align="center"><img src="../images/admin-2fa-filter.png" alt="Filter Ohne 2FA" width="80%"></p>

3. **Details** beim Benutzer zeigt Authenticator-App, Passkeys, Wiederherstellungscodes, App-Passwörter, OAuth-Verbindungen und Anmeldungen.
4. Typische Fälle:
   - *„Mein altes Handy hat noch ein App-Passwort“* → **Löschen** beim App-Passwort.
   - *„Ich habe mich zehnmal vertippt“* → **Sperre aufheben** (sonst geht es nach 15 Minuten von selbst wieder).
   - *„Ich war in einem fremden Browser angemeldet“* → **Überall abmelden**.
   - *„Handy und Schlüssel weg“* → **2FA zurücksetzen** und bestätigen.

Der Benutzer bekommt bei jedem Eingriff eine Sicherheits-Mail; im Abschnitt *📜 Letzte Ereignisse* steht, wer was gemacht hat.

## 🔐 Weiteren Admin anlegen

Nur der Superadmin: **⚙️ Admin → 👥 Benutzer & Zugang → 👥 Benutzer → ＋ Benutzer anlegen**, Rolle *Admin*. Passwörter haben mindestens 10 Zeichen. Rollen im Überblick: [Admin-Portal → Rollen](adminbereich.md#rollen).

## 🧪 Ausprobieren ohne Funkbetrieb

Mit erfundenen Stationen und Statistik (nie auf einem echten Server): [Betrieb & Fehlersuche → Testen ohne Funk](betrieb.md#testen-ohne-funk).

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
