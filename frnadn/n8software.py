"""📦 2.73 – N8-Software: Installationsanleitungen für N8 Client, N8 Hotspot, N8 Gateway und N8 WalkiTalki im Portal.

Seite ``/software`` (und ``/software/<produkt>``) im Menü des Portals. Je Produkt eine Rubrik mit Symbol aus dem
N8schicht-Logo-Set und einer bebilderten Schritt-für-Schritt-Anleitung je System:

* 🟠 **DEB** – Debian, Ubuntu, Linux Mint …   🔴 **RPM** – Fedora, openSUSE …   🔵 **Arch** – Arch, CachyOS, Manjaro …
* 📦 **TAR.GZ** – Slackware, Gentoo, Void und alle anderen · dazu Windows, macOS, Android, iOS wo es das Produkt gibt
* bei DEB/RPM/Arch zusätzlich die **N8-Paketquelle** (signierte Repositories auf GitHub Pages, Workflow
  ``paketquelle.yml``) – einbinden, installieren, Updates mit dem System, entfernen
* bei N8 Hotspot und N8 Gateway der **Image-Builder** Schritt für Schritt mit Bildern
* 🍓 2.75: Linux und Windows für **x86_64 und ARM64** (Raspberry Pi 4/5 mit 64-Bit-System, Snapdragon- und andere
  ARM-Notebooks) – zu jedem Download-Knopf der ARM64-Knopf (Schlüssel ``<knopf>@arm64``), Befehle passen für beide

Download-Knöpfe zeigen direkt auf das passende Paket: zuerst ein veröffentlichter Eintrag im Download-Center (Projekt →
Software, Zählung über ``/dl/<id>``), sonst die Datei am neuesten GitHub-Release. Die Release-Daten holt der Server
höchstens einmal pro Stunde (``ReleaseCache``, nur im Speicher – auf Master und Backup jeweils selbst), ebenso den
Fingerabdruck der Paketquelle (``n8schicht.json``). Ohne Netz bleiben die Anleitungen vollständig, die Knöpfe führen dann
zur Release-Seite.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
from typing import Any, Callable, Dict, List, Optional

REPO_URL_DEFAULT = "https://dhartmann1979.github.io/adn-frn-server"
TTL, TTL_FAIL = 3600, 600

# ------------------------------------------------------------------ Systeme (Reiter)
FAMILIES: Dict[str, Dict[str, Any]] = {
    "deb": {"label": "DEB", "icon": "🟠", "title": "Debian, Ubuntu, Linux Mint",
            "distros": ["Debian 12+", "Ubuntu 22.04+", "Linux Mint 21+", "Raspberry Pi OS (64 Bit)", "Pop!_OS", "Zorin OS", "MX Linux",
                        "elementary OS"]},
    "rpm": {"label": "RPM", "icon": "🔴", "title": "Fedora, openSUSE",
            "distros": ["Fedora 39+", "openSUSE Tumbleweed/Leap", "Nobara", "AlmaLinux/Rocky 9 (mit EPEL)", "Fedora ARM (aarch64)"]},
    "arch": {"label": "Arch", "icon": "🔵", "title": "Arch Linux, CachyOS, Manjaro",
             "distros": ["Arch Linux", "CachyOS", "Manjaro", "EndeavourOS", "Garuda", "Arch Linux ARM", "Manjaro ARM"]},
    "tar": {"label": "TAR.GZ", "icon": "📦", "title": "Alle anderen Linux-Systeme",
            "distros": ["Slackware", "Gentoo", "Void", "NixOS", "Alpine (glibc)", "jede andere Distribution (x86_64 oder ARM64)"]},
    "web": {"label": "Browser", "icon": "🌐", "title": "Im Browser flashen (Chrome, Edge)",
            "distros": ["Windows", "macOS", "Linux", "ChromeOS"]},
    "windows": {"label": "Windows", "icon": "🪟", "title": "Windows 10 und 11 (x64 und ARM64)", "distros": []},
    "macos": {"label": "macOS", "icon": "🍎", "title": "macOS 12 oder neuer", "distros": []},
    "android": {"label": "Android", "icon": "🤖", "title": "Android 7 oder neuer", "distros": []},
    "ios": {"label": "iOS", "icon": "📱", "title": "iPhone und iPad (iOS 15+)", "distros": []},
}
LINUX = ("deb", "rpm", "arch", "tar")
# 🍓 Prozessor-Architekturen: x86_64 (PC) und ARM64. ARM64-Dateien liegen unter „<knopf>@arm64“ (z. B. „deb@arm64“).
ARM = "@arm64"
ARCH_HINT = ("**Welche Datei?** Normaler PC oder Notebook mit Intel/AMD: **x86_64**. Raspberry Pi 4/5 mit 64-Bit-System, "
             "Snapdragon- und andere ARM-Notebooks: **ARM64**. Im Terminal verrät es `uname -m` (`x86_64` oder `aarch64`). "
             "32-Bit-Systeme (armhf, i386) gibt es nicht – Flutter baut Desktop-Programme nur für 64 Bit.")
WIN_HINT = ("**x64 oder ARM64?** *Einstellungen → System → Info → Systemtyp* zeigt „x64-basierter Prozessor“ oder „ARM-basierter "
            "Prozessor“ (Snapdragon, Surface Pro X …).")

# ------------------------------------------------------------------ Produkte
PRODUCTS: List[Dict[str, Any]] = [
    {"id": "client", "title": "N8 Client", "repo": "dhartmann1979/N8-Client", "pkg": "n8-client", "cmd": "n8-client",
     "app": "N8 Client", "tagline": "FRN-Client für PC und Handy",
     "intro": "Der **N8 Client** ist der FRN-Client im Die-N8schicht-Design: sprechen, chatten und moderieren auf "
              "FreeRadioNetwork-Servern – mit Funkgerät-Anzeige, PTT per Maus, Tastatur oder Bluetooth-Taste, Gateway-Betrieb "
              "mit Funkgerät, Statistik und Leitstelle. Für Linux, Windows, macOS, Android und iOS.",
     "families": ["deb", "rpm", "arch", "tar", "windows", "macos", "android", "ios"],
     "docs": "https://github.com/dhartmann1979/N8-Client/blob/main/docs/anleitung/de/README.md",
     "hero": "/static/software/client/funk.webp"},
    {"id": "hotspot", "title": "N8 Hotspot", "repo": "dhartmann1979/N8-HotSpot", "pkg": "n8-hotspot-imagebuilder",
     "cmd": "n8-hotspot-imagebuilder", "app": "N8 Image-Builder", "tagline": "MMDVM-/DMR-Hotspot auf dem Einplatinenrechner",
     "intro": "Der **N8 Hotspot** macht aus einem Raspberry Pi (oder gut 80 anderen Einplatinenrechnern) mit MMDVM-Modem "
              "einen DMR-Hotspot mit Weboberfläche. Am einfachsten geht es mit dem **N8 Image-Builder**: Programm auf dem PC "
              "installieren, Board und Modem wählen, Image bauen, auf die microSD schreiben – fertig.",
     "families": ["deb", "rpm", "arch", "tar", "windows", "macos"],
     "docs": "https://github.com/dhartmann1979/N8-HotSpot/blob/main/docs/de/imagebuilder.md",
     "hero": "/static/software/hotspot/ib-logo.webp", "builder": True},
    {"id": "gateway", "title": "N8 Gateway", "repo": "dhartmann1979/N8-Gateway", "pkg": "n8-gateway-imagebuilder",
     "cmd": "n8-gateway-imagebuilder", "app": "N8 Gateway Image-Builder", "tagline": "FRN-Gateway mit SA818 auf Orange Pi & Co.",
     "intro": "Das **N8 Gateway** verbindet ein Funkmodul (SA818) über einen Orange Pi, Raspberry Pi oder NanoPi mit dem "
              "FreeRadioNetwork. Der **N8 Gateway Image-Builder** baut das fertige SD-Karten-Image und zeigt für jede "
              "Platine die komplette Verdrahtung. Dazu gibt es das Kommandozeilen-Werkzeug `n8image`.",
     "families": ["deb", "rpm", "arch", "tar", "windows", "macos"],
     "docs": "https://github.com/dhartmann1979/N8-Gateway/blob/main/docs/IMAGE.md",
     "hero": "/static/software/gateway/ib-logo.webp", "builder": True},
    {"id": "groupware", "title": "N8M-Groupware", "repo": "dhartmann1979/n8m-groupware", "pkg": "n8m-groupware", "cmd": "n8m",
     "app": "N8M-Groupware", "tagline": "Mail, Kalender und Kontakte auf dem eigenen Server",
     "intro": "**N8M-Groupware** ist der eigene Mailserver der N8schicht zum Selbst-Installieren: Web-Client **N8M** im Stil "
              "von Outlook im Web, Kalender und Kontakte (CalDAV/CardDAV), Exchange ActiveSync, EWS und Autodiscover für Handy "
              "und Outlook, freigegebene Postfächer, Regeln und Abwesenheit, 2FA, Passkeys und App-Passwörter. Läuft auf "
              "Debian, Ubuntu, Raspberry Pi OS, Fedora und Arch – auch auf ARM64.",
     "families": ["deb", "rpm", "arch", "tar"],
     "docs": "https://github.com/dhartmann1979/n8m-groupware/blob/main/docs/de/installation.md",
     "hero": "/static/software/groupware/n8m.webp"},
    {"id": "walkitalki", "title": "N8 WalkiTalki", "repo": "dhartmann1979/N8-WalkiTalki", "pkg": "", "cmd": "", "app": "N8 WalkiTalki",
     "tagline": "FRN als Handfunkgerät auf ESP32-Geräten",
     "intro": "Das **N8 WalkiTalki** bringt FRN auf kleine ESP32-Geräte mit Display: LilyGO T-Deck, T-Deck Plus, T-Deck Pro, "
              "T-Embed und die „Cheap Yellow Displays“ (CYD 2,8″ und 3,5″). Die Firmware wird einmal per USB aufgespielt – "
              "im Browser oder mit `esptool` –, danach holt sich das Gerät Updates selbst.",
     "families": ["web", "deb", "rpm", "arch", "tar"],
     "docs": "https://github.com/dhartmann1979/N8-WalkiTalki/blob/main/docs/anleitung/de/README.md",
     "hero": "/static/software/walkitalki/geraete.webp"},
]
PRODUCT_IDS = [p["id"] for p in PRODUCTS]

# Welche Release-Datei zu welchem Knopf gehört (erste passende gewinnt)
ASSETS: Dict[str, Dict[str, str]] = {
    "client": {"deb": r"^n8-client_[\d.]+-\d+_amd64\.deb$", "rpm": r"^n8-client-[\d.]+-\d+\.x86_64\.rpm$",
               "arch": r"^n8-client-[\d.]+-\d+-x86_64\.pkg\.tar\.zst$", "pkgbuild": r"PKGBUILD$",
               "tar": r"linux-x64\.tar\.gz$", "windows": r"windows-x64\.zip$", "macos": r"macos\.zip$",
               "android": r"android\.apk$", "ios": r"ios-unsigned\.ipa$",
               "deb@arm64": r"^n8-client_[\d.]+-\d+_arm64\.deb$", "rpm@arm64": r"^n8-client-[\d.]+-\d+\.aarch64\.rpm$",
               "arch@arm64": r"^n8-client-[\d.]+-\d+-aarch64\.pkg\.tar\.zst$", "tar@arm64": r"linux-arm64\.tar\.gz$",
               "windows@arm64": r"windows-arm64\.zip$"},
    "hotspot": {"deb": r"^n8-hotspot-imagebuilder_.*_amd64\.deb$", "rpm": r"^n8-hotspot-imagebuilder-.*\.x86_64\.rpm$",
                "arch": r"^n8-hotspot-imagebuilder-.*-x86_64\.pkg\.tar\.zst$", "tar": r"^N8-Image-Builder-Linux-x64\.tar\.gz$",
                "windows": r"^N8-Image-Builder-Windows-x64\.zip$", "macos": r"^N8-Image-Builder-macOS\.zip$",
                "sums": r"SHA256SUMS\.txt$",
                "deb@arm64": r"^n8-hotspot-imagebuilder_.*_arm64\.deb$", "rpm@arm64": r"^n8-hotspot-imagebuilder-.*\.aarch64\.rpm$",
                "arch@arm64": r"^n8-hotspot-imagebuilder-.*-aarch64\.pkg\.tar\.zst$",
                "tar@arm64": r"^N8-Image-Builder-Linux-arm64\.tar\.gz$", "windows@arm64": r"^N8-Image-Builder-Windows-arm64\.zip$"},
    "gateway": {"deb": r"^n8-gateway-imagebuilder_.*_amd64\.deb$", "rpm": r"^n8-gateway-imagebuilder-.*\.x86_64\.rpm$",
                "arch": r"^n8-gateway-imagebuilder-.*-x86_64\.pkg\.tar\.zst$", "tar": r"^N8-Gateway-Image-Builder-Linux-x64\.tar\.gz$",
                "windows": r"^N8-Gateway-Image-Builder-Windows-x64\.zip$", "macos": r"^N8-Gateway-Image-Builder-macOS\.zip$",
                "cli_linux": r"^n8image-Linux-x64$", "cli_windows": r"^n8image-Windows-x64\.exe$", "cli_macos": r"^n8image-macOS",
                "deb@arm64": r"^n8-gateway-imagebuilder_.*_arm64\.deb$", "rpm@arm64": r"^n8-gateway-imagebuilder-.*\.aarch64\.rpm$",
                "arch@arm64": r"^n8-gateway-imagebuilder-.*-aarch64\.pkg\.tar\.zst$",
                "tar@arm64": r"^N8-Gateway-Image-Builder-Linux-arm64\.tar\.gz$",
                "windows@arm64": r"^N8-Gateway-Image-Builder-Windows-arm64\.zip$",
                "cli_linux@arm64": r"^n8image-Linux-arm64$", "cli_windows@arm64": r"^n8image-Windows-arm64\.exe$"},
    "groupware": {"deb": r"^n8m-groupware_[\d.]+-\d+_amd64\.deb$", "rpm": r"^n8m-groupware-[\d.]+-\d+\.x86_64\.rpm$",
                  "arch": r"^n8m-groupware-[\d.]+-\d+-x86_64\.pkg\.tar\.zst$", "tar": r"^n8m-groupware-[\d.]+\.tar\.gz$",
                  "sums": r"SHA256SUMS",
                  "deb@arm64": r"^n8m-groupware_[\d.]+-\d+_arm64\.deb$", "rpm@arm64": r"^n8m-groupware-[\d.]+-\d+\.aarch64\.rpm$",
                  "arch@arm64": r"^n8m-groupware-[\d.]+-\d+-aarch64\.pkg\.tar\.zst$"},
    "walkitalki": {"manual": r"Handbuch\.pdf$", "guide": r"Anleitung\.pdf$"},
}
# 📟 WalkiTalki: Geräte und ihre Firmware (Name in der Datei n8-walkitalki-<id>.bin), Chip für esptool, Download-Modus
DEVICES = [
    ("tdeck-plus", "LilyGO T-Deck Plus", "esp32s3", "Trackball gedrückt halten, Reset drücken, loslassen"),
    ("tdeck", "LilyGO T-Deck", "esp32s3", "Trackball gedrückt halten, Reset drücken, loslassen"),
    ("tdeck-pro", "LilyGO T-Deck Pro", "esp32s3", "Seitentaste (BOOT) gedrückt halten, Reset drücken"),
    ("tembed", "LilyGO T-Embed / T-Embed CC1101", "esp32s3", "Drehknopf gedrückt halten, Reset drücken"),
    ("cyd28", "CYD 2,8″ (ESP32-2432S028R)", "esp32", "BOOT gedrückt halten, RST drücken"),
    ("cyd28-mic", "CYD 2,8″ mit nachgerüstetem Mikrofon", "esp32", "BOOT gedrückt halten, RST drücken"),
    ("cyd35", "CYD 3,5″ (ESP32-3248S035C)", "esp32", "BOOT gedrückt halten, RST drücken"),
]


def product(pid: str) -> Optional[Dict[str, Any]]:
    return next((p for p in PRODUCTS if p["id"] == pid), None)


# ------------------------------------------------------------------ GitHub-Releases (zwischengespeichert)
def _fetch_json(url: str, timeout: float = 8) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "n8-portal", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read(2_000_000).decode("utf-8"))


class ReleaseCache:
    """Neuestes Release je GitHub-Repo und die Angaben der Paketquelle – höchstens einmal pro Stunde geholt, bei Fehlern
    nach 10 Minuten erneut. Läuft im Hintergrund (``refresh``); Anfragen bekommen sofort, was da ist."""

    def __init__(self, fetch: Callable[[str], Any] = _fetch_json, now: Callable[[], float] = time.time):
        self._fetch, self._now = fetch, now
        self._data: Dict[str, Any] = {}
        self._due: Dict[str, float] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any:
        with self._lock:
            return self._data.get(key)

    def stale(self, key: str) -> bool:
        with self._lock:
            return self._now() >= self._due.get(key, 0)

    def put(self, key: str, value: Any, ttl: float = TTL) -> None:
        with self._lock:
            self._data[key] = value
            self._due[key] = self._now() + ttl

    def refresh(self, key: str, url: str) -> Any:
        """Holt ``url`` neu, wenn ``key`` abgelaufen ist; bei Fehlern bleibt der alte Wert."""
        if not self.stale(key):
            return self.get(key)
        try:
            v = self._fetch(url)
            self.put(key, v)
        except Exception:  # noqa: BLE001
            with self._lock:
                self._due[key] = self._now() + TTL_FAIL
        return self.get(key)

    def refresh_all(self, repo_url: str) -> None:
        for p in PRODUCTS:
            self.refresh("rel:" + p["repo"], f"https://api.github.com/repos/{p['repo']}/releases/latest")
        self.refresh("repo:" + repo_url, repo_url.rstrip("/") + "/n8schicht.json")

    def any_stale(self, repo_url: str) -> bool:
        return any(self.stale("rel:" + p["repo"]) for p in PRODUCTS) or self.stale("repo:" + repo_url)


def _vkey(v: str):
    return tuple(int(x) if x.isdigit() else 0 for x in re.split(r"[.\-+]", str(v or "")))


def resolve(pid: str, release: Optional[Dict[str, Any]], dl_items: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Datei je Knopf: zuerst ein veröffentlichter Eintrag des Download-Centers (gleiche Datei, neueste Version), dann das
    neueste GitHub-Release. Ergebnis: key → {name, href, size, version, source}."""
    pats = {k: re.compile(v, re.I) for k, v in ASSETS.get(pid, {}).items()}
    if pid == "walkitalki":
        for dev, *_ in DEVICES:
            pats["fw:" + dev] = re.compile(rf"^n8-walkitalki-{re.escape(dev)}\.bin$")
            pats["ota:" + dev] = re.compile(rf"^n8-walkitalki-{re.escape(dev)}-ota\.bin$")
    out: Dict[str, Dict[str, Any]] = {}
    if release and isinstance(release, dict):
        ver = str(release.get("tag_name") or "").lstrip("v")
        for a in release.get("assets") or []:
            name = str(a.get("name") or "")
            for k, rx in pats.items():
                if k not in out and rx.search(name):
                    out[k] = {"name": name, "href": a.get("browser_download_url") or "", "size": int(a.get("size") or 0),
                              "version": ver, "source": "github"}
    # Download-Center: nur Links/Dateien mit genau diesem Dateinamen (nicht Quellpakete) – neuere Version gewinnt
    for d in sorted(dl_items, key=lambda d: _vkey(d.get("version")), reverse=True):
        if d.get("system") != pid or not d.get("published", True):
            continue
        name = d.get("filename") or str(d.get("url") or "").rsplit("/", 1)[-1]
        for k, rx in pats.items():
            if rx.search(name) and (k not in out or _vkey(d.get("version")) >= _vkey(out[k]["version"])):
                if k in out and out[k]["source"] == "portal":
                    continue
                out[k] = {"name": name, "href": d.get("href") or f"/dl/{d['id']}", "size": int(d.get("size") or 0),
                          "version": str(d.get("version") or ""), "source": "portal", "locked": bool(d.get("locked"))}
    return out


