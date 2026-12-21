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
