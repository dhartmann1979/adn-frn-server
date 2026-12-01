<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 🔁 Master & Backup

Zwei FRN-Server mit derselben Konfiguration: **frn.auf-der-nachtschicht.de** ist der **Master**, hier pflegst du Räume,
Zugangslisten, Server-Listen und FRN-Konten. **frn-backup.auf-der-nachtschicht.de** ist das **Backup**. Es holt sich die
Konfiguration des Masters **zu jeder vollen Stunde** und auf Knopfdruck. Die beiden unterscheiden sich also höchstens um eine Stunde.

<p align="center"><img src="../images/admin-cluster.png" alt="Master & Backup auf dem Master" width="90%"></p>

**Admin → Betrieb → ⚙️ Einstellungen → 🔁 Master & Backup**

## Wer macht was?

| | |
|---|---|
| **Ausfall** | Erledigt **FRN selbst**: Jeder Server nennt seinen Clients eine Ausweichadresse (`backup_server_addr`). Ist der Server weg, verbinden sich die Clients von selbst dorthin. Mit gesetzter Rolle ist das automatisch der Partner – mit **seiner echten FRN-Adresse und seinem FRN-Port** (siehe „📌 MAIN und BACKUP an die Clients geben“), solange unter *FRN-Server → Ausweichserver* nichts anderes steht. |
| **Abgleich** | Das Backup holt sich zu jeder vollen Stunde (ein paar Sekunden danach) die Konfiguration vom Master. **🔄 Jetzt abgleichen** geht auf beiden Servern: auf dem Backup holt es sofort, auf dem Master bittet es das Backup darum. |
| **Wartung** | Von Hand auf dem Master: **🛠️ An das Backup übergeben** und danach **↩️ Vom Backup zurückholen** (siehe unten). |
| **Verirrte Stationen** | **🧲 Stationen zum Master zwingen** – auf Master und Backup, jederzeit (siehe unten). Auf Wunsch auch automatisch. |
| **Updates** | **⬆️ Updates beider Server**: für Master und Backup je **🔍 Prüfen** und **⬆️ Jetzt aktualisieren** (siehe unten). |

## Einrichten

1. **Auf dem Master:** Rolle **Master**, *Dashboard des Partners* = `https://frn-backup.auf-der-nachtschicht.de`,
   **🎲 Neuer Schlüssel** → Schlüssel kopieren → **Speichern**.
2. **Auf dem Backup:** Rolle **Backup**, *Dashboard des Partners* = `https://frn.auf-der-nachtschicht.de`, denselben
   **Sync-Schlüssel** einfügen, *Jede volle Stunde abgleichen* an → **Speichern** → **🔄 Jetzt abgleichen**.
3. Auf beiden Servern unter **🔑 FRN-Konten** das jeweils **eigene** FRN-Konto eintragen (für das Backup vorher mit
   **📧 FRN-Passwort Backup** und einer anderen E-Mail anfordern).
4. In beiden Kästen steht jetzt beim *Partner* ein grüner Haken mit Name, Rolle, Version und Stationen. Im Kopfbereich steht
   hinter dem Titel **[Master]** bzw. **[Backup]** (ohne Rolle: **[Standalone]**).

Beide Server müssen dieselbe Version haben (mindestens 2.17.0). Die Uhren müssen stimmen (± 5 Minuten), sonst lehnt der
Partner die Anfrage ab.

<p align="center"><img src="../images/admin-cluster-backup.png" alt="Master & Backup auf dem Backup" width="90%"></p>

## 🔑 FRN-Konten von Master und Backup

Im Kasten *Master & Backup* steht unter **🔑 FRN-Konten beim SystemManager**, mit welchem Konto jeder der beiden Server beim
SystemManager angemeldet ist: E-Mail, ob ein Passwort gesetzt ist, und die Serveradresse. Den Partner zeigt er, sobald einmal
abgeglichen oder der Status abgerufen wurde. Steht dort zweimal dieselbe E-Mail, wird sie rot.

