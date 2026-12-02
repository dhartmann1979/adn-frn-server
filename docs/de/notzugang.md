# 🆘 Notzugang für alle N8-Systeme (seit 2.71)

Ein **Admin-Zugang für den Notfall**: Sind auf einem N8-System die eigenen Konten kaputt, vergessen oder gesperrt, kommt ein Admin
trotzdem hinein. Festgelegt wird er **einmal hier im Portal** – das Portal verteilt ihn an alle angebundenen Systeme:

| System | bekommt den Notzugang über |
|---|---|
| 📡 HBlink4-FreeRadioID | Portal-Feed (Widget) |
| 🔀 N8 Crosslink | Portal-Feed (Widget) |
| 📶 N8 Hotspot | Portal-Feed (Widget, nur im LAN) |
| 🛰️ N8 Gateway | Portal-Feed (Widget, nur im LAN) |
| 🖥️ Backup-Server | Master & Backup (stündlicher Abgleich) |
| 📰 Portal selbst | gilt auch hier |

N8-Client und WalkiTalki haben keine Weboberfläche mit Admin-Konten und sind deshalb nicht dabei.

<p align="center"><img src="../images/notzugang.png" alt="Admin → Benutzer & Zugang → Notzugang" width="90%"></p>

## Festlegen, ändern, widerrufen

**🔐 Admin → 👥 Benutzer & Zugang → 🆘 Notzugang**

1. **Name** eintragen – einen eigenen, den es auf keinem System als normales Konto gibt (Vorschlag: `n8-notzugang`).
2. **Passwort** zweimal eintragen – mindestens 12 Zeichen, am besten eine lange Passphrase. Sicher aufbewahren (z. B. ausgedruckt
   im Tresor), denn gebraucht wird es gerade dann, wenn sonst nichts mehr geht.
3. **Festlegen und verteilen.** Ist die eigene Anmeldung älter als 10 Minuten, fragt das Portal vorher nach dem eigenen Passwort.

Das Portal fragt sofort alle Systeme ab; danach reist der Stand mit jeder normalen Abfrage mit. Die Tabelle **🛰️ Systeme** zeigt je
System, ob der aktuelle Stand angekommen ist:

| Stand | Bedeutung |
|---|---|
| ✅ aktuell | Das System hat den neuesten Stand bestätigt. |
| ⏳ alter Stand | Das System hat zuletzt einen älteren Stand gemeldet (z. B. war es nicht erreichbar) – **🔄 Jetzt verteilen** versucht es erneut. |
| – noch keine Rückmeldung | Das System ist noch auf einer älteren Version oder wurde noch nicht erreicht. |
| 🚫 abgelehnt | Der Notzugang ist auf dem System im Adminbereich ausgeschaltet. |

**Ändern** (neuer Name oder neues Passwort): Das alte Passwort gilt nicht mehr, sobald der neue Stand angekommen ist. Hat der
Notzugang mit altem Namen schon Konten angelegt, werden sie gelöscht.

**🗑️ Widerrufen**: Der Notzugang gilt auf keinem System mehr. Konten, die er angelegt hat, werden samt Sitzungen gelöscht.

## Anmelden

Im normalen Anmeldefenster des Systems Namen und Passwort des Notzugangs eintragen. Beim ersten Gebrauch legt das System ein
Admin-Konto mit diesem Namen an (Anzeigename „🆘 Notzugang“, ohne eigenes nutzbares Passwort, hier im Portal ohne Postfach). Damit
lassen sich die eigenen Konten wieder reparieren. Danach den Notzugang am besten **im Portal neu festlegen**, denn sein Passwort ist
jetzt „verbraucht“.

- Der Notzugang hat **keinen zweiten Faktor** – 2FA bleibt freiwillig. Er gilt auch, wenn „Zwei-Faktor-Anmeldung Pflicht“ für
  Admins eingeschaltet ist.
- **5 falsche Passwörter in 15 Minuten** sperren ihn für 15 Minuten (zusätzlich zur normalen Sperre je Adresse).
- Gilt nur für das Anmeldefenster, nicht für Mailprogramme oder OAuth.

## Protokoll und Sicherheits-Mail

Jede Anmeldung mit dem Notzugang – hier oder auf einem System – und jede Sperre nach falschen Passwörtern landet im
**📜 Protokoll** der Seite (mit System und Adresse) und im Audit-Protokoll. Alle Admins bekommen eine **🔔 Sicherheits-Mail** in ihr
N8-Mail-Postfach (wenn N8 Mail eingerichtet und „Sicherheits-Mails“ eingeschaltet ist). Die Systeme melden das mit ihrer nächsten
Zusammenfassung, mit Push sofort.

## Wie das abgesichert ist

- Übertragen wird **nur der scrypt-Hash** des Passworts (N = 2¹⁴, r = 8, p = 1, Salz 16 Byte), nie das Passwort. Auch gespeichert
  wird nur der Hash (Schlüssel `n8.emergency`, geht über Master & Backup an den Backup-Server).
- Der Notzugang reist im **Portal-Feed**: Jede Anfrage ist mit dem Sync-Schlüssel des Widgets **verschlüsselt und signiert**
  (scrypt-abgeleitete Schlüssel, HMAC-SHA-256), höchstens 5 Minuten alt und nur einmal gültig; über HTTPS zusätzlich mit
  Zertifikatsprüfung. Ein System übernimmt nur einen Stand aus einer gültigen Anfrage.
- Jeder Stand trägt eine **Revision** (Zeit in ms). Ein System übernimmt nur eine neuere – ein aufgezeichneter alter Stand kann einen
  Widerruf nicht rückgängig machen.
- Ein manipulierter Stand mit riesigen scrypt-Werten wird abgelehnt (nur N = 2¹⁴…2¹⁶, r = 8).
- Die Rückmeldung eines Systems (Revision, Anmeldungen mit Adresse) nimmt das Portal aus der Zusammenfassung heraus – sie erscheint
  nie in den öffentlichen Widgets.
- Auf jedem System lässt sich der Notzugang unter **Benutzer & Zugang → 🆘 Notzugang** ablehnen; ein dort angelegtes Konto wird dann
  gelöscht.

Der gemeinsame Baustein heißt **N8 Notzugang 1.0** (`n8_emergency.py`, `n8-emergency.js`) und ist in allen N8-Repositorys gleich.
