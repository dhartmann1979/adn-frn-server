<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 🎙️ Dashboard

[← Übersicht](../../readme.md) · [Installation](installation.md) · **Dashboard** · [Admin-Portal](adminbereich.md) · [Konfiguration](konfiguration.md) · [Betrieb & Fehlersuche](betrieb.md) · [Updates](updates.md) · [Anleitungen](anleitungen.md)

Das Dashboard ist eine einzige Seite mit Tabs. Die Live-Daten liest frn_adn aus den beiden Logdateien des Java-FRN-Servers: `server_clients.log` – die vollständige Clientliste jedes Raums nach jeder Änderung, vom Autor des Servers genau dafür eingebaut – und `server.log` mit Logins, E-Mail, Client-Art, Sprechbeginn und -ende. Änderungen gehen per WebSocket sofort an alle Browser.

<p align="center"><img src="../images/live.png" alt="Live" width="90%"></p>

## Startseite wie beim DMR-Dashboard

Seit Version 2.3 ist die Live-Seite wie die Startseite von **DMR Die N8schicht** aufgebaut, ab 2.4 so, dass man am Desktop
praktisch nicht mehr scrollen muss. Seit **2.81** steht oben das **Funkdisplay** aus der Mini-Ansicht des N8-Clients,
seit **2.82** gibt es **eine einzige Raum-Leiste** für die ganze Seite:

1. **Raum-Leiste** – *Alle* und jeder Raum mit seiner Stationszahl (siehe unten)
2. **Funkdisplay + Kacheln** in **einem Kasten über die ganze Breite**, beide Hälften **gleich hoch** – links das Funkdisplay,
   rechts die Tageszahlen (2 + 2 + 1)
3. **Last heard** (links) und **Rooms** (rechts) **nebeneinander und gleich hoch**. Beide füllen den Rest des Fensters und rollen
   in sich; die Höhe passt sich an, wenn sich das Fenster ändert.

| Bereich | Inhalt |
|---|---|
| **Funkdisplay** | wer gerade spricht – siehe unten. Der frühere Bereich **On air** entfällt |
| **Kacheln** | *Online now*, *Talks today*, *Airtime today*, *Stations heard*, *Peak online* mit Uhrzeit |
| **Last heard** | eine Zeile pro Durchgang: Zeit, Avatar, Rufzeichen mit Flagge, Raum, Dauer, Band; nur der in der Raum-Leiste gewählte Raum. Am Desktop stehen alle letzten 20 Durchgänge in der Liste (sie rollt), bis 1400 px Breite ohne die Spalte *Band* |
| **Rooms** | bei *Alle* jeder Raum mit seinen Stationen untereinander, sonst nur der gewählte Raum |

### 🗂️ Eine Raum-Leiste für alles (seit 2.82)

<p align="center"><img src="../images/live-raum.png" alt="Live-Seite mit gewähltem Raum World" width="90%"></p>

Über dem Funkdisplay steht **eine** Reiterleiste: **Alle** und dann jeder Raum mit der Zahl seiner Stationen. Ein Klick schaltet
**alle Bereiche der Live-Seite** auf diesen Raum um – früher hatten *Rooms* eigene Raum-Reiter und *Last heard* einen eigenen Filter,
beide sind weg.

| Bereich | *Alle* | ein Raum gewählt |
|---|---|---|
| **Funkdisplay** | wer irgendwo spricht | nur wer in diesem Raum spricht, in Ruhe dieser Raum; spricht jemand in einem anderen Raum, steht darunter *Auf Sendung in Nachtschicht: DB0NAC*. *Zuletzt* und *Heute* gelten für den Raum |
| **Kacheln** | Zahlen des ganzen Servers | Stationen im Raum, Durchgänge, Sprechzeit, gehörte Stationen und Spitze online **dieses Raums** heute |
| **Last heard** | alle Durchgänge | nur Durchgänge in diesem Raum |
| **Rooms** | alle Räume untereinander | nur dieser Raum |

Der Browser merkt sich die Wahl. Verschwindet der Raum (geschlossen oder versteckt), gilt wieder *Alle*. Am Handy rollt die Leiste
waagrecht.

### 📟 Funkdisplay (seit 2.81)

<p align="center"><img src="../images/live-funkdisplay.png" alt="Funkdisplay und Tageszahlen in einem Kasten" width="90%"></p>

