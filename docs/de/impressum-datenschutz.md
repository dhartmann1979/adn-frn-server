<!-- n8logo -->
<p align="center"><img src="../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# ⚖️ Impressum & Datenschutz

Jede Installation von ADN FRN Server (N8-Portal) zeigt ein **Impressum** und eine **Datenschutzerklärung** mit den Angaben ihres **Betreibers**:

| Seite | Adresse | Inhalt |
|---|---|---|
| 📄 Impressum | `/impressum` | Name, Anschrift, Kontakt, Verantwortlicher nach § 18 Abs. 2 MStV, Haftungshinweise |
| 🔏 Datenschutz | `/datenschutz` | Verantwortlicher, Server-Protokolle, Cookies, Benutzerkonten, Funkbetrieb und weitere Abschnitte je nach System, Rechte der Betroffenen |

Beide Seiten sind **öffentlich** (auch ohne Anmeldung und ohne JavaScript lesbar) und in der **Fußzeile jeder Seite** verlinkt
(„Impressum · Datenschutz“).

## 🔗 Vom Portal übernehmen (Standard, ab 2.65)

Damit Impressum und Datenschutz **überall gleich** sind und nicht auf jeder Seite einzeln gepflegt werden müssen, übernehmen alle
N8-Systeme die Angaben **standardmäßig vom N8-Portal** <code>https://www.auf-der-nachtschicht.de</code>. Gepflegt wird nur noch dort.

<table><tr>
<td width="50%"><img src="../images/admin-impressum-portal.png" alt="Übernommen vom Portal"><br><b>🔗 Ein N8-System übernimmt</b> –
die Angaben sind hier nur zum Ansehen</td>
<td width="50%"><img src="../images/admin-impressum-quelle.png" alt="Das Portal ist die Quelle"><br><b>🏠 Das Portal ist die Quelle</b> –
hier wird gepflegt, alle anderen ziehen nach</td>
</tr></table>

**⚙️ Admin → 🎨 Darstellung → ⚖️ Impressum & Datenschutz → 🔗 Quelle der Angaben**

| Wahl | Was passiert |
|---|---|
| 🔗 **Vom Portal übernehmen** (Standard) | Das System holt die Angaben des Betreibers vom Portal. Die Felder sind gesperrt („nur zum Ansehen“). |
| ✏️ **Eigene Angaben** | Wie bisher: die Angaben werden auf diesem System gepflegt, vom Portal kommt nichts. |

- **Abgleich nur bei Änderung.** Jedes System fragt **stündlich** (und mit **🔄 Jetzt abgleichen**) beim Portal nach – mit dem
  **ETag** des zuletzt übernommenen Stands (`If-None-Match`). Hat sich am Portal nichts geändert, antwortet es mit **304** und
  **ohne Inhalt** – es wird nichts übertragen und nichts gespeichert. Erst nach einer Änderung am Portal kommen die neuen Angaben,
  geprüft mit einer **SHA-256-Prüfsumme**; passt sie nicht, wird nichts übernommen.
- **Was übernommen wird:** alle Angaben des Betreibers (Name, Anschrift, Kontakt, Verantwortlicher, Register, Hoster, Zusatztexte,
  eigener Datenschutztext). Die **Vorlage der Datenschutzerklärung** wird weiter auf jedem System **aus seinen eigenen Funktionen**
  erzeugt – N8 Crosslink bekommt z. B. den Abschnitt zu Zello, das Portal den zu E-Mail-Postfächern.
- **Das Portal erkennt sich selbst.** Jedes System hat eine eigene Kennung. Bekommt es beim Abruf seine eigene Kennung zurück, ist es die
  **Quelle** („🏠 Dieses System ist die Quelle“) und bleibt änderbar. Das gilt auch für den **Backup** des Portals (die Kennung kommt mit dem
  Master-Backup-Abgleich) und verhindert Kreisläufe, wenn zwei Systeme gegenseitig voneinander übernehmen würden.
- **Bestehende Installationen:** Beim ersten Abruf nach dem Update gilt: Wer **eigene, bestätigte Angaben** hat, die vom Portal abweichen
  (anderer Betreiber), **behält sie** – das System stellt sich auf „Eigene Angaben“. Alle anderen übernehmen vom Portal.
- **Portal nicht erreichbar:** Der zuletzt übernommene Stand bleibt sichtbar; der Fehler steht im Kasten und im Hinweisbalken.
- **Anderes Portal:** Wer selbst ein Portal betreibt, trägt dessen Adresse ein (`https://…`). Jedes N8-System mit N8 Legal ab 1.1
  kann Quelle sein.

## Pflegen im Adminpanel

**⚙️ Admin → 🎨 Darstellung → ⚖️ Impressum & Datenschutz**