Darunter trägst du direkt das **FRN-Konto dieses Servers** ein (E-Mail und Passwort, **💾 Konto speichern**). Das ist dasselbe Feld
wie unter *Einstellungen → SystemManager*. Am besten richtest du das Konto ein, **bevor** du die Rolle setzt und das erste Mal
abgleichst. Der Abgleich fasst die FRN-Konten **nie** an: Jeder Server behält sein eigenes, auch beim stündlichen Abgleich und
nach einer Übergabe. Die E-Mail des Partners nimmt das Feld nicht an.

## 🔒 Schutz: nie zwei Server mit demselben FRN-Konto

Der SystemManager lässt ein FRN-Konto nur auf **einem** Server online. Melden sich Master und Backup mit derselben E-Mail an,
werfen sie sich gegenseitig raus („wrong FRN password“ / „wrong credentials“), und am Ende sind oft **beide** offline. Deshalb:

- **Jede Verbindung zwischen den beiden** (Abgleich, Statusabruf, Übergabe) trägt die Kennung des FRN-Kontos mit (nur ein Hash der
  E-Mail, verschlüsselt). Beide Server merken sich die Kennung des Partners.
- **Das Backup sperrt sich selbst:** Hat es dasselbe Konto wie der Master, **stoppt es seinen FRN-Server und hält ihn gesperrt**.
  Der Keep-Alive startet ihn nicht, „▶ Start“ wird abgelehnt, nach einem Abgleich oder Neustart bleibt er aus, und beim Hochfahren
  wird er gleich wieder gestoppt. Der Master bleibt immer online.
- **Speichern wird verweigert:** Wer auf einem der beiden unter *SystemManager* die E-Mail des anderen einträgt, bekommt
  „Dieses FRN-Konto verwendet schon der Master/das Backup“.
- **Freigabe von selbst:** Sobald auf dem Backup ein **eigenes** FRN-Konto gespeichert ist, wird die Sperre aufgehoben und sein
  FRN-Server startet.
- Im Kasten *Master & Backup* steht dann rot „⛔ Master und Backup verwenden dasselbe FRN-Konto“ und auf dem Backup
  „🔒 FRN-Server hier gestoppt und gesperrt“. Jede Sperre und Freigabe steht im Protokoll (`cluster_guard`).

Stand-alone-Server (ohne SystemManager) sind ausgenommen – dort gibt es kein Konto beim SystemManager.

## 🔁 FRN-Clients kehren zum Master zurück

Das öffentliche `/api/info` nennt unter `cluster` Master und Backup (Host, FRN-Port, Wartung). **N8 Crosslink** (ab 1.21.0) liest
das, behandelt den Master immer als Priorität 1 und wechselt nach einem Ausfall vom Backup **von selbst zurück**, sobald der Master
wieder sauber läuft (3 Prüfungen im Minutentakt, zwischen zwei Durchgängen). Während einer Wartung bleibt er auf dem Backup.
Normale FRN-Clients bleiben nach einem Ausfall auf dem Backup – bis du sie mit **🧲 Stationen zum Master zwingen** zurückschickst
(oder das automatisch erledigen lässt, siehe nächster Abschnitt).

## 🧲 Verirrte Stationen zum Master zwingen

Fällt der Master kurz aus (Neustart, Java-Update, Netzwerk-Hänger), wechseln die Stationen zum Backup – und **bleiben dort**, auch
wenn der Master längst wieder läuft. Im Kasten steht dann unter **📡 Stationen**, wie viele Stationen auf Master und Backup verbunden
sind, und beim Backup „⚠️ verirrt – sie gehören auf den Master“.

<p align="center"><img src="../images/admin-cluster-zurueck.png" alt="Stationen zum Master zwingen – Rückfrage" width="45%"></p>

**🧲 Stationen zum Master zwingen** geht **auf beiden Servern** (auf dem Master bittet er das Backup darum, verschlüsselt):

1. Geprüft wird vorher: Der Master ist erreichbar, sein FRN-Server **läuft** und er ist **nicht in Wartung**. Sonst passiert nichts –
   die Stationen hätten kein Ziel.
2. Der FRN-Server des Backups **stoppt**. Die Stationen verlieren kurz die Verbindung und gehen zu ihrer Ausweichadresse – das ist
   beim Backup der Master.
3. Nach der **Pause** (Einstellung *Pause beim Zurückschicken*, Standard 20 Sekunden, 5–120) startet der FRN-Server des Backups
   wieder – bereit für den nächsten Ausfall. Während der Pause steht „⏳ wird zurückgeschickt“ im Kasten. Startet das Dashboard in
   dieser Zeit neu, holt es den Start nach.