Das Funkdisplay sieht aus wie die **Mini-Ansicht des N8-Clients auf PoC-Funkgeräten** (N8-GD-88-Stil): gleiche Farben, gleiche
Monospace-Schrift, gleicher Aufbau. **Live-Einblendungen gibt es auf der Live-Seite nur noch hier** – kein eigener Bereich
*On air*, kein *ON AIR*-Abzeichen an den Raum-Reitern, kein grüner Rahmen um den Raum und auf der Live-Seite kein *On air* in der
Statusleiste (auf den anderen Reitern bleibt es dort). Ein Klick auf das große Rufzeichen öffnet die Detailansicht der Station.

| Zeile | Inhalt |
|---|---|
| **Statuszeile** (blau) | links der Zustand: **RX** (grün, jemand spricht), **zZz** (Ruhe), **AUS** (FRN-Server aus), **···** (Live-Daten getrennt oder Server startet); rechts Live-Verbindung (WLAN-Symbol, durchgestrichen wenn getrennt), 👥 Stationen online und Uhrzeit |
| **Kanalzeile** | beim Sprechen Nummer und Name des Raums, in Ruhe der Name des Servers; rechts die Position, z. B. `2/3` |
| **Großer Name** | beim Sprechen das Rufzeichen, in Ruhe Nummer und Name des Raums (gewählter oder vollster Raum) |
| **Detailzeile** | Name · Ort der Station bzw. `11 online · 6 im Raum`, bei ausgeschaltetem Server *FRN-Server aus* |
| **Kästchen** | immer zuerst **FRN** und der Zustand des Servers (**QRV** grün, **QRL** gelb beim Start, **QRT** rot); beim Sprechen Client-Art (Crosslink, Gateway, Nur PC, Parrot), Band und Länderkürzel, in Ruhe die maximale Sendezeit des Raums (`TOT 3:00`) |
| **Zustand** | **Empfang** mit laufender Zeit, darunter die Beschreibung der Station oder `max. 180 s`; sprechen mehrere Räume gleichzeitig, steht dort *Auch auf Sendung: DL2XYZ (World)* |
| **Zuletzt / Heute** | letzter Durchgang mit Rufzeichen, Name und *vor … min*; Durchgänge und Sprechzeit von heute |
| **Pegelfeld** | Das Portal hört kein Audio, deshalb zeigt der Balken statt eines erfundenen Pegels die **Sendezeit**: mit `TOT` gemessen an der maximalen Sendezeit des Raums und rechts die Restzeit, ohne TOT an 3 Minuten mit der laufenden Zeit. Grün, ab 70 % gelb, ab 90 % rot |

<p align="center"><img src="../images/live-funkdisplay-ruhe.png" alt="Funkdisplay in Ruhe" width="60%"></p>

Das Display bleibt immer dunkel – auch im hellen Farbschema *Daylight* –, wie ein echtes Funkgerät-Display.

**Comings & goings** (Logins und Logouts) steht seit 2.4 im Tab **📈 Statistics** ganz unten.

Unter 1100 px Breite (Tablet, Handy) ist alles einspaltig: Funkdisplay, darunter die Kacheln (Tablet 5 in einer Reihe, Handy 3 + 2), Räume, Last heard (5 bzw. 8 Einträge, **Show all**).

<p align="center"><img src="../images/rooms-avatars.png" alt="Raumliste mit Client-Avataren und Rollen" width="60%"></p>

