#!/usr/bin/env bash
# =============================================================================
#  frn_adn – geführte Installation auf Debian / Ubuntu / Raspberry Pi OS
#
#  Installiert Schritt für Schritt:
#    • den Java-FRN-Server von freeradionetwork.de (FRN_Server.jar)
#    • frn_adn: Dashboard und Admin-Portal (Design: Auf der NachtSchicht)
#  Alle Einstellungen liegen in SQLite; frn_adn schreibt daraus nur die
#  Dateien, die der FRN-Server braucht (server.properties, log4j.xml, acl/).
#
#    sudo ./scripts/install.sh
#
#  Das Skript ist für eine FRISCHE Installation gedacht.
#  Vorhandene Installationen/Daten werden nicht überschrieben. Für Updates
#  ist ausschließlich scripts/update.sh vorgesehen. Alte server.properties
#  können nach der Neuinstallation freiwillig im Admin-Portal importiert werden.
#
#  Umgebungsvariablen (optional):
#    FRNADN_DIR=/opt/adn-frn-server Programmverzeichnis des Dashboards
#    FRNADN_PORT=8080             Web-Port des Dashboards (HTTP); eine vorhandene Installation behält ihren Port
#    FRNADN_DATA=/var/lib/adn-frn-server   neues, leeres Datenverzeichnis
#    FRNADN_FRN_HOME=/var/lib/adn-frn-server/frn  FRN-Konfiguration/Logs
#    FRN_DIR=/opt/frn-server      Verzeichnis für FRN_Server.jar
#    FRN_ZIP=/pfad/FRN_Server.zip vorhandenes Paket statt Download
#    FRNADN_YES=1                 keine Fragen, Vorgaben übernehmen
#    FRNADN_RESTORE=/pfad/x.frnbak          statt Einrichtung ein Backup einspielen (ohne Fragen)
#    FRNADN_RESTORE_PASSWORD_FILE=/pfad     Passwort des Backups (erste Zeile)
#    FRNADN_BEHIND_PROXY=1                  eigenes HTTPS aus (ein Reverse-Proxy wie nginx übernimmt Port 80/443 und die Domain)
#    FRNADN_DB_ENCRYPT=0                    Datenbank NICHT verschlüsseln (Vorgabe: verschlüsseln, SQLCipher)
#    FRNADN_DBSALT_FILE=/pfad               Salz für die Verschlüsselung (erste Zeile) statt Frage/Erzeugen
# =============================================================================
set -euo pipefail

DIR="${FRNADN_DIR:-/opt/adn-frn-server}"
# Web-Port (HTTP): Vorgabe 8080 – Port 80/443 bleiben frei für HTTPS (Let's Encrypt) oder einen Reverse-Proxy.
# Eine vorhandene Installation behält ihren Port (aus dem systemd-Dienst), FRNADN_PORT=… setzt ihn ausdrücklich.
OLD_PORT="$(sed -n 's/^Environment=FRNADN_PORT=//p' /etc/systemd/system/frnadn.service 2>/dev/null | head -1 | tr -dc 0-9 || true)"
PORT="${FRNADN_PORT:-${OLD_PORT:-8080}}"
FRN_DIR="${FRN_DIR:-/opt/frn-server}"
DATA="${FRNADN_DATA:-/var/lib/frnadn}"
FRN_HOME="${FRNADN_FRN_HOME:-$DATA/frn}"
SVC_USER=frnadn
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG=/var/log/frnadn-install.log
YES="${FRNADN_YES:-0}"
DL_URL="https://freeradionetwork.de/assets/files/FRN_Server.zip"
STEPS=9

C='\033[0;36m'; G='\033[0;32m'; Y='\033[1;33m'; R='\033[0;31m'; B='\033[1m'; D='\033[2m'; N='\033[0m'
step()  { echo; echo -e "${C}━━ Schritt $1/${STEPS}: $2${N}"; }
ok()    { echo -e "   ${G}✓${N} $*"; }
warn()  { echo -e "   ${Y}!${N} $*"; }
fail()  { echo -e "   ${R}✗ $*${N}"; exit 1; }
info()  { echo -e "   ${D}$*${N}"; }

