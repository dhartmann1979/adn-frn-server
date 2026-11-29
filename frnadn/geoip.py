"""🌍 Where visitors come from (2.41) – country and region from a local GeoIP database, never an outside service per visitor.

* Database: DB-IP „IP to Country Lite“ (about 8 MB) or „IP to City Lite“ (with regions, about 130 MB), MMDB format,
  licence CC BY 4.0 (attribution „IP geolocation by DB-IP“ is shown with the statistics). Loaded once a month from
  download.db-ip.com into ``<data>/geoip/``; an own MaxMind GeoLite2 file (GeoLite2-Country.mmdb / GeoLite2-City.mmdb) put
  there by hand is used as well.
* Only the result (country code, region name) is kept – the IP address itself is never stored (see pstats.py).
* LAN and loopback addresses → "LAN".
"""
from __future__ import annotations

import gzip
import ipaddress
import logging
import os
import shutil
import threading
import time
import urllib.request
from pathlib import Path
from typing import Optional, Tuple

log = logging.getLogger("frnadn.geoip")
URLS = {"country": "https://download.db-ip.com/free/dbip-country-lite-{ym}.mmdb.gz",
        "region": "https://download.db-ip.com/free/dbip-city-lite-{ym}.mmdb.gz"}
NAMES = {"country": ("dbip-country-lite.mmdb", "GeoLite2-Country.mmdb"), "region": ("dbip-city-lite.mmdb", "GeoLite2-City.mmdb")}
MAX_SIZE = 400 * 1024 * 1024


class GeoIP:
    def __init__(self, data: Path):
        self.dir = Path(data) / "geoip"
        self._reader = None
        self._path: Optional[Path] = None
        self._mtime = 0.0
        self._lock = threading.Lock()
        self.error = ""

    def file(self, level: str = "region") -> Optional[Path]:
        """The best database there is: with regions if wanted and present, else country."""
        order = (NAMES["region"] + NAMES["country"]) if level == "region" else NAMES["country"] + NAMES["region"]
        for n in order:
            p = self.dir / n
            if p.exists() and p.stat().st_size > 1000:
                return p
        return None

    def status(self, level: str = "country") -> dict:
        p = self.file(level)
        return {"file": p.name if p else "", "size": p.stat().st_size if p else 0, "date": p.stat().st_mtime if p else 0,
                "regions": bool(p and ("city" in p.name.lower())), "error": self.error, "available": _have_lib()}

    def _open(self, level: str):
        p = self.file(level)
        if not p or not _have_lib():
            return None
        m = p.stat().st_mtime
        if self._reader is None or p != self._path or m != self._mtime:
            with self._lock:
                import maxminddb
                try:
                    if self._reader is not None:
                        self._reader.close()
                except Exception:  # noqa: BLE001
                    pass
                self._reader = maxminddb.open_database(str(p))
                self._path, self._mtime = p, m
        return self._reader

    def lookup(self, ip: str, level: str = "country") -> Tuple[str, str]:
        """(country code, region) – ("LAN", "") for local addresses, ("", "") if unknown or no database."""
        try:
            a = ipaddress.ip_address((ip or "").split("%")[0])
        except ValueError:
            return "", ""
        if getattr(a, "ipv4_mapped", None):
            a = a.ipv4_mapped
        if a.is_private or a.is_loopback or a.is_link_local:
            return "LAN", ""
        if level == "off":
            return "", ""
        try:
            r = self._open(level)
            rec = r.get(str(a)) if r else None
        except Exception as e:  # noqa: BLE001
            self.error = str(e)[:200]
            return "", ""
        if not isinstance(rec, dict):
            return "", ""
        cc = str(((rec.get("country") or {}).get("iso_code")) or "")[:2].upper()
        region = ""
        if level == "region":
            subs = rec.get("subdivisions") or []
            if subs:
                names = subs[0].get("names") or {}
                region = str(names.get("de") or names.get("en") or "")[:60]
        return cc, region

    def update(self, level: str = "country", force: bool = False) -> str:
        """Fetch the database of this month (or the last one) – at most once a month unless forced."""
        if level not in URLS:
            return "off"
        self.dir.mkdir(parents=True, exist_ok=True)
        target = self.dir / NAMES[level][0]
        if not force and target.exists() and time.time() - target.stat().st_mtime < 27 * 86400:
            return "current"
        now = time.gmtime()
        months = [f"{now.tm_year}-{now.tm_mon:02d}"]
        y, m = (now.tm_year, now.tm_mon - 1) if now.tm_mon > 1 else (now.tm_year - 1, 12)
        months.append(f"{y}-{m:02d}")
        last = ""
        for ym in months:
            url = URLS[level].format(ym=ym)
            tmp = target.with_suffix(".tmp")
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "adn-frn-server (portal statistics)"})
                with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                    with gzip.GzipFile(fileobj=r) as g:
                        n = 0
                        while True:
                            chunk = g.read(1 << 20)
                            if not chunk:
                                break
                            n += len(chunk)
                            if n > MAX_SIZE:
                                raise OSError("file too large")
                            f.write(chunk)
                if _have_lib():
                    import maxminddb
                    maxminddb.open_database(str(tmp)).close()          # really an MMDB
                os.chmod(tmp, 0o600)
                shutil.move(str(tmp), target)
                self.error = ""
                log.info("GeoIP: %s loaded (%s)", target.name, ym)
                return "loaded"
            except Exception as e:  # noqa: BLE001
                last = f"{ym}: {e}"
                try:
                    tmp.unlink()
                except OSError:
                    pass
        self.error = f"GeoIP database not loaded ({last[:160]})"
        return "error"


def _have_lib() -> bool:
    try:
        import maxminddb  # noqa: F401
        return True
    except ImportError:
        return False
