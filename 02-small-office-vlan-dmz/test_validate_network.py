import unittest
import ipaddress
from validate_network import (
    check_private_networks,
    check_overlaps,
    check_gateways,
    check_dhcp_ranges,
    check_firewall_rules,
    NETWORKS,
    GATEWAYS,
    DHCP_RANGES,
    FIREWALL_RULES,
)


class ValidateNetworkTests(unittest.TestCase):
    def test_all_networks_private(self):
        errors, parsed = check_private_networks(NETWORKS)
        self.assertEqual(errors, [])
        for name, net in parsed.items():
            self.assertTrue(net.is_private)
            self.assertEqual(net.version, 4)
            self.assertEqual(net.prefixlen, 24)

    def test_no_overlaps(self):
        errors, parsed = check_private_networks(NETWORKS)
        self.assertEqual(errors, [])
        overlap_errors = check_overlaps(parsed)
        self.assertEqual(overlap_errors, [])

    def test_gateways_in_network_bounds(self):
        errors = check_gateways(NETWORKS, GATEWAYS)
        self.assertEqual(errors, [])
        # Zusatzprüfung: Gateway != network/broadcast
        for name, cidr in NETWORKS.items():
            net = ipaddress.ip_network(cidr)
            gw = ipaddress.ip_address(GATEWAYS[name])
            self.assertNotEqual(gw, net.network_address)
            self.assertNotEqual(gw, net.broadcast_address)

    def test_dhcp_ranges_valid(self):
        errors = check_dhcp_ranges(NETWORKS, DHCP_RANGES)
        self.assertEqual(errors, [])
        # Gateway nicht in DHCP-Bereich
        for name, cidr in NETWORKS.items():
            if DHCP_RANGES[name] is None:
                continue
            net = ipaddress.ip_network(cidr)
            start = ipaddress.ip_address(DHCP_RANGES[name][0])
            end = ipaddress.ip_address(DHCP_RANGES[name][1])
            gw = ipaddress.ip_address(GATEWAYS[name])
            self.assertNotIn(gw, [ip for ip in [start, end]])
            self.assertTrue(start <= end)
            self.assertIn(start, net)
            self.assertIn(end, net)

    def test_firewall_default_deny_last(self):
        errors = check_firewall_rules(NETWORKS, FIREWALL_RULES)
        self.assertEqual(errors, [])
        # Letzte Regel muss Default-Deny sein
        last = FIREWALL_RULES[-1]
        self.assertEqual(last[0], "Beliebig")
        self.assertEqual(last[1], "Beliebig")
        self.assertEqual(last[4], "deny")

    def test_firewall_rules_reference_valid_networks(self):
        errors = check_firewall_rules(NETWORKS, FIREWALL_RULES)
        self.assertEqual(errors, [])
        valid_names = set(NETWORKS.keys()) | {"Internet", "Beliebig"}
        for src, dst, proto, ports, action in FIREWALL_RULES:
            self.assertIn(src, valid_names)
            self.assertIn(dst, valid_names)
            self.assertIn(action, ("allow", "deny"))
            if proto != "any":
                self.assertIn(proto, ("tcp", "udp", "icmp"))

    def test_overlap_detection_works(self):
        # Injiziere Überlappung
        bad_networks = NETWORKS.copy()
        bad_networks["Test"] = "10.10.20.0/24"  # überlappt mit Mitarbeiter
        errors, parsed = check_private_networks(bad_networks)
        self.assertEqual(errors, [])
        overlap_errors = check_overlaps(parsed)
        self.assertTrue(any("Überlappung" in e for e in overlap_errors))

    def test_gateway_outside_network_detected(self):
        bad_gateways = GATEWAYS.copy()
        bad_gateways["Verwaltung"] = "192.168.1.1"  # außerhalb
        errors = check_gateways(NETWORKS, bad_gateways)
        self.assertTrue(any("nicht im Netz" in e for e in errors))

    def test_gateway_is_network_address_detected(self):
        bad_gateways = GATEWAYS.copy()
        bad_gateways["Verwaltung"] = "10.10.10.0"  # Netzwerkadresse
        errors = check_gateways(NETWORKS, bad_gateways)
        self.assertTrue(any("Netzwerkadresse" in e for e in errors))

    def test_gateway_is_broadcast_address_detected(self):
        bad_gateways = GATEWAYS.copy()
        bad_gateways["Verwaltung"] = "10.10.10.255"  # Broadcast
        errors = check_gateways(NETWORKS, bad_gateways)
        self.assertTrue(any("Broadcast" in e for e in errors))

    def test_dhcp_range_excludes_gateway(self):
        bad_dhcp = DHCP_RANGES.copy()
        bad_dhcp["Mitarbeiter"] = ("10.10.20.1", "10.10.20.50")  # enthält Gateway .1
        errors = check_dhcp_ranges(NETWORKS, bad_dhcp)
        self.assertTrue(any("Gateway" in e and "DHCP" in e for e in errors))

    def test_firewall_missing_default_deny_detected(self):
        bad_rules = FIREWALL_RULES[:-1]  # ohne letzte Default-Deny
        errors = check_firewall_rules(NETWORKS, bad_rules)
        self.assertTrue(any("Default-Deny" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