Wer gerade auf dem Backup sendet, wird dabei unterbrochen – die Rückfrage sagt das. Jeder Vorgang steht unter **Zuletzt
zurückgeschickt** und im Protokoll (`cluster_return`).

### 👑 MAIN / 🛟 BACKUP im Stationsfenster

<p align="center"><img src="../images/station-main-backup.png" alt="Stationsfenster mit MAIN- und BACKUP-Knopf" width="60%"></p>

Klickst du irgendwo im Dashboard auf eine Station, steht im Fenster direkt unter dem Kopf die Leiste **SERVER** mit zwei Knöpfen:

- **👑 MAIN** und **🛟 BACKUP** öffnen das Dashboard des jeweiligen Servers (der eigene im selben Tab, der Partner in einem neuen).
- Der Server, mit dem die Station **gerade verbunden** ist, ist grün umrandet und hat einen Punkt ●. Daneben steht
  „mit dem MAIN verbunden“ oder gelb „mit dem BACKUP verbunden – gehört auf den MAIN“. Admins sehen das auf **beiden** Servern
  (der Partner wird verschlüsselt gefragt, welche Rufzeichen dort verbunden sind); Gäste sehen nur, ob sie auf diesem Server ist.
- Ist die Station auf dem BACKUP (und keine Wartung), gibt es für Admins **🧲 Zum MAIN zwingen**. FRN kann keine **einzelne**
  Station umziehen – der Knopf macht dasselbe wie *Stationen zum Master zwingen*: Der FRN-Server des BACKUP stoppt kurz, **alle**
  dort verbundenen Stationen wechseln zum MAIN. Die Rückfrage sagt das.

**Automatisch:** Mit *Verirrte Stationen selbst zurückschicken* (Einstellung auf dem **Backup**) prüft das Backup alle 5 Minuten:
Sind Stationen hier, obwohl der Master läuft? Zurückgeschickt wird nur, wenn der Master **seit mindestens 10 Minuten** läuft, **nicht
in Wartung** ist und auf dem Backup **gerade niemand sendet**. Standard: aus.

Auch **↩️ Vom Backup zurückholen** (Ende der Wartung) arbeitet jetzt so: stoppen, Pause, starten – statt eines schnellen Neustarts,
nach dem manche Stationen gleich wieder auf dem Backup landeten.

## ⬆️ Updates beider Server

Unter **⬆️ Updates beider Server** stehen Master und Backup als zwei gleich hohe Blöcke nebeneinander – egal, auf welchem der beiden
du gerade angemeldet bist. Jeder Block zeigt die Version des Dashboards (mit Commit) und des Java-FRN-Servers, ob es etwas Neues gibt
(mit den neuen Commits) und das Ergebnis des letzten Updates.

- **🔍 Prüfen** fragt GitHub und freeradionetwork.de sofort (sonst gilt das Ergebnis der letzten 10 Minuten).
- **⬆️ Jetzt aktualisieren** installiert, was neu ist:
  - den **Java-FRN-Server** – er startet neu, seine Stationen wechseln kurz zum Partner. **Beim Master schickt das Backup sie danach
    von selbst zurück** (sobald der Master wieder läuft).
  - das **Dashboard** – wie unter *System → Update* als root über `scripts/n8-admin.sh update --auto`: vorspulen, Python-Pakete,
    **Berechtigungen prüfen und korrigieren**, Neustart, Prüfung, sonst Rückkehr zur vorigen Version. Ein Passwort ist dafür nicht nötig.
- Der Block zeigt „⏳ Update läuft“, fragt alle 8 Sekunden nach und meldet die neue Version. Wird **dieser** Server aktualisiert, lädt
  die Seite danach neu.
- Der Partner wird über die **verschlüsselte Verbindung** angesprochen (Sync-Schlüssel), genau wie beim Abgleich.

Damit das beim Partner geht, muss er selbst schon **2.31.0** oder neuer haben. Ältere Versionen meldet der Block: dann einmal dort
unter *System → Update* (oder auf seiner Konsole `sudo ./scripts/update.sh`) aktualisieren – danach geht alles von hier aus.

