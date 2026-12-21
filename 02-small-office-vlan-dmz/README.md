# 02-small-office-vlan-dmz

Netzwerkentwurf für ein kleines Büro mit Segmenten für Verwaltung, Mitarbeiter, Gäste und DMZ. Der Entwurf setzt das Prinzip der geringsten Rechte sowie eine eindeutige Default-Deny-Regelstruktur um.

## Inhalte

- [`docs/subnet-plan.md`](docs/subnet-plan.md)
- [`docs/firewall-rules.md`](docs/firewall-rules.md)

Die Labor-Netze können mit `python3 validate_network.py` auf Überlappungen geprüft werden.

## Kurzbeschreibung (Deutsch)

Netzwerksegmentierung für ein kleines Büro mit vier VLANs: Verwaltung, Mitarbeiter, Gäste und DMZ. Die Planung enthält IPv4-Subnetze und eine dokumentierte Default-Deny-Firewall-Matrix.
