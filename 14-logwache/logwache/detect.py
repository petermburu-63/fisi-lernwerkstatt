"""Regeln mit gleitendem Zeitfenster. MITRE ATT&CK: T1110 (Brute Force)."""
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Alert:
    severity: str
    rule: str
    technique: str
    ip: str
    time: datetime
    detail: str


def detect(events, window_min=10, fail_limit=5, spray_users=4):
    window = timedelta(minutes=window_min)
    recent = defaultdict(deque)  # IP -> Fehlversuche im Fenster
    seen = set()
    alerts = []

    def add(severity, rule, technique, event, detail):
        if (rule, event.ip) not in seen:  # ein Alarm pro Regel und IP
            seen.add((rule, event.ip))
            alerts.append(Alert(severity, rule, technique, event.ip, event.time, detail))

    for e in sorted(events, key=lambda ev: ev.time):
        q = recent[e.ip]
        while q and e.time - q[0].time > window:
            q.popleft()
        if e.ok:
            if len(q) >= fail_limit:
                add("KRITISCH", "Login nach Fehlversuchen", "T1110", e,
                    f"Benutzer {e.user} nach {len(q)} Fehlversuchen angemeldet")
            continue
        q.append(e)
        users = {f.user for f in q}
        if len(users) >= spray_users:
            add("HOCH", "Password Spraying", "T1110.003", e, f"{len(users)} verschiedene Benutzer")
        elif len(q) >= fail_limit:
            add("MITTEL", "Brute Force", "T1110.001", e, f"{len(q)} Fehlversuche")
    return alerts