# ask VAR "Frage" "Vorgabe"  – Enter übernimmt die Vorgabe
ask() {
    local __v="$1" q="$2" def="${3:-}" ans=""
    if [ "$YES" = 1 ] || [ ! -t 0 ]; then printf -v "$__v" '%s' "$def"; return 0; fi
    read -r -p "   $q [${def}]: " ans || true
    printf -v "$__v" '%s' "${ans:-$def}"
    return 0
}
ask_secret() {
    local __v="$1" q="$2" ans=""
    read -r -s -p "   $q: " ans || true; echo
    printf -v "$__v" '%s' "$ans"
    return 0
}
yesno() {   # yesno "Frage" j|n
    local __yn=""
    ask __yn "$1 (j/n)" "$2"
    [[ "$__yn" =~ ^[jJyY] ]]
}
interactive() { [ "$YES" != 1 ] && [ -t 0 ]; }
ver_of() { sed -n '1s/^\xEF\xBB\xBF//; 1s/.*Release V *\([0-9.]*\) *(Build *\([0-9.]*\)).*/\1 (\2)/p'; }

[ "$(id -u)" -eq 0 ] || fail "Bitte mit sudo starten: sudo $0"
# This installer is intentionally for a clean deployment. Never adopt or
# overwrite an earlier dashboard/FRN installation; import only a properties
# file later through the authenticated admin UI.
if [ -e "$DATA/frnadn.db" ] || [ -e "$FRN_HOME/server.properties" ] || [ -e "$FRN_DIR/FRN_Server.jar" ] \
   || systemctl is-active --quiet frnadn.service 2>/dev/null || systemctl is-active --quiet frn-server.service 2>/dev/null; then
    fail "Vorhandene FRN-Installation erkannt. Dieses Installationsskript richtet nur ein frisches System ein und überschreibt keine vorhandenen Daten. Für eine Neuinstallation bitte neue, leere Installationspfade verwenden. Eine alte server.properties kann nach der frischen Installation im Admin-Portal importiert werden."
fi
exec > >(tee -a "$LOG") 2>&1

echo -e "
   ${B}🌙 Auf der NachtSchicht – FRN-Server mit Dashboard${N}
   Java-FRN-Server von freeradionetwork.de · Dashboard · Admin-Portal · Einstellungen in SQLite
   Fragen haben eine Vorgabe in [Klammern] – Enter übernimmt sie.
"

# ---------------------------------------------------------------------------
step 1 "System prüfen"
. /etc/os-release 2>/dev/null || true
ok "${PRETTY_NAME:-Linux} · $(dpkg --print-architecture 2>/dev/null || uname -m)"
command -v systemctl >/dev/null || fail "systemd wird gebraucht."
command -v apt-get >/dev/null || fail "Dieses Skript ist für Debian, Ubuntu und Raspberry Pi OS (apt)."

# ---------------------------------------------------------------------------
step 2 "Pakete: Python und Java"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null
apt-get install -y -q --no-install-recommends python3 python3-venv python3-pip sudo curl unzip ca-certificates certbot >/dev/null \
    || fail "Pakete ließen sich nicht installieren (apt) – Log: apt-get install python3-venv certbot …"
command -v certbot >/dev/null && ok "certbot $(certbot --version 2>&1 | awk '{print $2}') (Let's Encrypt)" || warn "certbot fehlt – HTTPS mit Let's Encrypt geht erst nach: apt install certbot"
if ! command -v java >/dev/null; then
    info "Java wird installiert (der FRN-Server ist ein Java-Programm) …"
    apt-get install -y -q --no-install-recommends default-jre-headless >/dev/null || fail "Java (default-jre-headless) ließ sich nicht installieren."
fi
JAVA="$(command -v java)"
ok "Python $(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])') · $("$JAVA" -version 2>&1 | grep -v '^Picked up' | head -1)"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || fail "Python 3.9 oder neuer wird gebraucht."

# ---------------------------------------------------------------------------
step 3 "FRN-Server von freeradionetwork.de"
id "$SVC_USER" >/dev/null 2>&1 || useradd --system --home "$DATA" --shell /usr/sbin/nologin "$SVC_USER"
mkdir -p "$FRN_DIR"
INSTALLED="$( { ver_of < "$FRN_DIR/releasenotes.txt"; } 2>/dev/null || true)"
GET=1
if [ -f "$FRN_DIR/FRN_Server.jar" ]; then
    ok "vorhanden: Java FRN_Server ${INSTALLED:-?}"
    LATEST="$(curl -fsSL --max-time 20 https://freeradionetwork.de/assets/files/FRN_Server_releasenotes.txt 2>/dev/null | head -c 300 | tr -d '\r' | ver_of || true)"
    GET=0
    if [ -n "$LATEST" ] && [ "$LATEST" != "$INSTALLED" ]; then
        yesno "Neue Version ${LATEST} auf freeradionetwork.de – jetzt aktualisieren?" j && GET=1
    fi
