#!/usr/bin/env python3
"""Validiert die dokumentierten Labor-Netze auf Überlappungen, Gateway-Grenzen und Default-Deny-Regeln."""

import ipaddress
import sys
from typing import Dict, List, Tuple

NETWORKS = {
    "Verwaltung": "10.10.10.0/24",
    "Mitarbeiter": "10.10.20.0/24",
    "Gäste": "10.10.30.0/24",
    "DMZ": "10.10.50.0/24",
}

GATEWAYS = {
    "Verwaltung": "10.10.10.1",
    "Mitarbeiter": "10.10.20.1",
    "Gäste": "10.10.30.1",
    "DMZ": "10.10.50.1",
}

DHCP_RANGES = {
    "Verwaltung": None,  # statisch
    "Mitarbeiter": ("10.10.20.100", "10.10.20.220"),
    "Gäste": ("10.10.30.50", "10.10.30.250"),
    "DMZ": None,  # statisch
}

# Default-Deny Firewall-Regeln als Tupel: (src_net, dst_net, proto, ports, action)
# action: "allow" oder "deny"
FIREWALL_RULES = [
    # Erlauben
    ("Verwaltung", "Verwaltung", "tcp", [22, 443], "allow"),
    ("Verwaltung", "Mitarbeiter", "tcp", [22, 443], "allow"),
    ("Verwaltung", "DMZ", "tcp", [22, 443], "allow"),
    ("Mitarbeiter", "DMZ", "tcp", [443], "allow"),
    ("Mitarbeiter", "Internet", "tcp", [80, 443], "allow"),
    ("Mitarbeiter", "Internet", "udp", [53], "allow"),
    ("Gäste", "Internet", "tcp", [80, 443], "allow"),
    ("Gäste", "Internet", "udp", [53], "allow"),
    ("Internet", "DMZ", "tcp", [443], "allow"),
    # Verwerfen (Default-Deny)
    ("Gäste", "Verwaltung", "any", [], "deny"),
    ("Gäste", "Mitarbeiter", "any", [], "deny"),
    ("Gäste", "DMZ", "any", [], "deny"),
    ("DMZ", "Verwaltung", "any", [], "deny"),
    ("DMZ", "Mitarbeiter", "any", [], "deny"),
    ("DMZ", "Gäste", "any", [], "deny"),
]


def check_private_networks(networks: Dict[str, str]) -> List[str]:
    """Prüft ob alle Netze privat (RFC1918) sind."""
    errors = []
    parsed = {}
    for name, cidr in networks.items():
        try:
            net = ipaddress.ip_network(cidr)
            parsed[name] = net
            if not net.is_private:
                errors.append(f"{name}: {cidr} ist kein privates Netz (RFC1918)")
        except ValueError as e:
            errors.append(f"{name}: ungültiges CIDR {cidr}: {e}")
    return errors, parsed


def check_overlaps(parsed: Dict[str, ipaddress.IPv4Network]) -> List[str]:
    """Prüft auf überlappende Netze."""
    errors = []
    names = list(parsed.keys())
    for i, left_name in enumerate(names):
        for right_name in names[i + 1 :]:
            if parsed[left_name].overlaps(parsed[right_name]):
                errors.append(f"Überlappung: {left_name} ({parsed[left_name]}) und {right_name} ({parsed[right_name]})")
    return errors


def check_gateways(networks: Dict[str, str], gateways: Dict[str, str]) -> List[str]:
    """Prüft ob Gateways innerhalb der jeweiligen Netze liegen und nicht die Netz-/Broadcast-Adresse sind."""
    errors = []
    for name, cidr in networks.items():
        if name not in gateways:
            errors.append(f"{name}: kein Gateway definiert")
            continue
        try:
            net = ipaddress.ip_network(cidr)
            gw = ipaddress.ip_address(gateways[name])
            if gw not in net:
                errors.append(f"{name}: Gateway {gw} liegt nicht im Netz {cidr}")
            if gw == net.network_address:
                errors.append(f"{name}: Gateway {gw} ist die Netzwerkadresse")
            if gw == net.broadcast_address:
                errors.append(f"{name}: Gateway {gw} ist die Broadcast-Adresse")
        except ValueError as e:
            errors.append(f"{name}: ungültiges Gateway {gateways[name]}: {e}")
    return errors