**Avatar = Client-Software.** Jede Station zeigt als Bild, woher sie kommt: **DMR**, **Zello**, **SVX** (SvxLink), **EL** (EchoLink),
**ASL**, **YSF**, **D★**, **M17**, TeamSpeak/Mumble, Crosslink, Funk-Gateway (Antenne), PC/App (Monitor) oder der Parrot.
Erkannt wird das an Band, Beschreibung und Client-Art; der Admin kann jedes Bild durch ein eigenes ersetzen
([Admin → Theme → Client logos](adminbereich.md#-theme)).

**Rollen:** 👑 *Server owner*, ⭐ *Room owner* und 🛡️ *Admin* des Raums stehen direkt **hinter dem Avatar und vor dem Rufzeichen**. Ein grüner Punkt hinter
dem Rufzeichen heißt: spricht gerade.

## Kopfzeile und Menü

Wie bei HBlink4-FreeRadioID und N8-HotSpot gibt es oben **ein** Menü: links Logo, Titel und Untertitel, in der Mitte die **Reiter**,
rechts Links-Knopf und Anmeldung. Direkt darunter hängt eine schmale **Statusleiste** – bewusst niedriger als das Menü –, die nur den
Zustand der Dienste zeigt. Beides bleibt beim Scrollen oben stehen.

<p align="center"><img src="../images/header-desktop.png" alt="Kopfzeile mit Menü und Statusleiste" width="95%"></p>

**📰 News-Ticker (seit 2.63):** Unter Kopfzeile und Statusleiste läuft eine schmale Leiste mit den neuesten Schlagzeilen der
Portal-Seite – anhalten mit der Maus, Klick öffnet den Artikel. Ein- und ausschalten unter ✍️ Autorensystem → ⚙️ Portal-Seite, Details in
[Portal → News-Ticker](portal.md#-news-ticker-unter-der-kopfzeile-seit-263).

**Rolle hinter dem Titel:** `[Master]` (grün), `[Backup]` (gelb) oder `[Standalone]` (grau, Einzelserver) – je nach
*Einstellungen → 🔁 Master & Backup*, auch im Browser-Tab. So ist sofort klar, auf welchem Server man gerade ist.

<p align="center"><img src="../images/kopf-rolle.png" alt="Kopfzeile des Backups mit [Backup]" width="95%"></p>

**Menü**

| Eintrag | Bedeutung |
|---|---|
| 🎙️ Live · 📈 Statistics · 📇 Stations · 💬 Chat | die Reiter; *Chat* nur mit Berechtigung |
| ⚙️ Admin | erscheint nach dem Login für Admins als eigener Menüpunkt (gestrichelt umrandet) |
| 🔗 Links ▾ | das Link-Menü (siehe unten) |
| 🔐 Anmelden | ganz rechts; öffnet das [Anmeldefenster](sicherheit.md#anmeldung). Angemeldet steht dort **Avatar + Name ▾** – das Menü darunter enthält Rolle, 🔑 Mein Konto (Passwort), ✉️ Webmail, ⚙️ Admin und ⏻ Abmelden |

**Statusleiste** – der farbige Punkt sagt den Zustand: grün = ok, gelb = wartet, rot = Problem, blau = Info.

| Anzeige | Bedeutung |
|---|---|
| Live data | Verbindung des Browsers zum Dashboard steht; rot: *Live data offline*, wird automatisch neu aufgebaut |
| FRN server | Der Dienst `frn-server` läuft und lauscht auf seinem Port; rot mit Grund (gestoppt, SystemManager-Fehler) |
| n online | Stationen in allen sichtbaren Räumen (ohne Parrot) |
| On air / Quiet (rechts) | wer gerade spricht bzw. 💤 *Quiet* – nicht auf der Live-Seite, dort zeigt es das Funkdisplay |

Wer gerade spricht, steht im **Funkdisplay** der Live-Seite (dort fehlt deshalb *On air* in der Statusleiste). Das Farbschema (7 Profile, darunter das helle *Daylight*, jede Farbe frei wählbar) stellt der Admin unter **Admin → Theme** ein.

Unten auf jeder Seite steht die **Fußzeile** mit © Die N8schicht, der installierten Version mit Commit und deren Datum.

### 🔗 Link-Menü

Das Menü zeigt die eigenen Links des Betreibers – für alle, auch ohne Login. Es gibt zwei Darstellungen:

Jeder Weblink kann sein Website-Site-Icon anzeigen. Das Dashboard cached die abgerufenen Icons in SQLite und zeigt andernfalls das konfigurierte Fallback-Emoji.

<p align="center"><img src="../images/links-menu.png" alt="Link-Menü" width="62%"> <img src="../images/links-bar.png" alt="Knopfreihe" width="95%"></p>

*Button with drop-down menu* öffnet die Liste unter dem Knopf (Esc oder Klick daneben schließt sie); *Row of buttons* zeigt alle Links als Reihe unter der Kopfzeile. Ein Link `#stations` wechselt zu diesem Reiter. Einrichten: [Anleitungen → Link-Menü](anleitungen.md#-link-menü-einrichten).

### Am Smartphone

Oben stehen Logo, Titel sowie Links und Benutzer als Symbole, darunter die Reiter in voller Breite (*Stats* statt *Statistics*).
Die Statusleiste bleibt eine einzige, niedrige Zeile.

<p align="center"><img src="../images/header-mobile.png" alt="Kopfzeile am Smartphone" width="45%"> <img src="../images/live-mobile.png" alt="Live am Smartphone" width="30%"></p>

## Tab 🎙️ Live

Die Abschnitte lassen sich wie beim DMR-Dashboard mit **▾** zuklappen; der Browser merkt sich das.

- **Funkdisplay** – wer gerade spricht, mit Rufzeichen, Name, Ort, Client-Art, Band und laufender Zeit (siehe oben); auch der Parrot erscheint hier, wenn er einen Durchgang abspielt.
- **Today** – Online jetzt, Durchgänge, Sprechzeit, gehörte Stationen und Spitzenwert heute, im selben Kasten wie das Funkdisplay.
- **Rooms** – jeder Raum mit seinen Stationen, Avatar = Client-Software (siehe oben), danach 👑/🛡️, das Rufzeichen und das N8-Abzeichen (siehe unten); rechts Band und Dauer; 🔇 stumm. Die Stationsliste sortiert Crosslinks zuerst, dann Admins/Owner, QRV, QRL und die übrigen Stationen. **PC Only steht immer am Ende.** 🔒 = auf dem Dashboard versteckt (nur nach Login).
- **Last heard** – die letzten Durchgänge mit Dauer laut FRN-Server, für den in der Raum-Leiste gewählten Raum; neben den Räumen, gleich hoch.

Ein Klick auf eine Station öffnet ihre Detailansicht. Moderiert wird – wie bei FRN üblich – im FRN-Client als Owner oder Admin (Rechtsklick auf die Station); das Dashboard zeigt das Ergebnis sofort an.

### 🛡️ Raum-Admins setzen ohne Owner (seit 2.78)

Der Java-FRN-Server nimmt *Admin vergeben* (`AA`) und *Admin entziehen* (`DA`) nur vom **Server-Owner** an. Wer als Raum-Owner
oder Admin im FRN-Client (oder im N8-Client) einen Admin ernennen will, bekommt deshalb oft *„nicht bestätigt“*. Im Portal geht
es ohne den Owner:

<p align="center"><img src="../images/raum-admin-setzen.png" alt="Stationsfenster mit „Zum Admin machen“" width="60%"></p>

1. Als **Admin des Portals** anmelden und in **🎙️ Live** auf die Station klicken.
2. Im Stationsfenster steht für jeden Raum, in dem die Station gerade ist, **🛡️ Admin in &lt;Raum&gt;** mit dem Knopf
   **Zum Admin machen** bzw. **Admin-Rechte entziehen**. Server-Owner und Raum-Owner haben keinen Knopf – sie haben im Raum
   ohnehin alle Rechte.
3. Das Portal schreibt die Station mit Client-ID, E-Mail, Rufzeichen, Name, Typ, Band, Land und Ort in die Admin-Liste des
   Raums (`acl/AdminListNN.xml`, vorher wird die alte Datei unter `acl/backups/` gesichert) – genau wie *Add to list* unter
   **⚙️ Admin → 🛡️ Lists**. Beim Entziehen fallen alle Einträge weg, die über ID, E-Mail oder Rufzeichen zur Station passen.
4. Der FRN-Server liest die Liste beim **Neustart**: oben erscheint der Hinweis zum Neustart, die verbundenen Stationen verbinden
   sich danach von selbst wieder.

<p align="center"><img src="../images/raum-admin-wartet.png" alt="Admin gesetzt, wartet auf Neustart" width="60%"> <img src="../images/raum-admin-liste.png" alt="Stationsliste mit blassem Admin-Abzeichen" width="34%"></p>

Bis zum Neustart zeigt das Portal die neue Rolle schon an, aber **blass mit gestricheltem Rand** und mit dem Hinweis
**⏳ nach Neustart des FRN-Servers**; der N8-Client bekommt sie als `pending`. Nach dem Neustart meldet sich die Station neu an
und das Abzeichen ist normal. Ändert jemand die Admin-Liste in der Zwischenzeit anders (FRN-Client des Owners, *Lists*), gilt
wieder die Liste. Jede Vergabe steht im Ereignisprotokoll (*„… is admin now in … (set in the portal …)“*) und im Änderungsprotokoll
mit dem Namen des Portal-Admins. API: `POST /api/admin/room-admin` mit `{"room", "id", "admin": true|false}` (Admin-Login,
Header `X-N8: 1`).

### 👑 Rollen und 🌙 N8-Client (seit 2.46)

<p align="center"><img src="../images/station-n8.png" alt="Detailansicht mit Rolle Admin und N8-Client 1.22.0 · Windows" width="60%"></p>

- **Rolle** – 👑 *Server owner* (Besitzer des Servers, gelb), ⭐ *Room owner* (Besitzer des Raums, `NETOWNER`, orange), 🛡️ *Admin* (blau) –
  dieselben Abzeichen wie im N8-Client und im DMR-Dashboard. Sie steht in der **Stationsliste** vor dem Rufzeichen, in der
  **Detailansicht** als Pill und im Reiter **📇 Stations** (zuletzt gesehene Rolle).
- **Woher die Rolle kommt (seit 2.77)** – aus den Dateien, mit denen der Java-FRN-Server selbst arbeitet, nicht mehr aus der Anmeldung:
  Server-Owner = `server_owner` und Raum-Owner = `netNN_owner` in der `server.properties`, Admins = `acl/AdminListNN.xml` des Raums
  (Treffer über Client-ID, E-Mail oder Rufzeichen). Das Portal liest die Dateien nur neu, wenn sich eine ändert (Prüfung alle 3 s).
  Hat ein Raum keine Admin-Liste, zählt die `AL=` der Anmeldung. Bis 2.76 galt nur `AL=` plus eine Vermutung nach jedem `AA`/`DA` –
  ein später entzogener Admin behielt sein Abzeichen, ein abgelehnter Befehl wurde trotzdem angezeigt, und nach einem Neustart
  des Dashboards fehlten die Rollen.
- **Sofort nach der Vergabe** – ernennt ein Owner, Raum-Owner oder Admin eine Station zum Admin (`AA`) oder entzieht die Rechte (`DA`),
  zeigt das Portal die neue Rolle sofort – seit 2.77 **blass mit gestricheltem Rand**, bis der FRN-Server sie in seine Admin-Liste
  geschrieben hat. Ändert sich die Liste nicht innerhalb von 20 s, gilt wieder der Stand der Liste und das Ereignisprotokoll meldet
  *„⚠ … nicht bestätigt“*. Stummschalten/Aufheben (`MC`/`UM`) erscheint ebenfalls sofort. Diagnose für Admins:
  `GET /api/admin/moderation` → `roles` (gelesene Admin-Listen, Rolle und offene Vergabe jeder Station).
- **N8-Abzeichen** – hinter dem Rufzeichen, wenn die Station den **N8-Client** nutzt; der Tooltip und die Detailansicht nennen Version,
  System und bei Crosslink/Gateway die Betriebsart, z. B. *N8-Client 1.22.0 · Linux · Gateway*. Ist die Station gerade nicht online,
  zeigt die Detailansicht den zuletzt gemeldeten Stand mit Zeit.

**Wie der N8-Client erkannt wird:** Die FRN-Anmeldung bleibt unverändert – jeder FRN-Client und jeder FRN-Server funktioniert wie
bisher. Der N8-Client meldet sich nach dem Verbinden zusätzlich hier im Portal: `POST /api/n8/hello` (Header `X-N8: 1`, ohne
Portal-Login) mit Rufzeichen, der Kennung aus der FRN-Anmeldung (`ID`), Raum, Name, Version, System und Betriebsart, danach einmal
pro Minute. Das Portal nimmt die Meldung nur an, wenn

0. 🔒 sie **über HTTPS** kommt (seit 2.72) – die Kennung ist der Beweis und darf nie im Klartext unterwegs sein. Über HTTP
   antwortet das Portal **426 „HTTPS required“**, glaubt nichts und speichert nichts. Hinter einem Reverse-Proxy auf demselben
   Rechner zählt dessen `X-Forwarded-Proto: https`; von außen mitgeschickt zählt der Kopf nicht. Ohne Zertifikat (Portal nur
   unter `http://IP:8080`) wird der N8-Client deshalb nicht erkannt – HTTPS einschalten. Der N8-Client (ab 1.26.0) spricht das
   Portal ohnehin nur noch über HTTPS mit geprüftem Zertifikat an und folgt keiner Umleitung auf `http://`,
1. eine Station mit diesem Rufzeichen und dieser Kennung gerade **online** ist (sonst 404) – gesucht wird zuerst im genannten Raum,
   seit 2.47.1 auch in allen anderen; die Kennung zählt mit und ohne `~` und unabhängig von Groß-/Kleinschreibung,
2. die Kennung passt – sie ist der Beweis. Nur wenn das Portal die Kennung der Station nicht kennt (z. B. nach einem Neustart des
   Dashboards), muss die Anfrage von der **Adresse der FRN-Verbindung** kommen, sofern beide vergleichbar sind (sonst 403),
3. höchstens **20 Meldungen pro Minute** von einer Adresse kommen (sonst 429).

**Fehlersuche (seit 2.47.1):** Abgelehnte Meldungen stehen im Ereignisprotokoll (*„N8-Client 1.23.1 of DL1ABC not recognised (404: …)“*,
höchstens einmal in 10 Minuten je Station und Grund). Admins sehen die letzten 50 Meldungen mit Ergebnis unter
**`GET /api/admin/n8hello`** (Zeit, Adresse, Rufzeichen, Raum, Version, Status, Grund). `GET /api/n8/hello` antwortet ohne Login mit
`{"ok": true, "n8hello": 1, "version": …, "https": true}` – so prüft man, ob unter einer Adresse das Portal läuft und ob die
Anfrage als verschlüsselt erkannt wurde. Port 80 leitet POST-Anfragen mit **308** auf HTTPS um (Methode bleibt POST) und
verarbeitet selbst nichts – ältere N8-Clients (1.23.1–1.24.0), die noch HTTP probierten, wechseln so dauerhaft auf HTTPS.
Abgelehnte Klartext-Meldungen stehen mit Status 426 in `/api/admin/n8hello` und im Ereignisprotokoll.

**Moderations-Diagnose (ab 2.74):** Wirkt Stummschalten, Sperren oder Admin-Vergabe nicht, zeigt
**`GET /api/admin/moderation`** die letzten 30 Moderationsbefehle der Stationen (`MC`, `UM`, `BC`, `UC`, `AA`, `DA`, `AT`, `DT`,
`ETX`, `RTX`, `ENA`, `TXR`) mit Absender, Zugang, Ziel-ID, ob eine Station mit dieser ID angemeldet ist, ob der Server den
Absender danach getrennt hat, und allen Log-Zeilen der folgenden 6 Sekunden. Eine Trennung oder Fehlermeldung steht zusätzlich
als „⚠ Moderation …“ im Ereignisprotokoll.

Die Antwort nennt für jede Station im Raum Rolle und N8-Kennung – so zeigt der Client dieselben Abzeichen, auch wenn das Dashboard
nicht öffentlich ist. Das Ereignisprotokoll vermerkt *„DL1ABC uses N8-Client 1.22.0 (windows, client)“*. Gespeichert werden nur
Name, Version, System und Betriebsart (Tabelle `stations`, Spalten `app`, `app_ts`, `role`) – keine weiteren Daten.

## Tab 📈 Statistics

Zeitraum *Today, 24 h, 7/30/90 days, 1 year* und Maß *Airtime* oder *Talks*.

<p align="center"><img src="../images/stats-30d.png" alt="Statistik" width="90%"></p>

- **Top stations** und **Activity per room**
- **Stations online** – Maximum, alle 5 Minuten gemessen
- **When is talked** – Wochentag × Uhrzeit
- Tabellen **Rooms** und **Most active stations**
- **Comings & goings** – Logins und Logouts, live (die letzten 40)

<p align="center"><img src="../images/stats-feed.png" alt="Comings & goings im Statistik-Tab" width="90%"></p>

Für lange Zeiträume rechnet frn_adn mit Tagessummen und speichert Ergebnisse im Cache.

## Tab 📇 Stations

Alle gehörten Stationen mit Suche (Rufzeichen, Name, Ort, Land) und Filtern *Online now* und *Talked (30 d)*. Vor dem Rufzeichen
die zuletzt gesehene Rolle (👑/⭐/🛡️), dahinter das N8-Abzeichen für Stationen mit N8-Client.

<p align="center"><img src="../images/stations.png" alt="Stationen" width="90%"></p>

## Tab 💬 Chat

Öffentliche Textnachrichten aus den Räumen. Wer den Chat sieht, stellt der Admin ein (Vorgabe: nur Admins). Private Nachrichten zwischen Stationen werden nicht gespeichert.

### ✍️ Als Admin schreiben (seit 2.37)

<p align="center"><img src="../images/chat-schreiben.png" alt="Raum-Chat: als Admin schreiben" width="95%"></p>

- Angemeldete **Admins** sehen über dem Chat eine Eingabezeile: **Raum wählen**, Text eingeben, **📤 Senden** (oder Enter). Die Nachricht
  geht an **alle im Raum** – in jedem FRN-Client, wie von einer Station geschrieben – und erscheint sofort auch im Dashboard.
- **Wie das geht:** Der Java-FRN-Server nimmt Textnachrichten nur von FRN-Clients an. Das Dashboard meldet sich deshalb mit einem
  **eigenen FRN-Konto** als kleiner PC-Client im Raum an (Rufzeichen und Name wie eingestellt, „PC Only“), schreibt und bleibt einige
  Minuten im Raum (Vorgabe 10 min, oder dauerhaft), damit weitere Nachrichten sofort rausgehen. Danach meldet es sich ab.
- **Absender:** das eingestellte Rufzeichen (z. B. `DL0ADN`), auf Wunsch mit dem Namen des Admins davor: `[dennis] Hallo Runde`.
- Höchstens 400 Zeichen, eine Zeile, `<` `>` werden ersetzt; höchstens 20 Nachrichten pro Minute je Admin. Jede Nachricht steht im 📜 Protokoll (`chat_sent`).
- **✕** an jeder Nachricht löscht sie (nur Admins, nur im Dashboard), **🧹 Bereinigen** leert den Chat des gewählten Raums bzw. ganz.

**Einrichten:** *⚙️ Einstellungen → 💬 Raum-Chat*

<p align="center"><img src="../images/admin-chat-einstellungen.png" alt="Einstellungen → Raum-Chat" width="90%"></p>

| Einstellung | Standard | Wirkung |
|---|---|---|
| Admins dürfen im Chat schreiben | an | Eingabezeile im Reiter 💬 Chat |
| Absender (Rufzeichen) / Name | – / Dashboard | so erscheint der Schreiber in den Clients |
| FRN-Konto: E-Mail / Passwort | – | **ein eigenes FRN-Konto** für den Chat – am SystemManager über *📧 FRN-Passwort anfordern* (eigenes Rufzeichen/Name, z. B. „Dashboard“), Stand-alone unter *🔑 FRN-Konten*. Nicht das Konto des Servers – der SystemManager lässt dasselbe Konto nicht doppelt zu |
| Name des Admins vor dem Text | an | `[benutzer] Text` |
| Nach dem Schreiben im Raum bleiben | 10 min | 2 · 5 · 10 · 30 · 60 min oder **immer** (dann steht das Rufzeichen dauerhaft in der Teilnehmerliste) |

### 🧹 Geplante Bereinigung (seit 2.37)

| Einstellung | Standard | Wirkung |
|---|---|---|
| Chat-Verlauf bereinigen | nur nach Tagen | **Nur nach den Tagen unter 🗄️ Daten** (wie bisher, Vorgabe 30) · **jeden Tag um …** · **jede Woche am …** · **jeden Monat am 1. um …** |
| Wochentag / Zeit | Montag / 04:00 | wann (Ortszeit des Servers) |
| Letzte Stunden behalten | 0 | 0 = Chat ganz leeren, sonst bleiben die letzten N Stunden |

Die Bereinigung läuft zur geplanten Zeit einmal (nicht schon beim Einschalten des Plans); über der Eingabezeile steht, wann die nächste ist.
Gelöscht wird nur, was das Dashboard gespeichert hat – die FRN-Clients behalten ihren Verlauf. Protokoll: `chat_cleaned`, `chat_deleted`.
Die Einstellungen *💬 Raum-Chat* gelten je Server (bei Master & Backup braucht jeder sein eigenes Chat-Konto).

## Login

<p align="center"><img src="../images/login.png" alt="Login" width="40%"></p>

Ohne Anmeldung sieht man die öffentliche Ansicht – Funkdisplay, Räume, Last heard und Statistik, aber keine E-Mail- oder IP-Adressen und keine versteckten Räume:

<p align="center"><img src="../images/live-public.png" alt="Öffentliche Ansicht ohne Login" width="90%"></p>

Ist die öffentliche Ansicht abgeschaltet, sehen nur angemeldete Benutzer das Dashboard. E-Mail- und IP-Adressen der Stationen sehen nur Admins.

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