# ------------------------------------------------------------------ Anleitungen
def _s(title: str, text: str = "", code: str = "", img: str = "", alt: str = "", note: str = "", dl: str = "") -> Dict[str, str]:
    """Ein Schritt: Titel, Text (Markdown), Befehl(e) zum Kopieren, Bild, Hinweis, Download-Knopf (Schlüssel)."""
    return {k: v for k, v in {"title": title, "text": text, "code": code, "img": img, "alt": alt, "note": note, "dl": dl}.items() if v}


def _name(files: Dict[str, Dict[str, Any]], key: str, fallback: str) -> str:
    return (files.get(key) or {}).get("name") or fallback


def repo_guide(fam: str, p: Dict[str, Any], repo_url: str, fpr: str) -> Dict[str, Any]:
    """N8-Paketquelle einbinden – je Distribution (apt, dnf/zypper, pacman), mit echter Adresse und Fingerabdruck."""
    u, pkg = repo_url.rstrip("/"), p["pkg"]
    fp = fpr or "$(curl -fsSL " + u + "/n8schicht.json | grep -o '\"fingerprint\": *\"[0-9A-F]*' | grep -o '[0-9A-F]*$')"
    if fam == "deb":
        steps = [
            _s("Schlüssel der Paketquelle holen",
               "Damit `apt` nur Pakete annimmt, die wirklich von der N8schicht signiert sind, kommt der Schlüssel in einen "
               "eigenen Schlüsselbund – er gilt nur für diese Quelle.",
               f"curl -fsSL {u}/n8schicht.gpg | sudo tee /usr/share/keyrings/n8schicht.gpg >/dev/null"),
            _s("Quelle eintragen",
               "Eine Zeile in `/etc/apt/sources.list.d/` – gilt für Debian, Ubuntu, Linux Mint und alle Ableger gleich.",
               f'echo "deb [signed-by=/usr/share/keyrings/n8schicht.gpg] {u}/deb stable main" | sudo tee /etc/apt/sources.list.d/n8schicht.list'),
            _s("Installieren", "", f"sudo apt update\nsudo apt install {pkg}",
               img="/static/software/term-apt.webp", alt="Beispiel: apt install aus der N8-Paketquelle"),
            _s("Updates", "Ab jetzt kommen neue Versionen mit den normalen System-Updates – in der Aktualisierungsverwaltung "
                          "(Mint), „Software & Aktualisierungen“ (Ubuntu) oder im Terminal:",
               "sudo apt update && sudo apt upgrade"),
        ]
        remove = f"sudo apt remove {pkg}\nsudo rm /etc/apt/sources.list.d/n8schicht.list /usr/share/keyrings/n8schicht.gpg"
    elif fam == "rpm":
        steps = [
            _s("Quelle eintragen (Fedora, Nobara, Alma/Rocky)",
               "Die Datei `n8schicht.repo` bringt Adresse und Schlüssel mit. `dnf` fragt beim ersten Mal, ob es dem Schlüssel "
               f"trauen soll – der Fingerabdruck muss `{fpr or '… (siehe oben)'}` lauten.",
               f"sudo curl -fsSL -o /etc/yum.repos.d/n8schicht.repo {u}/n8schicht.repo"),
            _s("Installieren", "", f"sudo dnf install {pkg}", img="/static/software/term-dnf.webp", alt="Beispiel: dnf install aus der N8-Paketquelle (Fingerabdruck hier erfunden)"),
            _s("openSUSE (zypper)", "Unter openSUSE dieselbe Quelle mit `zypper`:",
               f"sudo rpm --import {u}/n8schicht.asc\nsudo zypper addrepo {u}/n8schicht.repo\nsudo zypper refresh\nsudo zypper install {pkg}"),
            _s("Updates", "Neue Versionen kommen mit den System-Updates (GNOME Software, KDE Discover) oder:",
               "sudo dnf upgrade --refresh"),
        ]
        remove = f"sudo dnf remove {pkg}\nsudo rm /etc/yum.repos.d/n8schicht.repo"
    elif fam == "arch":
        steps = [
            _s("Schlüssel in den pacman-Schlüsselbund",
               "pacman prüft jedes Paket und die Datenbank. Den Schlüssel einmal hinzufügen und lokal beglaubigen:",
               f"curl -fsSL {u}/n8schicht.asc | sudo pacman-key --add -\nsudo pacman-key --lsign-key {fp}"),
            _s("Quelle eintragen", "Am Ende von `/etc/pacman.conf` ein eigener Abschnitt `[n8schicht]`:",
               f"printf '\\n[n8schicht]\\nServer = {u}/arch/$arch\\n' | sudo tee -a /etc/pacman.conf"),
            _s("Installieren", "", f"sudo pacman -Sy {pkg}", img="/static/software/term-pacman.webp", alt="Beispiel: pacman -S aus der N8-Paketquelle"),
            _s("Updates", "Mit jedem Systemupdate (auch über `paru`/`yay` oder Pamac) kommt die neue Version mit:", "sudo pacman -Syu"),
        ]
        remove = f"sudo pacman -R {pkg}\n# Abschnitt [n8schicht] aus /etc/pacman.conf löschen"
    else:
        return {}
    return {"title": "🔁 N8-Paketquelle einbinden (empfohlen)",
            "lead": "Einmal eingebunden, kommen neue Versionen automatisch mit den normalen System-Updates – signiert und geprüft.",
            "steps": steps, "remove": remove}


