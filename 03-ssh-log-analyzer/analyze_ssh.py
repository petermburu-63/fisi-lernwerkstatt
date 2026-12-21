#!/usr/bin/env python3
"""Schreibgeschützter SSH-Parser zur Erkennung wiederholter Fehlanmeldungen."""

import argparse
import ipaddress
import re
from collections import Counter, defaultdict
from pathlib import Path

# Am Zeilenanfang verankert: Benutzernamen sind von Angreifern frei wählbar.
HEADER = (
    r"^(?:[A-Z][a-z]{2} +\d+ \d\d:\d\d:\d\d|\d{4}-\d\d-\d\dT\S+) "
    r"\S+ sshd(?:-session)?\[\d+\]: "
)
TAIL = r" from (?P<ip>[0-9A-Fa-f:.]+(?:%\w+)?) port \d+ ssh2"
FAILED_RE = re.compile(
    HEADER + r"Failed (?:password|keyboard-interactive/pam) for "
    r"(?:invalid user )?(?P<user>.*)" + TAIL + r"$"
)
ACCEPTED_RE = re.compile(
    HEADER + r"Accepted (?P<method>\S+) for (?P<user>.*)" + TAIL
    + r"(?:: \S+ SHA256:.*)?$"
)


def valid_ip(address: str) -> bool:
    try:
        ipaddress.ip_address(address)
    except ValueError:
        return False
    return True


def parse_log(log_path: Path):
    failed_by_ip = Counter()
    users_by_ip = defaultdict(set)
    accepted = []

    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            m_fail = FAILED_RE.match(line)
            if m_fail and valid_ip(m_fail["ip"]):
                failed_by_ip[m_fail["ip"]] += 1
                users_by_ip[m_fail["ip"]].add(m_fail["user"])
                continue

            m_ok = ACCEPTED_RE.match(line)
            if m_ok and valid_ip(m_ok["ip"]):
                accepted.append((m_ok["ip"], m_ok["user"], m_ok["method"]))

    return failed_by_ip, users_by_ip, accepted


def main():
    parser = argparse.ArgumentParser(
        description="SSH-Einträge aus einer auth.log-Datei auswerten."
    )
    parser.add_argument("logfile", type=Path, help="Pfad zur auth.log-Datei")
    parser.add_argument(
        "--threshold",
        type=int,
        default=5,
        help="IP-Adressen ab >= N Fehlversuchen kennzeichnen",
    )
    args = parser.parse_args()

    if not args.logfile.is_file():
        raise SystemExit(f"Protokolldatei nicht gefunden: {args.logfile}")
    if args.threshold < 1:
        raise SystemExit("Der Schwellenwert muss mindestens 1 sein.")

    failed_by_ip, users_by_ip, accepted = parse_log(args.logfile)

    print(f"=== Auswertung der SSH-Protokolldatei ({args.logfile}) ===")
    print(f"Schwellenwert: >= {args.threshold} Fehlversuche\n")

    print("[Gekennzeichnete IP-Adressen - möglicher Brute-Force-Angriff]")
    flagged = [(ip, n) for ip, n in failed_by_ip.most_common() if n >= args.threshold]
    if not flagged:
        print("  Keine")
    for ip, count in flagged:
        users = ", ".join(sorted(users_by_ip[ip]))
        print(f"  WARNUNG  {ip:<15}  Fehlversuche={count:<4}  Benutzer=[{users}]")

    print("\n[Alle Herkunftsadressen mit Fehlversuchen]")
    for ip, count in failed_by_ip.most_common():
        print(f"  {ip:<15}  Fehlversuche={count}")

    print("\n[Erfolgreiche Anmeldungen]")
    for ip, user, method in accepted:
        note = "  <- prüfen: Anmeldung mit Passwort" if method == "password" else ""
        print(f"  OK     {ip:<15}  Benutzer={user:<10}  Methode={method}{note}")


if __name__ == "__main__":
    main()
