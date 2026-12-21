# IPv4 Subnet Plan

| VLAN | Name | Network | Gateway | DHCP range | Purpose |
|---|---|---|---|---|---|
| 10 | Management | `10.10.10.0/24` | `10.10.10.1` | Static only | Switches, firewall, administration |
| 20 | Staff | `10.10.20.0/24` | `10.10.20.1` | `10.10.20.100-10.10.20.220` | Employee devices |
| 30 | Guest | `10.10.30.0/24` | `10.10.30.1` | `10.10.30.50-10.10.30.250` | Isolated visitor Wi-Fi |
| 50 | DMZ | `10.10.50.0/24` | `10.10.50.1` | Static only | Reverse proxy and public web services |

VLAN 1 is not used for user traffic. Management and DMZ addresses should be reserved outside DHCP pools.