def _client_guide(fam: str, f: Dict[str, Dict[str, Any]], u: str) -> List[Dict[str, str]]:
    v = (f.get("tar") or f.get("deb") or {}).get("version") or "…"
    # Befehle für x86_64 und ARM64 gleich: die Architektur setzt die Shell ein
    deb, rpm, zst = (f"n8-client_{v}-1_$(dpkg --print-architecture).deb", f"n8-client-{v}-1.$(uname -m).rpm",
                     f"n8-client-{v}-1-$(uname -m).pkg.tar.zst")
    tar = f"N8-Client-{v}-linux-*.tar.gz"
    start = _s("Starten", "Im Menü steht jetzt **N8 Client** mit Symbol – GNOME: *Aktivitäten*, KDE: *Anwendungsstarter*, "
                          "Cinnamon/XFCE: *Menü → Internet*. Oder im Terminal: `n8-client`.",
               img="/static/software/client/funk.webp", alt="N8 Client nach dem Start")
    setup = _s("FRN-Konto eintragen", "Beim ersten Start fragt der Client nach Server, E-Mail und Passwort deines FRN-Kontos, "
                                      "Rufzeichen und Name. Danach *Verbinden* – fertig.",
               img="/static/software/client/konto.webp", alt="FRN-Konto eintragen")
    if fam == "deb":
        return [_s("Paket laden", "Das DEB-Paket passt für alle Debian-Abkömmlinge ab Debian 12 / Ubuntu 22.04 / Mint 21 – "
                                  "auch Raspberry Pi OS (64 Bit) mit dem ARM64-Paket. " + ARCH_HINT, dl="deb"),
                _s("Installieren", "Im Ordner *Downloads* ein Terminal öffnen – `apt` holt fehlende Abhängigkeiten (GTK 3, ALSA) gleich mit. "
                                   "Alternativ die Datei doppelklicken (Software-Center bzw. GDebi).",
                   f"cd ~/Downloads\nsudo apt install ./{deb}"),
                start, setup,
                _s("Gateway-Betrieb (optional)", "Für Funkgerät am COM-Port die eigene Benutzerkennung in die Gruppe `dialout` – "
                                                 "danach einmal ab- und wieder anmelden. Die udev-Regel für USB-Soundkarten (CM108, AIOC) bringt das Paket mit.",
                   "sudo usermod -aG dialout $USER")]
    if fam == "rpm":
        return [_s("Paket laden", "Das RPM-Paket passt für Fedora ab 39 und openSUSE. " + ARCH_HINT, dl="rpm"),
                _s("Installieren", "`dnf` installiert die Datei samt Abhängigkeiten (gtk3, alsa-lib, libsecret). Unter openSUSE "
                                   "`sudo zypper install ./…` verwenden.", f"cd ~/Downloads\nsudo dnf install ./{rpm}"),
                start, setup,
                _s("Gateway-Betrieb (optional)", "Für den COM-Port die Gruppe `dialout`, danach neu anmelden:", "sudo usermod -aG dialout $USER")]
    if fam == "arch":
        pk = _name(f, "pkgbuild", f"N8-Client-{v}-PKGBUILD")
        pk_url = (f.get("pkgbuild") or {}).get("href") or ""
        return [_s("Paket laden", "Fertiges Paket für pacman – passt für Arch Linux, CachyOS, Manjaro, EndeavourOS, Garuda und "
                                  "(ARM64) Arch Linux ARM. " + ARCH_HINT, dl="arch"),
                _s("Installieren", "", f"cd ~/Downloads\nsudo pacman -U {zst}"),
                _s("Oder: selbst bauen mit PKGBUILD", "Wer lieber `makepkg` nimmt (wie aus dem AUR): das PKGBUILD lädt das "
                                                     "Release-Archiv passend zur Architektur (x86_64 oder aarch64), prüft die SHA-256-Summe und baut das Paket `n8-client-bin`.",
                   (f"mkdir n8-client && cd n8-client\ncurl -fsSL -o PKGBUILD {pk_url}\nmakepkg -si" if pk_url
                    else f"mkdir n8-client && cd n8-client\n# {pk} aus dem Release als PKGBUILD speichern\nmakepkg -si"), dl="pkgbuild"),
                start, setup,
                _s("Gateway-Betrieb (optional)", "Unter Arch heißt die Gruppe für den COM-Port `uucp`:", "sudo usermod -aG uucp $USER")]
    if fam == "tar":
        return [_s("Archiv laden", "Das Archiv läuft auf jeder Distribution mit glibc 2.35+, GTK 3 und ALSA/PipeWire. " + ARCH_HINT, dl="tar"),
                _s("Entpacken und einrichten", "`install.sh` installiert ohne `sudo` für dich nach `~/.local` (mit `sudo` systemweit nach "
                                               "`/opt/n8-client`), legt Startmenü-Eintrag und Icons in allen Größen an und prüft die Rechte.",
                   f"cd ~/Downloads\ntar xzf {tar}\ncd n8-client\n./install.sh"),
                start, setup,
                _s("Updates", "Das tar.gz aktualisiert sich selbst: *System → Update* lädt die neue Version, prüft die Prüfsumme und "
                              "startet neu.", img="/static/software/client/update.webp", alt="Update im N8 Client"),
                _s("Entfernen", "", "~/.local/share/n8-client/install.sh --uninstall")]
    if fam == "windows":
        return [_s("ZIP laden", WIN_HINT, dl="windows"),
                _s("Entpacken", "Rechtsklick → **Alle extrahieren …**, z. B. nach *Dokumente\\N8 Client*."),
                _s("Starten", "`n8_client.exe` doppelklicken. Meldet Windows „Der Computer wurde durch Windows geschützt“: "
                              "*Weitere Informationen → Trotzdem ausführen* (nur beim ersten Start).",
                   img="/static/software/client/funk.webp", alt="N8 Client unter Windows"),
                setup,
                _s("Updates", "Der Client aktualisiert sich selbst (*System → Update*).")]
    if fam == "macos":
        return [_s("ZIP laden", dl="macos"),
                _s("Installieren", "ZIP doppelklicken, **N8 Client** in den Ordner *Programme* ziehen."),
                _s("Erster Start", "Die App ist nicht von Apple beglaubigt: Rechtsklick → **Öffnen** → **Öffnen**. Ab macOS 15 einmal "
                                   "normal starten, dann *Systemeinstellungen → Datenschutz & Sicherheit → Dennoch öffnen*.",
                   'xattr -dr com.apple.quarantine "/Applications/N8 Client.app"'),
                setup]
    if fam == "android":
        return [_s("APK laden", "Auf dem Handy diese Seite öffnen und die APK laden.", dl="android"),
                _s("Installieren", "Die geladene Datei antippen. Beim ersten Mal fragt Android, ob der Browser Apps installieren darf – "
                                   "*Einstellungen → Zulassen*.", img="/static/software/client/handy.webp", alt="N8 Client auf dem Handy"),
                setup,
                _s("Updates", "Neue Versionen lädt die App selbst; Android fragt vor dem Installieren nach.")]
    if fam == "ios":
        return [_s("IPA laden", "Apple erlaubt Apps außerhalb des App Store nur selbst signiert.", dl="ios"),
                _s("Selbst signieren", "Mit **AltStore** oder **Sideloadly** und deiner Apple-ID auf das iPhone/iPad bringen "
                                       "(kostenlose Apple-ID: alle 7 Tage neu signieren)."),
                setup]
    return []


