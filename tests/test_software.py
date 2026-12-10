"""📦 2.73: N8-Software – Anleitungen je Produkt und Distribution, Downloads (Download-Center vor GitHub), N8-Paketquelle."""
import json
import re
import subprocess
import sys
from pathlib import Path

from frnadn import downloads as fdl, n8software as sw, pstats
from tests.test_mcp import H, client  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[1]
REL = {"tag_name": "v1.27.0", "published_at": "2026-12-03T08:00:00Z", "assets": [
    {"name": n, "size": 10, "browser_download_url": "https://github.com/x/" + n} for n in (
        "n8-client_1.27.0-1_amd64.deb", "n8-client-1.27.0-1.x86_64.rpm", "n8-client-1.27.0-1-x86_64.pkg.tar.zst",
        "N8-Client-1.27.0-PKGBUILD", "N8-Client-1.27.0-linux-x64.tar.gz", "N8-Client-1.27.0-windows-x64.zip",
        "N8-Client-1.27.0-macos.zip", "N8-Client-1.27.0-android.apk", "N8-Client-1.27.0-ios-unsigned.ipa")]}


def test_every_file_finds_its_button():
    f = sw.resolve("client", REL, [])
    assert set(f) == {"deb", "rpm", "arch", "pkgbuild", "tar", "windows", "macos", "android", "ios"}
    assert f["deb"]["name"] == "n8-client_1.27.0-1_amd64.deb" and f["deb"]["version"] == "1.27.0" and f["deb"]["source"] == "github"
    assert sw.resolve("client", None, []) == {}                               # offline: no buttons, guides stay


def test_download_center_wins_over_github():
    dl = [{"id": 7, "system": "client", "version": "1.27.0", "published": True, "kind": "link", "href": "/dl/7",
           "url": "https://github.com/x/n8-client_1.27.0-1_amd64.deb", "filename": ""},
          {"id": 8, "system": "client", "version": "1.26.0", "published": True, "url": "https://e.org/n8-client-1.26.0-1.x86_64.rpm"},
          {"id": 9, "system": "client", "version": "1.27.0", "published": True, "url": "https://github.com/x/archive/refs/tags/v1.27.0.tar.gz"}]
    f = sw.resolve("client", REL, dl)
    assert f["deb"]["href"] == "/dl/7" and f["deb"]["source"] == "portal"     # counted in the download center
    assert f["rpm"]["source"] == "github"                                     # the older RPM of the center does not win
    assert f["tar"]["name"].endswith("linux-x64.tar.gz")                      # a source package is not the Linux archive


def test_walkitalki_devices_and_builders():
    rel = {"tag_name": "v0.4.15", "assets": [{"name": f"n8-walkitalki-{d}{s}.bin", "browser_download_url": "u"}
                                              for d, *_ in sw.DEVICES for s in ("", "-ota")]}
    f = sw.resolve("walkitalki", rel, [])
    assert f["fw:tdeck"]["name"] == "n8-walkitalki-tdeck.bin" and f["ota:tdeck"]["name"] == "n8-walkitalki-tdeck-ota.bin"
    assert f["fw:cyd28"]["name"] == "n8-walkitalki-cyd28.bin"                 # not the -mic variant
    g = sw.resolve("gateway", {"tag_name": "v1.3.0", "assets": [{"name": "n8-gateway-imagebuilder_1.3.0-1_amd64.deb", "browser_download_url": "u"},
                                                                 {"name": "N8-Gateway-Image-Builder-Linux-x64.tar.gz", "browser_download_url": "u"}]}, [])
    assert set(g) == {"deb", "tar"}


def test_cache_refreshes_once_an_hour_and_keeps_old_data_on_errors():
    now, calls = [1000.0], []

    def fetch(url):
        calls.append(url)
        if len(calls) == 2:
            raise OSError("offline")
        return {"tag_name": f"v{len(calls)}"}
    c = sw.ReleaseCache(fetch, lambda: now[0])
    assert c.refresh("k", "u")["tag_name"] == "v1"
    assert c.refresh("k", "u")["tag_name"] == "v1" and len(calls) == 1       # fresh: no second request
    now[0] += sw.TTL
    assert c.refresh("k", "u")["tag_name"] == "v1" and len(calls) == 2       # error: the old value stays
    now[0] += sw.TTL_FAIL - 1
    c.refresh("k", "u"); assert len(calls) == 2                               # retried only after 10 minutes
    now[0] += 1
    assert c.refresh("k", "u")["tag_name"] == "v3"


