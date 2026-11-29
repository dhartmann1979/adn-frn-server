<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 📰 Portal-Seite (News)

[← Übersicht](../../readme.md) · [Installation](installation.md) · [Dashboard](dashboard.md) · [Admin-Portal](adminbereich.md) · **Portal-Seite** · [Konfiguration](konfiguration.md) · [Betrieb & Fehlersuche](betrieb.md)

Seit **2.24.0** hat der ADN-FRN-Server eine öffentliche **Portal-Seite mit News** der Betreiber – unter `/portal` und auf Wunsch
unter einer **eigenen Domain mit Let's-Encrypt-Zertifikat** (z. B. `news.auf-der-nachtschicht.de`).

Seit **2.34.0** ist die Portal-Seite die **Startseite**: `www.…` (und die Hauptdomain) zeigen das Portal, `frn.…` das Live-Dashboard,
und die News können **Bilder im Text** haben – siehe [🏠 Startseite](#-startseite-www--portal-frn--live) und
[🖼️ Bilder im Text](#️-bilder-im-text).

<p align="center"><img src="../images/portal-startseite.png" alt="Portal-Seite als Startseite" width="95%"></p>

## Was Besucher sehen

- **Kopfzeile wie im Dashboard** (Logo, Titel mit [Master]/[Backup]/[Standalone], 📰 News · 🎙️ Live · 📈 Statistik, Links-Menü, Sprachmenü 🌐 mit neun Sprachen, Anmelden)
  und die schmale Statuszeile (FRN-Server, online, wer sendet).
- **Begrüßung** mit Titel, Untertitel, Begrüßungstext und zwei Kennzahlen (jetzt online, Durchgänge heute).
- **News als Karten** über die ganze Breite: angeheftete News oben über die volle Breite, die übrigen gleich breit nebeneinander.
  Jede Karte mit Kategorie (ℹ️ Info · ⚠️ Wichtig · 🛠️ Technik · 📅 Termin · 📻 Netz & Räume), Datum, Autor, Symbol, Titel und Anreißer.
  Oben lässt sich nach Kategorie filtern, unten lädt **Ältere News** nach.
- **Artikel-Seite** `/news/<Nummer>` mit dem ganzen Text.
- **Widgets am Rand** (ab 2.33.0, siehe [🧩 Widgets](#-widgets-am-rand-live-daten-der-anderen-n8-systeme)): Zahlen von heute, Räume mit
  Stationen online (wer gerade sendet, blinkt magenta), *Verbinden* (FRN-Server, Betreiber, Webseite) **und die Live-Daten von
  HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot und N8 Gateway** – in der Reihenfolge, die die Admins wählen, links oder rechts.
  Räume und Zahlen nur, wenn das Dashboard öffentlich ist (oder man angemeldet ist); versteckte Räume nie.
- **RSS-Feed** `/portal/rss.xml` mit den letzten 30 veröffentlichten News.
- Auf dem Handy eine Spalte. Die Seite lädt alle 30 s neu.

<p align="center"><img src="../images/portal-artikel.png" alt="Artikel" width="62%"> <img src="../images/portal-mobile.png" alt="Portal auf dem Handy" width="26%"></p>

Im Dashboard steht der Menüpunkt **📰 News** vorne in der Kopfzeile, sobald die Portal-Seite an ist.

## Nur Admins sind Autoren

Für Admins steht oben in der Kopfzeile **✍️ Autorensystem** (seit 2.41, siehe [✍️ Autorensystem-Zentrale](#️-autorensystem-zentrale-mit-besucherstatistik-seit-241)) mit 📊 Übersicht, 📝 News, 🗂️ Galerie, ⬇️ Downloads, ⚙️ Portal-Seite, 🧩 Widgets und 🤖 Claude & MCP.

- **Nur Admins** (Rolle *Admin* oder *Superadmin*) schreiben, bearbeiten, veröffentlichen, zurückziehen und löschen News.
  Benutzer mit Rolle *User* und Besucher lesen nur – der Server lehnt alles andere ab (403).
- Jede Änderung steht im **📜 Protokoll** (*news_saved*, *news_published*, *news_unpublished*, *news_deleted*).
- **Entwürfe** sieht man nur im Admin-Portal. Veröffentlichen setzt das Datum; Zurückziehen nimmt die News von der Seite.

<p align="center"><img src="../images/admin-news.png" alt="Admin → Portal → News" width="95%"></p>

### Schreiben

**＋ Neue News** bzw. **✏️ Bearbeiten** öffnet den Editor: Symbol (Emoji), Titel, Kategorie, **🖼️ Themenbild** (seit 2.28: JPEG, PNG oder WebP, wird im Browser auf höchstens 1600 px verkleinert, mit Bildbeschreibung für Screenreader – oben auf der Karte, bei angehefteten News links daneben, im Artikel als breites Titelbild), Anreißer (kurz, steht auf der Karte), Text
und links daneben die **Vorschau**. *📌 Oben anheften* und *🚀 Veröffentlicht*; **💾 Als Entwurf speichern** oder
**🚀 Speichern & veröffentlichen**.

<p align="center"><img src="../images/admin-news-editor.png" alt="News-Editor mit Vorschau" width="90%"></p>

#### ✍️ N8 Editor – schreiben wie in Word (seit 2.38)

Seit **2.38.0** schreibst du den Text direkt formatiert – dieselbe Werkzeugleiste wie beim Mail-Schreiben im Webmail:

<p align="center"><img src="../images/portal-editor.png" alt="News-Editor mit N8 Editor und Bildleiste" width="90%"></p>

- **Schriftart** (Arial, Georgia, Verdana, Courier, …) und **Größe** (10–36 px) · **Fett** · *Kursiv* · Unterstrichen · ~~Durchgestrichen~~ ·
  Textfarbe · Hervorheben · **linksbündig · zentriert · rechtsbündig · Blocksatz** · Liste · nummerierte Liste · Einzug · Zitat ·
  Überschrift · Link · Bild · Linie · Formatierung entfernen · Rückgängig/Wiederholen. Tastenkürzel Strg+B/I/U/Z/Y.
- **Bilder** über 🖼️, durch **Hineinziehen** oder **Einfügen mit Strg+V** (z. B. ein Screenshot) – sie werden im Browser verkleinert
  und wie bisher in SQLite gespeichert (`news_images`).
- **Bilder frei skalieren und platzieren:** Ein Klick aufs Bild zeigt die **Bildleiste** und einen **Anfasser** unten rechts zum Ziehen.
  - **Breite** 5–100 % (Schieberegler, Anfasser oder 25/50/75/100 %)
  - **Abstand zum Text** 0–48 px
  - **Lage**: ◧ links, Text rechts daneben · ◨ rechts, Text links daneben · ⬒ eigene Zeile links · ▣ eigene Zeile zentriert ·
    ⬓ eigene Zeile rechts (Text darüber und darunter) · ¶ in der Textzeile · 🗑 entfernen
- **Rechtsklick** im Text: Ausschneiden, Kopieren, Einfügen, Fett/Kursiv/…, Schriftart, Größe, Ausrichtung, **Bild** (Größe, Lage),
  Link, Formatierung entfernen, Alles auswählen.

<p align="center"><img src="../images/editor-rechtsklick.png" alt="Rechtsklickmenü im Editor" width="80%"></p>

**Sicherheit:** Der Server lässt nur eine feste Liste von Auszeichnungen und Stil-Angaben durch (`frnadn/htmlsafe.py`) – Skripte,
Ereignis-Attribute, fremde Bildquellen, `javascript:`-Links, Formulare und Rahmen werden beim Speichern entfernt. Bilder im Text
müssen von diesem Server stammen (`/api/portal/images/<Nummer>`). Grenze: 300 kB HTML (ohne die Bilder).

**Ältere News** (Markdown, bis 2.37) werden weiter unverändert angezeigt. Beim Öffnen im Editor werden sie umgewandelt und beim
Speichern als HTML abgelegt. Die Markdown-Regeln unten gelten weiter für den **Begrüßungstext** der Portal-Seite.

#### 🗂️ Galerie: Bilder, Icons und Logos (seit 2.39)

<p align="center"><img src="../images/admin-galerie.png" alt="Admin → Portal → Galerie" width="95%"></p>

**📰 Portal → 🗂️ Galerie** sammelt alles, was in News wiederkehrt – Bilder, Icons und Logos – und enthält von Anfang an das
**N8schicht-Logo-Set** (siehe unten).

- **Hochladen:** 📤 Hochladen (mehrere auf einmal), Dateien **hineinziehen** oder ein Bild **einfügen (Strg+V)**. Vorher die **Art** wählen:
  🖼️ Bild · ✳️ Icon · 🏷️ Logo. Erlaubt: JPEG, PNG, WebP, GIF und **SVG**, höchstens 2 MB; Fotos werden im Browser auf höchstens 1600 px
  verkleinert, SVG bleibt, wie es ist.
- **SVG wird geprüft:** keine Skripte, keine `on…`-Attribute, keine externen Verweise (`href`, `url(…)`), kein `foreignObject`, keine
  Entities. Ausgeliefert wird jede Datei mit `Content-Security-Policy: … sandbox` – auch direkt geöffnet läuft nichts.
- **Filter** Alle · Logos · Icons · Bilder mit Anzahl, **Suche** nach Name oder System.
- Je Eintrag (Maus drüber oder **Rechtsklick**): 🔍 Anzeigen, 📋 Adresse kopieren, ⬇️ Herunterladen, ✏️ Umbenennen (Name, Art), 🗑️ Entfernen.
- **Entfernen:** Hochgeladenes wird gelöscht. Logos des Sets werden nur **ausgeblendet** – **♻️ Logo-Set wiederherstellen** holt sie zurück.
- Jede Datei hat eine feste Adresse `/api/portal/media/<Nummer>` – öffentlich, damit News sie zeigen können. Gespeichert in SQLite
  (Tabelle `media`); mit **Master & Backup** geht die Galerie beim Abgleich mit aufs Backup, im 💾 Backup ist sie ohnehin.
- Protokoll: `gallery_added`, `gallery_removed`, `gallery_restored`.

<p align="center"><img src="../images/admin-galerie-logos.png" alt="Galerie, Filter Logos" width="95%"></p>

**In der News:** Im Editor **🗂️ Aus der Galerie wählen** (Werkzeugleiste oder Rechtsklick) – eine Auswahl öffnet sich über dem Editor,
mit Filter, Suche und Hochladen; ein Klick fügt das Bild an der Cursor-Stelle ein. Danach wie jedes Bild frei skalieren und platzieren.
Auch das **Themenbild** kann aus der Galerie kommen (*🗂️ Aus der Galerie* neben *Bild wählen*; SVG-Logos werden dafür in ein Bild umgewandelt).

<p align="center"><img src="../images/editor-galerie-auswahl.png" alt="Aus der Galerie wählen" width="48%"> <img src="../images/editor-galerie-logo.png" alt="Logo in der News" width="48%"></p>

Im **Webmail** können Admins ebenfalls aus der Galerie einfügen – dort als PNG, weil Mailprogramme kein SVG zeigen.

#### 🌙 Das N8schicht-Logo-Set

<p align="center"><img src="../images/n8-logo-set.png" alt="N8schicht-Logo-Set" width="95%"></p>

Ein einheitliches Set für alle N8schicht-Projekte – Nachthimmel, Mondsichel, Antenne, „N8“, Symbol und farbige Pille:
**Die N8schicht, ADN-FRN-Server (FRN), HBlink4 DMR, N8 Crosslink, N8 Hotspot, N8 Gateway, N8 Mail, N8 Portal, N8 Client,
N8 WalkiTalki, N8 APRS, N8 Statistik**. Je System:

| Datei | Größe | wofür |
|---|---|---|
| `<system>.svg` / `.png` | 512 × 512 | App-Icon, Favicon, Kachel |
| `<system>-logo.svg` / `.png` | 1200 × 360 | breites Logo für News-Köpfe, Doku, soziale Netze |
| `<system>-symbol.svg` | 160 × 170 | nur das Symbol, ohne Hintergrund |
| `<system>-mini.svg` | 128 × 128 | Mini-Badge für Link-Listen, bis 16 px lesbar |

Die Dateien liegen unter `static/n8logos/` (auch direkt unter `https://<domain>/static/n8logos/…`), dazu `set.json` mit Titeln und
Untertiteln. Erzeugt werden sie mit `python3 tools/n8logos/make.py` (PNG mit `rsvg-convert`); dieselben SVGs liegen in HBlink4-FreeRadioID,
N8 Crosslink und N8 Hotspot – die Link-Listen über Kreuz nutzen sie. In der Galerie sind alle SVG-Varianten (48 Einträge) von Anfang an da.

**Seit 2.42 überall im Einsatz** – in allen N8schicht-Projekten gleich, erzeugt mit `tools/n8logos/brand.py`:
- **Anwendungen:** Favicon, Apple-Touch-Icon, App-Icons 192/512 und `site.webmanifest` jeder Weboberfläche kommen aus dem Set
  (`brand.py icons <set> <system> <ziel>`; 16/32 px aus dem Mini-Badge, ab 180 px das volle Icon).
- **Handbücher, Doku und Anleitungen:** oben auf jeder Seite das breite Logo des Systems, unten die Leiste *Teil der N8schicht-Familie*
  mit den Mini-Badges aller Projekte (verlinkt) – in allen neun Sprachen der Anleitungen (`brand.py docs …`, wiederholbar, zwischen
  `<!-- n8logo -->` / `

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
