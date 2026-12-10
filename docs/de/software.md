# 📦 N8-Software – Installationsanleitungen und N8-Paketquelle

<p align="center"><img src="../images/software-uebersicht.png" alt="N8-Software im Portal" width="90%"></p>

Seit **2.73.0** hat das Portal den Menüpunkt **📦 N8-Software** (`/software`). Dort bekommt jedes Programm der N8schicht eine
eigene Rubrik mit Symbol aus dem N8schicht-Logo-Set und eine bebilderte Schritt-für-Schritt-Anleitung:

| Rubrik | Adresse | Was installiert wird |
|---|---|---|
| <img src="../images/n8logos/client-mini.svg" width="20"> **N8 Client** | `/software/client` | der FRN-Client (Linux, Windows, macOS, Android, iOS) |
| <img src="../images/n8logos/hotspot-mini.svg" width="20"> **N8 Hotspot** | `/software/hotspot` | der **N8 Image-Builder** für das Hotspot-Image – plus Anleitung Schritt für Schritt |
| <img src="../images/n8logos/gateway-mini.svg" width="20"> **N8 Gateway** | `/software/gateway` | der **N8 Gateway Image-Builder** (mit `n8image`) – plus Anleitung Schritt für Schritt |
| <img src="../images/n8logos/walkitalki-mini.svg" width="20"> **N8 WalkiTalki** | `/software/walkitalki` | die Firmware für T-Deck, T-Embed, CYD – im Browser oder mit `esptool` |

## Welches System?

<p align="center"><img src="../images/software-systeme.png" alt="Reiter je System" width="90%"></p>

Jede Anleitung hat Reiter je System. Die Seite schlägt das passende vor (Windows, macOS, Android, iPhone oder Linux) und merkt
sich die Wahl; ein Link kann den Reiter mitgeben, z. B. `/software/client#arch`.

| Reiter | Für | Paket |
|---|---|---|
| 🟠 **DEB** | Debian 12+, Ubuntu 22.04+, Linux Mint 21+, Pop!_OS, Zorin, MX, elementary | `.deb` – `sudo apt install ./…` |
| 🔴 **RPM** | Fedora 39+, openSUSE, Nobara, Alma/Rocky (EPEL) | `.rpm` – `sudo dnf install ./…` bzw. `zypper` |
| 🔵 **Arch** | Arch Linux, CachyOS, Manjaro, EndeavourOS, Garuda | `.pkg.tar.zst` – `sudo pacman -U …`, beim Client auch **PKGBUILD** |
| 📦 **TAR.GZ** | Slackware, Gentoo, Void, NixOS und alle anderen | Archiv mit `install.sh` (Startmenü und Icons ohne `sudo`) |
| 🪟 🍎 🤖 📱 | Windows, macOS, Android, iOS | wo es das Programm gibt |
| 🌐 **Browser** | WalkiTalki: ESP Web Flasher in Chrome/Edge | `.bin` |

<p align="center"><img src="../images/software-client-kopf.png" alt="Kopf der Rubrik N8 Client" width="90%"></p>

## Download-Knöpfe

Jeder Knopf führt **direkt zur passenden Datei** – mit Version, Größe und Herkunft:

1. Gibt es im **Download-Center** einen veröffentlichten Eintrag des Projekts mit genau dieser Datei (Link oder Datei), wird er
   genommen – dann zählt das Download-Center den Klick (`/dl/<id>`). Ist es eine Datei und der Besucher nicht angemeldet, öffnet der
   Knopf wie im Download-Center erst die Anmeldung.
2. Sonst die Datei am **neuesten GitHub-Release** des Projekts.
3. Gibt es die Datei (noch) nicht, führt der Knopf zur Release-Seite.

Die Release-Daten holt der Server höchstens **einmal pro Stunde** von GitHub, nur im Speicher (Master und Backup jeweils selbst).
Ohne Internet bleiben die Anleitungen vollständig.

## 🍓 x86_64 und ARM64