## 📌 MAIN und BACKUP an die Clients geben

**Was FRN kann:** In der Antwort auf die Anmeldung eines Clients schickt der FRN-Server **genau eine** Ausweichadresse mit
(`BN` = Adresse, `BP` = Port; in `server.properties` `backup_server_addr` / `backup_server_port`). Fällt der Server weg, verbindet
sich der Client dorthin. Ein zweites Feld, eine Web-Adresse (URL) oder eine Liste kennt das Protokoll nicht.

**So nutzt adn-frn-server das:** Jeder Client bekommt beim Verbinden **den jeweils anderen Server**:

| Client verbunden mit | bekommt beim Verbinden |
|---|---|
| 👑 **MAIN** (Master) | 🛟 **BACKUP** – FRN-Adresse und Port des Backups |
| 🛟 **BACKUP** | 👑 **MAIN** – FRN-Adresse und Port des Masters |

Damit kennt jeder Client beide: den, mit dem er verbunden ist, und den anderen als Ausweichserver. Adresse und Port meldet der
Partner selbst über die verschlüsselte Verbindung (bei jedem Abgleich und Statusabruf) – auch wenn sein FRN-Port ein anderer ist
oder sein Dashboard unter einem anderen Namen läuft. Solange der Partner sich noch nicht gemeldet hat, gilt der Host aus
„Dashboard des Partners“ mit dem eigenen FRN-Port. Ändert sich die Adresse, wird `server.properties` neu geschrieben; der Java-Server
übernimmt sie beim nächsten Neustart (Hinweis „Jetzt neu starten“).

Im Kasten zeigt die Zeile **An die Clients gegeben**, welche Adresse gerade mitgeschickt wird. Die FRN-Clients übernehmen sie beim
nächsten Verbinden.

## 🔗 Partner im Link-Menü

Master und Backup stehen sich **über Kreuz automatisch als erster Eintrag** im Link-Menü der Kopfzeile: auf dem Master
**🔁 FRN Backup**, auf dem Backup **🔁 FRN Master** (Adresse = *Dashboard des Partners*, mit dessen Site-Icon, öffnet in einem
neuen Tab). Der Eintrag wird nicht unter *Darstellung → 🔗 Links* gespeichert, ändert sich mit der Rolle von selbst und erscheint
auch dann, wenn das Link-Menü sonst ausgeschaltet ist. Steht dieselbe Adresse schon in deinen Links, erscheint sie nur einmal.

<p align="center"><img src="../images/links-partner.png" alt="FRN Backup als erster Eintrag im Link-Menü des Masters" width="55%"></p>

## 🔐 Verschlüsselte Übertragung

Alles zwischen Master und Backup ist **mit dem Sync-Schlüssel verschlüsselt**, zusätzlich zu HTTPS. Der Schlüssel selbst
wird **nie** übertragen:

- Jede Anfrage und jede Antwort ist mit einem aus dem Schlüssel abgeleiteten Schlüssel verschlüsselt und signiert
  (scrypt, SHAKE-256, HMAC-SHA-256; dieselben Bausteine wie die verschlüsselte Datensicherung `*.frnbak`).
- Eine Anfrage gilt nur für die Adresse, an die sie geht, höchstens 5 Minuten lang und nur einmal. Eine mitgeschnittene
  Anfrage lässt sich also nicht noch einmal abspielen. Die Antwort muss zur Anfrage gehören.
- Wer den Schlüssel nicht kennt, kann weder die Konfiguration lesen (sie enthält die FRN-Konten mit Passwörtern) noch
  einen Abgleich, eine Übergabe oder einen Neustart auslösen. Falsche Versuche werden gebremst.
- Neuen Schlüssel erzeugen: **🎲 Neuer Schlüssel**. Er gilt sofort hier; trag ihn danach auf dem anderen Server ein.

## Was wird abgeglichen? (seit 2.54: alles)

**Das Backup übernimmt alle Funktionen und Daten des Masters – auch jede künftige.** Gepflegt wird auf dem Master.

<p align="center"><img src="../images/admin-cluster-alles.png" alt="Was zum Backup geht – im Kasten Master & Backup" width="90%"></p>