def test_guides_for_every_family_and_the_package_source():
    c = sw.ReleaseCache(lambda u: None)
    sw.demo_seed(c, sw.REPO_URL_DEFAULT)
    d = sw.page(c, [], sw.REPO_URL_DEFAULT)
    assert [p["id"] for p in d["products"]] == ["client", "hotspot", "gateway", "groupware", "walkitalki"]
    fpr = d["repo"]["fingerprint"]
    assert re.fullmatch(r"[0-9A-F]{40}", fpr)
    for p in d["products"]:
        assert p["logo"] == f"/static/n8logos/{p['id']}.svg" and (ROOT / "static" / p["logo"][8:]).exists()
        for fam in p["families"]:
            g = p["guides"][fam]
            assert g["steps"], (p["id"], fam)
            for s in g["steps"]:
                if s.get("img"):
                    assert (ROOT / "static" / s["img"][8:]).exists(), s["img"]
                if s.get("dl") and p["id"] != "walkitalki":
                    assert s["dl"] in p["files"], (p["id"], fam, s["dl"])
            assert ("repo" in g) == (fam in ("deb", "rpm", "arch") and bool(p["pkg"]))
    cl = d["products"][0]
    deb = "\n".join(s.get("code", "") for s in cl["guides"]["deb"]["repo"]["steps"])
    assert "signed-by=/usr/share/keyrings/n8schicht.gpg] https://dhartmann1979.github.io/adn-frn-server/deb stable main" in deb
    assert "sudo apt install n8-client" in deb
    arch = "\n".join(s.get("code", "") for s in cl["guides"]["arch"]["repo"]["steps"])
    assert f"pacman-key --lsign-key {fpr}" in arch and "Server = https://dhartmann1979.github.io/adn-frn-server/arch/$arch" in arch
    rpm = "\n".join(s.get("code", "") for s in cl["guides"]["rpm"]["repo"]["steps"])
    assert "/etc/yum.repos.d/n8schicht.repo" in rpm and "zypper addrepo" in rpm
    assert "sudo apt install ./n8-client_1.28.0-1_$(dpkg --print-architecture).deb" in "\n".join(s.get("code", "") for s in cl["guides"]["deb"]["steps"])
    hs = d["products"][1]
    assert len(hs["imagebuilder"]["steps"]) >= 7 and all(s.get("img") for s in hs["imagebuilder"]["steps"][:6])
    assert len(d["products"][2]["imagebuilder"]["steps"]) >= 8
    assert len(d["products"][4]["devices"]) == len(sw.DEVICES)


def test_unknown_fingerprint_is_not_shown():
    c = sw.ReleaseCache(lambda u: None)
    c.put("repo:" + sw.REPO_URL_DEFAULT, {"fingerprint": "<script>"})
    d = sw.page(c, [], sw.REPO_URL_DEFAULT)
    assert d["repo"]["fingerprint"] == ""
    arch = "\n".join(s.get("code", "") for s in d["products"][0]["guides"]["arch"]["repo"]["steps"])
    assert "n8schicht.json" in arch                                           # fingerprint is fetched from the source instead