def _builder_guide(p: Dict[str, Any], fam: str, f: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    """Image-Builder (Hotspot/Gateway) installieren – je System."""
    gw = p["id"] == "gateway"
    v = (f.get("deb") or f.get("tar") or {}).get("version") or "…"
    pkg, app = p["pkg"], p["app"]
    deb, rpm, zst = (f"{pkg}_{v}-1_$(dpkg --print-architecture).deb", f"{pkg}-{v}-1.$(uname -m).rpm",
                     f"{pkg}-{v}-1-$(uname -m).pkg.tar.zst")
    tar = "N8-Gateway-Image-Builder-Linux-*.tar.gz" if gw else "N8-Image-Builder-Linux-*.tar.gz"
    icon = f"/static/software/{p['id']}/ib-icon.webp"
    start = _s("Starten", f"Im Menü steht jetzt **{app}** mit seinem Symbol (GNOME: *Aktivitäten*, KDE: *Anwendungsstarter*). "
                          f"Oder im Terminal: `{p['cmd']}`." + (" Die Kommandozeile `n8image` ist mit dabei." if gw else ""),
               img=icon, alt=f"Symbol {app}")
    more = _s("Weiter mit dem Image", "Wie du mit dem Programm das Image baust, steht unten Schritt für Schritt – mit Bildern.")
    if fam == "deb":
        return [_s("Paket laden", "Für Debian 12+, Ubuntu 22.04+, Linux Mint 21+ und Raspberry Pi OS (64 Bit). " + ARCH_HINT, dl="deb"),
                _s("Installieren", "`apt` holt GTK 3 gleich mit. Administratorrechte braucht nur die Installation, nicht das Programm.",
                   f"cd ~/Downloads\nsudo apt install ./{deb}"), start, more]
    if fam == "rpm":
        return [_s("Paket laden", "Für Fedora 39+ und openSUSE. " + ARCH_HINT, dl="rpm"),
                _s("Installieren", "Unter openSUSE `sudo zypper install ./…`.", f"cd ~/Downloads\nsudo dnf install ./{rpm}"), start, more]
    if fam == "arch":
        return [_s("Paket laden", "Für Arch Linux, CachyOS, Manjaro, EndeavourOS und Arch Linux ARM. " + ARCH_HINT, dl="arch"),
                _s("Installieren", "", f"cd ~/Downloads\nsudo pacman -U {zst}"), start, more]
    if fam == "tar":
        if gw:
            cmds = f"cd ~/Downloads\ntar xzf {tar}\ncd N8-Gateway-Image-Builder\n./menue-eintrag.sh      # Startmenü + Icons (ohne sudo)\n./N8-Gateway-Image-Builder"
        else:
            cmds = f"cd ~/Downloads\ntar xzf {tar}\ncd N8-Image-Builder-*-linux-*/\n./install.sh            # Startmenü + Icons (ohne sudo)\n./n8_imagebuilder"
        return [_s("Archiv laden", "Läuft auf jeder Distribution mit glibc 2.35+ und GTK 3. " + ARCH_HINT, dl="tar"),
                _s("Entpacken und starten", "Das Skript legt Startmenü-Eintrag und hochauflösende Icons für GNOME und KDE nur für "
                                            "dich an – ohne Administratorrechte.", cmds),
                start, more]
    if fam == "windows":
        exe = "N8-Gateway-Image-Builder.exe" if gw else "n8_imagebuilder.exe"
        return [_s("ZIP laden", WIN_HINT, dl="windows"),
                _s("Entpacken und starten", f"Rechtsklick → **Alle extrahieren …**, dann `{exe}` doppelklicken. SmartScreen: "
                                            "*Weitere Informationen → Trotzdem ausführen*. Administratorrechte sind nicht nötig."),
                more]
    if fam == "macos":
        name = "N8 Gateway Image-Builder" if gw else "N8 Image-Builder"
        return [_s("ZIP laden", dl="macos"),
                _s("Installieren", f"ZIP doppelklicken, **{name}** nach *Programme* ziehen. Erster Start: Rechtsklick → **Öffnen**.",
                   f'xattr -dr com.apple.quarantine "/Applications/{name}.app"'),
                more]
    return []


def imagebuilder_steps(pid: str) -> Dict[str, Any]:
    """Der Image-Builder Schritt für Schritt – mit den Bildern der App."""
    b = f"/static/software/{pid}/"
    flash = _s("Image auf die microSD schreiben",
               "Am sichersten mit dem **[Raspberry Pi Imager](https://www.raspberrypi.com/software/)** (für alle Boards): "
               "*Betriebssystem wählen → Eigenes Image → Datei → SD-Karte*. Die Frage nach **OS-Anpassungen mit „Nein“** "
               "beantworten – die Einstellungen stecken schon im Image. Alternativ **[balenaEtcher](https://etcher.balena.io/)** "
               "oder unter Linux `dd`. Fragt Windows danach, ob die Karte formatiert werden soll: **Abbrechen**.",
               "sudo dd if=~/Downloads/N8-….img of=/dev/sdX bs=4M conv=fsync status=progress   # sdX vorher mit lsblk prüfen!")
    if pid == "hotspot":
        return {"title": "💿 N8 Image-Builder Schritt für Schritt", "logo": b + "ib-logo.webp",
                "lead": "Der Image-Builder baut ein fertiges N8-Hotspot-Image auf Basis von **DietPi** – für den Raspberry Pi und gut "
                        "80 weitere Boards. Er lädt das Image direkt von dietpi.com, prüft die SHA-256-Prüfsumme und schreibt deine "
                        "Einstellungen hinein. Keine Administratorrechte, etwa 4 GB freier Platz.",
                "steps": [
                    _s("Board wählen", "Familie oben wählen oder suchen. Empfohlen: **Raspberry Pi 3 / 4 / Zero 2 W**. Jede Karte zeigt "
                                       "Architektur, 40-Pin-Stecker und das DietPi-Image; Debian 13 (Trixie) ist vorgewählt.",
                       img=b + "ib-1-board.webp", alt="Schritt 1: Board"),
                    _s("Modem wählen", "Nach Anschluss (GPIO oder USB) und Betrieb (Simplex/Duplex) gruppiert. ⚡ heißt: Es gibt die "
                                       "eigene Firmware **N8-DMR-Modem** für dieses Modem.", img=b + "ib-2-modem.webp", alt="Schritt 2: Modem"),
                    _s("Netzwerk & Zugang", "Rechnername (später `http://<name>.local`), WLAN mit Land – leer lassen bei Netzwerkkabel –, "
                                            "SSH-Passwort, Zeitzone und Sprache. Die Weboberfläche startet mit `n8schicht` / `n8schicht`.",
                       img=b + "ib-3-netzwerk.webp", alt="Schritt 3: Netzwerk"),
                    _s("Hotspot gleich einrichten (optional)", "Rufzeichen, DMR-ID, Frequenz und Passwort für den DMR-Server – dann funkt "
                                                               "der Hotspot nach dem ersten Start sofort.", img=b + "ib-4-hotspot.webp",
                       alt="Schritt 4: Hotspot"),
                    _s("Image bauen", "Übersicht prüfen, Zielordner wählen (Vorgabe *Downloads*), **Image bauen**. Ein schon geladenes "
                                      "DietPi-Image wird nach Prüfsummenvergleich wiederverwendet.", img=b + "ib-5-bauen.webp", alt="Schritt 5: Bauen"),
                    _s("Fertig", "Die App zeigt jeden Schritt; am Ende liegt `N8-Hotspot-<Board>-<Datum>.img` im Zielordner.",
                       img=b + "ib-7-fertig.webp", alt="Image fertig"),
                    flash,
                    _s("Erster Start", "Karte ins Board, Modem aufstecken, Strom an. Der erste Start dauert **10–20 Minuten** (DietPi richtet "
                                       "sich ein, installiert N8-Hotspot, startet einmal neu). Dann im Browser **http://n8-hotspot.local** öffnen."),
                ]}
    if pid == "gateway":
        return {"title": "💿 N8 Gateway Image-Builder Schritt für Schritt", "logo": b + "ib-logo.webp",
                "lead": "Der Image-Builder nimmt das offizielle **DietPi**-Image deiner Platine, prüft die SHA-256-Summe und trägt "
                        "Netzwerk, Passwort und die Ersteinrichtung ein. Beim ersten Start wird die Platine ganz allein zum N8 Gateway – "
                        "ohne Tastatur, ohne Bildschirm. Keine Administratorrechte nötig.",
                "steps": [
                    _s("Willkommen", "Was du brauchst und die wichtigste Regel: **Nie ohne Antenne senden.**",
                       img=b + "ib-1-willkommen.webp", alt="Schritt 1: Willkommen"),
                    _s("Platine wählen", "Galerie mit allen Platinen; die Plakette zeigt, wie der Ton angeschlossen wird (🟢 analog eingebaut, "
                                         "🟠 teilweise, 🔵 USB-Soundkarte). Beim Orange Pi Zero ist die **VoltNode**-Belegung vorbelegt.",
                       img=b + "ib-2-platine.webp", alt="Schritt 2: Platine"),
                    _s("Verdrahtung ansehen", "Fünf farbige Pläne je Platine – SA818, Ton, Display I2C und SPI, ganze Stiftleiste. "
                                              "Als Bild speichern oder als Text kopieren.", img=b + "ib-3-verdrahtung.webp", alt="Schritt 3: Verdrahtung"),
                    _s("Netzwerk", "Gerätename (später `http://<name>.local/`), LAN oder WLAN, DHCP oder feste IP. Orange Pi Zero: beim ersten "
                                   "Start bitte LAN-Kabel nehmen.", img=b + "ib-4-netzwerk.webp", alt="Schritt 4: Netzwerk"),
                    _s("System", "System-Passwort für `root`/`dietpi`, Zeitzone, Sprache, Tastatur, SSH-Server, Titel und Port der "
                                 "Weboberfläche. Die Weboberfläche startet mit `n8schicht` / `n8schicht`.", img=b + "ib-5-system.webp",
                       alt="Schritt 5: System"),
                    _s("Image bauen", "Zusammenfassung prüfen, Ordner wählen (Vorgabe *Downloads*), **Image bauen** – etwa 1–2 GB.",
                       img=b + "ib-6-bauen.webp", alt="Schritt 6: Bauen"),
                    _s("SD-Karte", flash["text"], flash.get("code", ""), img=b + "ib-7-sd-karte.webp", alt="Schritt 7: SD-Karte"),
                    _s("Erster Start", "Antenne an, Karte rein, LAN-Kabel, Strom an. **15–30 Minuten** warten, dann `http://<name>.local/` "
                                       "öffnen, mit `n8schicht`/`n8schicht` anmelden – der Einrichtungsassistent übernimmt.",
                       img=b + "ib-8-erster-start.webp", alt="Schritt 8: Erster Start"),
                    _s("Kommandozeile n8image", "Alles auch ohne Oberfläche, z. B. auf einem Server – im Paket als `n8image` enthalten.",
                       "n8image help"),
                ]}
    return {}


def _server_guide(pid: str) -> Dict[str, Any]:
    """Ohne Image-Builder: auf einem vorhandenen Debian/DietPi/Armbian/Raspberry Pi OS installieren."""
    if pid == "hotspot":
        return {"title": "🛠️ Ohne Image-Builder: auf einem vorhandenen System",
                "lead": "Läuft schon Raspberry Pi OS, DietPi oder Armbian (Debian 12/13)? Dann geht es auch mit dem Installer:",
                "steps": [_s("Geführte Einrichtung", "Fragt Rufzeichen, DMR-ID, Modem und Netz ab und installiert alles.",
                             "sudo apt install git\ngit clone https://github.com/dhartmann1979/N8-HotSpot\ncd N8-HotSpot\nsudo ./scripts/setup.sh"),
                          _s("Ohne Fragen", "Mit Vorgabewerten installieren, Rest im Browser:",
                             "sudo git clone https://github.com/dhartmann1979/N8-HotSpot /opt/n8hotspot\nsudo /opt/n8hotspot/scripts/install.sh")]}
    if pid == "gateway":
        return {"title": "🛠️ Ohne Image-Builder: auf einem vorhandenen System",
                "lead": "Auf DietPi (empfohlen), Armbian oder Raspberry Pi OS installiert der Installer alles Nötige:",
                "steps": [_s("Installieren", "", "sudo apt install git\ngit clone https://github.com/dhartmann1979/N8-Gateway.git\ncd N8-Gateway\nsudo ./install.sh"),
                          _s("Weiter im Browser", "Danach `http://<rechner>/` öffnen, mit `n8schicht`/`n8schicht` anmelden.")]}
    return {}


GW_ARCH = ("**Welche Datei?** Server oder PC mit Intel/AMD: **x86_64**, Raspberry Pi 4/5 mit 64-Bit-System und ARM-Server "
           "(z. B. Ampere, Graviton): **ARM64** – `uname -m` verrät es. Der Inhalt ist gleich, das Programm ist reines Python.")


def _groupware_guide(fam: str, f: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    """✉️ N8M-Groupware (seit 2.80): ein Server-Programm – Paket installieren, Superadmin setzen, im Browser weiter."""
    v = (f.get("deb") or f.get("tar") or {}).get("version") or "1.0.0"
    before = _s("Vorher klären", "Ein eigener Rechner oder VPS mit fester IP, ein DNS-Name (z. B. `mail.example.org`, MX-Eintrag "
                                 "darauf) und offene Ports **25, 80, 443, 465, 587, 993**. Auf einem Rechner läuft immer nur **ein** "
                                 "Mailserver – läuft N8-Mail schon im Portal, zuerst umziehen (Admin-Center → 📦 Umzug aus dem Portal).")
    admin = _s("Superadmin festlegen und anmelden", "Dann im Browser `http://<rechner>:8090/admin` öffnen, mit diesem Konto anmelden "
                                                     "und dem Rundgang im Admin-Center folgen: Mail-Domains, Mailserver anwerfen, DNS-Vorlage, HTTPS.",
               "sudo n8m set-superadmin chef", img="/static/software/groupware/admin.webp", alt="Admin-Center der N8M-Groupware")
    web = _s("N8M im Browser", "Postfächer öffnen ihre Mails unter `https://<domain>/n8m` – Handys und Outlook richten das Konto per "
                               "Autodiscover selbst ein.", img="/static/software/groupware/n8m.webp", alt="Web-Client N8M")
    if fam == "deb":
        deb = f"n8m-groupware_{v}-1_$(dpkg --print-architecture).deb"
        return [before, _s("Paket laden", "Für Debian 12/13, Ubuntu 22.04+ und Raspberry Pi OS (64 Bit). " + GW_ARCH, dl="deb"),
                _s("Installieren", "`apt` holt Python, certbot und Co.; die Einrichtung legt Dienst `n8m`, Benutzer und venv an.",
                   f"cd ~/Downloads\nsudo apt install ./{deb}"), admin, web,
                _s("Updates", "Mit der Paketquelle (oben) kommen Updates mit `sudo apt upgrade`.")]
    if fam == "rpm":
        rpm = f"n8m-groupware-{v}-1.$(uname -m).rpm"
        return [before, _s("Paket laden", "Für Fedora, AlmaLinux/Rocky 9 und openSUSE. " + GW_ARCH, dl="rpm"),
                _s("Installieren", "", f"cd ~/Downloads\nsudo dnf install ./{rpm}"), admin, web]
    if fam == "arch":
        zst = f"n8m-groupware-{v}-1-$(uname -m).pkg.tar.zst"
        return [before, _s("Paket laden", "Für Arch Linux, Manjaro und Arch Linux ARM. " + GW_ARCH, dl="arch"),
                _s("Installieren", "", f"cd ~/Downloads\nsudo pacman -U {zst}"), admin, web]
    if fam == "tar":
        tar = _name(f, "tar", f"n8m-groupware-{v}.tar.gz")
        return [before, _s("Archiv laden", "Läuft auf jeder Distribution mit systemd und Python 3.9+; für amd64 und arm64 gleich.", dl="tar"),
                _s("Installieren", "Der Installer fragt Superadmin und Mail-Domain ab, legt `/opt/n8m-groupware` an und "
                                   "wird später mit `sudo /opt/n8m-groupware/scripts/update.sh` aktualisiert.",
                   f"cd ~/Downloads\ntar xzf {tar}\nsudo ./n8m-groupware/scripts/install.sh"), web,
                _s("Oder direkt aus Git", "", "sudo git clone https://github.com/dhartmann1979/n8m-groupware /opt/n8m-groupware\n"
                                              "sudo /opt/n8m-groupware/scripts/install.sh")]
    return []


def _walki_guide(fam: str, f: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    pick = _s("Firmware wählen", "Unten in der Geräte-Tabelle die Datei für dein Gerät laden: **Erstinstallation** = volles Image "
                                 "(Adresse `0x0`), **Update ohne Datenverlust** = `…-ota.bin` (Adresse `0x10000`).")
    setup = [_s("WLAN einrichten", "Zahnrad → WLAN → **Suchen**, Netz wählen, Passwort eingeben.", img="/static/software/walkitalki/wlan.webp",
                alt="WLAN am T-Deck"),
             _s("FRN-Konto", "Server, Port, E-Mail, Passwort, Rufzeichen – dieselben Angaben wie im N8 Client – und **Speichern und verbinden**.",
                img="/static/software/walkitalki/konto.webp", alt="FRN-Konto am T-Deck"),
             _s("Funken", "PTT-Taste auf dem Display (T-Deck: Trackball gedrückt halten). Updates holt sich das Gerät danach selbst "
                          "(*Einstellungen → Update & Version*).", img="/static/software/walkitalki/funk.webp", alt="Funk-Ansicht")]
    if fam == "web":
        return [pick,
                _s("ESP Web Flasher öffnen", "In **Chrome oder Edge** den [ESP Web Flasher](https://espressif.github.io/esptool-js/) öffnen, "
                                             "Gerät per USB anschließen, **Connect**."),
                _s("Programmieren", "Datei wählen und die Adresse **0x0** eintragen – der Flasher schlägt `0x1000` vor, das unbedingt ändern, "
                                    "sonst bleibt das Display schwarz. **Program**. Erkennt der Rechner das Gerät nicht: Download-Modus "
                                    "(siehe Tabelle)."),
                *setup]
    inst = {"deb": "sudo apt install esptool", "rpm": "sudo dnf install esptool",
            "arch": "sudo pacman -S esptool", "tar": "pipx install esptool        # oder: pip install --user esptool"}[fam]
    grp = "uucp" if fam == "arch" else "dialout"
    return [pick,
            _s("esptool installieren", "Das Werkzeug von Espressif zum Flashen – aus den Paketquellen deiner Distribution:", inst),
            _s("Zugriff auf den USB-Port", f"Einmal die Gruppe `{grp}` (danach ab- und wieder anmelden):", f"sudo usermod -aG {grp} $USER"),
            _s("Flashen", "Gerät per USB anschließen; der Port heißt meist `/dev/ttyACM0` (T-Deck, T-Embed) oder `/dev/ttyUSB0` (CYD). "
                          "Bei esptool 5 heißt der Befehl `esptool write-flash`.",
               "esptool.py --port /dev/ttyACM0 write_flash 0x0 ~/Downloads/n8-walkitalki-tdeck-plus.bin\n"
               "# Update ohne Datenverlust:\nesptool.py --port /dev/ttyACM0 write_flash 0x10000 ~/Downloads/n8-walkitalki-tdeck-plus-ota.bin"),
            *setup]


# ------------------------------------------------------------------ alles zusammen
def page(cache: ReleaseCache, dl_items: List[Dict[str, Any]], repo_url: str) -> Dict[str, Any]:
    """Alles für die Seite /software: Produkte mit Downloads, Anleitungen je System, Paketquelle, Image-Builder."""
    info = cache.get("repo:" + repo_url) or {}
    fpr = str(info.get("fingerprint") or "") if isinstance(info, dict) else ""
    if not re.fullmatch(r"[0-9A-F]{16,40}", fpr):
        fpr = ""
    out = []
    for p in PRODUCTS:
        rel = cache.get("rel:" + p["repo"])
        files = resolve(p["id"], rel, dl_items)
        version = str((rel or {}).get("tag_name") or "").lstrip("v") if isinstance(rel, dict) else ""
        guides = {}
        for fam in p["families"]:
            if p["id"] == "client":
                steps = _client_guide(fam, files, repo_url)
            elif p["id"] == "walkitalki":
                steps = _walki_guide(fam, files)
            elif p["id"] == "groupware":
                steps = _groupware_guide(fam, files)
            else:
                steps = _builder_guide(p, fam, files)
            g = {"steps": steps}
            if fam in ("deb", "rpm", "arch") and p["pkg"]:
                g["repo"] = repo_guide(fam, p, repo_url, fpr)
            guides[fam] = g
        item = {k: p[k] for k in ("id", "title", "tagline", "intro", "families", "docs", "hero", "app", "pkg")}
        item.update({"logo": f"/static/n8logos/{p['id']}.svg", "logo_wide": f"/static/n8logos/{p['id']}-logo.png",
                     "version": version, "released": (rel or {}).get("published_at", "") if isinstance(rel, dict) else "",
                     "release_url": f"https://github.com/{p['repo']}/releases/latest", "github": f"https://github.com/{p['repo']}",
                     "downloads_url": f"/downloads/{p['id']}", "files": files, "guides": guides,
                     "arm64": any(k.endswith(ARM) for k in files)})
        if p.get("builder"):
            item["imagebuilder"] = imagebuilder_steps(p["id"])
            item["server"] = _server_guide(p["id"])
        if p["id"] == "walkitalki":
            item["devices"] = [{"id": d, "title": t, "chip": c, "boot": b, "full": files.get("fw:" + d), "ota": files.get("ota:" + d)}
                               for d, t, c, b in DEVICES]
        out.append(item)
    return {"products": out, "families": FAMILIES, "linux": list(LINUX),
            "repo": {"url": repo_url.rstrip("/"), "fingerprint": fpr, "key": repo_url.rstrip("/") + "/n8schicht.asc",
                     "packages": [p["pkg"] for p in PRODUCTS if p["pkg"]], "online": bool(info)}}


def demo_seed(cache: ReleaseCache, repo_url: str) -> None:
    """Vorführmodus (FRNADN_DEMO=1): erfundene Releases und Paketquelle, damit Seite und Screenshots ohne Netz vollständig sind."""
    def rel(repo: str, tag: str, names: List[str]) -> Dict[str, Any]:
        return {"tag_name": tag, "published_at": "2026-12-03T08:00:00Z",
                "assets": [{"name": n, "size": 15_000_000 if not n.endswith(".bin") else 1_400_000,
                            "browser_download_url": f"https://github.com/{repo}/releases/download/{tag}/{n}"} for n in names]}
    c, h, g = "1.28.0", "3.2.0", "1.4.0"
    cache.put("rel:dhartmann1979/N8-Client", rel("dhartmann1979/N8-Client", "v" + c, [
        f"n8-client_{c}-1_{d}.deb" for d in ("amd64", "arm64")] + [f"n8-client-{c}-1.{a}.rpm" for a in ("x86_64", "aarch64")] + [
        f"n8-client-{c}-1-{a}.pkg.tar.zst" for a in ("x86_64", "aarch64")] + [f"N8-Client-{c}-PKGBUILD",
        f"N8-Client-{c}-linux-x64.tar.gz", f"N8-Client-{c}-linux-arm64.tar.gz", f"N8-Client-{c}-windows-x64.zip",
        f"N8-Client-{c}-windows-arm64.zip", f"N8-Client-{c}-macos.zip", f"N8-Client-{c}-android.apk", f"N8-Client-{c}-ios-unsigned.ipa"]),
        10 ** 9)
    for repo, ver, pkg, tar in (("N8-HotSpot", h, "n8-hotspot-imagebuilder", "N8-Image-Builder"),
                                ("N8-Gateway", g, "n8-gateway-imagebuilder", "N8-Gateway-Image-Builder")):
        names = [f"{pkg}_{ver}-1_{d}.deb" for d in ("amd64", "arm64")] + [f"{pkg}-{ver}-1.{a}.rpm" for a in ("x86_64", "aarch64")] \
            + [f"{pkg}-{ver}-1-{a}.pkg.tar.zst" for a in ("x86_64", "aarch64")] \
            + [f"{tar}-Linux-{a}.tar.gz" for a in ("x64", "arm64")] + [f"{tar}-Windows-{a}.zip" for a in ("x64", "arm64")] \
            + [f"{tar}-macOS.zip"]
        names += ["N8-Image-Builder-SHA256SUMS.txt"] if repo == "N8-HotSpot" else \
            ["n8image-Linux-x64", "n8image-Linux-arm64", "n8image-Windows-x64.exe", "n8image-Windows-arm64.exe", "n8image-macOS-arm64"]
        cache.put(f"rel:dhartmann1979/{repo}", rel(f"dhartmann1979/{repo}", "v" + ver, names), 10 ** 9)
    m = "1.0.0"
    cache.put("rel:dhartmann1979/n8m-groupware", rel("dhartmann1979/n8m-groupware", "v" + m,
                                                    [f"n8m-groupware_{m}-1_{d}.deb" for d in ("amd64", "arm64")]
                                                    + [f"n8m-groupware-{m}-1.{a}.rpm" for a in ("x86_64", "aarch64")]
                                                    + [f"n8m-groupware-{m}-1-{a}.pkg.tar.zst" for a in ("x86_64", "aarch64")]
                                                    + [f"n8m-groupware-{m}.tar.gz", "SHA256SUMS"]), 10 ** 9)
    cache.put("rel:dhartmann1979/N8-WalkiTalki", rel("dhartmann1979/N8-WalkiTalki", "v0.4.15",
                                                    [f"n8-walkitalki-{d}{s}.bin" for d, *_ in DEVICES for s in ("", "-ota")]
                                                    + ["N8-WalkiTalki-Handbuch.pdf", "N8-WalkiTalki-Anleitung.pdf"]), 10 ** 9)
    cache.put("repo:" + repo_url, {"url": repo_url, "fingerprint": "3A7F0C2E9B41D58E6C0F2A9B7D13E4C58F60A2B1"}, 10 ** 9)
