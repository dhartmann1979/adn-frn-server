"""N8 DB-Wartung – automatic care of the SQLite database of an N8schicht system, once a week.

The same module in every N8 system with SQLite (adn-frn-server, HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot). Standard
library only; works with any DB-API connection – the standard ``sqlite3`` and ``sqlcipher3`` (N8 DB-Crypt, n8_dbcrypt.py):
VACUUM, incremental_vacuum and ANALYZE run inside the encrypted file, the key stays the same.

At every start (``tune``)
    * ``journal_size_limit`` – the ``-wal`` file is cut back to 64 MB after a checkpoint instead of staying at its biggest size;
    * ``PRAGMA optimize=0x10002`` – the query planner looks at the tables once (cheap, limited).

Once a week (``run``, planned with ``due``) – the night from Saturday to Sunday at 04:00 by default
    1. **purge** – the caller deletes old statistics and logs (in small batches, ``purge_batched``);
    2. **check** – ``PRAGMA quick_check``; a damaged database is never vacuumed (the result says what is wrong);
    3. **shrink** – the first time the database is switched to ``auto_vacuum = INCREMENTAL`` (one full ``VACUUM``, only with
       enough free disk space), afterwards ``PRAGMA incremental_vacuum`` gives every free page back to the file system;
       ``vacuum=True`` forces a full ``VACUUM`` (also defragments);
    4. **optimize** – ``ANALYZE`` (with ``analysis_limit``, fast on big tables) and ``PRAGMA optimize``;
    5. **checkpoint** – ``PRAGMA wal_checkpoint(TRUNCATE)``: everything from the ``-wal`` file into the database, ``-wal`` back to 0.

The result (sizes before/after, what was done, how long it took, errors) is a dict that the application keeps (e.g. in its
``kv`` table) and shows. ``run`` never raises.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional

VERSION = "1.0.0"
WEEK = 7 * 86400
WAL_LIMIT = 64 * 1024 * 1024
ANALYSIS_LIMIT = 1000
DISK_RESERVE = 64 * 1024 * 1024          # a full VACUUM needs room for a second copy of the database plus this
AUTO_VACUUM = {0: "none", 1: "full", 2: "incremental"}


def _one(con, sql: str, default: Any = None) -> Any:
    try:
        row = con.execute(sql).fetchone()
        return row[0] if row else default
    except Exception:   # noqa: BLE001 – older SQLite / SQLCipher without this pragma
        return default


def _size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return 0


def tune(con) -> None:
    """At every start, right after the connection is opened."""
    for sql in (f"PRAGMA journal_size_limit = {WAL_LIMIT}", "PRAGMA optimize = 0x10002"):
        try:
            con.execute(sql).fetchall()
        except Exception:   # noqa: BLE001
            pass


def info(con, db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Pages, free pages, auto_vacuum mode and file sizes."""
    ps, pages, free = _one(con, "PRAGMA page_size", 4096), _one(con, "PRAGMA page_count", 0), _one(con, "PRAGMA freelist_count", 0)
    out: Dict[str, Any] = {"page_size": ps, "pages": pages, "free_pages": free, "free_bytes": int(free or 0) * int(ps or 0),
                           "auto_vacuum": AUTO_VACUUM.get(_one(con, "PRAGMA auto_vacuum", 0), "?"),
                           "journal_mode": str(_one(con, "PRAGMA journal_mode", "") or ""),
                           "sqlite": str(_one(con, "SELECT sqlite_version()", "") or "")}
    if db_path:
        p = Path(db_path)
        out.update(db_bytes=_size(p), wal_bytes=_size(p.with_name(p.name + "-wal")))
    return out


def purge_batched(con, table: str, where: str, args: Iterable[Any] = (), batch: int = 5000, lock=None) -> int:
    """DELETE in small batches – the lock is given back between the batches, so the live data never waits long."""
    sql = f'DELETE FROM "{table}" WHERE rowid IN (SELECT rowid FROM "{table}" WHERE {where} LIMIT {int(batch)})'
    args, total = tuple(args), 0
    while True:
        if lock is not None:
            with lock:
                n = con.execute(sql, args).rowcount
        else:
            n = con.execute(sql, args).rowcount
        total += max(0, n or 0)
        if not n or n < batch:
            return total
        time.sleep(0.01)


def due(last: Optional[Dict[str, Any]], now: Optional[float] = None, weekday: int = 6, hour: int = 4) -> bool:
    """Is the weekly maintenance due? weekday 0 = Monday … 6 = Sunday, hour in local time. Runs in the planned hour once at
    least 6 days have passed. Missed (the machine was off) → as soon as 8 days have passed, at any hour. Never run yet → the
    next planned hour (the first run converts the database with a full VACUUM – better at night)."""
    now = time.time() if now is None else now
    last_t = float((last or {}).get("time") or 0)
    if last_t and now - last_t < 6 * 86400:
        return False
    lt = time.localtime(now)
    return (lt.tm_wday == int(weekday) and lt.tm_hour == int(hour)) or bool(last_t and now - last_t > 8 * 86400)