Im Kasten **🔁 Master & Backup** zeigt **📋 Was zum Backup geht** (aufklappen) die Liste direkt aus dem Programm:

| Bereich | wird übernommen |
|---|---|
| 📡 FRN | Räume (mit fester `netNN`-Nummer) und Raum-Einstellungen, Zugangs-, Admin-, Stumm- und Sperrlisten, ACL-Dateien, FRN-Konten (Passwortliste) |
| 📰 Portal & Autorensystem | News, Bilder in News, Galerie, Downloads **mit den Dateien**, Widgets |
| 👤 Benutzer | Dashboard-Benutzer mit Rollen und Postfach-Passwort, **2FA** (Authenticator-App, Wiederherstellungscodes, Passkeys) – Anmeldung und Mail gehen auf dem Backup mit denselben Zugangsdaten |
| ✉️ N8 Mail | **App-Passwörter**, **OAuth-Clients, -Freigaben und -Tokens**, Aliase, Signaturen, freigegebene Postfächer, Gruppen, Rechte (Senden als / im Auftrag), **Kalender und Kontakte**, Kalender-Feeds, Mail-Richtlinien (Kontingent, Signatur, ActiveSync, Autodiscover, **Exchange-Host**, Zeitzone, Spam, DMARC, MTA-STS, BIMI) |
| 🤖 Claude & MCP | MCP-Zugänge, OAuth-Clients und -Tokens, Zuordnung der Release-News |
| 🎨 Aussehen | Theme, Logo, Site-Icon, Link-Menü, Client-Logos |
| ⚖️ Rechtliches | Impressum und Datenschutzerklärung |
| ⚙️ Einstellungen | alle, außer denen dieser Maschine (rechts) – neue Einstellungen gehen von selbst mit |
| 📈 Statistik (zusammengezählt) | Besucherstatistik (Portal, je Domain, Bereiche, gelesene Artikel) und Stationsverzeichnis: das Backup bekommt die Zahlen des Masters **dazu**, seine eigenen bleiben. Nach dem ersten Abgleich nur noch die letzten Tage. |

**Bleibt auf jedem Server eigen:** Serveradresse und FRN-Port, Ausweichserver, **FRN-Konto beim SystemManager**, **Konto des Chat-Bots**
(zwei Server mit demselben FRN-Konto werfen sich gegenseitig raus), HTTPS und Domains, der Mailserver der Maschine (an/aus, Mail-Domains,
Versandweg und Relay-Zugang, DKIM-Schlüssel) und die Postfachinhalte, Anmeldesitzungen, Protokoll, Funkverkehr-Statistik (Durchgänge,
Besuche, Chat), Stand der ActiveSync-Geräte, GeoIP-Datenbank, Zertifikate, Datensicherungen, Update- und Absturzdaten – und Master & Backup selbst.

### 🧩 Neue Funktionen werden nicht vergessen

In `frnadn/cluster.py` steht eine **zentrale Liste**: jede Tabelle der Datenbank, jeder `kv`-Schlüssel, jede Datei und jeder Ordner im
Datenverzeichnis und jede Einstellung – mit *mirror* (Backup = Master), *merge* (zusammenzählen), *blob* (Dateiinhalt) oder *local*
(mit Grund). Die Tests in `tests/test_cluster_registry.py` **schlagen fehl**, sobald etwas Neues dort fehlt, und prüfen für **jede**
abgeglichene Tabelle, dass sie wirklich auf dem Backup ankommt.

### ⚡ So läuft ein Abgleich

- Das Backup schickt mit, was es schon hat (ein Hash je Tabelle). Unveränderte Tabellen kommen ohne Inhalt; Dateien (Kalender, Logo,
  Download-Dateien) holt es einzeln in Stücken von 8 MB – nur wenn sich ihr SHA-256 unterscheidet, und es prüft ihn danach.
- Alles landet in **einer Transaktion**. Anmeldungen auf dem Backup bleiben erhalten; nur die eines Benutzers, den der Master nicht kennt, enden.
- **Schutz:** Schickt der Master keinen Superadmin, bleiben Benutzer und Postfächer des Backups unangetastet. Ein älterer Master (vor 2.54)
  löscht auf dem Backup nichts von den neuen Teilen – trotzdem beide Server gleich aktualisieren.