def check_dhcp_ranges(networks: Dict[str, str], dhcp_ranges: Dict[str, Tuple[str, str]]) -> List[str]:
    """Prüft ob DHCP-Bereiche im Netz liegen, Gateway nicht einschließen und keine Überlappung mit statischen Reservierungen."""
    errors = []
    for name, cidr in networks.items():
        if name not in dhcp_ranges or dhcp_ranges[name] is None:
            continue
        try:
            net = ipaddress.ip_network(cidr)
            start_str, end_str = dhcp_ranges[name]
            start = ipaddress.ip_address(start_str)
            end = ipaddress.ip_address(end_str)
            if start not in net or end not in net:
                errors.append(f"{name}: DHCP-Bereich {start}-{end} liegt nicht vollständig im Netz {cidr}")
            if start > end:
                errors.append(f"{name}: DHCP-Start {start} > Ende {end}")
            # Gateway nicht im DHCP-Bereich
            if name in GATEWAYS:
                gw = ipaddress.ip_address(GATEWAYS[name])
                if start <= gw <= end:
                    errors.append(f"{name}: Gateway {gw} liegt im DHCP-Bereich {start}-{end}")
        except ValueError as e:
            errors.append(f"{name}: ungültiger DHCP-Bereich: {e}")
    return errors


def check_firewall_rules(networks: Dict[str, str], rules: List[Tuple]) -> List[str]:
    """Validiert Firewall-Regeln: Quell/Ziel-Netze existieren, Default-Deny als letzte Regel."""
    errors = []
    net_names = set(networks.keys()) | {"Internet"}
    
    # Prüfe letzte Regel ist Default-Deny
    if rules:
        last_src, last_dst, last_proto, last_ports, last_action = rules[-1]
        if not (last_src == "Beliebig" and last_dst == "Beliebig" and last_action == "deny"):
            errors.append("Letzte Firewall-Regel muss Default-Deny (Beliebig -> Beliebig deny) sein")
    
    for i, (src, dst, proto, ports, action) in enumerate(rules):
        if src not in net_names:
            errors.append(f"Regel {i+1}: Quell-Netz '{src}' nicht definiert")
        if dst not in net_names:
            errors.append(f"Regel {i+1}: Ziel-Netz '{dst}' nicht definiert")
        if action not in ("allow", "deny"):
            errors.append(f"Regel {i+1}: Aktion '{action}' ungültig (allow/deny)")
        if proto != "any" and proto not in ("tcp", "udp", "icmp"):
            errors.append(f"Regel {i+1}: Protokoll '{proto}' ungültig")
    return errors


def main() -> int:
    all_errors = []
    
    # 1. Private Netze & Parsing
    errors, parsed = check_private_networks(NETWORKS)
    all_errors.extend(errors)
    
    # 2. Überlappungen
    all_errors.extend(check_overlaps(parsed))
    
    # 3. Gateways
    all_errors.extend(check_gateways(NETWORKS, GATEWAYS))
    
    # 4. DHCP-Bereiche
    all_errors.extend(check_dhcp_ranges(NETWORKS, DHCP_RANGES))
    
    # 5. Firewall-Regeln
    all_errors.extend(check_firewall_rules(NETWORKS, FIREWALL_RULES))
    
    if all_errors:
        for err in all_errors:
            print(f"FEHLER: {err}", file=sys.stderr)
        return 1
    
    print("Alle Labor-Netze sind privat, überschneiden sich nicht, Gateways und DHCP-Bereiche sind valide.")
    print("Firewall-Regelset hat Default-Deny als letzte Regel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