def next_run(last: Optional[Dict[str, Any]], now: Optional[float] = None, weekday: int = 6, hour: int = 4) -> float:
    """When the next maintenance starts (for the display; the check runs once an hour)."""
    now = time.time() if now is None else now
    last_t = float((last or {}).get("time") or 0)
    if last_t and now - last_t > 8 * 86400:
        return now
    t = max(now, last_t + 6 * 86400) if last_t else now
    lt = time.localtime(t)
    for d in range(0, 15):
        day = time.localtime(time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + d, 12, 0, 0, 0, 0, -1)))
        cand = time.mktime((day.tm_year, day.tm_mon, day.tm_mday, int(hour), 0, 0, 0, 0, -1))
        if day.tm_wday == int(weekday) and cand + 3600 > t:
            return max(cand, t)
    return t


def incremental_vacuum(con) -> None:
    """Every free page back to the file system. Each sqlite3_step frees one page and the statement returns no rows, so
    execute().fetchall() freed only one page with Python 3.11 (SQLite 3.45) – executescript() runs it to the end
    (sqlite3_exec) with every module, sqlcipher3 included."""
    con.executescript("PRAGMA incremental_vacuum;")


def run(con, db_path: Optional[Path] = None, lock=None, purge: Optional[Callable[[], Dict[str, int]]] = None,
        vacuum: bool = False, actor: str = "auto", log: Optional[Callable[[str], Any]] = None) -> Dict[str, Any]:
    """The weekly maintenance. Never raises – look at result["ok"] and result["error"]."""
    t0 = time.time()
    res: Dict[str, Any] = {"time": t0, "version": VERSION, "actor": actor, "ok": False, "steps": [], "error": ""}
    say = log or (lambda m: None)

    def step(name: str, fn: Callable[[], Any]) -> Any:
        s = time.time()
        out = fn()
        res["steps"].append({"step": name, "sec": round(time.time() - s, 3)})
        return out

    def locked(fn: Callable[[], Any]) -> Callable[[], Any]:
        def inner():
            if lock is None:
                return fn()
            with lock:
                return fn()
        return inner

    try:
        res["before"] = locked(lambda: info(con, db_path))()
        if purge is not None:
            res["purged"] = step("purge", purge) or {}
        problems = step("check", locked(lambda: [r[0] for r in con.execute("PRAGMA quick_check(5)").fetchall()]))
        res["check"] = "ok" if problems == ["ok"] else "; ".join(str(p) for p in problems)[:500]
        if res["check"] != "ok":
            raise RuntimeError(f"Database check failed: {res['check']}")
        av = res["before"]["auto_vacuum"]
        full = vacuum or av != "incremental"
        if full:
            need = 2 * int(res["before"].get("db_bytes") or res["before"]["pages"] * res["before"]["page_size"]) + DISK_RESERVE
            free = shutil.disk_usage(str(Path(db_path).parent if db_path else ".")).free
            if free < need:
                res["skipped_vacuum"] = f"not enough free disk space for VACUUM ({free // 1048576} MB free, {need // 1048576} MB needed)"
                say(res["skipped_vacuum"])
                full = False
        if full:
            def _vacuum():
                con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
                if av != "incremental":
                    con.execute("PRAGMA auto_vacuum = INCREMENTAL")
                con.execute("VACUUM")
            step("vacuum", locked(_vacuum))
            res["mode"] = "vacuum"
        elif av == "incremental":
            step("incremental_vacuum", locked(lambda: incremental_vacuum(con)))
            res["mode"] = "incremental"
        else:
            res["mode"] = "none"

        def _optimize():
            try:
                con.execute(f"PRAGMA analysis_limit = {ANALYSIS_LIMIT}").fetchall()
            except Exception:   # noqa: BLE001
                pass
            con.execute("ANALYZE")
            con.execute("PRAGMA optimize").fetchall()
        step("optimize", locked(_optimize))
        cp = step("checkpoint", locked(lambda: con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()))
        res["checkpoint"] = list(cp) if cp else None
        res["after"] = locked(lambda: info(con, db_path))()
        b, a = res["before"], res["after"]
        res["freed_bytes"] = max(0, (b.get("db_bytes", 0) + b.get("wal_bytes", 0)) - (a.get("db_bytes", 0) + a.get("wal_bytes", 0)))
        res["ok"] = True
    except Exception as e:   # noqa: BLE001 – maintenance must never stop the service
        res["error"] = str(e)[:500]
        say(f"database maintenance: {e}")
    res["duration"] = round(time.time() - t0, 3)
    return res