- Nach einem Abgleich mit geänderten Benutzern, Postfächern oder Einstellungen schreibt das Backup die Postfachliste seines Mailservers neu
  (wenn N8 Mail dort eingeschaltet ist).

- **Nur bei Unterschieden** wird etwas geschrieben. Ein Abgleich ohne Änderung meldet „unverändert“. Dass sich jemand
  angemeldet hat, zählt nicht als Änderung.
- Der Java-FRN-Server liest Räume, Listen und Konten nur beim Start. Haben sie sich geändert, startet das Backup ihn
  **nur neu, wenn keine Station verbunden ist**. Sind Stationen da (zum Beispiel weil der Master gerade ausgefallen ist),
  bleibt er laufen und oben erscheint der Hinweis „Jetzt neu starten“.
- Schutz: Schickt der Master keine Räume (leer oder kaputt), übernimmt das Backup nichts. Alte ACL-Dateien des Backups
  landen vorher in `acl/backups/…sync.bak`.
- Änderungen direkt auf dem Backup (auch Stummschalten aus dem FRN-Client heraus) überschreibt der nächste Abgleich. Gepflegt
  wird auf dem Master.

## 🛠️ Wartung: an das Backup übergeben

<p align="center"><img src="../images/admin-cluster-wartung.png" alt="Master in Wartung" width="90%"></p>

**🛠️ An das Backup übergeben** (nur auf dem Master):

1. Die Konfiguration wird zum Backup abgeglichen. Klappt das nicht, wird **nichts** umgeschaltet.
2. Ist das Backup im **💤 Standby** (seit 2.55), wird es zuerst geweckt: FRN- und Mailserver starten dort.
   Läuft der FRN-Server auf dem Backup dann nicht, wird **nichts** umgeschaltet.
3. Der FRN-Server auf dem Master stoppt. Die Stationen wechseln von selbst zum Backup (FRN-Ausweichadresse). Der Keep-Alive
   startet ihn nicht wieder; das Dashboard des Masters läuft weiter.

Oben steht dann „🛠️ Wartung – die Stationen sind auf dem Backup“. Jetzt kannst du den Master warten, aktualisieren oder neu
starten.

**↩️ Vom Backup zurückholen:** Der FRN-Server auf dem Master startet. Sobald er läuft, stoppt das Backup seinen FRN-Server für
die eingestellte Pause und startet ihn dann wieder, damit seine Stationen zum Master zurückkommen (für sie ist der Master die
Ausweichadresse).

## 💤 Standby: FRN- und Mailserver des Backups bleiben aus (seit 2.55)

<p align="center"><img src="../images/admin-cluster-standby.png" alt="Standby des Backups" width="90%"></p>

Fällt der Master aus, muss erst die **IP bzw. der DNS** der Namen auf den Backup umgestellt werden – vorher erreicht ihn niemand. Deshalb
hält der Backup seine Dienste im **Standby**, solange der Master läuft:

| Master | Backup |
|---|---|
| FRN-Server läuft, Mailserver (wenn eingeschaltet) antwortet | **💤 Standby:** FRN-Server und Mailserver (Postfix, Dovecot, rspamd) **aus**, Web-Anfragen gehen zum Master |
| 3 Prüfungen (3 Minuten) nicht erreichbar oder Dienst aus | **🔥 aktiv:** FRN- und Mailserver starten – jetzt IP/DNS umstellen |
| in Wartung (🛠️ An das Backup übergeben) | sofort **aktiv** |
| wieder da, FRN-Server 2 Minuten stabil | wieder **Standby** (nie mitten in einer Durchsage) |

- Der Backup prüft **jede Minute** (verschlüsselt, `/api/cluster/hello`). Der **stündliche Abgleich läuft immer weiter** – auch im
  Standby ist der Backup höchstens eine Stunde hinter dem Master.
- Der Mailserver im Standby bekommt beim Abgleich trotzdem die neue Konfiguration (Postfächer, Aliase, Regeln) – sie wird geschrieben, aber
  nicht gestartet.
- **Einstellungen** (nur auf dem Backup wirksam, nicht abgeglichen): *Standby: FRN- und Mailserver aus, solange der Master läuft*
  (Standard: an – aus = wie bis 2.54, beide Server laufen) und *Standby: Web-Anfragen an den Master umleiten* (Standard: an).