def test_page_api_menu_and_switch(client):  # noqa: F811
    A = client.A
    sw.demo_seed(A.SOFTWARE_CACHE, sw.REPO_URL_DEFAULT)
    assert client.get("/software").status_code == 200 and client.get("/software/client").status_code == 200
    assert 'id="tabSoftware"' in client.get("/software").text and "n8-software.js" in client.get("/portal").text
    j = client.get("/api/portal/software").json()
    assert j["products"][0]["files"]["deb"]["name"].endswith("_amd64.deb")
    assert j["products"][0]["files"]["deb@arm64"]["name"].endswith("_arm64.deb") and j["products"][0]["arm64"] is True
    assert client.get("/api/portal").json()["software"] is True
    # a published download of the center is used (and counted) instead of GitHub
    fdl.save(A.ctx.db, {"title": "N8 Client 1.28.0 (DEB)", "url": "https://github.com/x/n8-client_1.28.0-1_amd64.deb",
                        "system": "client", "version": "1.28.0", "published": True}, "chef")
    deb = client.get("/api/portal/software").json()["products"][0]["files"]["deb"]
    assert deb["source"] == "portal" and deb["href"].startswith("/dl/")
    assert client.post("/api/admin/settings", json={"changes": {"software.enabled": False}}, headers=H).status_code == 200
    assert client.get("/api/portal/software").status_code == 404
    assert client.get("/software", follow_redirects=False).status_code == 302
    assert client.get("/api/portal").json()["software"] is False


def test_visitor_area():
    assert pstats.area_of("/software", "portal") == ("software", 0)
    assert pstats.area_of("/software/gateway", "portal") == ("software", 0)
    assert "software" in pstats.PORTAL_AREAS


def test_package_source_builder_picks_newest_releases():
    sys.path.insert(0, str(ROOT / "paketquelle"))
    import build as pq  # noqa: E402
    rels = [{"tag_name": "v3", "draft": True, "assets": [{"name": "n8-client_3.0.0-1_amd64.deb", "id": 1, "browser_download_url": "u"}]},
            {"tag_name": "v2", "assets": [{"name": "n8-client_2.0.0-1_amd64.deb", "id": 2, "browser_download_url": "u"},
                                          {"name": "n8-client-2.0.0-1.x86_64.rpm", "id": 3, "browser_download_url": "u"},
                                          {"name": "N8-Client-2.0.0-linux-x64.tar.gz", "id": 4, "browser_download_url": "u"}]},
            {"tag_name": "v1.9", "assets": [{"name": "N8-Client-1.9-windows-x64.zip", "id": 5, "browser_download_url": "u"}]},
            {"tag_name": "v1", "assets": [{"name": "n8-client-1.0.0-1-x86_64.pkg.tar.zst", "id": 6, "browser_download_url": "u"}]},
            {"tag_name": "v0", "assets": [{"name": "n8-client_0.1.0-1_amd64.deb", "id": 7, "browser_download_url": "u"}]}]
    picked = pq.pick_assets(rels, "n8-client", keep=2)
    assert [a["id"] for a in picked] == [2, 3, 6]                             # no draft, no tar.gz, releases without packages skipped
    assert pq.pkg_of("n8-hotspot-imagebuilder_3.1.0-1_amd64.deb") == "n8-hotspot-imagebuilder"
    assert pq.pkg_of("n8-client-1.0.0-1-x86_64.pkg.tar.zst") == "n8-client" and pq.kind_of("x.pkg.tar.zst") == "arch"
    # every package the portal page shows is in the source (the source may carry more, e.g. n8-opengd77-cps)
    assert {p["pkg"] for p in sw.PRODUCTS if p["pkg"]} <= {p for p, _, _ in pq.PACKAGES}


def test_workflow_and_key_script_are_there():
    wf = (ROOT / ".github/workflows/paketquelle.yml").read_text()
    assert "N8_REPO_GPG_KEY" in wf and "deploy-pages" in wf and "cron" in wf
    r = subprocess.run(["bash", "-n", str(ROOT / "paketquelle/schluessel-erzeugen.sh")], capture_output=True)
    assert r.returncode == 0, r.stderr
    assert json.loads(json.dumps(sw.FAMILIES))["deb"]["label"] == "DEB"


