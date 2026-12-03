# 📦 N8-Paketquelle

Signierte Paket-Repositories für die N8-Software auf GitHub Pages: **https://dhartmann1979.github.io/adn-frn-server/**

| Distribution | Format | Pfad |
|---|---|---|
| Debian, Ubuntu, Linux Mint, Raspberry Pi OS (64 Bit) … | apt (DEB) | `/deb` – Suite `stable`, Komponente `main`, `binary-amd64` und `binary-arm64` |
| Fedora, openSUSE, RHEL-Klone | dnf/zypper (RPM) | `/rpm` (`x86_64/`, `aarch64/`, ein gemeinsames `repodata`) + `/n8schicht.repo` |
| Arch, CachyOS, Manjaro, EndeavourOS, Arch Linux ARM | pacman | `/arch/x86_64` und `/arch/aarch64` – Repo `[n8schicht]` |

Enthalten (je Paket die zwei neuesten Versionen, Architekturen x86_64 und ARM64/aarch64 – seit 2.75):

| Paket | Programm | aus |
|---|---|---|
| `n8-client` | N8 Client (FRN-Client) | [N8-Client](https://github.com/dhartmann1979/N8-Client/releases) |
| `n8-hotspot-imagebuilder` | N8 Image-Builder für den N8-Hotspot | [N8-HotSpot](https://github.com/dhartmann1979/N8-HotSpot/releases) |
| `n8-gateway-imagebuilder` | N8 Gateway Image-Builder + `n8image` | [N8-Gateway](https://github.com/dhartmann1979/N8-Gateway/releases) |
| `n8-opengd77-cps` | N8 OpenGD77 CPS (Codeplug und Firmware, Kommandozeile `n8gd77`) | [N8-OpenGD77](https://github.com/dhartmann1979/N8-OpenGD77/releases) |

Die Anleitung zum Einbinden je Distribution steht im N8-Portal unter **N8-Software**
(https://www.auf-der-nachtschicht.de/software) und auf der Startseite der Quelle.

## So funktioniert es

1. Die Projekte bauen bei jedem Release DEB, RPM und Arch-Paket (nfpm) und hängen sie an ihr GitHub-Release.
2. Der Workflow [`.github/workflows/paketquelle.yml`](../.github/workflows/paketquelle.yml) läuft stündlich, prüft mit
   `build.py stand`, ob neue Pakete da sind, und baut nur dann neu:
   - **apt:** `apt-ftparchive` → `Packages`, `Release`, signiert als `InRelease` und `Release.gpg`
   - **dnf:** jedes RPM mit `rpmsign` signiert, `createrepo_c`, `repomd.xml.asc`
   - **pacman:** jedes Paket mit `.sig`, Datenbank mit `repo-add --sign` (im Container `archlinux:base`)
3. Ergebnis geht per `actions/deploy-pages` online, dazu `n8schicht.asc` (Schlüssel), `n8schicht.gpg` (für apt
   `signed-by`), `n8schicht.repo`, `n8schicht.json` (Fingerabdruck und Paketliste – das N8-Portal zeigt ihn an).

## Einmalig einrichten

1. **Schlüssel erzeugen:** `bash paketquelle/schluessel-erzeugen.sh` (Linux/macOS mit gpg). Mit angemeldetem `gh`
   setzt das Skript das Secret **`N8_REPO_GPG_KEY`** selbst, sonst den Inhalt von `~/.n8-paketquelle/privat.asc` unter
   *Settings → Secrets and variables → Actions* eintragen. Den Ordner `~/.n8-paketquelle` sicher aufbewahren.
2. **Pages einschalten:** *Settings → Pages → Build and deployment → Source: GitHub Actions*.
3. *Actions → N8-Paketquelle → Run workflow* (Haken „Immer neu bauen“).

Ohne Secret läuft der Workflow durch, veröffentlicht aber nichts und meldet das in der Zusammenfassung.

## Lokal testen

```bash
export GNUPGHOME=$(mktemp -d); gpg --batch --passphrase '' --quick-gen-key "Test <t@example.org>" rsa3072 sign never
N8_GPG_KEY_ID=$(gpg --with-colons -k | awk -F: '/^fpr/{print $10; exit}') \
  python3 paketquelle/build.py bauen /tmp/site --lokal <ordner-mit-paketen>
```

Braucht `apt-ftparchive` (apt-utils), `createrepo_c`, `rpmsign` (rpm), `gpg` und Docker. Getestet mit Debian 12 (apt),
Fedora 41 (dnf) und Arch Linux (pacman): Signaturen werden geprüft, Pakete installieren sich.