Seit 2.75 gibt es N8 Client, N8 Image-Builder (Hotspot) und N8 Gateway Image-Builder für Linux und Windows auch für **ARM64** –
Raspberry Pi 4/5 mit 64-Bit-System (Raspberry Pi OS, Ubuntu, Arch Linux ARM), Snapdragon-Notebooks und andere ARM-Rechner.
Neben jedem Download-Knopf steht dann der zweite für die andere Architektur, markiert mit **🖥️ x86_64** bzw. **🍓 ARM64**.
Meldet der Browser ein ARM-System, steht der ARM64-Knopf vorne.

<p align="center"><img src="../images/software-arm64.png" alt="Download-Knöpfe für x86_64 und ARM64" width="80%"></p>

- Die Befehle der Anleitungen passen für beide: `sudo apt install ./n8-client_1.30.0-1_$(dpkg --print-architecture).deb`,
  `….$(uname -m).rpm`, `…-$(uname -m).pkg.tar.zst`, `tar xzf N8-Client-1.30.0-linux-*.tar.gz`.
- Unter Windows hilft *Einstellungen → System → Info → Systemtyp* bei der Wahl (x64 oder ARM64).
- macOS-Programme sind ohnehin für Intel und Apple Silicon in einer App, Android-APKs enthalten ARM64 und ARMv7.
- **Nicht** dabei: 32-Bit-Systeme (armhf, i386) – Flutter baut Desktop-Programme nur für 64 Bit. Ein Raspberry Pi 3 braucht
  dafür ein 64-Bit-System. Das N8 WalkiTalki ist Firmware für ESP32-Geräte und hat keine Desktop-Fassung.

<p align="center"><img src="../images/software-arm64-windows.png" alt="Windows x64 und ARM64" width="70%"></p>

Die **Paketquelle** führt beide Architekturen: apt liest `binary-amd64` bzw. `binary-arm64`, dnf nimmt `x86_64` oder `aarch64` aus
derselben Quelle, pacman holt `…/arch/$arch` (auf Arch Linux ARM ist `$arch` = `aarch64`). Die Befehle zum Einbinden sind
für beide gleich.

## 🔁 N8-Paketquelle

<p align="center"><img src="../images/software-paketquelle-deb.png" alt="N8-Paketquelle einbinden unter Debian/Ubuntu/Mint" width="85%"></p>

Bei DEB, RPM und Arch steht ganz oben, wie man die **N8-Paketquelle** einbindet – signierte Repositories für apt, dnf/zypper und
pacman auf GitHub Pages (`https://dhartmann1979.github.io/adn-frn-server`). Einmal eingebunden, kommen neue Versionen von
**N8 Client**, **N8 Image-Builder** (Hotspot) und **N8 Gateway Image-Builder** mit den normalen System-Updates.

**Debian, Ubuntu, Linux Mint**

```bash
curl -fsSL https://dhartmann1979.github.io/adn-frn-server/n8schicht.gpg | sudo tee /usr/share/keyrings/n8schicht.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/n8schicht.gpg] https://dhartmann1979.github.io/adn-frn-server/deb stable main" | sudo tee /etc/apt/sources.list.d/n8schicht.list
sudo apt update && sudo apt install n8-client
```

**Fedora** (openSUSE: `sudo zypper addrepo …/n8schicht.repo`)

```bash
sudo curl -fsSL -o /etc/yum.repos.d/n8schicht.repo https://dhartmann1979.github.io/adn-frn-server/n8schicht.repo
sudo dnf install n8-client
```

**Arch, CachyOS, Manjaro**

```bash
curl -fsSL https://dhartmann1979.github.io/adn-frn-server/n8schicht.asc | sudo pacman-key --add -
sudo pacman-key --lsign-key <FINGERABDRUCK>          # steht auf der Seite N8-Software
printf '\n[n8schicht]\nServer = https://dhartmann1979.github.io/adn-frn-server/arch/$arch\n' | sudo tee -a /etc/pacman.conf
sudo pacman -Sy n8-client
```

Der **Fingerabdruck** des Schlüssels steht auf der Seite (aus `n8schicht.json` der Quelle). Wie die Quelle gebaut, signiert und
einmalig eingerichtet wird: [`paketquelle/README.md`](../../paketquelle/README.md).