def test_portal_form_saves_all_its_fields(client):  # noqa: F811
    """The ⚙️ Portal page form sends every field of its section – before 2.73 downloads.*/stats.* made the save fail."""
    r = client.post("/api/admin/portal/settings", json={"changes": {"portal.per_page": 9, "downloads.keep_versions": 4,
                                                                    "software.enabled": True, "stats.portal": True}}, headers=H)
    assert r.status_code == 200, r.text
    assert client.post("/api/admin/portal/settings", json={"changes": {"portal.domain": "x.org"}}, headers=H).status_code == 400
    assert client.post("/api/admin/portal/settings", json={"changes": {"frn.port": 1}}, headers=H).status_code == 400


def test_software_heads_scroll_with_the_page():
    """2.73.1: hero and guide heads are <header> elements and must not inherit the sticky portal header."""
    css = (ROOT / "static/portal.css").read_text()
    assert re.search(r"\.sw-hero, \.sw-guide-h \{ position: static;", css)


ARM_REL = {"tag_name": "v1.28.0", "assets": [{"name": n, "size": 1, "browser_download_url": "u/" + n} for n in (
    "n8-client_1.28.0-1_amd64.deb", "n8-client_1.28.0-1_arm64.deb", "n8-client-1.28.0-1.x86_64.rpm", "n8-client-1.28.0-1.aarch64.rpm",
    "n8-client-1.28.0-1-x86_64.pkg.tar.zst", "n8-client-1.28.0-1-aarch64.pkg.tar.zst", "N8-Client-1.28.0-linux-x64.tar.gz",
    "N8-Client-1.28.0-linux-arm64.tar.gz", "N8-Client-1.28.0-windows-x64.zip", "N8-Client-1.28.0-windows-arm64.zip")]}


def test_arm64_gets_its_own_buttons():
    """2.75: x86_64 and ARM64 never get mixed up – every button finds the file of its own architecture."""
    f = sw.resolve("client", ARM_REL, [])
    for k, x86, arm in (("deb", "_amd64.deb", "_arm64.deb"), ("rpm", ".x86_64.rpm", ".aarch64.rpm"),
                        ("arch", "-x86_64.pkg.tar.zst", "-aarch64.pkg.tar.zst"), ("tar", "linux-x64.tar.gz", "linux-arm64.tar.gz"),
                        ("windows", "windows-x64.zip", "windows-arm64.zip")):
        assert f[k]["name"].endswith(x86) and f[k + sw.ARM]["name"].endswith(arm), k
    g = sw.resolve("gateway", {"tag_name": "v1.4.0", "assets": [{"name": n, "browser_download_url": "u"} for n in (
        "n8-gateway-imagebuilder-1.4.0-1-aarch64.pkg.tar.zst", "n8-gateway-imagebuilder-1.4.0-1-x86_64.pkg.tar.zst",
        "n8image-Linux-arm64", "n8image-Linux-x64")]}, [])
    assert g["arch"]["name"].endswith("x86_64.pkg.tar.zst") and g["arch@arm64"]["name"].endswith("aarch64.pkg.tar.zst")
    assert g["cli_linux"]["name"] == "n8image-Linux-x64" and g["cli_linux@arm64"]["name"] == "n8image-Linux-arm64"


def test_commands_fit_both_architectures():
    c = sw.ReleaseCache(lambda u: None)
    c.put("rel:dhartmann1979/N8-Client", ARM_REL)
    d = sw.page(c, [], sw.REPO_URL_DEFAULT)
    cl = d["products"][0]
    code = lambda fam: "\n".join(s.get("code", "") for s in cl["guides"][fam]["steps"])  # noqa: E731
    assert "n8-client-1.28.0-1.$(uname -m).rpm" in code("rpm") and "n8-client-1.28.0-1-$(uname -m).pkg.tar.zst" in code("arch")
    assert "N8-Client-1.28.0-linux-*.tar.gz" in code("tar")
    assert "uname -m" in cl["guides"]["deb"]["steps"][0]["text"] and "ARM64" in cl["guides"]["windows"]["steps"][0]["text"]
    assert "x64" not in code("deb") + code("rpm") + code("arch") + code("tar")
    assert cl["arm64"] is True and d["products"][4]["arm64"] is False                # WalkiTalki: firmware, no ARM desktop build