fi
if [ "$GET" = 1 ]; then
    TMP="$(mktemp -d)"
    if [ -n "${FRN_ZIP:-}" ]; then
        cp "$FRN_ZIP" "$TMP/frn.zip"
    else
        info "Lade ${DL_URL} …"
        curl -fsSL --max-time 300 -o "$TMP/frn.zip" "$DL_URL" || fail "Download fehlgeschlagen. Paket von https://freeradionetwork.de/frn_server.html laden und mit FRN_ZIP=/pfad/FRN_Server.zip erneut starten."
    fi
    unzip -q -o "$TMP/frn.zip" -d "$TMP/x" || fail "Das Paket ist kein gültiges ZIP."
    JAR="$(find "$TMP/x" -name FRN_Server.jar | head -1)"
    [ -n "$JAR" ] || fail "Im Paket fehlt FRN_Server.jar."
    PKG="$(dirname "$JAR")"
    install -m 0644 "$JAR" "$FRN_DIR/FRN_Server.jar"
    for f in releasenotes.txt properties_doc.pdf server_example.properties; do
        [ -f "$PKG/$f" ] && install -m 0644 "$PKG/$f" "$FRN_DIR/$f"
    done
    rm -rf "$TMP"
    ok "installiert: Java FRN_Server $(ver_of < "$FRN_DIR/releasenotes.txt") nach ${FRN_DIR}"
fi
chown -R "$SVC_USER:$SVC_USER" "$FRN_DIR"           # frn_adn installiert Java-Updates aus dem Admin-Portal (als frnadn, nie root)

# ---------------------------------------------------------------------------
step 4 "Dashboard frn_adn nach ${DIR}"
mkdir -p "$DIR" "$DATA" "$FRN_HOME/acl" "$FRN_HOME/logs"
if [ "$SRC_DIR" != "$DIR" ]; then
    rm -rf "$DIR/frnadn" "$DIR/static"
    if [ -d "$SRC_DIR/.git" ]; then
        # das ganze Repository (Programm, Doku, LICENSE …) – sonst hält „Update jetzt“ die fehlenden Dateien für von Hand gelöscht
        rm -rf "$DIR/.git"
        tar -C "$SRC_DIR" --exclude=./venv --exclude=./data --exclude='__pycache__' -cf - . | tar -C "$DIR" -xf -
        git -c "safe.directory=$DIR" -C "$DIR" checkout -q -- . 2>/dev/null || true
    else
        cp -a "$SRC_DIR/frnadn" "$SRC_DIR/static" "$SRC_DIR/scripts" "$SRC_DIR/systemd" "$SRC_DIR/requirements.txt" "$DIR/"
    fi
fi
[ -x "$DIR/venv/bin/python" ] || python3 -m venv "$DIR/venv"
"$DIR/venv/bin/pip" install -q --upgrade pip >/dev/null
"$DIR/venv/bin/pip" install -q -r "$DIR/requirements.txt" >/dev/null
ok "Python-Umgebung mit FastAPI und uvicorn"
for g in systemd-journal adm; do getent group "$g" >/dev/null && usermod -aG "$g" "$SVC_USER"; done
chown -R "$SVC_USER:$SVC_USER" "$DATA"
chmod 750 "$DATA" "$FRN_HOME"
# Backups enthalten alle Zugangsdaten: Ordner 700, Dateien 600 (auch bei einer Neuinstallation über einen alten Stand)
install -d -m 700 -o "$SVC_USER" -g "$SVC_USER" "$DATA/backups"
install -d -m 750 -o "$SVC_USER" -g "$SVC_USER" "$DATA/geoip"            # 2.41: GeoIP-Datenbank für die Besucherstatistik (DB-IP lite, monatlich)
find "$DATA/backups" -type f -exec chmod 600 {} + 2>/dev/null || true
for f in "$DATA"/frnadn.db*; do [ -e "$f" ] && chmod 600 "$f"; done
ok "Benutzer ${SVC_USER} · Daten in ${DATA} (SQLite) · Konfiguration des FRN-Servers in ${FRN_HOME}"


