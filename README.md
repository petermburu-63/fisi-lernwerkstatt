# FiSi-Lernwerkstatt

Hands-on IT systems administration, networking, and defensive security labs built during my TVET/CDACC Level 5 IT & Cybersecurity program in Kenya in preparation for a **2028 *Fachinformatiker für Systemintegration (FiSi)*** *Ausbildung* in Germany.

## Projects
| # | Folder | Focus | Tech |
|---|---|---|---|
| 01 | [`01-linux-hardening-audit`](01-linux-hardening-audit/) | Read-only Linux security audit (SSH, firewall, `/etc` permissions, UID 0 accounts, ports) | Bash |
| 02 | [`02-small-office-vlan-dmz`](02-small-office-vlan-dmz/) | 4-VLAN + DMZ subnet plan and default-deny firewall matrix | Networking / Docs |
| 03 | [`03-ssh-log-analyzer`](03-ssh-log-analyzer/) | Parse `auth.log`, count failures, and highlight accepted logins | Python 3 |
| 04 | [`04-backup-integrity-check`](04-backup-integrity-check/) | SHA-256 baseline manifest and drift detector | Python 3 |
| 05 | [`05-service-health-monitor`](05-service-health-monitor/) | DNS, TCP, and HTTP/HTTPS availability monitor | Python 3 |
| 06 | [`06-toolchain-inventory`](06-toolchain-inventory/) | Tool availability and read-only password/SSH policy collectors | Python 3, C, Bash |
| 07 | [`07-bsi-grundschutz-check`](07-bsi-grundschutz-check/) | Fail-closed policy checker modeled on BSI IT-Grundschutz ORP.4 | Python 3, JSON |

Interview & concept notes: [`NOTES.md`](NOTES.md)

> All scripts are **defensive and read-only** or are tested against local lab and synthetic data.

---

## Kurzbeschreibung (Deutsch)

Praktische Laborprojekte aus den Bereichen **Linux-Systemadministration, Netzwerksegmentierung und IT-Sicherheit**, erstellt während meiner IT-/Cybersecurity-Ausbildung (Level 5) in Kenia zur Vorbereitung auf eine **Ausbildung als Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

Alle Projekte nutzen überwiegend Bordmittel (Bash, C-Standardbibliothek und Python-Standardbibliothek), arbeiten **defensiv und lesend** (ohne Systeme zu verändern) und sind zweisprachig dokumentiert. Die wichtigsten Fachbegriffe und Gesprächsnotizen befinden sich in [`NOTES.md`](NOTES.md).
