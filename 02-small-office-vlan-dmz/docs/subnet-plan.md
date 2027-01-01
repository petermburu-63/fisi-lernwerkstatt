# IPv4-Subnetzplanung

| VLAN | Name | Netz | Gateway | DHCP-Bereich | Zweck |
|---|---|---|---|---|---|
| 10 | Verwaltung | `10.10.10.0/24` | `10.10.10.1` | Nur statisch | Switches, Firewall, Administration |
| 20 | Mitarbeiter | `10.10.20.0/24` | `10.10.20.1` | `10.10.20.100-10.10.20.220` | Arbeitsgeräte |
| 30 | Gäste | `10.10.30.0/24` | `10.10.30.1` | `10.10.30.50-10.10.30.250` | Isoliertes Besucher-WLAN |
| 50 | DMZ | `10.10.50.0/24` | `10.10.50.1` | Nur statisch | Reverse Proxy und öffentlich erreichbare Dienste |

VLAN 1 wird nicht für Benutzerverkehr verwendet. Verwaltungs- und DMZ-Adressen werden außerhalb der DHCP-Bereiche reserviert.

## IPv6 (ULA) – Optional für Dual-Stack-Labs

| VLAN | Name | ULA-Prefix |
|---|---|---|
| 10 | Verwaltung | `fd00:10:10::/64` |
| 20 | Mitarbeiter | `fd00:10:20::/64` |
| 30 | Gäste | `fd00:10:30::/64` |
| 50 | DMZ | `fd00:10:50::/64` |