# ---------------------------------------------------------------------------
step 5 "Datenbank verschlüsseln (SQLCipher)"
# 🔐 N8 DB-Crypt: neue Installationen bekommen eine verschlüsselte SQLite-Datenbank (AES-256). Aus einem Salz, das nur du
# kennst, wird der Schlüssel abgeleitet (scrypt); der Dienst bewahrt nur den Schlüssel auf ($DATA/.dbkey, 600).
sc_ok() { "$DIR/venv/bin/python" -c 'from sqlcipher3 import dbapi2' >/dev/null 2>&1; }
if ! sc_ok; then
    "$DIR/venv/bin/pip" install -q --prefer-binary sqlcipher3-binary >/dev/null 2>&1 || true
fi
if ! sc_ok; then
    info "Kein fertiges Paket für $(uname -m) – SQLCipher wird gegen libsqlcipher gebaut (dauert einige Minuten) …"
    apt-get install -y -q --no-install-recommends libsqlcipher-dev build-essential python3-dev >/dev/null 2>&1 || true
    "$DIR/venv/bin/pip" install -q --no-binary sqlcipher3 sqlcipher3 >/dev/null 2>&1 || true
fi
DB_ENC="${FRNADN_DB_ENCRYPT:-1}"
SALT=""
norm_salt() { local x; x="$(printf '%s' "$1" | tr -d '[:space:]_-' | tr '[:lower:]' '[:upper:]')"
    if [ ${#x} -eq 40 ] && [[ "$x" =~ ^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]+$ ]]; then echo "$x"; else printf '%s' "$1" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'; fi; }
if ! sc_ok; then
    warn "SQLCipher ließ sich nicht installieren – die Datenbank bleibt vorerst unverschlüsselt."
    info "Später: sudo $DIR/scripts/n8-admin.sh fix-perms, dann Admin → System → 🔐 Datenbank-Verschlüsselung"
    DB_ENC=0
elif [ "$DB_ENC" = 1 ]; then
    info "Die SQLite-Datenbank enthält alles: Einstellungen, Benutzer, FRN-Konten, Statistik, News."
    info "Verschlüsselt ist eine Kopie der Datei ohne den Schlüssel nicht lesbar (Snapshots, ausgebaute Platte, Weitergabe)."
    interactive && { yesno "Datenbank verschlüsseln? (empfohlen)" j || DB_ENC=0; }
fi
if [ "$DB_ENC" = 1 ]; then
    if [ -n "${FRNADN_DBSALT_FILE:-}" ]; then
        [ -f "$FRNADN_DBSALT_FILE" ] || fail "FRNADN_DBSALT_FILE nicht gefunden: $FRNADN_DBSALT_FILE"
        SALT="$(head -n1 "$FRNADN_DBSALT_FILE")"
    elif interactive; then
        info "Das Salz ist dein Wiederherstellungsschlüssel – es wird nirgends gespeichert. Schreib es auf!"
        info "  1 = Salz erzeugen lassen (empfohlen, 40 Zeichen in 8 Gruppen, ohne 0/O und 1/I)"
        info "  2 = eigene Phrase (mindestens 20 Zeichen, zählt genau so, wie du sie tippst)"
        ask SMODE "Salz (1/2)" 1
        if [ "$SMODE" = 2 ]; then
            while :; do
                ask_secret SALT "Eigenes Salz (min. 20 Zeichen)"
                [ ${#SALT} -ge 20 ] || { warn "zu kurz"; continue; }
                ask_secret SALT2 "Salz wiederholen"
                [ "$SALT" = "$SALT2" ] && break
                warn "Die Eingaben sind verschieden."
            done
        else
            SALT="$(cd "$DIR" && sudo -u "$SVC_USER" env FRNADN_DATA="$DATA" "$DIR/venv/bin/python" -m frnadn db-salt)"
            echo
            echo -e "   ${B}┌─────────────────────────────────────────────────────┐${N}"
            echo -e "   ${B}│${N}   ${Y}${SALT}${N}   ${B}│${N}"
            echo -e "   ${B}└─────────────────────────────────────────────────────┘${N}"
            info "Jetzt aufschreiben (Passwort-Safe oder Papier an einem sicheren Ort)."
            while :; do
                ask_secret SALT2 "Zur Kontrolle das Salz von deiner Notiz abtippen (Groß/klein, Leerzeichen, Striche egal)"
                [ "$(norm_salt "$SALT2")" = "$(norm_salt "$SALT")" ] && break
                warn "Stimmt nicht – bitte noch einmal von der Notiz abtippen."
            done
        fi
        unset SALT2
    else
        # ohne Eingabe (FRNADN_YES=1): Salz erzeugen und nur für root lesbar ablegen
        SALT="$(cd "$DIR" && sudo -u "$SVC_USER" env FRNADN_DATA="$DATA" "$DIR/venv/bin/python" -m frnadn db-salt)"
        ( umask 077; printf 'adn-frn-server – Salz der Datenbank (N8 DB-Crypt)\n%s\nWiederherstellen: sudo frnadn db-key-recover\n' "$SALT" > /root/adn-frn-server-salz.txt )
        warn "Salz erzeugt und in /root/adn-frn-server-salz.txt abgelegt – an einen sicheren Ort übertragen und die Datei dann löschen!"
    fi
    if (cd "$DIR" && sudo -u "$SVC_USER" env FRNADN_DATA="$DATA" FRNADN_DBSALT="$SALT" "$DIR/venv/bin/python" -m frnadn db-encrypt); then
        ok "SQLite-Datenbank wird verschlüsselt angelegt (SQLCipher, AES-256) – Schlüssel in ${DATA}/.dbkey (600)"
    else
        warn "Verschlüsselung nicht eingerichtet – später im Adminbereich: System → 🔐 Datenbank-Verschlüsselung"
    fi
    unset SALT
else
    ok "Datenbank bleibt unverschlüsselt – jederzeit nachholen: Admin → System → 🔐 Datenbank-Verschlüsselung"
fi

cat > /usr/local/bin/frnadn <<EOF
#!/bin/sh
# frn_adn command line: frnadn set-superadmin NAME | reset-password NAME | add-account EMAIL CALL | show-settings | write-config
cd "$DIR" && exec sudo -u $SVC_USER env FRNADN_DATA=$DATA FRNADN_FRN_HOME=$FRN_HOME FRNADN_FRN_JAR=$FRN_DIR/FRN_Server.jar "$DIR/venv/bin/python" -m frnadn "\$@"
EOF
chmod 755 /usr/local/bin/frnadn
ok "Befehl ${B}frnadn${N} (z. B. sudo frnadn reset-password NAME)"

PY="$DIR/venv/bin/python"
run_app() { (cd "$DIR" && sudo -u "$SVC_USER" env FRNADN_DATA="$DATA" FRNADN_FRN_HOME="$FRN_HOME" FRNADN_FRN_JAR="$FRN_DIR/FRN_Server.jar" "$PY" -m frnadn "$@"); }
CUR="$(run_app show-settings 2>/dev/null || echo '{}')"
cget() { python3 -c "import json,sys; d=json.loads(sys.argv[1] or '{}'); v=d.get(sys.argv[2], ''); print(', '.join(v) if isinstance(v, list) else v)" "$CUR" "$1" 2>/dev/null || true; }
cdef() { local v; v="$(cget "$1")"; echo "${v:-$2}"; }

RESTORED=0
if [ -n "${FRNADN_RESTORE:-}" ]; then
    [ -f "$FRNADN_RESTORE" ] || fail "Backup nicht gefunden: $FRNADN_RESTORE"
    [ -f "${FRNADN_RESTORE_PASSWORD_FILE:-}" ] || fail "FRNADN_RESTORE_PASSWORD_FILE fehlt (Passwort des Backups)"
    systemctl stop frnadn 2>/dev/null || true
    install -m 600 -o "$SVC_USER" -g "$SVC_USER" "$FRNADN_RESTORE" "$DATA/restore-install.frnbak"
    BKPW="$(head -n1 "$FRNADN_RESTORE_PASSWORD_FILE")"
    if (cd "$DIR" && sudo -u "$SVC_USER" env FRNADN_DATA="$DATA" FRNADN_FRN_HOME="$FRN_HOME" FRNADN_PASSWORD="$BKPW" "$PY" -m frnadn restore "$DATA/restore-install.frnbak"); then
        RESTORED=1; YES=1
    fi
    rm -f "$DATA/restore-install.frnbak"; unset BKPW
    [ "$RESTORED" = 1 ] || fail "Backup nicht eingespielt (Passwort falsch oder Datei beschädigt)"
    ok "Backup eingespielt – Einstellungen, Räume, Listen, FRN-Konten, Benutzer, Statistik und Branding übernommen"
fi
if [ "${FRNADN_BEHIND_PROXY:-0}" = 1 ]; then
    run_app behind-proxy >/dev/null && ok "Eigenes HTTPS aus – Port 80/443 und die Domain übernimmt der Reverse-Proxy"
fi

if [ "$RESTORED" = 1 ]; then
step 6 "Superadmin für das Admin-Portal"; ok "aus dem Backup übernommen – Anmeldung mit den Konten des alten Servers"
step 7 "FRN-Server einrichten"; run_app write-config >/dev/null && ok "server.properties und Zugriffslisten aus dem Backup geschrieben"
CUR="$(run_app show-settings 2>/dev/null || echo '{}')"
FPORT="$(cdef frn.port 10024)"
else
# ---------------------------------------------------------------------------
step 6 "Superadmin für das Admin-Portal"
SA_USER=""; SA_PASS=""; SA_NEW=1
if [ "$(cget _superadmin)" = "True" ]; then
    ok "Ein Superadmin ist schon angelegt."
    SA_NEW=0
    if interactive && yesno "Superadmin neu setzen (anderer Name oder neues Passwort)?" n; then SA_NEW=1; fi
else
    info "Der Superadmin darf alles – auch Admins anlegen und die Maschine neu starten."
    info "Es gibt keinen Werks-Login: ohne Superadmin kann sich niemand anmelden."
fi
if [ "$SA_NEW" = 1 ]; then
    if ! interactive; then
        warn "Keine Eingabe möglich – Superadmin später anlegen: ${B}sudo frnadn set-superadmin NAME${N}"
    else
        while :; do
            ask SA_USER "Benutzername des Superadmins" "admin"
            [[ "$SA_USER" =~ ^[A-Za-z0-9._@-]{2,32}$ ]] && break
            warn "2–32 Zeichen: Buchstaben, Ziffern, . _ @ -"
        done
        while :; do
            ask_secret SA_PASS "Passwort für ${SA_USER} (min. 10 Zeichen)"
            if [ ${#SA_PASS} -lt 10 ]; then warn "zu kurz"; continue; fi
            ask_secret SA_REP "Passwort wiederholen"
            [ "$SA_PASS" = "$SA_REP" ] && break
            warn "Die Passwörter sind verschieden."
        done
        ok "wird als scrypt-Hash gespeichert – das Passwort selbst steht nirgends"
    fi
fi

# ---------------------------------------------------------------------------
step 7 "FRN-Server einrichten"
CONFIGURE=1
if [ -n "$(cget _rooms)" ] && interactive; then
    ok "Vorhanden: $(cget frn.address):$(cget frn.port) · Räume $(cget _rooms) · $( [ "$(cget frn.standalone)" = True ] && echo Stand-alone || echo "SystemManager $(cget sysman.host)")"
    yesno "Einstellungen jetzt ändern? (geht auch später im Admin-Portal)" n || CONFIGURE=0
fi
umask 077
if [ "$CONFIGURE" = 1 ]; then
    info "Betriebsart:"
    info "  1 = am SystemManager sysman.freeradionetwork.de anmelden – öffentlicher Server im FRN-System,"
    info "      die Logins prüft der SystemManager. Du brauchst dein FRN-Konto (E-Mail und Passwort)."
    info "  2 = Stand-alone – eigenständig, z. B. für einen eigenen Verbund oder das Heimnetz;"
    info "      die Logins prüft die eigene Passwortliste im Admin-Portal."
    MODE_DEF=1; [ "$(cget frn.standalone)" = True ] && MODE_DEF=2
    ask MODE "Betriebsart (1/2)" "$MODE_DEF"
    STANDALONE=false; LAN=false; SM_EMAIL="$(cget sysman.email)"; SM_PASS=""
    if [ "$MODE" = 2 ]; then
        STANDALONE=true
        if yesno "LAN-Adresse als Serveradresse erlauben (nur fürs Heimnetz)?" "$( [ "$(cget frn.allow_lan)" = True ] && echo j || echo n)"; then LAN=true; fi
    else
        ask SM_EMAIL "E-Mail deines FRN-Kontos (sysman_auth_emailaddr)" "$SM_EMAIL"
        if interactive; then ask_secret SM_PASS "Passwort dieses FRN-Kontos (Enter = unverändert)"; fi
        info "Der SystemManager prüft beim Start, ob der Server von außen erreichbar ist."
        info "Richte die Portweiterleitung im Router deshalb VOR dem Start ein (TCP, Port siehe unten)."
    fi
    ask HOST "Öffentlicher Hostname oder IP des Servers (server_addr)" "$(cget frn.address)"
    [ -n "$HOST" ] || warn "Ohne Serveradresse startet der FRN-Server nicht – später im Admin-Portal eintragen."
    ask FPORT "FRN-Port (TCP) für die Clients (server_port)" "$(cdef frn.port 10024)"
    ask OEMAIL "Server-Besitzer: E-Mail mit OWNER-Rechten (Enter = FRN-Konto)" "$(cdef frn.owner_email "$SM_EMAIL")"
    ask OCALL "Server-Besitzer: Rufzeichen (für das Dashboard)" "$(cget frn.owner_callsign)"
    ask ONAME "Server-Besitzer: Name" "$(cget frn.owner_name)"
    ROOMS_DEF="$(cget _rooms)"; [ -n "$ROOMS_DEF" ] || ROOMS_DEF="Test, Nachtschicht, World"
    info "Räume: Der erste wird net00 – beim Java-FRN-Server immer der Test-/Parrot-Raum (Echotest)."
    ask ROOMS "Räume (mit Komma getrennt)" "$ROOMS_DEF"
    TESTROOM="$(echo "$ROOMS" | cut -d, -f1 | xargs)"
    OTHERS="$(echo "$ROOMS" | cut -s -d, -f2- | xargs)"
    DEFROOM_DEF="$(cget frn.default_room)"; [ -n "$DEFROOM_DEF" ] || DEFROOM_DEF="$(echo "$OTHERS" | cut -d, -f1 | xargs)"
    ask DEFROOM "Standardraum (für Clients mit unbekanntem Raum)" "${DEFROOM_DEF:-$TESTROOM}"
    ask TITLE "Titel des Dashboards" "$(cdef dashboard.title 'Auf der NachtSchicht')"
    PUBLIC=true; yesno "Dashboard öffentlich ohne Login?" "$( [ "$(cget dashboard.public)" = False ] && echo n || echo j)" || PUBLIC=false
    python3 - "$STANDALONE" "$LAN" "$SM_EMAIL" "$SM_PASS" "$HOST" "$FPORT" "$OEMAIL" "$OCALL" "$ONAME" "$TESTROOM" "$OTHERS" \
             "$DEFROOM" "$TITLE" "$PUBLIC" "$SA_USER" "$SA_PASS" > /tmp/frnadn-setup.json <<'EOF'
import json, sys
(sa_mode, lan, sm_email, sm_pass, host, port, oemail, ocall, oname, test, others, default, title, pub, su, sp) = sys.argv[1:17]
s = {"frn.standalone": sa_mode == "true", "frn.allow_lan": lan == "true", "sysman.email": sm_email.lower(), "frn.address": host,
     "frn.port": int(port or 10024), "frn.owner_email": oemail.lower() if oemail.lower() != sm_email.lower() else "",
     "frn.owner_callsign": ocall.upper(), "frn.owner_name": oname, "frn.default_room": default, "dashboard.title": title,
     "dashboard.public": pub == "true"}
if sm_pass:
    s["sysman.password"] = sm_pass
rooms = [x.strip() for x in others.split(",") if x.strip()]
print(json.dumps({"settings": s, "test_room": test, "rooms": rooms,
                  "superadmin": {"username": su, "password": sp} if su else {}}))
EOF
else
    python3 - "$SA_USER" "$SA_PASS" > /tmp/frnadn-setup.json <<'EOF'
import json, sys
print(json.dumps({"superadmin": {"username": sys.argv[1], "password": sys.argv[2]} if sys.argv[1] else {}}))
EOF
fi
umask 022
chown "$SVC_USER" /tmp/frnadn-setup.json
run_app apply-setup /tmp/frnadn-setup.json || { rm -f /tmp/frnadn-setup.json; fail "Einrichtung fehlgeschlagen"; }
rm -f /tmp/frnadn-setup.json
unset SA_PASS SA_REP SM_PASS
CUR="$(run_app show-settings 2>/dev/null || echo '{}')"
FPORT="$(cdef frn.port 10024)"
fi   # neu einrichten

# ---------------------------------------------------------------------------
step 8 "Dienste frn-server und frnadn"
if [ -z "${FRNADN_PORT:-}" ] && [ -z "$OLD_PORT" ]; then
    ask PORT "Web-Port des Dashboards (HTTP)" "$PORT"
fi
[[ "$PORT" =~ ^[0-9]+$ ]] && [ "$PORT" -ge 1 ] && [ "$PORT" -le 65535 ] || fail "Web-Port „$PORT“ ist keine gültige Portnummer."
if [ "$PORT" != "${OLD_PORT:-}" ] && command -v ss >/dev/null && ss -Hltn "sport = :$PORT" 2>/dev/null | grep -q .; then
    warn "Port $PORT ist schon belegt ($(ss -Hltnp "sport = :$PORT" 2>/dev/null | grep -o 'users:(("[^"]*' | head -1 | cut -d'"' -f2)) – das Dashboard startet dort nicht. Anderen Port mit FRNADN_PORT=… wählen."
fi
sed -e "s#/var/lib/frnadn/frn#${FRN_HOME}#g" -e "s#/var/lib/frnadn#${DATA}#g" -e "s#/opt/frn-server#${FRN_DIR}#g" -e "s#/usr/bin/java#${JAVA}#" \
    "$DIR/systemd/frn-server.service" > /etc/systemd/system/frn-server.service
sed -e "s#/opt/frnadn#${DIR}#g" -e "s#^Environment=FRNADN_PORT=.*#Environment=FRNADN_PORT=${PORT}#" -e "s#/var/lib/frnadn/frn#${FRN_HOME}#g" \
    -e "s#/var/lib/frnadn#${DATA}#g" -e "s#/opt/frn-server#${FRN_DIR}#g" "$DIR/systemd/frnadn.service" > /etc/systemd/system/frnadn.service
systemctl daemon-reload
systemctl enable -q frn-server frnadn
systemctl restart frn-server
systemctl restart frnadn
ok "frn-server und frnadn laufen und starten beim Booten"
# Programm gehört root, Daten dem Dienst; sudo-Freigaben, „Update jetzt“ und Prüfung – dasselbe wie im Adminbereich
chmod 755 "$DIR/scripts/n8-admin.sh"
"$DIR/scripts/n8-admin.sh" fix-perms || warn "Berechtigungen: siehe oben – später: sudo $DIR/scripts/n8-admin.sh fix-perms"
if command -v ufw >/dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
    ufw allow "$PORT/tcp" >/dev/null; ufw allow "$FPORT/tcp" >/dev/null; ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
    ok "Firewall (ufw): Port ${PORT} (Dashboard), ${FPORT} (FRN) sowie 80/443 (HTTPS) freigegeben"
fi

# ---------------------------------------------------------------------------
step 9 "Prüfen"
SLOG="$FRN_HOME/logs/server.log"
RESULT=""
for _ in $(seq 1 30); do
    sleep 1
    if [ -f "$SLOG" ]; then
        E="$(grep -o 'Error -[4-9].*' "$SLOG" 2>/dev/null | tail -1 || true)"
        if [ -n "$E" ]; then RESULT="error:$E"; break; fi
        if grep -q "server listening on port" "$SLOG" 2>/dev/null; then RESULT="ok"; break; fi
    fi
done
case "$RESULT" in
    ok)  ok "FRN-Server lauscht auf Port ${FPORT} – $(grep -o 'Java FRN_Server V [0-9.]* Build \[[0-9.]*\]' "$SLOG" | tail -1)" ;;
    error:*)
        warn "Der SystemManager meldet: ${RESULT#error:}"
        case "$RESULT" in
            *-4*) info "→ E-Mail oder Passwort des FRN-Kontos falsch: Admin-Portal → Settings → SystemManager" ;;
            *-5*) info "→ Server von außen nicht erreichbar: Serveradresse, Portweiterleitung TCP ${FPORT} und Firewall prüfen" ;;
            *-8*) info "→ Adresse und Port nutzt schon ein anderer FRN-Server" ;;
            *-9*) info "→ Dieses FRN-Konto ist schon mit einem anderen Server online" ;;
        esac
        info "Der Dienst versucht es jede Minute erneut; Log: journalctl -u frn-server -f" ;;
    *)   warn "Noch keine Rückmeldung vom FRN-Server – im Admin-Portal unter Logs nachsehen oder: journalctl -u frn-server -n 50" ;;
esac
if systemctl is-active -q frnadn; then ok "Dashboard läuft"; else warn "frnadn startet nicht: journalctl -u frnadn -n 50"; fi

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
SFX=""; [ "$PORT" != "80" ] && SFX=":$PORT"
echo -e "
${G}━━ ✅ Fertig!${N}
   Dashboard:     ${B}http://${IP}${SFX}${N}
   Admin-Portal:  Login oben rechts$( [ -n "$SA_USER" ] && echo " als ${B}${SA_USER}${N}")
   FRN-Server:    ${B}$(cget frn.address):${FPORT}${N} – Port ${FPORT}/TCP muss von außen erreichbar sein
   Konfiguration: in SQLite; der FRN-Server bekommt sie als ${FRN_HOME}/server.properties
   Befehle:       sudo frnadn reset-password NAME · journalctl -u frn-server -f · journalctl -u frnadn -f
"