<p align="center"><img src="../images/software-client-arch.png" alt="Anleitung N8 Client für Arch, CachyOS und Manjaro" width="70%"> <img src="../images/software-mobil.png" alt="N8-Software auf dem Handy" width="26%"></p>

## 💿 Image-Builder Schritt für Schritt

<p align="center"><img src="../images/software-hotspot-imagebuilder.png" alt="N8 Image-Builder Schritt für Schritt" width="80%"></p>

Bei **N8 Hotspot** und **N8 Gateway** steht unter der Installation der Image-Builder Schritt für Schritt – mit den Bildern der App,
abwechselnd links und rechts: Board/Platine, Modem bzw. Verdrahtung, Netzwerk, System, Image bauen, auf die microSD schreiben,
erster Start. Darunter aufklappbar: Installation **ohne** Image-Builder auf einem vorhandenen Debian/DietPi/Armbian.
Der Knopf **💿 Direkt zum Image-Builder** im Kopf springt dorthin (`/software/gateway#imagebuilder`).

<p align="center"><img src="../images/software-gateway-deb.png" alt="N8 Gateway Image-Builder unter Debian" width="70%"></p>

## ✉️ N8M-Groupware (seit 2.80)

<p align="center"><img src="../images/software-groupware.png" alt="N8M-Groupware auf der N8-Software-Seite" width="90%"></p>

Die **N8M-Groupware** – Mailserver, Web-Client N8M, Kalender, Kontakte, ActiveSync und EWS – gibt es seit 2.80 als **eigenes
System** zum Selbst-Installieren ([Repository](https://github.com/dhartmann1979/n8m-groupware)). Die Rubrik `/software/groupware`
zeigt sie wie die anderen Programme: Paketquelle (`sudo apt install n8m-groupware`), einzelne Pakete für **DEB, RPM und Arch**
jeweils für **x86_64 und ARM64**, und das **TAR.GZ** mit Installer. Anders als bei den Desktop-Programmen geht es nach der
Installation im Browser weiter: `sudo n8m set-superadmin <name>` legt den Superadmin an, dann `http://<rechner>:8090/admin`.

<p align="center"><img src="../images/software-groupware-deb.png" alt="Anleitung N8M-Groupware unter Debian/Ubuntu" width="70%"></p>

Wie die Postfächer aus dem Portal dorthin umziehen, steht in [E-Mail → N8M-Groupware auf eigenem Server](email.md#-n8m-groupware-auf-eigenem-server-seit-280).

## 📟 WalkiTalki

<p align="center"><img src="../images/software-walkitalki-geraete.png" alt="Geräte und Firmware des N8 WalkiTalki" width="85%"></p>

Tabelle aller Geräte mit Firmware für die **Erstinstallation** (`0x0`) und das **Update ohne Datenverlust** (`…-ota.bin`, `0x10000`)
und dem Download-Modus. Reiter: im Browser (ESP Web Flasher) oder unter Linux mit `esptool` aus den Paketquellen der Distribution.

## Einstellungen

Unter **Admin → 📰 Portal → ⚙️ Portal-Seite**:

| Einstellung | Vorgabe | Bedeutung |
|---|---|---|
| `software.enabled` – *N8-Software page on* | an | Menüpunkt 📦 N8-Software und `/software` |
| `software.repo_url` – *N8-Paketquelle address* | `https://dhartmann1979.github.io/adn-frn-server` | Adresse der Paketquelle in den Anleitungen |

Beide gehen mit Master → Backup mit (Einstellungen werden gespiegelt). Besuche zählt die Statistik als eigenen Bereich
**📦 N8-Software**.

## Technik

- `frnadn/n8software.py` – Produkte, Systeme, Anleitungen, Zuordnung der Release-Dateien, `ReleaseCache`
- `GET /api/portal/software` – alles für die Seite (Produkte, Dateien, Anleitungen, Paketquelle)
- `static/n8-software.js` – Darstellung; Kopieren-Knopf an jedem Befehl, Bilder groß per Klick
- `paketquelle/` und `.github/workflows/paketquelle.yml` – die Paketquelle
- Tests: `tests/test_software.py`
