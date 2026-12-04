"""
2.77: roles of the stations from the files the Java FRN server itself works with – not from guesses.

Until 2.76 the role of a station was the AL of its login ("server response: AL=ADMIN") plus a guess after every
AARequest/DARequest in the log. Both went wrong: the AL is only true at the moment of the login (an admin removed later
still had the badge, one granted later had none until the next login), and the guess was taken even when the FRN server
refused the command. After a restart of the dashboard the stations of the seeded client list had no role at all.

The truth lives in the working directory of the FRN server:

  server.properties        server_owner=<e-mail(s)>          → owner     (server owner)
                           netNN=<room>, netNN_owner=<e-mails> → netowner  (owner of the room)
  acl/AdminListNN.xml      <Admin><Client><ID>…<EMailAddressEncrypted>…<OperatorName>CALL, Name</OperatorName>…
                                                                  → admin     (admins of room NN, written by the FRN
                                                                     server after AA/DA and by the dashboard's ACL page)

RoleBook reads them (only again when a file changed) and answers the role of a station in a room. A station of the
admin list is recognised by its client ID, its e-mail address or its callsign. When there is no admin list for a room
(server never had an admin there, files not reachable) the AL of the login still counts.
"""
from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

PRIO = {"owner": 3, "netowner": 2, "admin": 1, "": 0}


def norm_id(s: Any) -> str:
    """"~bf8d~", " bf8d", "BF8D" are the same client ID."""
    return str(s or "").strip().strip("~").strip().lower()


def _unescape(v: str) -> str:
    v = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), v)
    return re.sub(r"\\(.)", r"\1", v)


def parse_properties(raw: str) -> Dict[str, str]:
    values: Dict[str, str] = {}
    logical = ""
    for line in raw.splitlines():
        line = line.rstrip()
        if not logical and (not line.strip() or line.lstrip().startswith(("#", "!"))):
            continue
        logical += line.lstrip() if logical else line
        if logical.endswith("\\") and not logical.endswith("\\\\"):
            logical = logical[:-1]
            continue
        m = re.match(r"^([^:=\s]+)\s*(?:[:=]|\s)\s*(.*)$", logical)
        if m:
            values[m.group(1)] = _unescape(m.group(2).strip())
        logical = ""
    return values


def emails(v: str) -> Set[str]:
    return {e.strip().lower() for e in re.split(r"[,;\s]+", v or "") if "@" in e}


class AdminEntry:
    __slots__ = ("id", "email", "callsign")

    def __init__(self, fields: Dict[str, str]):
        self.id = norm_id(fields.get("ID"))
        self.email = str(fields.get("EMailAddressEncrypted") or fields.get("EMailAddress") or "").strip().lower()
        self.callsign = str(fields.get("OperatorName") or "").partition(",")[0].strip().upper()

    def matches(self, cid: str, email: str, callsign: str) -> bool:
        return bool((self.id and self.id == norm_id(cid)) or (self.email and self.email == (email or "").strip().lower())
                    or (self.callsign and self.callsign == (callsign or "").strip().upper()))


class RoleBook:
    def __init__(self, home: Path):
        self.home = Path(home)
        self._sig: Optional[Tuple] = None
        self.server_owners: Set[str] = set()
        self.room_owners: Dict[str, Set[str]] = {}        # room name → e-mails
        self.admins: Dict[str, List[AdminEntry]] = {}      # room name → admin list (only rooms that have a file)
        self.admin_sig: Dict[str, float] = {}             # room name → mtime of its admin list
        self.errors: List[str] = []

    def _files(self) -> List[Path]:
        acl = self.home / "acl"
        try:
            lists = sorted(p for p in acl.iterdir() if re.fullmatch(r"AdminList\d{1,2}\.xml", p.name))
        except OSError:
            lists = []
        return [self.home / "server.properties", *lists]

    def _signature(self) -> Tuple:
        out = []
        for p in self._files():
            try:
                st = os.stat(p)
                out.append((p.name, st.st_mtime_ns, st.st_size))
            except OSError:
                out.append((p.name, 0, 0))
        return tuple(out)

    def refresh(self) -> bool:
        """Read the files again if one of them changed. True if something was read."""
        sig = self._signature()
        if sig == self._sig:
            return False
        self._sig = sig
        self.errors = []
        try:
            props = parse_properties((self.home / "server.properties").read_text(encoding="utf-8", errors="replace"))
        except OSError:
            props = {}
        self.server_owners = emails(props.get("server_owner", ""))
        names: Dict[int, str] = {}
        self.room_owners = {}
        for k, v in props.items():
            m = re.fullmatch(r"net(\d{2})", k)
            if m and v:
                names[int(m.group(1))] = v
        for idx, name in names.items():
            self.room_owners[name] = emails(props.get("net%02d_owner" % idx, ""))
        admins: Dict[str, List[AdminEntry]] = {}
        stamps: Dict[str, float] = {}
        for p in self._files()[1:]:
            idx = int(re.search(r"(\d+)", p.name).group(1))
            try:
                raw = p.read_bytes()
                root = ET.fromstring(raw)
                stamp = p.stat().st_mtime
            except (OSError, ET.ParseError) as e:
                self.errors.append(f"{p.name}: {e}")
                continue
            net = next((n.text for n in root.iter("Net") if n.text), None)
            room = names.get(idx) or (net or "").strip() or f"net{idx:02d}"
            entries = []
            for node in root.iter("Client"):
                fields = {c.tag: (c.text or "").strip() for c in list(node)}
                if fields.get("Admin", "true").strip().lower() in ("false", "0", "no"):
                    continue
                entries.append(AdminEntry(fields))
            admins[room] = entries
            stamps[room] = stamp
        self.admins, self.admin_sig = admins, stamps
        return True

    def has_admin_list(self, room: str) -> bool:
        return room in self.admins

    def is_admin(self, room: str, cid: str, email: str, callsign: str) -> Optional[bool]:
        """True/False from the admin list of the room, None if the room has none."""
        lst = self.admins.get(room)
        if lst is None:
            return None
        return any(e.matches(cid, email, callsign) for e in lst)

    def role(self, room: str, access: str, cid: str, email: str, callsign: str) -> str:
        """Role of a station in a room: owner · netowner · admin · ''. Owner and room owner come from server.properties
        (or the AL of the login), admin from the admin list of the room (or the AL when the room has none)."""
        al = str(access or "").upper()
        mail = (email or "").strip().lower()
        if al == "OWNER" or (mail and mail in self.server_owners):
            return "owner"
        if al == "NETOWNER" or (mail and mail in self.room_owners.get(room, set())):
            return "netowner"
        listed = self.is_admin(room, cid, email, callsign)
        if listed is None:
            return "admin" if al == "ADMIN" else ""
        return "admin" if listed else ""
