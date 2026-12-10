#!/usr/bin/env python3
"""📦 N8-Paketquelle – signierte Paket-Repositories für apt, dnf und pacman auf GitHub Pages.

Sammelt die Linux-Pakete (DEB, RPM, Arch) der N8-Software aus den GitHub-Releases, legt sie in die drei Repository-Formate
und signiert alles mit dem N8-Paketschlüssel. Ergebnis: ein fertiger Ordner für GitHub Pages.

  python3 paketquelle/build.py stand              Stand der Releases als JSON (ändert sich nur bei neuen Paketen)
  python3 paketquelle/build.py bauen <ziel>       Repository bauen (lädt die Pakete, braucht gpg, apt-ftparchive,
                                                  createrepo_c, rpmsign, docker für repo-add)
  python3 paketquelle/build.py bauen <ziel> --lokal <ordner>   mit Paketen aus einem Ordner (Tests)

Umgebung: N8_GPG_KEY_ID (Fingerabdruck des Schlüssels im gpg-Schlüsselbund), GH_TOKEN (optional, gegen das API-Limit),
N8_REPO_URL (Adresse der Seite, Vorgabe https://dhartmann1979.github.io/adn-frn-server).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import lzma
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

HERE = Path(__file__).resolve().parent
REPO_URL = os.environ.get("N8_REPO_URL", "https://dhartmann1979.github.io/adn-frn-server").rstrip("/")
# Paket → GitHub-Repo, Titel; die Reihenfolge ist die Anzeige-Reihenfolge
PACKAGES = [
    ("n8-client", "dhartmann1979/N8-Client", "N8 Client – FRN-Client"),
    ("n8-hotspot-imagebuilder", "dhartmann1979/N8-HotSpot", "N8 Image-Builder für den N8-Hotspot"),
    ("n8-gateway-imagebuilder", "dhartmann1979/N8-Gateway", "N8 Gateway Image-Builder (mit n8image)"),
    ("n8m-groupware", "dhartmann1979/n8m-groupware", "N8M-Groupware – Mail, Kalender, Kontakte (Server)"),
    ("n8-opengd77-cps", "dhartmann1979/N8-OpenGD77", "N8 OpenGD77 CPS – Codeplug und Firmware für GD-77, DM-1801, RD-5R"),
]
KEEP = 2                      # so viele Versionen je Paket bleiben in der Quelle (Zurückgehen mit apt/dnf/pacman möglich)
KINDS = {"deb": r"\.deb$", "rpm": r"\.rpm$", "arch": r"\.pkg\.tar\.zst$"}
# Prozessor-Architekturen (seit 2.75): x86_64 (PC) und ARM64 (Raspberry Pi 4/5 mit 64-Bit-System, ARM-Notebooks).
# Je Paketsystem heißen sie anders: apt amd64/arm64, dnf und pacman x86_64/aarch64.
ARCHES = {"x86_64": {"deb": "amd64", "rpm": "x86_64", "arch": "x86_64"},
          "aarch64": {"deb": "arm64", "rpm": "aarch64", "arch": "aarch64"}}
APT_SUITE, APT_COMPONENT, PACMAN_REPO = "stable", "main", "n8schicht"


def kind_of(name: str) -> str:
    for k, rx in KINDS.items():
        if re.search(rx, name):
            return k
    return ""


def arch_of(name: str) -> str:
    """x86_64 oder aarch64 aus dem Dateinamen (n8-client_1.0.0-1_arm64.deb, …-1.aarch64.rpm, …-1-aarch64.pkg.tar.zst)."""
    return "aarch64" if re.search(r"[_.-](arm64|aarch64)(?:\.deb|\.rpm|\.pkg\.tar\.zst)$", name) else "x86_64"


def pkg_of(name: str) -> str:
    """Paketname aus dem Dateinamen (längster passender Name zuerst, z. B. n8-client vs. n8-client-xyz)."""
    for p, _, _ in sorted(PACKAGES, key=lambda x: -len(x[0])):
        if re.match(re.escape(p) + r"[_-]\d", name):
            return p
    return ""


def pick_assets(releases: List[dict], pkg: str, keep: int = KEEP) -> List[dict]:
    """Die Pakete der neuesten `keep` Releases, die überhaupt Linux-Pakete haben (Entwürfe und Vorabversionen nicht)."""
    out, versions = [], 0
    for rel in releases:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        found = [a for a in rel.get("assets", []) if kind_of(a["name"]) and pkg_of(a["name"]) == pkg]
        if not found:
            continue
        out += [{"name": a["name"], "url": a["browser_download_url"], "id": a["id"], "size": a.get("size", 0),
                 "updated": a.get("updated_at", ""), "tag": rel.get("tag_name", "")} for a in found]
        versions += 1
        if versions >= keep:
            break
    return out


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "n8-paketquelle", "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {tok}")
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))
    return b""


def stand() -> Dict:
    """Welche Pakete in die Quelle gehören – ändert sich nur, wenn ein Release neue Pakete bringt."""
    items = []
    for pkg, repo, _ in PACKAGES:
        rels = json.loads(_get(f"https://api.github.com/repos/{repo}/releases?per_page=15"))
        items += pick_assets(rels, pkg)
    # die Bau-Werkzeuge gehören zum Stand: geänderte Skripte bauen die Quelle neu
    tools = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(HERE.glob("*")) if p.is_file())).hexdigest()[:16]
    return {"pakete": [{k: a[k] for k in ("name", "id", "updated")} for a in items], "werkzeuge": tools, "_items": items}


def run(*cmd, cwd=None, inp=None, env=None) -> str:
    r = subprocess.run(cmd, cwd=cwd, input=inp, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise SystemExit(f"Fehler bei {' '.join(map(str, cmd))}:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def build(dest: Path, local: Path | None = None) -> Dict:
    key = os.environ.get("N8_GPG_KEY_ID", "").strip()
    if not key:
        raise SystemExit("N8_GPG_KEY_ID fehlt (Fingerabdruck des Paketschlüssels)")
    if dest.exists():
        shutil.rmtree(dest)
    deb_pool, rpm_root, arch_root = dest / "deb" / "pool" / APT_COMPONENT, dest / "rpm", dest / "arch"
    for d in [deb_pool] + [rpm_root / a for a in ARCHES] + [arch_root / a for a in ARCHES]:
        d.mkdir(parents=True)
    # 1) Pakete holen
    files: List[Path] = []
    if local:
        srcs = [p for p in sorted(local.iterdir()) if kind_of(p.name) and pkg_of(p.name)]
        items = [{"name": p.name, "src": p} for p in srcs]
    else:
        items = stand()["_items"]
    for a in items:
        k, pkg = kind_of(a["name"]), pkg_of(a["name"])
        ar = arch_of(a["name"])
        target = {"deb": deb_pool / pkg[0] / pkg, "rpm": rpm_root / ar, "arch": arch_root / ar}[k] / a["name"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if "src" in a:
            shutil.copy(a["src"], target)
        else:
            target.write_bytes(_get(a["url"]))
        files.append(target)
    # 2) Schlüssel veröffentlichen (ASCII für dnf/pacman, binär für apt „signed-by“)
    asc = run("gpg", "--armor", "--export", key)
    (dest / "n8schicht.asc").write_text(asc)
    (dest / "n8schicht.gpg").write_bytes(subprocess.run(["gpg", "--export", key], capture_output=True, check=True).stdout)
    fpr = next((l.split(":")[9] for l in run("gpg", "--with-colons", "--fingerprint", key).splitlines() if l.startswith("fpr:")), key)
    # 3) apt: Packages, Release, InRelease (signiert)
    deb_root = dest / "deb"
    deb_arches = [v["deb"] for v in ARCHES.values()]
    for da in deb_arches:     # je Architektur eine eigene Liste – apt liest nur die passende
        binary = deb_root / "dists" / APT_SUITE / APT_COMPONENT / f"binary-{da}"
        binary.mkdir(parents=True)
        packages = run("apt-ftparchive", "--arch", da, "packages", "pool", cwd=deb_root)
        (binary / "Packages").write_text(packages)
        (binary / "Packages.gz").write_bytes(gzip.compress(packages.encode(), 9))
        (binary / "Packages.xz").write_bytes(lzma.compress(packages.encode()))
    rel = run("apt-ftparchive", "-o", "APT::FTPArchive::Release::Origin=Die N8schicht",
              "-o", "APT::FTPArchive::Release::Label=N8-Paketquelle", "-o", f"APT::FTPArchive::Release::Suite={APT_SUITE}",
              "-o", f"APT::FTPArchive::Release::Codename={APT_SUITE}", "-o", f"APT::FTPArchive::Release::Architectures={' '.join(deb_arches)}",
              "-o", f"APT::FTPArchive::Release::Components={APT_COMPONENT}",
              "-o", "APT::FTPArchive::Release::Description=N8-Software: N8 Client, Image-Builder und OpenGD77 CPS",
              "release", f"dists/{APT_SUITE}", cwd=deb_root)
    rdir = deb_root / "dists" / APT_SUITE
    (rdir / "Release").write_text(rel)
    run("gpg", "--batch", "--yes", "--default-key", key, "--clearsign", "-o", str(rdir / "InRelease"), str(rdir / "Release"))
    run("gpg", "--batch", "--yes", "--default-key", key, "-abs", "-o", str(rdir / "Release.gpg"), str(rdir / "Release"))
    # 4) dnf: Pakete signieren, repodata, repomd.xml signieren
    rpms = sorted(rpm_root.glob("*/*.rpm"))     # eine Quelle für x86_64 und aarch64 – dnf nimmt die passende Architektur
    if rpms:
        run("rpmsign", "--define", f"_gpg_name {key}", "--define", "_gpg_digest_algo sha256", "--addsign", *map(str, rpms))
    run("createrepo_c", "--quiet", str(rpm_root))
    run("gpg", "--batch", "--yes", "--default-key", key, "--detach-sign", "--armor", str(rpm_root / "repodata" / "repomd.xml"))
    (dest / "n8schicht.repo").write_text(
        "[n8schicht]\nname=N8-Paketquelle (Die N8schicht)\n"
        f"baseurl={REPO_URL}/rpm\nenabled=1\ngpgcheck=1\nrepo_gpgcheck=1\ngpgkey={REPO_URL}/n8schicht.asc\n"
        "metadata_expire=6h\n")
    # 5) pacman: Pakete signieren, Datenbank mit repo-add (signiert) – repo-add gibt es nur unter Arch, daher im Container
    for a in ARCHES:          # je Architektur eine Datenbank: Server = …/arch/$arch (Arch Linux ARM: $arch = aarch64)
        arch_dir = arch_root / a
        zsts = sorted(arch_dir.glob("*.pkg.tar.zst"))
        for z in zsts:
            run("gpg", "--batch", "--yes", "--default-key", key, "--detach-sign", "-o", str(z) + ".sig", str(z))
        if zsts:
            _repo_add(arch_dir, key, [z.name for z in zsts])
    # 6) Übersicht, Stand, Startseite
    info = {"url": REPO_URL, "fingerprint": fpr, "erstellt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "apt": {"suite": APT_SUITE, "component": APT_COMPONENT}, "pacman": {"repo": PACMAN_REPO},
            "pakete": _overview(files)}
    (dest / "n8schicht.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
    (dest / "index.html").write_text(_index(info), encoding="utf-8")
    (dest / ".nojekyll").write_text("")
    return info


def _repo_add(arch_dir: Path, key: str, names: List[str]) -> None:
    gnupg = os.environ.get("GNUPGHOME") or str(Path.home() / ".gnupg")
    script = (f"repo-add --sign --key {key} {PACMAN_REPO}.db.tar.gz {' '.join(names)} >/dev/null && "
              f"for f in {PACMAN_REPO}.db {PACMAN_REPO}.files {PACMAN_REPO}.db.sig {PACMAN_REPO}.files.sig; do "
              f"[ -L $f ] && cp --remove-destination \"$(readlink -f $f)\" $f; done; chown -R {os.getuid()}:{os.getgid()} .")
    run("docker", "run", "--rm", "-v", f"{arch_dir}:/repo", "-v", f"{gnupg}:/gnupg", "-e", "GNUPGHOME=/gnupg", "-w", "/repo",
        os.environ.get("N8_ARCH_IMAGE", "archlinux:base"), "bash", "-c", script)


def _overview(files: List[Path]) -> List[Dict]:
    out = []
    for f in sorted(files):
        m = re.match(r"(.+?)[_-](\d[\w.+~]*?)(?:-\d+)?(?:[_.-](?:amd64|x86_64|arm64|aarch64))", f.name)
        out.append({"datei": f.name, "paket": pkg_of(f.name), "art": kind_of(f.name), "version": m.group(2) if m else "",
                    "architektur": arch_of(f.name), "groesse": f.stat().st_size})
    return out


def _index(info: Dict) -> str:
    u = info["url"]
    rows = "".join(f"<tr><td>{p['paket']}</td><td>{p['version']}</td><td>{p['art'].upper()}</td><td>{p['architektur']}</td>"
                   f"<td>{p['datei']}</td></tr>"
                   for p in info["pakete"])
    return f"""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>N8-Paketquelle</title><style>body{{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:2em auto;padding:0 16px;
background:#0c1230;color:#e8ecf8}}a{{color:#ffd60a}}code,pre{{background:#14204a;border-radius:6px;padding:2px 6px}}pre{{padding:10px;
overflow:auto}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #26305a;padding:4px 8px;text-align:left}}</style>
<h1>📦 N8-Paketquelle</h1><p>Signierte Paket-Repositories für die N8-Software (N8 Client, Image-Builder, N8 OpenGD77 CPS) –
Anleitung je Distribution im <a href="https://www.auf-der-nachtschicht.de/software">N8-Portal → N8-Software</a>.</p>
<p>Schlüssel: <a href="n8schicht.asc">n8schicht.asc</a> · Fingerabdruck <code>{info['fingerprint']}</code></p>
<h2>Debian, Ubuntu, Linux Mint</h2><pre>curl -fsSL {u}/n8schicht.gpg | sudo tee /usr/share/keyrings/n8schicht.gpg >/dev/null
echo "deb [signed-by=/usr/share/keyrings/n8schicht.gpg] {u}/deb stable main" | sudo tee /etc/apt/sources.list.d/n8schicht.list
sudo apt update && sudo apt install n8-client   # bzw. n8-opengd77-cps</pre>
<h2>Fedora, openSUSE</h2><pre>sudo curl -fsSL -o /etc/yum.repos.d/n8schicht.repo {u}/n8schicht.repo
sudo dnf install n8-client   # bzw. n8-opengd77-cps</pre>
<h2>Arch, CachyOS, Manjaro, EndeavourOS, Arch Linux ARM</h2><pre>curl -fsSL {u}/n8schicht.asc | sudo pacman-key --add -
sudo pacman-key --lsign-key {info['fingerprint']}
printf '\\n[n8schicht]\\nServer = {u}/arch/$arch\\n' | sudo tee -a /etc/pacman.conf
sudo pacman -Sy n8-client   # bzw. n8-opengd77-cps</pre>
<p>Für <b>x86_64</b> (PC, Notebook) und <b>ARM64</b> (Raspberry Pi 4/5 mit 64-Bit-System, ARM-Notebooks) – apt, dnf und pacman
wählen die passende Architektur selbst.</p>
<h2>Pakete</h2><table><tr><th>Paket</th><th>Version</th><th>Art</th><th>Architektur</th><th>Datei</th></tr>{rows}</table>
<p>Stand {info['erstellt']}</p></html>"""


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "stand":
        s = stand()
        s.pop("_items")
        print(json.dumps(s, sort_keys=True))
    elif len(sys.argv) >= 3 and sys.argv[1] == "bauen":
        local = Path(sys.argv[sys.argv.index("--lokal") + 1]) if "--lokal" in sys.argv else None
        info = build(Path(sys.argv[2]).resolve(), local)
        print(json.dumps({k: info[k] for k in ("url", "fingerprint")}, ensure_ascii=False), f"{len(info['pakete'])} Pakete")
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