<img src="../images/admin-impressum.png" alt="Adminpanel: Impressum & Datenschutz" width="100%">

- **👤 Betreiber & Anschrift**: Name (Pflicht), Verein/Club/Firma, Straße, PLZ und Ort, Land, Rufzeichen.
- **✉️ Kontakt & Verantwortung**: E-Mail (Pflicht), Telefon, Verantwortlicher nach § 18 Abs. 2 MStV (leer = Betreiber),
  Register/USt-IdNr., Hosting-Anbieter. Die E-Mail wird auf Wunsch **verschleiert** angezeigt (`info(at)example.org`).
- **📄 Impressum – Zusatz**: eigener Text unter dem Impressum.
- **🔏 Datenschutzerklärung**: entweder die **Vorlage** (wird aus deinen Angaben und den Funktionen dieses Systems erzeugt,
  mit optionaler Ergänzung) oder ein **eigener Text** – „📋 Vorlage übernehmen“ kopiert die Vorlage zum Anpassen.
- Texte können **Markdown light** enthalten: `# Überschrift`, `- Liste`, `**fett**`, `` `Code` ``, `[Text](https://…)`.
- **💾 Speichern & bestätigen** speichert alles in der SQLite-Datenbank (verschlüsselt, wenn die Datenbank-Verschlüsselung an ist)
  und schreibt einen Eintrag ins Admin-Protokoll. **⟲ Standard** setzt auf die Vorgaben zurück.

## Vorbelegung und Hinweisbalken

Vorbelegt sind die Angaben von **Die N8schicht** (Dennis Prohl · info(at)auf-der-nachtschicht.de). **Wer ADN FRN Server (N8-Portal) selbst betreibt,
muss hier seine eigenen Angaben eintragen** – rechtlich verantwortlich ist immer der Betreiber der jeweiligen Installation.

Solange die Angaben **nicht bestätigt** sind oder **Pflichtangaben fehlen** (Name, E-Mail, Postanschrift), zeigen Admins nach der
Anmeldung einen **Hinweisbalken** mit „Jetzt prüfen“, und der Menüpunkt trägt ein **!**. Das gilt auch nach einem Update für bestehende
Installationen.

> ℹ️ Nach § 5 DDG bzw. § 18 MStV gehört in der Regel eine **ladungsfähige Postanschrift** (kein Postfach) ins Impressum.
> Die Texte sind eine Vorlage für private, nicht-kommerzielle Funkprojekte und **ersetzen keine Rechtsberatung**.

## Ansicht

<table><tr>
<td width="50%"><img src="../images/impressum.png" alt="Impressum"><br><b>📄 Impressum</b> unter <code>/impressum</code></td>
<td width="50%"><img src="../images/datenschutz.png" alt="Datenschutz"><br><b>🔏 Datenschutzerklärung</b> unter <code>/datenschutz</code></td>
</tr></table>

## Technik

Gemeinsamer Baustein **N8 Legal 1.1** – gleich in allen N8schicht-Systemen (adn-frn-server, HBlink4-FreeRadioID, N8 Crosslink,
N8-HotSpot, N8-Gateway):

- `n8_legal.py` – Angaben (ein JSON-Wert in der SQLite-Datenbank), Prüfung, Vorlage der Datenschutzerklärung, HTML-Seiten
- `n8-legal.js` – Fußzeilen-Links, Admin-Seite und Hinweisbalken

| Methode | Adresse | Wer |
|---|---|---|
| GET | `/impressum`, `/datenschutz` | alle |
| GET | `/api/legal` | alle (Links für die Fußzeile) |
| GET | `/api/admin/legal` | Admins – Angaben, Hinweise, Vorlage |
| POST | `/api/admin/legal` `{"data": {…}}` | Admins – speichern und bestätigen |
| POST | `/api/admin/legal/reset` | Admins – Vorgaben wiederherstellen |
| GET | `/api/legal/export` | alle – Angaben für andere N8-Systeme (JSON mit `origin`, `hash`, `data`; `ETag`, bei `If-None-Match` → 304) |
| POST | `/api/admin/legal/source` `{"mode": "portal"\|"local", "url": "https://…"}` | Admins – Quelle wählen (danach sofort ein Abgleich) |
| POST | `/api/admin/legal/sync` | Admins – jetzt abgleichen |

Gespeichert wird der Stand der Übernahme als JSON in `kv` unter `n8.legal.sync` (Modus, Adresse, Kennung dieses Systems, übernommene
Angaben, Prüfsumme, ETag, Zeitpunkte). Er wird wie `n8.legal` **vom Master zum Backup gespiegelt**.


<!-- n8family -->
---
<p align="center"><sub>Teil der <b>N8schicht</b>-Familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
