# FiSi-Lernwerkstatt

Hands-on IT systems administration, networking, and defensive security labs built during my TVET/CDACC Level 5 IT & Cybersecurity program in Kenya in preparation for a **2028 *Fachinformatiker für Systemintegration (FiSi)*** *Ausbildung* in Germany.

## Projects
| # | Folder | Focus | Tech |
|---|---|---|---|
| 01 | `01-linux-hardening-audit` | Read-only baseline Linux security audit (SSH, UFW, `/etc` perms, open ports) | Bash |
| 02 | `02-small-office-vlan-dmz` | 4-VLAN + DMZ IPv4 subnet plan & default-deny firewall matrix | Networking / Docs |
| 03 | `03-ssh-log-analyzer` | Parse `auth.log` to flag brute-force IP spikes & inspect accepted logins | Python 3 (stdlib) |
| 04 | `04-backup-integrity-check` | SHA-256 baseline manifest & tamper/drift detector for backups | Python 3 (stdlib) |
| 05 | `05-service-health-monitor` | DNS, TCP port & HTTP/HTTPS latency monitor for core lab services | Python 3 (stdlib) |
| 06 | `06-toolchain-inventory` | Tool availability and read-only password/SSH policy inventory | Python 3, C, Bash |

Interview & concept notes: [`NOTES.md`](NOTES.md)

> All scripts are strictly **defensive and read-only** (or tested against local lab/sample data).

---

## Kurzbeschreibung (Deutsch)

Praktische Laborprojekte aus den Bereichen **Linux-Systemadministration, Netzwerksegmentierung und IT-Sicherheit**, erstellt während meiner IT-/Cybersecurity-Ausbildung (Level 5) in Kenia zur Vorbereitung auf eine **Ausbildung als Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

Alle Skripte nutzen ausschließlich Bordmittel (Bash, C-Standardbibliothek und Python-Standardbibliothek), arbeiten **defensiv und lesend** (ohne Systeme zu verändern) und sind zweisprachig dokumentiert. Die wichtigsten Fachbegriffe und Gesprächsnotizen befinden sich in [`NOTES.md`](NOTES.md).
