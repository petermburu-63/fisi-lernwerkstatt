"""Liest OpenSSH-Zeilen aus auth.log (klassisches und ISO-Zeitformat)."""
import ipaddress
import re
from dataclasses import dataclass
from datetime import datetime, timezone

LINE = re.compile(
    r"^(?P<ts>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\S*|[A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d) "
    r"\S+ sshd(?:-session)?\[\d+\]: "
    r"(?P<result>Failed|Accepted) (?P<method>\S+) for (?:invalid user )?"
    # Benutzernamen sind vom Angreifer steuerbar: Adresse am Zeilenende verankern.
    r"(?P<user>.*) from (?P<ip>[0-9A-Fa-f:.]+) port \d+ ssh2(?::.*)?$"
)

MONTHS = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


@dataclass(frozen=True)
class Event:
    time: datetime
    ok: bool
    method: str
    user: str
    ip: str


def parse_time(text: str, year: int) -> datetime:
    if text[0].isdigit():
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt
    # Monate fest auf Englisch mappen, damit die Locale des Systems egal ist.
    month = MONTHS[text[:3]]
    return datetime(year, month, int(text[4:6]), int(text[7:9]), int(text[10:12]), int(text[13:15]))


def parse(lines, year: int):
    for line in lines:
        m = LINE.match(line.rstrip("\r\n"))
        if not m:
            continue
        try:
            time = parse_time(m["ts"], year)
            # Nur echte IPv4-/IPv6-Adressen akzeptieren, nicht beliebige Ziffernfolgen.
            ip = str(ipaddress.ip_address(m["ip"]))
        except (KeyError, ValueError):
            continue
        yield Event(time, m["result"] == "Accepted", m["method"], m["user"], ip)
