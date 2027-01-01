# Inter-VLAN-Firewall-Matrix

Die Regeln werden von oben nach unten ausgewertet. Eine abschließende Auffangregel mit Verwerfen erzwingt das Default-Deny-Verhalten.

| Reihenfolge | Quelle | Ziel | Protokoll / Port | Aktion |
|---|---|---|---|---|
| 1 | Verwaltung | Verwaltung / Mitarbeiter / DMZ | TCP 22, 443 | Erlauben |
| 2 | Mitarbeiter | DMZ-Reverse-Proxy | TCP 443 | Erlauben |
| 3 | Mitarbeiter | Internet | TCP 80, 443; UDP 53 | Erlauben |
| 4 | Gäste | Interne Netze | Beliebig | Verwerfen |
| 5 | Gäste | Internet | TCP 80, 443; UDP 53 | Erlauben |
| 6 | Internet | DMZ-Reverse-Proxy | TCP 443 | Erlauben |
| 7 | DMZ | Interne Netze | Beliebig | Verwerfen |
| 99 | Beliebig | Beliebig | Beliebig | Verwerfen |

Die zustandsbehaftete Firewall erlaubt etablierte und zugehörige Rückantworten. Administrativer SSH-Zugriff sollte auf das Verwaltungs-VLAN und auf Public-Key-Authentifizierung beschränkt sein.

## nftables Declarative Ruleset (Lab-Referenz)

```nft
#!/usr/sbin/nft -f

flush ruleset

table inet filter {
    chain input {
        type filter hook input priority 0; policy drop;
        iifname "lo" accept
        ct state established,related accept
        # SSH nur aus Verwaltungs-VLAN
        ip saddr 10.10.10.0/24 tcp dport 22 accept
        # ICMP für Troubleshooting
        ip protocol icmp accept
        ip6 nexthdr icmpv6 accept
    }

    chain forward {
        type filter hook forward priority 0; policy drop;
        ct state established,related accept

        # VLAN 10 (Verwaltung) -> VLAN 20, 50
        ip saddr 10.10.10.0/24 ip daddr { 10.10.20.0/24, 10.10.50.0/24 } tcp dport { 22, 443 } accept

        # VLAN 20 (Mitarbeiter) -> DMZ Reverse Proxy
        ip saddr 10.10.20.0/24 ip daddr 10.10.50.0/24 tcp dport 443 accept

        # VLAN 20 -> Internet
        ip saddr 10.10.20.0/24 ip daddr != 10.10.0.0/16 tcp dport { 80, 443 } accept
        ip saddr 10.10.20.0/24 ip daddr != 10.10.0.0/16 udp dport 53 accept

        # VLAN 30 (Gäste) -> Internet ONLY
        ip saddr 10.10.30.0/24 ip daddr != 10.10.0.0/16 tcp dport { 80, 443 } accept
        ip saddr 10.10.30.0/24 ip daddr != 10.10.0.0/16 udp dport 53 accept

        # Internet -> DMZ Reverse Proxy
        ip daddr 10.10.50.0/24 tcp dport 443 accept

        # DMZ -> Intern verwerfen (Default-Deny via policy drop)
    }

    chain output {
        type filter hook output priority 0; policy accept;
    }
}
```

## ufw Equivalent (für schnelle Tests)

```bash
# Default-Deny
ufw default deny incoming
ufw default deny forward
ufw default allow outgoing

# Loopback
ufw allow in on lo
ufw allow out on lo

# Established/Related (automatisch durch ufw)

# SSH nur aus Verwaltungs-VLAN
ufw allow in on vlan10 from 10.10.10.0/24 to any port 22 proto tcp

# Verwaltung -> Mitarbeiter/DMZ
ufw allow in on vlan10 from 10.10.10.0/24 to 10.10.20.0/24 port 22,443 proto tcp
ufw allow in on vlan10 from 10.10.10.0/24 to 10.10.50.0/24 port 22,443 proto tcp

# Mitarbeiter -> DMZ Reverse Proxy
ufw allow in on vlan20 from 10.10.20.0/24 to 10.10.50.0/24 port 443 proto tcp

# Mitarbeiter -> Internet
ufw allow in on vlan20 from 10.10.20.0/24 to any port 80,443 proto tcp
ufw allow in on vlan20 from 10.10.20.0/24 to any port 53 proto udp

# Gäste -> Internet ONLY
ufw allow in on vlan30 from 10.10.30.0/24 to any port 80,443 proto tcp
ufw allow in on vlan30 from 10.10.30.0/24 to any port 53 proto udp

# Explizit verwerfen: Gäste -> Intern
ufw deny in on vlan30 from 10.10.30.0/24 to 10.10.0.0/16

# Internet -> DMZ
ufw allow in on wan from any to 10.10.50.0/24 port 443 proto tcp

# DMZ -> Intern (bereits default deny forward)
```