def test_package_source_keeps_architectures_apart():
    sys.path.insert(0, str(ROOT / "paketquelle"))
    import build as pq  # noqa: E402
    assert pq.arch_of("n8-client_1.28.0-1_arm64.deb") == "aarch64" and pq.arch_of("n8-client_1.28.0-1_amd64.deb") == "x86_64"
    assert pq.arch_of("n8-client-1.28.0-1.aarch64.rpm") == "aarch64" and pq.arch_of("n8-client-1.28.0-1-x86_64.pkg.tar.zst") == "x86_64"
    assert pq.pkg_of("n8-hotspot-imagebuilder-3.2.0-1-aarch64.pkg.tar.zst") == "n8-hotspot-imagebuilder"
    assert {v["deb"] for v in pq.ARCHES.values()} == {"amd64", "arm64"}
    src = (ROOT / "paketquelle/build.py").read_text()
    assert '"--arch", da' in src and "binary-{da}" in src                                 # one Packages list per architecture


def test_groupware_product_packages_and_guides():
    """✉️ 2.80: N8M-Groupware steht auf der Software-Seite und in der Paketquelle – mit DEB/RPM/Arch/TAR.GZ und ARM64."""
    names = [f"n8m-groupware_1.0.0-1_{d}.deb" for d in ("amd64", "arm64")] + \
        [f"n8m-groupware-1.0.0-1.{a}.rpm" for a in ("x86_64", "aarch64")] + \
        [f"n8m-groupware-1.0.0-1-{a}.pkg.tar.zst" for a in ("x86_64", "aarch64")] + ["n8m-groupware-1.0.0.tar.gz", "SHA256SUMS"]
    f = sw.resolve("groupware", {"tag_name": "v1.0.0", "assets": [{"name": n, "browser_download_url": "u"} for n in names]}, [])
    assert set(f) == {"deb", "rpm", "arch", "tar", "sums", "deb@arm64", "rpm@arm64", "arch@arm64"}
    p = sw.product("groupware")
    assert p["pkg"] == "n8m-groupware" and p["repo"] == "dhartmann1979/n8m-groupware"
    for fam in p["families"]:
        steps = sw._groupware_guide(fam, f)
        assert steps and any("set-superadmin" in s.get("code", "") or "install.sh" in s.get("code", "") for s in steps)
    assert "sudo apt install ./n8m-groupware_1.0.0-1_$(dpkg --print-architecture).deb" in sw._groupware_guide("deb", f)[2]["code"]
    sys.path.insert(0, str(ROOT / "paketquelle"))
    import build  # noqa: E402
    assert ("n8m-groupware", "dhartmann1979/n8m-groupware") in [(a, b) for a, b, _ in build.PACKAGES]
    assert build.pkg_of("n8m-groupware_1.0.0-1_arm64.deb") == "n8m-groupware"
    assert (ROOT / "static/n8logos/groupware.svg").exists() and (ROOT / "static/software/groupware/n8m.webp").exists()


def test_external_groupware_takes_over_the_mail_addresses(client):  # noqa: F811
    """✉️ 2.80: mit mail.n8m_url leiten /mail, /n8m, /owa, /webmail zur eigenen N8M-Groupware – ohne Eintrag bleibt alles wie bisher."""
    assert client.get("/n8m").status_code == 200 and client.get("/owa", follow_redirects=False).headers["location"] == "/n8m"
    assert client.post("/api/admin/settings", json={"changes": {"mail.n8m_url": "https://mail.example.org/"}}, headers=H).status_code == 200
    for path in ("/mail", "/n8m", "/owa", "/webmail"):
        r = client.get(path, follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == "https://mail.example.org/n8m", path
    assert client.get("/api/info").json()["mail"] == {"webmail": False, "external": "https://mail.example.org/n8m"}
    r = client.post("/api/admin/settings", json={"changes": {"mail.n8m_url": "javascript:alert(1)"}}, headers=H)
    assert r.status_code == 400
    assert client.post("/api/admin/settings", json={"changes": {"mail.n8m_url": ""}}, headers=H).status_code == 200
    assert client.get("/n8m", follow_redirects=False).status_code == 200