- Der Kasten zeigt Zustand, Grund, letzte Prüfung und Fehlversuche; **🔍 Jetzt prüfen** prüft sofort.

### ↪️ Anfragen an den Backup gehen zum Master

Im Standby beantwortet der Backup keine Seiten selbst, sondern leitet weiter – Pfad und Parameter bleiben:
`https://frn-backup.auf-der-nachtschicht.de/portal?x=1` → `https://frn.auf-der-nachtschicht.de/portal?x=1` (Ziel ist die Adresse unter
*Dashboard des Partners*). GET mit **302**, POST & Co. mit **307** (Formulare und Mailprogramme behalten ihren Inhalt).

**Ausgenommen:** der Abgleich (`/api/cluster/…`), Let's Encrypt (`/.well-known/…`) und Anfragen der Maschine selbst (Keep-Alive).
**Auf dem Backup arbeiten:** einmal **`https://<backup>/standby-bypass`** öffnen – dieser Browser bleibt dann 7 Tage auf dem Backup
(`/standby-bypass?off=1` hebt es auf). Sobald der Backup **aktiv** wird, antwortet er wieder selbst.

### 🔀 FRN-Stationen vom Backup an den Master weiterleiten (seit 2.61)

<p align="center"><img src="../images/admin-cluster-weiterleitung.png" alt="Backup im Standby leitet FRN-Stationen an den Master weiter" width="90%"></p>

Manche Stationen melden sich auch im Standby noch beim Backup – weil im FRN-Client noch dessen Adresse steht, der DNS-Cache alt ist oder
der Client nach einem kurzen Aussetzer seine Ausweichadresse genommen hat. Damit sie nicht ins Leere laufen, **lauscht der Backup im
Standby selbst auf seinem FRN-Port** (Standard TCP 10024) und reicht jede Verbindung unverändert an den FRN-Server des Masters weiter.
Für die Station ist das, als wäre sie direkt beim Master: gleicher Raum, gleiche Durchsagen.

- **Nur der FRN-Port** wird weitergeleitet – keine anderen Ports.
- **Ziel:** die FRN-Adresse und der Port, die der Master bei jeder Prüfung meldet. Fest einstellen unter *Einstellungen → Master &
  Backup → Weiterleitung: Zieladresse / Zielport* (z. B. die **IP des Masters**, wenn der Name zeitweise auf den Backup zeigt).
- **Übernahme:** Master 3 Minuten weg, in Wartung oder Standby aus → die Weiterleitung endet **sofort**, die weitergeleiteten Stationen
  werden getrennt, und erst dann startet der eigene FRN-Server auf dem Port. Jeder andere Start des FRN-Servers gibt den Port ebenfalls
  vorher frei.
- **Schleifenschutz:** Zeigt das Ziel auf den Backup selbst, startet nichts – der Kasten zeigt ⚠️ mit dem Grund.
- **Grenzen:** 400 Verbindungen gleichzeitig, 12 je IP, 30 Minuten ohne Daten → getrennt.
- **Gut zu wissen:** Der Master sieht weitergeleitete Stationen mit der IP des Backups – IP-Sperren auf dem Master greifen für sie nicht,
  Sperren nach Rufzeichen oder E-Mail schon.

Auf dem **Master** zeigt der Kasten, wie viele Stationen der Backup gerade hierher weiterleitet:

<p align="center"><img src="../images/admin-cluster-weiterleitung-master.png" alt="Anzeige auf dem Master" width="90%"></p>

**Einstellungen** (nur auf dem Backup wirksam, nie abgeglichen):

<p align="center"><img src="../images/admin-cluster-weiterleitung-einstellungen.png" alt="Einstellungen der Weiterleitung" width="80%"></p>

| Einstellung | Standard | Bedeutung |
|---|---|---|
| *Standby: FRN-Stationen an den Master weiterleiten* | an | aus = im Standby antwortet auf dem FRN-Port niemand (wie bis 2.60) |
| *Weiterleitung: Zieladresse des Masters* | leer | leer = Adresse, die der Master meldet (sonst Host von *Dashboard des Partners*) |
| *Weiterleitung: Zielport* | 0 | 0 = Port, den der Master meldet (sonst der eigene FRN-Port) |

