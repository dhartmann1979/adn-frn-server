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
- **News-Übersicht mit Aufmacher und Raster** (neu gestaltet in 2.50, siehe [unten](#-news-übersicht-aufmacher-raster-und-ganze-bannerlogos-seit-250)):
  die neueste (oder angeheftete) Meldung groß oben, darunter **Weitere Meldungen** als gleichmäßiges Raster. Jede Karte mit Kategorie
  (ℹ️ Info · ⚠️ Wichtig · 🛠️ Technik · 📅 Termin · 📻 Netz & Räume), Datum, Autor, Lesezeit, Symbol, Titel und Anreißer.
  Oben lässt sich nach Kategorie filtern, unten lädt **Ältere News** nach.
- **Artikel-Seite** `/news/<Nummer>` mit dem ganzen Text.
- **Widgets am Rand** (ab 2.33.0, seit 2.59 live und im Funkdisplay-Look, siehe [🧩 Widgets](#-widgets-am-rand-live-daten-der-anderen-n8-systeme)):
  der Kasten **📻 FRN** (wer gerade spricht mit laufender Zeit, wer zuletzt gesprochen hat, Zahlen von heute, Grafik der letzten 24 Stunden,
  Räume, Adresse und Knopf **▶ Live-Ansicht**) **und die Live-Daten von HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot und N8 Gateway** –
  in der Reihenfolge, die die Admins wählen, links oder rechts. Änderungen kommen **sofort** (Push), ohne Flackern.
  Räume und Zahlen nur, wenn das Dashboard öffentlich ist (oder man angemeldet ist); versteckte Räume nie.
- **RSS-Feed** `/portal/rss.xml` mit den letzten 30 veröffentlichten News.
- Auf dem Handy eine Spalte. Die Seite lädt alle 30 s neu.

<p align="center"><img src="../images/portal-artikel.png" alt="Artikel" width="62%"> <img src="../images/portal-mobile.png" alt="Portal auf dem Handy" width="26%"></p>

Im Dashboard steht der Menüpunkt **📰 News** vorne in der Kopfzeile, sobald die Portal-Seite an ist.

### 📰 News-Übersicht: Aufmacher, Raster und ganze Bannerlogos (seit 2.50)

Die Übersicht ist klar gegliedert wie eine Nachrichtenseite:

1. **Aufmacher** – die neueste Meldung (oder eine angeheftete: dann *Top-Thema*) über die ganze Breite: großes Kopfbild, Kategorie und
   *Neu*-Marke auf dem Bild, großer Titel, Anreißer, darunter 📅 Datum · ✍️ Autor · ⏱️ Lesezeit und der Knopf **Weiterlesen**.
2. **Weitere Meldungen** mit Anzahl – ein gleichmäßiges Raster (zwei Spalten, auf breiten Bildschirmen drei, auf dem Handy eine).
   Jede Karte hat denselben Bildrahmen (2:1), Kategorie oben links auf dem Bild, Titel (höchstens drei Zeilen), Anreißer (höchstens drei
   Zeilen) und eine Fußzeile mit Datum, Autor und Lesezeit. News **ohne Bild** bekommen statt einer Lücke ihr Symbol auf der Farbe ihrer
   Kategorie – das Raster bleibt gleichmäßig.
3. Meldungen der letzten drei Tage tragen die Marke **Neu**.

**Bannerlogos werden nie mehr abgeschnitten.** Der Server kennt die echte Größe jedes Kopfbilds (er liest sie aus dem Bild selbst, ohne
Zusatzprogramm) und gibt sie mit (`image_w`, `image_h` in `/api/portal` und `/api/portal/news/<Nummer>`). Damit entscheidet die Seite:

| Bild | Aufmacher | Karte (2:1) | Artikel (Layout breit, Banner, 16:9) |
|---|---|---|---|
| **Breites Logo/Banner** (doppelt so breit wie hoch oder mehr, z. B. die N8schicht-Logos 1200 × 360) | ganz, in seiner eigenen Form | ganz, über die volle Breite, auf einer weichgezeichneten Kopie seiner selbst | ganz, in seiner eigenen Form |
| **Foto** | Rahmen 21:9, Ausschnitt wie eingestellt | füllt den Rahmen, Ausschnitt wie eingestellt | wie bisher |

Vorher (2.48) – die Logos waren links und rechts abgeschnitten:

<p align="center"><img src="../images/portal-uebersicht-vorher.png" alt="News-Übersicht vorher: Bannerlogos abgeschnitten" width="95%"></p>

Nachher (2.50) – Aufmacher, Raster, ganze Logos:

<p align="center"><img src="../images/portal-uebersicht-nachher.png" alt="News-Übersicht nachher" width="95%"></p>

<p align="center"><img src="../images/portal-artikel-banner-ganz.png" alt="Artikel mit ganzem Bannerlogo als Kopfbild" width="66%"> <img src="../images/portal-uebersicht-mobil.png" alt="News-Übersicht auf dem Handy" width="24%"></p>

Auf dem Handy rutscht die Kategorie-Leiste seitlich, statt die Seite breiter zu machen. Die Lesezeit (`read_min`) rechnet mit etwa
200 Wörtern pro Minute.

### 🗞️ Aufgebaut wie eine Tageszeitung (seit 2.67)

Die News-Übersicht ist eine ruhige **Zeitungsseite**:

- **Zeitungskopf**: oben das heutige Datum, der Name des Portals und die Zahl der Meldungen, darunter groß **Nachrichten** in
  Serifenschrift und die **Rubriken** (Alle · Info · Wichtig · Technik · Termin · Netz & Räume) als Leiste zwischen zwei Linien –
  ein Klick filtert.
- **Titelseite**: links der **Aufmacher** (zwei Drittel der Breite) mit **schlanker Grafik** (Rahmen 3:1, höchstens 220 px hoch –
  Bannerlogos bleiben ganz, auf einer weichgezeichneten Kopie), Rubrik, Schlagzeile, Anreißer und *Weiterlesen*; rechts, durch eine
  Spaltenlinie getrennt, **Kurz gemeldet** mit den nächsten drei Meldungen ohne Bild.
- **Weitere Meldungen** in **drei Spalten mit Spaltenlinien** – kleines Bild, Rubrik, Schlagzeile, kurzer Anreißer, Datum.
- **Archiv**: alles Weitere zweispaltig als Einzeiler (Datum · Rubrik · Titel); *Ältere News* lädt mehr dazu.
- Schlagzeilen in Serifenschrift, Rubriken als farbige Großbuchstaben, keine Symbole – wie im Druck.
- Auf dem Handy eine Spalte in derselben Reihenfolge.
- *News je Seite* steht jetzt auf **13** (1 Aufmacher + 3 Kurzmeldungen + 6 in Spalten + 3 im Archiv).
- **Schlankere Grafiken im Artikel**: Ein Kopfbild als Banner ist höchstens 240 px hoch, das Systemlogo oben in Release-News
  höchstens 220 px – nicht mehr über die volle Breite.

<p align="center"><img src="../images/portal-zeitung.png" alt="News-Übersicht als Tageszeitung" width="70%"> <img src="../images/portal-zeitung-mobil.png" alt="Zeitungsseite auf dem Handy" width="24%"></p>

<p align="center"><img src="../images/portal-artikel-logo-schlank.png" alt="Release-News mit schlankem Logo" width="80%"></p>

### 👁️ Ruhiger und übersichtlicher (seit 2.63)

Die Übersicht ist augenfreundlicher geworden – weniger Glanz, mehr Ordnung:

- **Ruhige Flächen** statt Glas und Leuchten: Karten und Liste haben einen festen, dunklen Grund mit feiner Linie. Titel stehen in
  gedämpftem Weiß, Texte in einem weichen Grau mit mehr Zeilenabstand (1,65) – auf hellem Thema entsprechend dunkel auf weiß.
- **Kategorie als kleines Etikett mit Farbpunkt** (Info blau, Wichtig orange, Technik blau, Termin violett, Netz & Räume grün) statt
  bunter Flächen. Die Metazeile ist reiner Text: *Datum · Autor · Lesezeit*.
- **Nichts springt mehr**: Karten heben sich beim Überfahren nur leicht ab, Bilder zoomen nicht.
- **Klare Gliederung in drei Stufen**: Aufmacher → **Weitere Meldungen** (vier Karten, Bildrahmen 12:5, Titel höchstens zwei Zeilen) →
  **Ältere News** als ruhige Liste mit kleinem Bild, Etikett, Datum, Titel und einer Zeile Anreißer. Unten lädt *Ältere News* weitere
  Einträge in diese Liste.
- Bannerlogos bleiben wie seit 2.50 immer ganz sichtbar.

<p align="center"><img src="../images/portal-uebersicht-ruhig.png" alt="News-Übersicht 2.63: Aufmacher, vier Karten, Liste der älteren News" width="70%"> <img src="../images/portal-uebersicht-ruhig-mobil.png" alt="Die Übersicht auf dem Handy" width="24%"></p>

### 📰 News-Ticker unter der Kopfzeile (seit 2.63)

Unter der Kopfzeile des **Live-Dashboards** läuft eine schmale Leiste über die ganze Seitenbreite – mit etwas Abstand zur Kopfzeile und
zum Inhalt – mit den neuesten Schlagzeilen des Portals: Symbol, Datum, Titel. Angeheftete News stehen vorne, *Wichtig* ist orange.

<p align="center"><img src="../images/n8-ticker-dashboard.png" alt="News-Ticker unter der Kopfzeile des Live-Dashboards" width="95%"></p>

- Sie läuft langsam von rechts nach links und **hält an**, sobald die Maus darüber steht oder eine Schlagzeile den Fokus hat.
  Wer im System „Bewegung reduzieren“ eingestellt hat, bekommt eine stehende Leiste zum seitlichen Wischen.
- Passen alle Schlagzeilen hinein, steht sie still. Klick auf eine Schlagzeile öffnet den Artikel, **📰 News** links und **Alle News →**
  rechts öffnen die Portal-Seite (bei eigener Portal-Domain dort).
- Alle 5 Minuten holt sie neue Schlagzeilen. Gibt es keine veröffentlichten News, ist sie unsichtbar.
- Auf dem Handy nur Symbol und Titel, etwas flacher:

<p align="center"><img src="../images/n8-ticker-mobil.png" alt="News-Ticker auf dem Handy" width="40%"></p>

**Einstellungen** (✍️ Autorensystem → ⚙️ Portal-Seite): *News-Ticker unter der Kopfzeile* (an/aus, Standard an) und
*Schlagzeilen im Ticker* (1–15, Standard 6).

**In den anderen N8-Systemen** (N8 Crosslink, HBlink4-FreeRadioID, N8-HotSpot, N8 Gateway …) steckt der Ticker im gemeinsamen
**N8 Kit 1.7.0** (`static/n8-kit.js`, Aussehen in `static/n8-header.css`). Beide Dateien in das andere Projekt kopieren und am Ende der
Seite eine Zeile ergänzen:

```html
<script>N8Kit.ticker({ src: 'https://www.example.org/api/portal/ticker' });</script>
```

Optionen: `after` (wohinter die Leiste kommt, Standard `.n8-topbar`), `speed` (Pixel pro Sekunde, Standard 45), `refresh` (Sekunden,
Standard 300). Die genaue Zeile für dieses Portal steht unter ⚙️ Portal-Seite. Hat das andere System eine Content-Security-Policy, muss
sie `connect-src` für die Portal-Domain erlauben.

**API:** `GET /api/portal/ticker` – öffentlich, nur veröffentlichte Titel, darf von jeder Herkunft gelesen werden
(`Access-Control-Allow-Origin: *`), eine Minute zwischenspeicherbar:

```json
{"enabled": true, "title": "…", "portal": "https://www.example.org",
 "items": [{"id": 12, "title": "…", "category": "tech", "category_label": "🛠️ Technology", "icon": "🚀",
            "pinned": false, "published_at": 1796000000, "url": "https://www.example.org/news/12"}]}
```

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

#### 🎨 Bilder kreativ einsetzen (seit 2.51)

Die Bildleiste hat eine **dritte Reihe** und eine neue Lage – damit lassen sich Artikel wie in einem Magazin gestalten:

<p align="center"><img src="../images/editor-bildleiste-kreativ.png" alt="Bildleiste mit Bildunterschrift, Galerie und Bildstil" width="90%"></p>

- **⬛ Volle Breite** – das Bild geht über die ganze Textbreite (neben ◧ ◨ ⬒ ▣ ⬓ ¶).
- **📝 Bildunterschrift** – das Bild kommt in einen Rahmen mit Text darunter (`<figure class="n8-fig">`); die Unterschrift tippst du
  direkt im Text. Größe und Lage gelten dann für Bild *und* Unterschrift, auch umflossen links oder rechts. Noch einmal klicken entfernt sie.
- **▦ Galerie** – das Bild und die Bilder **direkt daneben** (gleiche Zeile oder die Bild-Zeilen darüber/darunter) werden zu einem
  **Raster** zusammengefasst (`<div class="n8-gallery">`). In der Galerie wählst du **2▥ 3▥ 4▥ Spalten**, jedes Bild kann eine eigene
  Unterschrift haben; Breite und Lage gelten für die ganze Galerie – sie kann also auch rechts neben dem Text stehen. **⊟** löst sie wieder auf.
- **Bildstil:** 🌑 **Schatten**, ◯ **runde Ecken**, ▢ **Rahmen** – einzeln oder kombiniert, für ein Bild, einen Bildrahmen oder die ganze Galerie.
- Alles auch im **Rechtsklick → Bild**.

<p align="center"><img src="../images/editor-galerie-im-text.png" alt="Galerie mit drei Bildern im Editor" width="90%"></p>

Auf der Portal-Seite sieht das so aus – Titelbild als Banner, ein Bild rechts umflossen mit Unterschrift, ein kleines links mit Rahmen,
darunter eine Galerie mit drei Bildern. **Auf dem Handy** stehen umflossene Bilder automatisch in voller Breite, Galerien mit 3–4 Spalten
werden zweispaltig:

<p align="center"><img src="../images/portal-bilder-kreativ.png" alt="Artikel mit kreativ gesetzten Bildern" width="66%"> <img src="../images/portal-bilder-handy.png" alt="Derselbe Artikel auf dem Handy" width="22%"></p>

> **Regel für alle N8-Projekte:** News nutzen Bilder kreativ – Größe und Position abwechseln (Titelbild breit, Screenshot rechts
> umflossen, Detail klein links, mehrere Bilder als Galerie, Panorama über die volle Breite, Logos in der Zeile). Nicht einfach alle Bilder
> untereinander.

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
  mit den Mini-Badges aller Projekte (verlinkt) – in allen neun Sprachen der Anleitungen (`brand.py docs …`, wiederholbar; das Werkzeug
  erkennt seine eigenen HTML-Kommentar-Markierungen nur, wenn sie allein in einer Zeile am Anfang bzw. am Ende der Seite stehen).

#### 🖼️ Kopfbild: Layout, Größe, Ausschnitt (seit 2.36)

Unter dem Themenbild stehen drei Auswahlen – sie bestimmen, wie das Bild **im Artikel** erscheint (auf der Karte ist es immer oben):

| Einstellung | Auswahl |
|---|---|
| **Layout** | Breit oben (21:9, Standard) · Flaches Banner (4:1) · Klassisch (16:9) · Ganzes Bild, ohne Zuschnitt · Links neben dem Text · Rechts neben dem Text · Nur auf der Karte |
| **Größe** | Klein · Mittel · Groß · Sehr groß – Höhe bei breiten Layouts, Breite (26–62 %) neben dem Text |
| **Ausschnitt beim Zuschnitt** | Oben · Mitte · Unten – welcher Teil sichtbar bleibt (auch auf der Karte) |

<p align="center"><img src="../images/admin-news-kopfbild.png" alt="Editor mit Kopfbild-Einstellungen und Werkzeugleiste" width="90%"></p>

#### ✏️ Markdown: Werkzeugleiste und Schriftgrößen (2.36–2.37, Begrüßungstext)

Über dem Text: **B** · *I* · H2 · H3 · **A− · A+ · A++** (Schriftgröße) · Liste · nummerierte Liste · Zitat · Link · Linie – setzt die
Zeichen um die Markierung bzw. an die Cursor-Stelle. Schriftgrößen im Text: `{klein}…{/klein}`, `{groß}…{/groß}`, `{riesig}…{/riesig}`.

Formatierung im Text (auch im Begrüßungstext):

| Schreiben | ergibt |
|---|---|
| `**fett**` · `*kursiv*` · `` `Code` `` | **fett** · *kursiv* · `Code` |
| `[Text](https://…)` oder einfach `https://…` | Link (öffnet in neuem Tab) |
| `# Überschrift` · `## …` · `### …` | Zwischenüberschriften |
| `- Punkt` · `1. Punkt` | Listen |
| `> Zitat` · `---` | Hinweis-Kasten · Trennlinie |
| Leerzeile | neuer Absatz |

| `{klein}…{/klein}` · `{groß}…{/groß}` · `{riesig}…{/riesig}` | kleinere, größere, sehr große Schrift (seit 2.36) |
| `![Beschreibung](bild:12)` | Bild im Text (seit 2.34, siehe unten) – mit Größe und Lage seit 2.36 |

Alles andere wird **als Text** angezeigt: HTML oder Skripte eines Autors erreichen nie einen Besucher (der Text wird erst vollständig
maskiert, dann formatiert). Grenzen: Titel 140, Anreißer 400, Text 20 000 Zeichen.

## ⚙️ Portal-Seite

<p align="center"><img src="../images/admin-portal.png" alt="Admin → Portal → Portal-Seite" width="95%"></p>

| Einstellung | Standard | Wirkung |
|---|---|---|
| Portal-Seite an | an | aus = `/portal` leitet auf das Dashboard, die Portal-Domain zeigt das Dashboard |
| Titel des Portals | leer | leer = Titel des Dashboards |
| Untertitel | leer | steht über dem Titel und in der Kopfzeile |
| Begrüßungstext | leer | steht über den News, Formatierung wie oben |
| Räume und Stationen online zeigen | an | Seitenkasten *Räume* (nur bei öffentlichem Dashboard) |
| Zahlen von heute zeigen | an | Seitenkasten *Heute* und Kennzahlen oben |
| News je Seite | 8 | 3–30 |

Mit **Master & Backup** gehen News und diese Einstellungen beim stündlichen Abgleich mit zum Backup – nur die Portal-Domain bleibt je
Server eigen.

### 🖼️ Bilder im Text

Seit **2.34.0** kann jede News beliebig viele Bilder im Text haben (höchstens 40) – zusätzlich zum Themenbild.

<p align="center"><img src="../images/admin-news-bilder.png" alt="News-Editor mit Bildern im Text" width="90%"></p>

- Im Editor unter dem Text: **🖼️ Bilder im Text** mit **📤 Bilder hinzufügen** (mehrere auf einmal). Bilder lassen sich auch direkt
  **in den Text ziehen** oder mit **Strg+V einfügen** (z. B. ein Screenshot).
- Jedes Bild wird **im Browser verkleinert** (höchstens 1600 × 1200 px, WebP/JPEG), sofort in **SQLite** gespeichert (Tabelle
  `news_images`) und an der Cursor-Stelle als `![Beschreibung](bild:12)` eingefügt. Die Beschreibung (aus dem Dateinamen, im Text
  änderbar) ist Alternativtext und Bildunterschrift.
- Je Bild **Größe** (voll · groß · mittel · klein) und **Lage** (mitte · links · rechts) wählen, dann **＋ Einfügen** – setzt das Bild an die Cursor-Stelle, **🗑** löscht es (auch aus dem Text). ✓ = steht im Text.
- Darstellung:

  | Schreiben | ergibt |
  |---|---|
  | `![Mast](bild:12)` allein in einer Zeile | Bild über die ganze Breite mit Bildunterschrift |
  | **Größe** (seit 2.36): `klein` · `mittel` · `groß` · `voll` oder `40%` | 35 % · 55 % · 80 % · 100 % bzw. 10–100 % der Breite, zentriert |
  | **Lage**: `rechts` · `links` · `mitte` | rechts bzw. links mit Textumfluss (Standardbreite 45 %), sonst zentriert |
  | kombiniert: `![Shack](bild:13 mittel rechts)` · `![Mast](bild:14 klein links)` · `![Feld](bild:15 70%)` | |
  | `![a](bild:15) ![b](bild:16) ![c](bild:17)` in einer Zeile | **Galerie** (2–4 nebeneinander) |
  | `… im Satz ![x](bild:18) …` | kleines Bild in der Zeile |

- Auf der Portal-Seite öffnet ein Klick das Bild **groß** (Pfeile/Tasten ◀ ▶ blättern durch alle Bilder des Artikels, Esc schließt).
- **Bilder eines Entwurfs** sehen nur Admins; Besucher bekommen nur Bilder veröffentlichter News (`/api/portal/images/<Nummer>`).
- Beim **Speichern** werden Bilder der News entfernt, die nicht mehr im Text stehen; **Löschen** einer News löscht auch ihre Bilder.
  Bilder einer anderen News lassen sich nicht übernehmen.
- Wie das Themenbild: nur **JPEG, PNG oder WebP**, höchstens 1,5 MB, der Inhalt wird geprüft (kein SVG, kein HTML).
- **Master & Backup**: die Bilder gehen beim Abgleich mit auf das Backup; im **💾 Backup** sind sie ohnehin (Datenbank).
- Protokoll: `news_image_added`, `news_image_deleted`.

<p align="center"><img src="../images/portal-news-bilder.png" alt="Artikel mit Bildern und Galerie" width="62%"> <img src="../images/portal-bild-gross.png" alt="Bild groß" width="34%"></p>

<p align="center"><img src="../images/portal-news-groessen.png" alt="Artikel mit Banner und Bildern in verschiedenen Größen" width="70%"></p>

## ✍️ Autorensystem-Zentrale mit Besucherstatistik (seit 2.41)

Wer als **Admin** angemeldet ist, sieht in der Kopfzeile – im Dashboard wie auf der Portal-Seite – den Menüpunkt **✍️ Autorensystem**.
Er öffnet die **Zentrale**: links nur der Baum des Autorensystems, rechts die Übersicht.

<p align="center"><img src="../images/autorensystem-ganz.png" alt="Autorensystem-Zentrale" width="95%"></p>

| Bereich | Was es dort gibt |
|---|---|
| 📊 **Übersicht** | Schnellknöpfe (＋ Neue News, Galerie, Downloads, Claude, Portal-Seite öffnen), Eckdaten (veröffentlicht/Entwürfe, Bilder in der Galerie, Downloads und Klicks, Tokens) und die **Besucherstatistik** |
| 📝 News | schreiben, bearbeiten, veröffentlichen ([Schreiben](#schreiben)) |
| 🗂️ Galerie | Bilder, Icons und das N8schicht-Logo-Set ([Galerie](#️-galerie-bilder-icons-und-logos-seit-239)) |
| ⬇️ Downloads | die [Download-Center](#️-download-center-mit-projekten-und-bereichen-seit-241-kategorien-seit-262) |
| ⚙️ Portal-Seite · 🧩 Widgets | Einstellungen der Seite und die Kästen am Rand |
| 🤖 Claude & MCP | [Claude anbinden](#-claude--mcp-releases-automatisch-vorstellen-seit-240) |

Der Punkt **⚙️ Admin** bleibt wie gehabt für alles andere (Server, Räume, Benutzer, System); dort steht das Autorensystem ebenfalls als Gruppe im Baum.

### 📈 Besucher der Portal-Seite

Zeitraum oben rechts: **7 Tage · 30 Tage · 90 Tage · 1 Jahr**.

- **Vier Kennzahlen:** Besucher heute (und wie viele davon einen Artikel geöffnet haben), Besucher im Zeitraum mit Ø je Tag,
  **Artikel geöffnet** (Besucher mit mindestens einem Artikel, Anteil in %, Artikel gelesen insgesamt) und die
  **durchschnittliche Verweildauer** auf der Seite samt Zahl der Seitenaufrufe.
- **Verlauf je Tag:** Balken *Besucher* (hell) und *haben einen Artikel geöffnet* (kräftig), dazu die gelbe Linie *Ø Verweildauer*.
- **🌍 Woher die Besucher kommen:** kleine **Weltkarte** – je mehr Besucher, desto kräftiger das Land; mit der Maus über ein Land zeigt
  Besucher und Leser. Darunter die **Regionen** (Bundesland/Kanton/Bundesstaat), wenn die Herkunft auf *Land und Region* steht.
- **🏳️ Länder** als Liste mit Spalten *Besucher* und *Leser*; Besucher aus dem eigenen Netz stehen als 🏠 *Lokales Netz*.
- **🏆 Meistgelesene Artikel** (Leser, Aufrufe, Ø Zeit), **🕒 Tageszeit** (Besucher je Stunde) und **🔗 Kamen von** (nur der Rechnername der verweisenden Seite).

<p align="center"><img src="../images/autorensystem-weltkarte.png" alt="Weltkarte und Länder" width="95%"></p>

### 🌐 Alle Domains & Subdomains (seit 2.45)

Seit 2.45 **zählt der Server selbst** jede Seite, die er ausliefert – für **jede Domain**: `www.…` (Portal), `frn.…` (Live-Dashboard),
`mail.…` (Webmail), die Hauptdomain und alle Subdomains der eingetragenen Domains. Das geht **ohne JavaScript** und lässt sich von
Skript- oder Tracking-Blockern nicht wegfiltern. Vorher zählte nur ein Skript der Portal-Seite – `frn.…`, das Backup, `mail.…` und
die Tabs des Dashboards kamen nie in der Statistik an.

<p align="center"><img src="../images/autorensystem-domains.png" alt="Alle Domains und Subdomains" width="95%"></p>

- **Kennzahlen gesamt:** Besucher über alle Domains (wer auf `www.` und `frn.` war, zählt **einmal**), Zahl der Domains,
  Seitenaufrufe (Ø je Besucher) und Ø Verweildauer je Besucher und Tag.
- **Tabelle je Domain:** Besucher, Aufrufe, Ø Zeit, die häufigsten **Länder** und **Bereiche**, unten **∑ Alle Domains**.
  Ein Klick auf eine Domain zeigt sie auf der Weltkarte.
- **🧭 Von wo in welchen Bereich:** je Domain (aufklappbar) eine Tabelle **Bereich × Land** – die sechs häufigsten Länder, der Rest als
  *andere* – mit Besuchern, Aufrufen und Ø Zeit je Bereich.
- **∑ Bereiche aller Domains** als Balken.

| Bereich | gezählt bei |
|---|---|
| 📰 Portal-Seite (News) | `/` einer Portal-Domain, `/portal` |
| 📄 Artikel | `/news/<Nummer>` (zählt auch für *Meistgelesene Artikel*) |
| ⬇️ Downloads | `/downloads` |
| 📦 N8-Software | `/software` – Installationsanleitungen und N8-Paketquelle, siehe [N8-Software](software.md) |
| 🎙️ Live-Dashboard | `/` einer Live-Domain, `/dashboard` |
| 📊 Statistik · 📻 Stationen · 💬 Chat · ✉️ Webmail · ✍️ Autorensystem · ⚙️ Admin-Bereich | Tab im Dashboard (meldet die Seite) |
| 📁 Andere Seiten | alles andere, was eine Seite ist (z. B. Einrichtung) |

**Weltkarte für eine Domain:** Die Auswahl neben *🌍 Woher die Besucher kommen* stellt Karte und Länderliste von *Alle Domains* auf
eine einzelne Domain um.

<p align="center"><img src="../images/autorensystem-domain-karte.png" alt="Weltkarte für frn.auf-der-nachtschicht.de" width="95%"></p>

**Master & Backup:** Auf dem Master stehen auch die Domains des Backup-Servers (z. B. `frn-backup.…`) in der Tabelle, mit dem Abzeichen
*Backup-Server*. Der Master fragt die Zahlen über die **verschlüsselte Sync-Verbindung** ab (`POST /api/cluster/visits`, nur Zahlen,
keine Besucher-Nummern). Weil jeder Server sein eigenes Tages-Salz hat, werden die Besucher beider Server in der Gesamtzahl **addiert**.
Ist der Partner nicht erreichbar, steht ein Hinweis über der Tabelle.

**Nicht gezählt:** Bots (nach Browserkennung), Seiten, die der Browser nur **vorab lädt** (`Sec-Purpose: prefetch`), API-Aufrufe,
Dateien unter `/static/` und angemeldete Admins (*Admins mitzählen* schaltet das ein). Ein erfundener Rechnername im `Host`-Header
landet als *andere Namen*, ein Aufruf über die IP-Adresse als *IP-Adresse*.

> **Tipp:** Wer als Admin angemeldet nachsieht, ob gezählt wird, wird selbst nicht gezählt. Zum Ausprobieren ein privates Fenster
> nehmen (ohne Anmeldung) – der Besuch steht sofort in der Statistik.

**Datenschutz – so wird gezählt**

- **Keine Cookies, kein Fingerprint, keine IP-Adressen in der Datenbank.** Ein Besucher ist eine Nummer aus
  `SHA-256(Tages-Salz + IP + Browser)`; das Salz liegt nur im Arbeitsspeicher und ist **jeden Tag neu** – über Tage hinweg ist niemand wiederzuerkennen.
- Den **Seitenaufruf zählt der Server** beim Ausliefern (seit 2.45). Die Seite schickt nur noch alle 30 s (solange sie sichtbar ist),
  beim Verlassen und beim Wechsel eines Dashboard-Tabs einen kleinen **Beacon** (`POST /portal/beacon`) mit Bereich, Artikel und
  Sekunden; mehr als 120 s je Meldung zählen nicht. Bots (nach Browserkennung) und Admins werden nicht gezählt
  (*Admins mitzählen* lässt sich einschalten). Höchstens 240 Meldungen je Besucher und Stunde.
- **Land und Region** kommen aus einer **lokalen** Datenbank (DB-IP *IP to Country/City Lite*, CC BY 4.0) unter `<data>/geoip/` – es wird
  nichts an einen fremden Dienst geschickt. Der Server lädt sie **einmal im Monat** selbst; **🔄 Jetzt laden** holt sie sofort.
  Eigene MaxMind-GeoLite2-Dateien (`GeoLite2-Country.mmdb`/`GeoLite2-City.mmdb`) in diesem Ordner werden bevorzugt.
- Aufbewahrung: Standard **400 Tage**, danach löscht der Server die Tage selbst.
- Einstellungen unter *⚙️ Portal-Seite*: **Besucher zählen (alle Domains)** an/aus, **Herkunft** (*Land* · *Land und Region* · *Gar nicht*),
  **Tage aufbewahren**, **Admins mitzählen**.

Technik: Module `frnadn/pstats.py` (Zählen, Bericht) und `frnadn/geoip.py`, Tabellen `portal_visits`, `portal_reads`,
`site_visits` und `site_areas` (2.45, je Domain und Bereich),
Weltkarte `static/worldmap.json` (Natural Earth über *world-atlas*, Equal-Earth-Projektion, erzeugt mit `tools/worldmap/make.py`).
Jeder Server zählt, was bei ihm ankommt; der Master zeigt die Domains des Backups mit an (siehe oben).

## ⬇️ Download-Center mit Projekten und Bereichen (seit 2.41, Kategorien seit 2.62)

Unter **✍️ Autorensystem → ⬇️ Downloads** liegt die **Download-Datenbank** für Programme, Handbücher, Firmware, Images und Konfigurationen.
Seit **2.62** ist sie in **zwei Ebenen** sortiert:

| Ebene | Was | Beispiele |
|---|---|---|
| **Oberkategorie: Projekt** | das N8schicht-System (Logo aus dem Logo-Set) | ADN-FRN-Server, N8 Mail, N8 Crosslink, HBlink4 DMR … · *Allgemein* ohne Projekt |
| **Unterkategorie: Bereich** | was es ist | 💾 Software · 📘 Handbuch · 🔧 Firmware · 💿 System-Image · ⚙️ Konfiguration · 🖼️ Bilder & Medien · 📦 Sonstiges |

<p align="center"><img src="../images/autorensystem-downloads.png" alt="Downloads im Autorensystem, nach Projekt gruppiert" width="95%"></p>

- **＋ Neuer Download:** Titel, Version, **Bereich**, **Projekt**, Beschreibung und die **Art**:
  - **🔗 Link (Standard)** – nur die Adresse wird gespeichert (z. B. ein GitHub-Release), `http(s)://`.
  - **📄 Datei** – die Datei liegt in der Datenbank des Servers, **höchstens 50 MB**; größere Dateien als Link. Der Server merkt sich
    Größe, Typ und **SHA-256** (steht auf der Seite und im Header `X-SHA256`).
- *🚀 Veröffentlicht* bringt den Eintrag auf die Portal-Seite; Entwürfe sieht nur ein Admin.
- *📌 Immer behalten* nimmt den Eintrag von der Versionsgrenze aus (z. B. eine allgemeine Kurzanleitung).
- Oben filtern Knöpfe nach Projekt; die Tabelle ist nach Projekt gruppiert und zeigt je Zeile den Bereich, die neueste Version zuerst.

<p align="center"><img src="../images/autorensystem-download-neu.png" alt="Download bearbeiten mit Bereich, Projekt und Immer behalten" width="70%"></p>

### 🧹 Höchstens 5 Versionen je Projekt und Bereich

Je Projekt und Bereich bleiben nur die **neuesten 5 Versionen**. Kommt eine neue Version dazu, entfernt der Server die älteste **samt
Datei** und vermerkt das im Protokoll (`download_pruned`). Regeln:

- Die Versionsnummer wird richtig sortiert (2.10.0 ist neuer als 2.9.1). Mehrere Dateien derselben Version zählen als **eine** Version.
- Einträge ohne Version oder ohne Projekt und mit 📌 markierte bleiben immer; der gerade gespeicherte Eintrag wird nie entfernt.
- Die Zahl stellt man unter *Portal-Seite → Downloads: Versionen je Projekt und Bereich behalten* ein – oder im Autorensystem über
  **Ändern** in der Zeile 🧹 über der Tabelle. **0** = alle Versionen behalten.

### 🚀 Releases sortieren sich selbst ein

Stellt Claude eine Release über MCP vor (`release_announce`), landen ihre Downloads automatisch im richtigen Fach:

1. **Projekt** = das System der News (z. B. `frn` → ADN-FRN-Server).
2. **Bereich**: ein Handbuch (Titel/Adresse mit *Handbuch*, *Anleitung*, *Manual*, `.pdf` oder `/docs/`) wird 📘 Handbuch, alles andere 💾 Software.
3. Ist ein **GitHub-Link** angegeben und fehlt ein Bereich, legt Claude ihn selbst an: das **Quellpaket** des Tags
   (`…/archive/refs/tags/v<Version>.tar.gz`) als Software und das **Handbuch** `docs/de` des Tags als Handbuch.
   (`auto_downloads: false` schaltet das ab, `tag` nimmt einen anderen Tag-Namen.)
4. Danach greift die Grenze von 5 Versionen – das Download-Center bleibt aufgeräumt, ohne dass jemand alte Einträge löschen muss.

Der Artikel bekommt den Abschnitt *⬇️ Downloads* mit Symbol je Bereich und einem Link auf das Projekt im Download-Center.

### Auf der Portal-Seite

**Seit 2.69 hat das Download-Center einen eigenen Menüpunkt ⬇️ Downloads** im Menüband – auf der Portal-Seite direkt neben 📰 News
und im Live-Dashboard ebenso (er führt dort zur Portal-Domain). Der Menüpunkt ist **für alle sichtbar, auch ohne Anmeldung**.

<p align="center"><img src="../images/dashboard-menue-downloads.png" alt="Menüband mit dem Menüpunkt Downloads" width="95%"></p>

Am Rand der News steht weiterhin der Kasten **⬇️ Downloads** mit den neuesten fünf (Reihenfolge und An/Aus unter 🧩 Widgets);
**Alle Downloads** führt ebenfalls zum **Download-Center** `/downloads`. So ist es sortiert:

1. **Projekt** (N8 Gateway, ADN-FRN-Server, N8 Mail …) – oben als Knöpfe mit Anzahl, darunter eine Karte je Projekt;
   ↗ öffnet nur dieses Projekt.
2. **Bereich** (💾 Software, 📘 Handbuch, ⚙️ Konfiguration …) nebeneinander.
3. **Version** – seit 2.69 stehen **alle Dateien einer Version zusammen** (z. B. Windows, macOS und Linux des Image-Builders);
   die neueste Version ist hervorgehoben (*neueste*, Datum), ältere Versionen liegen gesammelt zum Aufklappen darunter.
4. **Plattform** – jede Datei bekommt ein Schild (🪟 Windows, 🍎 macOS, 🐧 Linux, 🤖 Android, 📱 iOS, 🍓 Einplatinenrechner,
   🧾 Quellcode, 📄 PDF). Erkannt wird es von selbst aus Dateiname, Titel und Adresse – innerhalb einer Version in dieser Reihenfolge.

<p align="center"><img src="../images/portal-downloadcenter.png" alt="Download-Center mit allen Projekten, für Gäste" width="70%"></p>

Darüber stehen **🔎 Suche** (Titel, Beschreibung, Version, Dateiname, Plattform), **Sortieren** (🗂️ Nach Projekt · 🆕 Neueste zuerst ·
🔤 A–Z · 🔥 Am häufigsten geladen – die Wahl merkt sich der Browser) und die **Plattform-Knöpfe** (nur Plattformen, die es gibt).
Bei *Neueste zuerst*, *A–Z* und *Am häufigsten geladen* steht alles in einer Liste.

<p align="center"><img src="../images/portal-downloads-sortierung.png" alt="Neueste zuerst, nur Windows" width="70%"></p>

#### Gäste: Links frei, Dateien mit Benutzerkonto (seit 2.69)

- **Ohne Anmeldung** sieht man das ganze Download-Center. **Links** (z. B. GitHub-Releases, Handbücher) funktionieren für alle.
- **Dateien, die auf dem Server liegen**, tragen für Gäste das Schild **🔒 Anmelden**; oben steht ein Hinweis mit Knopf *Anmelden*.
  Ein Klick öffnet das Anmeldefenster („Melde dich an, um diese Datei herunterzuladen.“) – nach der Anmeldung startet der Download sofort.
- Auch wer `/dl/<Nummer>` einer Datei direkt aufruft, landet ohne Anmeldung auf `/downloads?login=<Nummer>` mit offenem
  Anmeldefenster (die Datei wird dabei **nicht** ausgeliefert und nicht gezählt). Jedes Benutzerkonto genügt, Admin ist nicht nötig.
- Abschaltbar unter *Portal-Seite → **Downloads: Dateien nur für angemeldete Benutzer*** (Standard: an). Aus = Dateien für alle wie bisher.

<p align="center"><img src="../images/portal-downloads-anmelden.png" alt="Anmeldefenster beim Klick auf eine Datei" width="62%"></p>

Jedes Projekt hat eine eigene Adresse, z. B. **`/downloads/gateway`**, **`/downloads/frn`** oder **`/downloads/mail`** – dort sind die
älteren Versionen gleich aufgeklappt. Auf dem Handy stehen die Bereiche untereinander, das Schild 🔒 ist dort nur ein Schloss.

<p align="center"><img src="../images/portal-downloadcenter-projekt.png" alt="Ein Projekt im Download-Center" width="62%"> <img src="../images/portal-downloadcenter-mobil.png" alt="Download-Center auf dem Handy" width="26%"></p>

- Jeder Download hat eine feste Adresse **`/dl/<Nummer>`** – ein Link leitet weiter, eine Datei wird als Anhang geliefert
  (mit `Content-Security-Policy: sandbox` und `nosniff`). Jeder Klick wird gezählt (nicht von Admins). In News lassen sich `/dl/<Nummer>`,
  `/downloads` und `/downloads/<projekt>` direkt verlinken.
- **Ältere Downloads** (vor 2.62) werden beim ersten Start einmal einsortiert: das Projekt wird aus Titel und Adresse erkannt,
  Handbücher wandern nach 📘 Handbuch. Gelöscht wird dabei nichts.

Bei **Master & Backup** werden die Einträge **und seit 2.54 auch die Dateien** abgeglichen – das Backup holt nur geänderte Dateien,
in Stücken von 8 MB, mit SHA-256-Prüfung. Die Einstellung *Versionen behalten* geht wie alle Einstellungen mit. Technik:
`frnadn/downloads.py`, Tabellen `downloads` (seit 2.62 mit Spalte `keep`) und `download_files`; Schnittstelle `GET /api/portal/downloads`
(mit `projects`, `keep`, Filter `?project=`; seit 2.69 je Bereich `versions`, je Download `platform` und `locked`, dazu
`platforms`, `files_locked` und `logged_in`).

## 🤖 Claude & MCP: Releases automatisch vorstellen (seit 2.40)

Claude kann über das **Model Context Protocol (MCP)** News im Autorensystem schreiben – vor allem **Release-Artikel mit Changelog,
Logo und Screenshots** zu jedem N8schicht-Projekt. Standardmäßig landen sie als **Entwurf**; ein Admin sieht sie an und veröffentlicht.

Seit **2.51** kann Claude auf Wunsch **alles, was ein Autor im Dashboard kann** (*Vollzugriff Autorensystem*): News schreiben, ändern,
veröffentlichen und **löschen**, Kategorie, Symbol, Anheften, **Titelbild** mit Layout/Größe/Ausschnitt, Galerie pflegen (hochladen,
umbenennen, entfernen) und Downloads – und **Bilder frei im Artikel setzen**: Größe, Lage, Bildunterschrift, Stil und Galerien, genau wie
im Editor.

<p align="center"><img src="../images/admin-mcp.png" alt="Admin → Portal → Claude & MCP" width="95%"></p>

### Einrichten (✍️ Autorensystem → 🤖 Claude & MCP)

Seit **2.43** meldet sich Claude mit **OAuth 2.1** an – genau so, wie claude.ai eigene Konnektoren verbindet. Es braucht **nur die
Adresse des Portals**, kein Token zum Abschreiben. (Die Anmeldung per festem Request-Header ist bei claude.ai noch eine Beta, die nur
wenige Organisationen sehen – darum ging die Verbindung vorher meist nicht.)

1. **MCP-Zugang an** (nur der Superadmin). Das Portal muss **öffentlich per HTTPS** erreichbar sein – claude.ai verbindet sich aus der
   Anthropic-Cloud (`160.79.104.0/21`), nicht von deinem Rechner.
2. Die **Adresse** steht oben in der Kachel *Claude verbinden*: immer die des **Portals**, z. B. `https://www.auf-der-nachtschicht.de/mcp`
   (die erste Portal-Domain unter *Netz, Ports & Domains*).
3. **claude.ai · Claude Desktop · Claude-App:** *Einstellungen → Konnektoren → Benutzerdefinierten Konnektor hinzufügen*, Name
   „N8 Portal“, die Adresse – die **erweiterten Einstellungen leer lassen** – *Hinzufügen*, dann **Verbinden**.
4. Es öffnet sich die **Freigabeseite des Portals**: als **Superadmin** anmelden (falls nicht schon angemeldet), **Rechte** ankreuzen
   (*Veröffentlichen* und *Löschen* sind aus), **Gültigkeit** wählen (30/90/365 Tage) und **✅ Erlauben** – oder gleich
   **🔓 Vollzugriff erlauben** (alle Rechte des Autorensystems, seit 2.51). Claude ist verbunden.
5. **Claude Code:** `claude mcp add --transport http n8-portal https://<portal>/mcp`, dann in Claude Code `/mcp` → *n8-portal* →
   *Authenticate* – der Browser öffnet dieselbe Freigabeseite.
6. Für **Skripte und Tests** gibt es weiter eigene Tokens (**＋ Neues Token**, `n8mcp_…`, im Header `Authorization: Bearer …`):
   `curl -s https://<portal>/mcp -H "Authorization: Bearer n8mcp_…" -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'`
7. Claude bitten, z. B.: *„Schreib einen Release-Artikel für N8 Crosslink 1.31.0 mit dem Changelog aus CHANGELOG.md und dem Screenshot
   docs/screenshots/links-n8-netz.png.“*

<p align="center"><img src="../images/mcp-oauth-freigabe.png" alt="Freigabeseite: Claude mit dem Autorensystem verbinden" width="44%"></p>

Jede Verbindung steht danach in der Token-Liste als **🔐 OAuth · <Admin>** – dort lässt sie sich jederzeit **widerrufen**.

<p align="center"><img src="../images/mcp-oauth-vollzugriff.png" alt="Freigabeseite mit Vollzugriff erlauben" width="44%"> <img src="../images/admin-mcp-rechte.png" alt="Rechte einer Verbindung ändern" width="44%"></p>

**✏️ Rechte ändern (seit 2.51):** In der Token-Liste hat jede aktive Verbindung und jedes Token den Knopf **✏️ Rechte** – Häkchen
setzen oder **🔓 Vollzugriff Autorensystem**, *Speichern*. Das gilt **sofort**, Claude muss sich nicht neu verbinden (die stündlichen
Zugangstokens hängen an der Verbindung). Protokoll: `mcp_token_scopes`.

### Was Claude kann (Werkzeuge)

| Werkzeug | Recht | macht |
|---|---|---|
| `authoring_guide` | `news.read` | **Leitfaden** (seit 2.51): Kategorien, Titelbild-Layouts, Bildlagen, Größen, Stile, Galerien, Platzhalter und Rezepte für kreative Layouts |
| `news_list`, `news_get` | `news.read` | News auflisten (Filter seit 2.51: `status` Entwurf/veröffentlicht, `category`) und lesen – mit Titelbild-Einstellungen und den benutzten Galeriebildern |
| `news_create_draft` | `news.write` | News als **Entwurf** schreiben – Text in Markdown oder HTML, Kategorie, Symbol, Anheften, **Titelbild** (`topic_image` als Data-URL oder `topic_image_gallery_id`, `topic_image_layout/size/focus/alt`) und **Bilder frei gesetzt** (siehe unten) |
| `news_update` | `news.write` | Entwurf ändern (auch Titelbild entfernen: `topic_image_remove`); **veröffentlichte** News nur mit `news.publish` |
| `news_publish` | `news.publish` | veröffentlichen oder zurückziehen |
| `news_delete` | `news.delete` | News **löschen** (seit 2.51); veröffentlichte zusätzlich nur mit `news.publish` |
| `release_announce` | `news.write` | **Release-Artikel**: System (Logo aus dem N8schicht-Logo-Set als Kopf und Kartenbild), Version, Einleitung, „✨ Das Wichtigste“, Screenshots, „📋 Alle Änderungen“ aus dem Changelog (Markdown; relative Links wie `docs/x.md` zeigen auf das GitHub-Repository), Link; mit `downloads` auch ein Abschnitt **⬇️ Downloads** mit Links auf `/dl/<Nummer>`. Dieselbe Version noch einmal = derselbe Artikel wird aktualisiert. Sofort veröffentlichen nur mit `news.publish`. |
| `gallery_list`, `logo_set` | `gallery.read` | Galerie und Logo-Set ansehen (Ids zum Einbauen) |
| `gallery_upload` | `gallery.write` | Bild in die Galerie legen |
| `gallery_update` | `gallery.write` | Galerie-Eintrag umbenennen oder Art ändern (Bild/Icon/Logo) – seit 2.51 |
| `gallery_delete` | `news.delete` | Galerie-Eintrag entfernen (Logo-Set nur ausblenden); **abgelehnt**, solange eine veröffentlichte News das Bild zeigt – seit 2.51 |
| `downloads_list` | `downloads.read` | Download-Datenbank ansehen (auch Entwürfe) – seit 2.41 |
| `download_save` | `downloads.write` | Download anlegen oder ändern: **als Link (Standard)** oder **als Datei** (Base64, höchstens 50 MB); veröffentlichen nur mit `news.publish` – seit 2.41 |

<p align="center"><img src="../images/portal-release-artikel.png" alt="Release-Artikel von Claude" width="48%"> <img src="../images/portal-release-changelog.png" alt="Changelog im Artikel" width="48%"></p>

### 🎨 Bilder im Artikel: Größe, Lage, Unterschrift, Galerie (seit 2.51)

Jedes Bild in `images` (bei `news_create_draft`, `news_update`, `release_announce`) ist ein Objekt:

| Feld | Werte |
|---|---|
| `gallery_id` oder `data` | Galerie-Eintrag oder neues Bild als Data-URL (landet in der Galerie) |
| `position` | `left` / `right` (Text fließt herum) · `center` (eigene Zeile, mittig) · `wide` (volle Breite) · `blockleft` / `blockright` (eigene Zeile am Rand) · `inline` (klein in der Textzeile) |
| `size` oder `width` | `xs` 20 % · `s` 30 % · `m` 45 % · `l` 65 % · `xl` 80 % · `full` 100 % – oder genau 5–100 % |
| `gap` | Abstand zum Text 0–48 px (Standard 16) |
| `look` | `shadow`, `round`, `frame` – kombinierbar |
| `caption`, `alt` | Bildunterschrift (Bild im Rahmen mit Text darunter) und Beschreibung |
| `gallery` + `columns` | statt eines Bildes eine **Galerie** aus 2–12 Bildern mit 2–4 Spalten (jedes mit eigener `caption`); Lage, Größe und Stil gelten für die ganze Galerie |

**Platzieren:** `[[bild:N]]` auf einer eigenen Zeile im Text setzt Bild N genau dorthin (N ab 1) – ein Bild mit `left`/`right` vor einem
Absatz steht neben diesem Absatz. Bilder ohne Platzhalter: das erste über dem Text, die übrigen am Ende. Ein Platzhalter ohne Bild wird
abgelehnt. Beispiel:

```json
{"title": "Freitagsrunde mit Rekordbeteiligung", "category": "net", "topic_image_gallery_id": 52, "topic_image_layout": "banner",
 "body": "Einstieg …\n\n[[bild:1]]\n\nText neben dem Bild …\n\n[[bild:2]]",
 "images": [{"gallery_id": 53, "position": "right", "size": "m", "look": ["shadow", "round"], "caption": "Live: wer gerade spricht"},
            {"gallery": [{"gallery_id": 55, "caption": "Stationen"}, {"gallery_id": 53}, {"gallery_id": 54}], "columns": 3, "position": "wide"}]}
```

**`release_announce`** nutzt das ebenso – mit `[[bild:N]]` im Changelog, eigenem Titelbild (`topic_image…`, dann Layout *breit*) oder
ohne Angaben mit einem kreativen Standard: **Bild 1 rechts neben „✨ Das Wichtigste“** (mit Schatten und runden Ecken), die übrigen
Screenshots als **Galerie „🖼️ Bilder“** vor dem Changelog.

Das HTML ist dasselbe, das der Editor erzeugt (`<img>` mit `data-wrap`, `<figure class="n8-fig">`, `<div class="n8-gallery">`) – ein
Artikel von Claude lässt sich also im Editor mit der Maus weiter bearbeiten, und umgekehrt.

### Sicherheit

**Grundregeln**
- **Aus**, bis der Superadmin es einschaltet – ohne Schalter antworten `/mcp`, `/oauth/*` und die `/.well-known/oauth-*`-Adressen mit 404.
  Nur der Superadmin verbindet Claude, legt Tokens an und widerruft sie.
- **Jede Verbindung handelt als der Admin, der sie erlaubt hat** – verliert er die Admin-Rechte (oder wird gesperrt/gelöscht), geht sie
  nicht mehr; auch das Erneuern wird abgelehnt.
- **Standard: nur Entwürfe.** Veröffentlichen, Zurückziehen und Ändern veröffentlichter News braucht das eigene Recht `news.publish`,
  **Löschen** das Recht `news.delete` (seit 2.51, nicht im Standard; *Vollzugriff* gibt beide).
- **Nur News, Galerie und Downloads** – keine Benutzer, Einstellungen, Mails, Räume, kein FRN-Server, kein System.
- **Gleiche Prüfungen wie im Editor:** HTML nur mit erlaubten Formaten (`htmlsafe`), Markdown wird erst maskiert, Bilder nur über die
  Galerie (Typ am Inhalt erkannt, SVG ohne Skripte/Verweise, höchstens 2 MB), Links nur `https://`.

**OAuth 2.1 (seit 2.43, `frnadn/mcpauth.py`)**
- **Nur Claude darf sich registrieren:** Rückkehradressen nur `https://claude.ai/api/mcp/auth_callback` (claude.com ebenso) und für
  Claude Code `http://localhost`/`127.0.0.1` auf dem eigenen Rechner (Port beliebig, Pfad fest). Jede andere Adresse wird abgelehnt –
  ein fremder Dienst kann sich keine Freigabe erschleichen. Höchstens 10 Registrierungen je IP und Stunde, höchstens 100 Clients.
- **PKCE mit S256 ist Pflicht**, Codes gelten **2 Minuten** und **einmal** – wird ein Code zweimal benutzt, wird die Verbindung beendet.
- **Freigabeseite:** zeigt deutlich, **wohin** es zurückgeht (bei Claude Code mit Warnung), nur nach Anmeldung als Superadmin
  (Passwortsperre wie beim Login), mit **CSRF-Schutz**, nicht einbettbar (`frame-ancestors 'none'`, `X-Frame-Options: DENY`),
  `form-action` nur zu Claude, kein Referrer.
- **Zugangstokens gelten 1 Stunde**, Erneuerungstokens höchstens so lange wie gewählt (30/90/365 Tage) und werden **bei jeder Benutzung
  ausgetauscht**. Taucht ein schon benutztes Erneuerungstoken wieder auf (es wurde also kopiert), wird die Verbindung **sofort beendet**.
- Gespeichert wird von Codes und Tokens **nur der SHA-256**; Widerruf per Liste oder `POST /oauth/revoke` (RFC 7009).
- Die Freigabe gilt nur für die eigene Ressource `https://<portal>/mcp` (Resource Indicator wird geprüft).

**Transport und Netz**
- **Nur HTTPS** (außer direkt vom Rechner selbst). **Hinter einem Reverse-Proxy** (nginx auf demselben Rechner) gelten
  `X-Forwarded-For`/`X-Forwarded-Proto` – **von woanders nie**, sonst ließe sich HTTPS oder die IP vortäuschen (seit 2.43; vorher galt
  hinter dem Proxy jede Anfrage als „lokal“ und die IP-Sperren griffen nicht).
- **Origin-Prüfung** gegen fremde Webseiten (DNS-Rebinding): erlaubt sind nur Claude/Anthropic und das Portal selbst.
- **64 Aufrufe je Minute** und Verbindung, höchstens 12 MB je Anfrage, **10 falsche Tokens je IP sperren 15 Minuten**.

**Protokoll:** jede Änderung (`mcp_news_saved`, `mcp_release`, `mcp_news_published`, `mcp_news_deleted`, `mcp_gallery_added`,
`mcp_gallery_changed`, `mcp_gallery_removed`, `mcp_download`, `mcp_token_scopes`), jede
Freigabe und Ablehnung (`mcp_oauth_client`, `mcp_oauth_allowed`, `mcp_oauth_denied`, `mcp_oauth_connected`) und jede Abweisung
(`mcp_refused`) mit Admin, Verbindung und IP; je Verbindung „zuletzt benutzt“, IP und Anzahl der Aufrufe. Die Kachel
**📜 Was Claude getan hat** zeigt die letzten 40.

Technik: `frnadn/mcp.py` (Werkzeuge, MCP 2025-06-18 und 2025-11-25, Streamable HTTP: JSON-RPC 2.0 per POST, Antwort als JSON, kein SSE),
`frnadn/mcpauth.py` (OAuth: RFC 9728, RFC 8414, RFC 7591, RFC 7636, RFC 7009), Tabellen `mcp_tokens`, `mcp_clients`, `mcp_oauth`
(werden seit 2.54 bei Master & Backup abgeglichen – der Konnektor geht auch auf dem Backup).

## 🏠 Startseite: www → Portal, frn → Live

Seit **2.34.0** ist die **📰 Portal-Seite die Startseite**. Was eine Adresse unter `/` zeigt, entscheidet in dieser Reihenfolge:

1. **Eigener Eintrag** unter *🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS* („Zeigt“) – hat immer Vorrang.
2. **Nach dem Namen**: `www.…` und die **Hauptdomain** (z. B. `auf-der-nachtschicht.de`) → 📰 Portal;
   alles, was mit **`frn`** beginnt (`frn.auf-der-nachtschicht.de`, `frn-backup.…`) → 🎙️ Live-Dashboard.
3. **Sonst** (IP-Adresse, andere Namen): die **Startseite** aus *📰 Portal → ⚙️ Portal-Seite* – Vorgabe **📰 Portal-Seite**,
   umstellbar auf 🎙️ Live-Dashboard.

Das **Live-Dashboard** gibt es auf jeder Adresse immer auch unter **`/dashboard`**, das Portal unter **`/portal`**. Ist die Portal-Seite
ausgeschaltet, zeigt jede Adresse das Dashboard wie bisher.

### 🧭 Menü und Anmeldung über www (seit 2.36)

Alles läuft über **eine Adresse** – z. B. `https://www.auf-der-nachtschicht.de`, kein Wechsel mehr auf eine andere Domain:

- Die Portal-Seite hat **dasselbe Menü wie das Dashboard**: 📰 News · 🎙️ Live · 📈 Statistik · 📇 Stationen · 💬 Chat (wenn erlaubt) ·
  ✉️ Mail (mit Postfach) · ⚙️ Admin (Admins). Live, Statistik & Co. öffnen `/dashboard` **derselben Adresse**.
- **🔐 Anmelden** öffnet das Anmeldefenster **direkt auf der Portal-Seite**; danach das gleiche Konto-Menü wie im Dashboard
  (🔑 Mein Konto · ✉️ Webmail · ⚙️ Admin · ⏻ Abmelden). Die Anmeldung gilt für Portal und Dashboard dieser Adresse.
- Im Dashboard unter `www…/dashboard` führt **📰 News** zurück zu `www…/`. Auf `frn.…` (FRN-Server) bleibt das Live-Dashboard unter `/`,
  📰 News führt dort zur Portal-Domain.

<p align="center"><img src="../images/portal-menue-angemeldet.png" alt="Portal: Menü und Konto-Menü nach der Anmeldung" width="95%"></p>
<p align="center"><img src="../images/portal-anmelden.png" alt="Anmelden auf der Portal-Seite" width="70%"></p>

<p align="center"><img src="../images/admin-portal-startseite.png" alt="Portal-Seite – Startseite einstellen" width="90%"></p>

> Damit `www.…` mit HTTPS funktioniert, muss die Domain unter *🔒 Domains & HTTPS* eingetragen sein (sie kommt dann aufs
> Let's-Encrypt-Zertifikat) – beim Eintragen schlägt der Server das Ziel nach dem Namen vor.

## 🌐 Domains: Live oder Portal

Seit **2.26.0** wählst du unter **🌐 Netz, Ports & Domains → 🔒 Domains & HTTPS** für **jede Domain und Subdomain**, was sie zeigt:

<p align="center"><img src="../images/admin-domains-zuordnung.png" alt="Domains & HTTPS – Spalte Zeigt" width="95%"></p>

- Spalte **„Zeigt“**: **🎙️ Live-Dashboard** oder **📰 Portal (News)** – umstellen wirkt **sofort, ohne Neustart**.
- **➕ Domain hinzufügen** fragt das Ziel gleich mit ab. Beliebig viele Domains, z. B. `frn.example.org` → Live,
  `news.example.org` und `www.example.org` → Portal.
- Alle Domains kommen auf **ein Let's-Encrypt-Zertifikat**; die erste ist der **🔒 Hauptname**. Beim Hinzufügen startet das Dashboard
  neu und erweitert das Zertifikat (DNS der neuen Domain muss auf diesen Server zeigen, Port 80 erreichbar). Der HTTP-Port leitet je
  Domain auf die richtige HTTPS-Adresse um.
- **Entfernen** einer Domain: das Portal bleibt unter `/portal` erreichbar, das Dashboard unter `/dashboard`. Wird der Hauptname
  entfernt, rückt die nächste Domain nach.
- Auf einer Portal-Domain führt **🎙️ Live** zur ersten Live-Domain; im Dashboard führt **📰 News** zur ersten Portal-Domain.
- Ist die Portal-Seite unter *📰 Portal → ⚙️ Portal-Seite* ausgeschaltet, zeigen auch Portal-Domains das Dashboard.

## Schnittstellen

| Pfad | Wer | Inhalt |
|---|---|---|
| `GET /portal`, `GET /news/<id>` | alle | Portal-Seite bzw. Artikel |
| `GET /api/portal?offset=&category=` | alle | Titel, Begrüßung, veröffentlichte News, ggf. Räume und Zahlen von heute |
| `GET /api/portal/news/<id>` | alle | eine veröffentlichte News |
| `GET /portal/rss.xml` | alle | RSS 2.0 |
| `GET /api/admin/portal` | Admins | Einstellungen und alle News (auch Entwürfe) |
| `POST /api/admin/news` · `POST /api/admin/news/<id>/publish` · `DELETE /api/admin/news/<id>` | Admins | schreiben, (de)veröffentlichen, löschen |
| `POST /api/admin/portal/settings` | Admins | Einstellungen `portal.*` (ohne Domain) |

## 🧩 Widgets am Rand: Live-Daten der anderen N8-Systeme

### ⚡📻 Live und im Funkdisplay-Look (seit 2.59)

<p align="center"><img src="../images/portal-frn-widget.png" alt="Der Kasten FRN im Funkdisplay-Look" width="42%"> <img src="../images/portal-widgets.png" alt="Alle Widgets live am Rand" width="34%"></p>

- **📻 FRN – ein Kasten für den eigenen Server:** oben das Display mit **RX** und dem Rufzeichen, das **gerade spricht** (Name, Ort,
  Raum und eine mitlaufende Zeit `00:42`); spricht niemand, steht dort **QRV · Ruhe** und *zuletzt: Rufzeichen · vor x Min.* Darunter
  **Durchgänge, Sendezeit, Stationen und Spitze von heute**, eine **Grafik der letzten 24 Stunden** (Balken = Sendezeit je Stunde,
  magenta Linie = Stationen online, Maus auf einen Balken zeigt die Werte der Stunde), **Zuletzt gehört** (4 Einträge), die Räume als
  schlanke Badges in einer Zeile (der Raum mit Sendung leuchtet, „+n“ für weitere), die FRN-Adresse mit **⧉ Kopieren** und der Knopf
  **▶ Live-Ansicht**.
- **Feste Größe (seit 2.64):** Die Widgets ändern beim Live-Aktualisieren ihre Höhe nicht. *Wer spricht* hat immer zwei Zeilen
  (mehrere Sprecher: „+1 RX“), *Zuletzt gehört* immer dieselbe Zahl Zeilen (fehlende als „–“), lange Texte werden mit „…“ gekürzt.
  Er ersetzt die drei Kästen *Heute*, *Räume* und *Verbinden*: beim Update auf 2.59 steht **FRN** an der Stelle von *Heute*, die
  drei alten werden ausgeschaltet – unter ✍️ Autorensystem → 🧩 Widgets lassen sie sich wieder einschalten. Der Titel ist frei
  wählbar (leer = „FRN“).
- **Alle Widgets im selben Look:** Kopf mit Symbol, Name und LED (🟢 läuft · 🟣 blinkt, wenn gesprochen wird · 🟡/🔴 Störung ·
  ⚪ keine aktuellen Daten), dunkles Display mit Leuchtschrift, *wer spricht*, Kennzahlen, *Zuletzt gehört* und **▶ Live-Ansicht**.
  **Alle Knöpfe öffnen im selben Tab.**
- **Live per Push statt alle 30 Sekunden neu laden:** Die Seite öffnet einen Datenstrom (Server-Sent Events, `GET /api/portal/live`).
  Der Server schickt zuerst alles und danach **nur die Teile, die sich geändert haben** – spätestens ~0,4 s nach einem Ereignis
  (Durchgang beginnt/endet, Station kommt/geht, neue Daten eines anderen Systems, Admin verschiebt ein Widget). Mehrere Ereignisse
  kurz hintereinander geben ein Update.
- **Ohne Flackern:** Die Seite baut nichts neu auf, sie ändert nur die Stellen, die anders sind. Geänderte Zahlen leuchten kurz auf,
  neue Zeilen blenden weich ein, die Balken der Grafik wachsen weich. Laufzeit und „vor x Min.“ zählen im Browser weiter, ohne den
  Server zu fragen. Wer *Bewegung reduzieren* eingestellt hat, bekommt keine Animationen.
- **Sparsam:** Der Server baut die Daten einmal für alle Besucher, nicht je Besucher. Ein Tab im Hintergrund gibt seinen Datenstrom
  nach einer Minute ab und holt ihn beim Zurückkommen wieder. Die News werden nur noch alle 2 Minuten geprüft und nur neu gezeichnet,
  wenn sich etwas geändert hat.
- **Grenzen und Rückfall:** höchstens 6 Datenströme je Adresse und 2000 insgesamt; darüber (oder hinter einem Proxy, der keine Ströme
  durchlässt) fragt die Seite alle 15 Sekunden `GET /api/portal/live?once=1` – gleiche Daten, gleiche Darstellung – und versucht es nach
  2 Minuten wieder mit dem Strom.
- **Hinter nginx:** nichts nötig – die Antwort trägt `X-Accel-Buffering: no`. Bei anderen Proxys ggf. das Puffern für
  `/api/portal/live` ausschalten.

| Schnittstelle | wer | was |
|---|---|---|
| `GET /api/portal/live` | alle (wenn die Portal-Seite an ist) | Datenstrom `text/event-stream`, Ereignis `side` mit den Teilen `live`, `today`, `graph`, `widgets`, `side` (beim ersten Mal `full: true`) |
| `GET /api/portal/live?once=1` | alle | dasselbe einmal als JSON (Rückfall) |

`live`, `today` und `graph` gehen nur an Seiten, die sie sehen dürfen (*Live-Räume zeigen* / *Statistik zeigen* und öffentliches
Dashboard oder Anmeldung) – genau wie bei `/api/portal`.

### Die Widgets

<p align="center"><img src="../images/admin-widgets.png" alt="Admin → Portal → Widgets" width="66%"></p>

Seit **2.33.0** zeigt die Portal-Seite am Rand **Widgets** – den Kasten des eigenen FRN-Servers und die **Live-Daten der anderen
N8-Systeme**:

| Widget | woher | Inhalt |
|---|---|---|
| 📻 **FRN** (seit 2.59) | dieser FRN-Server | wer spricht, zuletzt gehört, Zahlen von heute, Grafik 24 h, Räume, Adresse, ▶ Live-Ansicht |
| 📊 Heute · 🎙️ Räume · 📻 Verbinden | dieser FRN-Server | die einzelnen Kästen von früher (seit 2.59 aus, lassen sich einschalten) |
| 📡 **HBlink4 DMR** | HBlink4-FreeRadioID (ab 1.19.0) | Repeater & Hotspots, wer gerade spricht, Durchgänge und Sprechzeit heute, zuletzt gehört |
| 🔀 **N8 Crosslink** | N8 Crosslink (ab 1.28.0) | Netze online (FRN/DMR/Zello), wer gerade spricht und wohin, Durchgänge/Sprechzeit/Stationen heute, zuletzt gehört |
| 📶 **N8 Hotspot** | N8 Hotspot (ab 1.13.0) – **nur im lokalen Netz** | Netz, wer gerade spricht (RF oder Netz), Durchgänge/Sprechzeit/Stationen heute, zuletzt gehört |
| 🛰️ **N8 Gateway** | N8 Gateway – **nur im lokalen Netz** | sobald N8 Gateway den Portal-Feed anbietet (Schnittstelle unten) |

Jedes Widget hat oben einen Punkt: 🟢 läuft · 🟡 teilweise (z. B. ein Netz offline) · 🔴 aus · ⚪ keine aktuellen Daten (dann steht
dort „Stand …“ mit der Zeit der letzten Daten).

### Einrichten (✍️ Autorensystem → 🧩 Widgets)

1. **＋ HBlink4 DMR** (bzw. Crosslink, Hotspot, Gateway) → Dashboard-Adresse des Systems eintragen
   (z. B. `https://dmr.die-n8schicht.de`, beim Hotspot die LAN-Adresse wie `http://192.168.1.20`) → **🎲 Neuer Schlüssel** → **📋** kopieren.
2. Auf dem System den Portal-Feed einschalten und den Schlüssel einfügen:
   - **HBlink4-FreeRadioID:** Admin → Einstellungen → 🔐 Zugang zum Dashboard → *Live-Daten für die Portal-Seite* an, *Sync-Schlüssel* einfügen.
   - **N8 Crosslink:** Admin → 🏠 Allgemein → *📰 Live-Daten für die Portal-Seite* an, *Sync-Schlüssel für das Portal* einfügen.
   - **N8 Hotspot:** Admin → Einstellungen → 🌐 Dashboard → *Live-Daten für die Portal-Seite* an, *Sync-Schlüssel* einfügen.
3. Hier **💾 Speichern** – das Portal ruft sofort ab und meldet „✅ Live-Daten empfangen“ oder den Grund (falscher Schlüssel,
   nicht erreichbar, System zu alt …).

<p align="center"><img src="../images/admin-widget-edit.png" alt="Widget bearbeiten" width="55%"></p>

- **Reihenfolge:** mit **▲ ▼** – von oben nach unten so, wie es auf der Portal-Seite erscheint. Die eigenen Kästen (FRN, Heute, Räume,
  Verbinden) lassen sich genauso verschieben und ausschalten, aber nicht löschen.
- **An/Aus:** der Schalter je Widget. **Titel** frei wählbar (leer = Titel des Systems), **Link** für den Knopf „▶ Live-Ansicht“
  (öffnet im selben Tab; leer = kein Knopf; die Abrufadresse sehen Besucher nie), **Zuletzt gehört** an/aus und Anzahl (3–8).
- **Seite und Abruf-Abstand** unter ⚙️ Portal-Seite: *Widgets* rechts oder links der News, *Live-Daten abrufen alle* 15–600 s (Standard 30 s).
- **🔄 Jetzt abrufen** fragt sofort; Fehler stehen in der Liste mit Zeit der letzten guten Daten.

### Wie die Daten fließen

- Das Portal fragt jedes eingeschaltete System im eingestellten Abstand (Standard **30 s**; Systeme mit ⚡ Push nur alle 15 Minuten, sie schicken selbst), **speichert die Antwort in SQLite**
  (Tabelle `portal_widgets`) und schickt sie seit 2.59 sofort per Push an die offenen Portal-Seiten. Besucher bekommen immer die **gespeicherte Kopie** – ein langsames oder ausgeschaltetes System bremst die
  Portal-Seite nie. Bleibt ein System stumm, bleiben die letzten Daten mit „keine aktuellen Daten · Stand …“ stehen.
- **Verschlüsselt mit dem Sync-Schlüssel** des Systems – wie bei Master & Backup, zusätzlich zu HTTPS. Der Schlüssel wird nie
  übertragen; jede Anfrage gilt nur einmal und höchstens 5 Minuten. Ohne Schlüssel bekommt niemand die Daten.
- Die Systeme schicken **nur, was ihre öffentliche Live-Seite zeigt**: Status, Kennzahlen, Rufzeichen/Namen, TG bzw. Raum, Zeiten –
  **keine IP-Adressen, keine Ports, keine Konten**.
- **N8 Hotspot und N8 Gateway nur im lokalen Netz:** Das Portal nimmt für sie nur LAN-Adressen an (privat, Loopback, Link-Local; der
  Name muss dorthin auflösen), und Hotspot/Gateway beantworten den Feed nur aus dem lokalen Netz. Hat man keinen Hotspot/Gateway,
  legt man einfach keins an.
- Mit **Master & Backup** gehen die Widgets (mit Schlüsseln, verschlüsselt) beim Abgleich auch auf das Backup.
- Jede Änderung steht im 📜 Protokoll (`widget_saved`, `widget_order`, `widget_deleted`).

### ⚡ Die anderen Systeme schicken selbst – live bei wenig Verkehr (seit 2.66)

<p align="center"><img src="../images/admin-widgets-push.png" alt="Widgets im Autorensystem: HBlink4 mit ⚡ Push, Crosslink noch per Abfrage" width="62%"></p>

Bisher fragte das Portal jedes System alle 30 Sekunden – eine Änderung (jemand spricht auf DMR) kam also bis zu 30 s später auf
der Portal-Seite an, und auch in ruhigen Stunden liefen **2 880 Anfragen je System und Tag**. Jetzt dreht sich das um:

- **Das System schickt selbst, sobald sich etwas ändert** – eine kleine verschlüsselte Nachricht an das Portal (Push). Das Portal
  speichert sie und gibt sie sofort per Datenstrom an die offenen Portal-Seiten weiter (siehe oben). Ein Durchgang auf HBlink4 steht
  damit **in etwa einer Sekunde** im Widget.
- **Wenig Verkehr:** gesendet wird nur bei einer **echten Änderung** (die Uhrzeit der Zusammenfassung zählt nicht), höchstens
  **1× je Sekunde**, sonst alle **5 Minuten** ein Lebenszeichen. Ein System mit Push wird nur noch **alle 15 Minuten** gefragt (damit es
  die Push-Adresse behält). In einer ruhigen Stunde sind das statt 120 nur noch etwa 16 Nachrichten – **rund 85 % weniger**, und
  trotzdem live.
- **Von selbst:** Das Portal schickt bei jeder Anfrage mit, wohin gepusht werden darf. Ein System, das Push kann, fängt damit an; eins,
  das es (noch) nicht kann, wird wie bisher im eingestellten Abstand gefragt. Nichts einzustellen.
- **Fällt der Push aus** (kein Lebenszeichen seit 6 Minuten), fragt das Portal wieder im normalen Abstand. Ist das Portal nicht
  erreichbar, versucht es das System seltener (5 s, 10 s, … höchstens alle 5 Minuten). Fragt das Portal 30 Minuten lang nicht, hört das
  System auf zu schicken.
- **Sicher wie der Feed:** derselbe Sync-Schlüssel des Widgets, jede Nachricht gilt nur einmal und höchstens 5 Minuten, höchstens
  64 KB, höchstens 2 je Sekunde und Widget. **N8 Hotspot und N8 Gateway dürfen nur aus dem lokalen Netz pushen.**
- **Im Autorensystem** (🧩 Widgets) steht bei einem System mit Push **⚡ Push** neben „✓ Live-Daten“.

**Schnittstelle für die Systeme** (HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot, N8 Gateway, N8 Client, N8 WalkiTalki …):

| | |
|---|---|
| Push-Ziel | steht in **jeder Feed-Anfrage** des Portals in `data["push"] = {"url": "https://www.…/api/n8/feed/push", "id": <Widget-Nr.>, "min": 1, "beat": 300}` |
| Senden | `POST <url>` mit Kopf `X-N8: 1`, `X-N8-Feed-Widget: <id>`, `Content-Type: application/x-n8-feed`; Körper = `n8feed.seal({"path": "/api/n8/feed/push", "ts": <jetzt>, "id": <zufällig>, "data": <Zusammenfassung wie im Feed>}, <Sync-Schlüssel>)` |
| Wann | bei geänderter Zusammenfassung (ohne `time`), höchstens alle `min` Sekunden; ohne Änderung alle `beat` Sekunden; nur bis 30 min nach der letzten Anfrage des Portals |
| Antwort | `200 {"ok": true}` · `403` falscher Schlüssel/zu alt/nicht aus dem LAN · `404` Widget unbekannt oder Portal aus · `429` zu oft |

In der Praxis sind das **drei Zeilen**, weil `n8feed.py` (in allen N8-Systemen gleich) alles mitbringt:

```python
from . import n8feed
pusher = n8feed.Pusher(lambda: einstellung("portal_key"), baue_zusammenfassung, agent="N8 Crosslink/1.31").start()

# im vorhandenen Feed-Endpunkt: die Anfrage des Portals merkt sich das Push-Ziel
blob = n8feed.answer_request(body, key, replay, baue_zusammenfassung, on_data=lambda d: (links.store(d), pusher.note(d)))
```

`baue_zusammenfassung` ist dieselbe Funktion wie für den Feed und sollte billig sein (der Pusher ruft sie jede Sekunde auf). Das System
muss das Portal per HTTPS erreichen können. Kein SSE und kein ETag nötig: das System schickt nur, wenn es etwas Neues gibt.

### 🔗 Über Kreuz in der Link-Liste (seit 2.39)

<p align="center"><img src="../images/links-n8-netz.png" alt="Link-Liste mit den N8-Systemen" width="62%"></p>

Wie Master und Backup stehen die verbundenen Systeme **über Kreuz oben in der Link-Liste**, jeweils mit ihrem **Logo** aus dem
N8schicht-Logo-Set – ein Klick, und man ist im anderen System, und von dort genauso zurück:

- **Hier im Portal:** jedes System mit eingeschaltetem Widget und Adresse (Titel = Titel des Widgets bzw. des Systems). N8 Hotspot und
  N8 Gateway sehen nur Besucher aus dem lokalen Netz (ihre Adressen sind LAN-Adressen).
- **In den anderen Systemen:** Das Portal schickt bei jedem Abruf die Liste mit – sich selbst (Portal-Domain, sonst Dashboard-Adresse; bei
  **Master & Backup** den Master **und** den Backup) und alle anderen Systeme mit Widget, aber nie das gefragte System selbst. HBlink4-
  FreeRadioID (ab 1.20.0), N8 Crosslink (ab 1.31.0) und N8 Hotspot (ab 1.14.0) zeigen sie oben in ihrer Link-Liste.
- Die Liste reist **im verschlüsselten Feed** (nur mit gültigem Sync-Schlüssel), wird dort geprüft (bekannte Systeme, nur http/https,
  höchstens 8), in `n8net.json` gehalten und verschwindet nach **24 Stunden** ohne Abruf von selbst. Nur der Master schickt sie; der
  Backup fragt die Live-Daten ab, ändert die Liste aber nicht.
- **Reihenfolge:** Master & Backup stehen immer auf **Platz 1**, danach die Systeme **in der Reihenfolge der Widgets** (Verschieben unter
  🧩 Widgets ändert auch die Link-Liste – hier und in den anderen Systemen). Eigene Links (*Darstellung → 🔗 Links*) folgen darunter,
  doppelte Adressen erscheinen nur einmal. Nichts einzustellen.

### Schnittstelle (für N8 Gateway und weitere Systeme)

Ein System, das ein Widget liefern will, braucht nur die Datei `n8feed.py` (in allen N8-Systemen gleich, nur Python-Standardbibliothek)
und einen Endpunkt:

```python
from . import n8feed
replay = n8feed.Replay()

@app.post(n8feed.PATH)                       # POST /api/n8/feed – ohne Anmeldung, eigene Verschlüsselung
async def portal_feed(request):
    key = einstellung("portal_key") if einstellung("portal_feed") else ""
    if lokal_only and not n8feed.is_local(client_ip(request)):     # Hotspot/Gateway
        return 403
    try:
        blob = n8feed.answer_request(await request.body(), key, replay, lambda: n8feed.summary(
            "gateway", titel, version, "ok", "", [("Kennzahl", 1), ...], on_air=[...], last_heard=[...]))
    except n8feed.FeedError as e:
        return 403 (404, wenn aus)
    return Response(blob, media_type=n8feed.CTYPE)
```

Format der Zusammenfassung und der Verschlüsselung: siehe Kopf von [`frnadn/n8feed.py`](../../frnadn/n8feed.py).

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
