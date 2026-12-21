#!/usr/bin/env python3
"""Validiert die dokumentierten Labor-Netze auf Überlappungen und Grenzen."""

import ipaddress
from pathlib import Path

NETWORKS = {
    "Verwaltung": "10.10.10.0/24",
    "Mitarbeiter": "10.10.20.0/24",
    "Gäste": "10.10.30.0/24",
    "DMZ": "10.10.50.0/24",
}


def main() -> int:
    parsed = {name: ipaddress.ip_network(cidr) for name, cidr in NETWORKS.items()}
    for name, network in parsed.items():
        if not network.is_private:
            print(f"{name}: kein privates Netz")
            return 1

    names = list(parsed)
    for index, left_name in enumerate(names):
        for right_name in names[index + 1 :]:
            if parsed[left_name].overlaps(parsed[right_name]):
                print(f"Überlappung: {left_name} und {right_name}")
                return 1

    print("Alle Labor-Netze sind privat und überschneiden sich nicht.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
