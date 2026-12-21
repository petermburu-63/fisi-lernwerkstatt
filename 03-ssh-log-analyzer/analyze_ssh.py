#!/usr/bin/env python3
"""Schreibgeschützter SSH-Parser zur Erkennung wiederholter Fehlanmeldungen."""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

FAILED_RE = re.compile(
    r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3})"
)
ACCEPTED_RE = re.compile(
    r"Accepted (?P<method>\S+) for (?P<user>\S+) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3})"
)


def parse_log(log_path: Path):
    failed_by_ip = Counter()
    users_by_ip = defaultdict(set)
    accepted = []

    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m_fail = FAILED_RE.search(line)
            if m_fail:
                ip = m_fail.group("ip")
                if not valid_ipv4(ip):
                    continue
                failed_by_ip[ip] += 1
                users_by_ip[ip].add(m_fail.group("user"))
                continue

            m_ok = ACCEPTED_RE.search(line)
            if m_ok:
                ip = m_ok.group("ip")
                if not valid_ipv4(ip):
                    continue
                accepted.append(
                    (ip, m_ok.group("user"), m_ok.group("method"))
                )

    return failed_by_ip, users_by_ip, accepted


def valid_ipv4(address: str) -> bool:
    parts = address.split(".")
    return len(parts) == 4 and all(
        part.isdigit() and 0 <= int(part) <= 255 for part in parts
    )


def main():
    parser = argparse.ArgumentParser(description="SSH-Einträge aus einer auth.log-Datei auswerten.")
    parser.add_argument("logfile", type=Path, help="Pfad zur auth.log-Datei")
    parser.add_argument(
        "--threshold", type=int, default=5, help="IP-Adressen ab >= N Fehlversuchen kennzeichnen"
    )
    args = parser.parse_args()

    if not args.logfile.is_file():
        raise SystemExit(f"Protokolldatei nicht gefunden: {args.logfile}")
    if args.threshold < 1:
        raise SystemExit("Der Schwellenwert muss mindestens 1 sein.")

    failed_by_ip, users_by_ip, accepted = parse_log(args.logfile)

    print(f"=== Auswertung der SSH-Protokolldatei ({args.logfile}) ===")
    print(f"Schwellenwert: >= {args.threshold} Fehlversuche\n")

    print("[Kenngezeichnete IP-Adressen - möglicher Brute-Force-Angriff]")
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