Änderungen greifen bei der nächsten Prüfung (spätestens nach einer Minute) oder sofort mit **🔍 Jetzt prüfen**.

## 📧 FRN-Passwort für Master und Backup

<p align="center"><img src="../images/admin-cluster-passwort.png" alt="FRN-Passwort für das Backup anfordern" width="60%"></p>

Jeder Server braucht **sein eigenes FRN-Konto** beim SystemManager. Mit denselben Zugangsdaten auf zwei Servern lehnt er den
zweiten ab („falsches FRN-Passwort“ bzw. „bereits online“). Deshalb gibt es zwei Knöpfe:

- **📧 FRN-Passwort Master** und **📧 FRN-Passwort Backup** öffnen das Formular, schon mit Rufzeichen, Name (+ „Master“
  oder „Backup“) und Beschreibung ausgefüllt. Rufzeichen und Name zusammen müssen beim SystemManager neu sein.
- Das Passwort kommt per E-Mail. Trag es mit genau dieser E-Mail **auf dem Server ein, für den es ist**: unter
  *Einstellungen → SystemManager*. Dieser Teil wird nie abgeglichen.

## Fehlersuche

| Meldung | Ursache und Lösung |
|---|---|
| **⛔ Master und Backup verwenden dasselbe FRN-Konto** (roter Kasten) / FRN-Server stoppt mit *SystemManager: wrong credentials* | Beide Server melden sich mit derselben E-Mail beim SystemManager an. Er lässt nur einen online: Wer zuerst kommt (z. B. das Backup, während der Master für ein Update neu startet), bleibt – der andere bekommt „wrong credentials“, sein FRN-Server beendet sich, und die Stationen landen auf dem anderen. Lösung: FRN-Server auf dem Backup stoppen (Master kommt wieder), mit **📧 FRN-Passwort Backup** ein eigenes Konto anfordern und auf dem Backup unter *SystemManager* eintragen. |
| *Partner … nicht erreichbar* | Adresse falsch, Partner aus, Firewall. Die Adresse ist die des **Dashboards** (https://…), nicht der FRN-Port. |
| *Der Partner hat abgelehnt: wrong sync key* | Der Schlüssel ist auf beiden Servern nicht gleich. Neu erzeugen und auf dem anderen Server eintragen. |
| *request expired …* | Die Uhrzeit eines Servers geht falsch: `timedatectl` prüfen, NTP einschalten. |
| *Der Partner kennt Master & Backup noch nicht* | Den Partner auf dieselbe Version aktualisieren. |
| *this server is master, not backup* | Die Rollen sind vertauscht oder beide gleich. |
| *Der Master ist in Wartung …* / *Der FRN-Server auf dem Master läuft nicht …* (beim Zurückschicken) | Zurückschicken geht nur zu einem laufenden Master ohne Wartung. Wartung mit **↩️ Vom Backup zurückholen** beenden bzw. den FRN-Server des Masters starten. |
| ⚠️ *the target … is this server itself (loop)* (Zeile FRN-Stationen) | Die Zieladresse zeigt auf den Backup selbst, meist weil der DNS-Name nach einem Ausfall noch auf den Backup zeigt. Unter *Weiterleitung: Zieladresse des Masters* die IP des Masters eintragen. |
| ⚠️ *port 10024 is busy* | Der eigene FRN-Server oder ein anderes Programm hält den Port noch. Die nächste Prüfung versucht es erneut. |
| *the FRN server here still runs (somebody transmitting?)* | Der FRN-Server des Backups wird im Standby nie mitten in einer Durchsage gestoppt – die Weiterleitung startet danach. |
| *Der Partner kennt Fern-Updates noch nicht (ältere Version)* | Den Partner einmal selbst aktualisieren (*System → Update* oder `sudo ./scripts/update.sh`), ab 2.31.0 geht es von hier. |
| *Neustart steht aus – Stationen verbunden* | Das Backup hat Stationen, deshalb kein automatischer Neustart. Später **Jetzt neu starten** oder beim nächsten ruhigen Abgleich. |

Jeder Abgleich steht unter **📜 Protokoll** (`cluster_sync`, `cluster_maintenance`, `cluster_key`, `cluster_return`, `cluster_update`).

<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
