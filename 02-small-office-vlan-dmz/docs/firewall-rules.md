# Inter-VLAN Firewall Matrix

Rules are evaluated from first to last. A final catch-all deny rule provides default-deny behavior.

| Order | Source | Destination | Protocol / port | Action |
|---|---|---|---|---|
| 1 | Management | Management / staff / DMZ | TCP 22, 443 | Allow |
| 2 | Staff | DMZ reverse proxy | TCP 443 | Allow |
| 3 | Staff | Internet | TCP 80, 443; UDP 53 | Allow |
| 4 | Guest | Internal networks | Any | Deny |
| 5 | Guest | Internet | TCP 80, 443; UDP 53 | Allow |
| 6 | Internet | DMZ reverse proxy | TCP 443 | Allow |
| 7 | DMZ | Internal networks | Any | Deny |
| 99 | Any | Any | Any | Deny |

Established and related return traffic is allowed by the stateful firewall. Administrative SSH should be restricted to the management VLAN and public-key authentication.
