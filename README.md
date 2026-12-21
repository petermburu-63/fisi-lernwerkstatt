# FiSi-Lernwerkstatt

[![CI](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml/badge.svg)](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml)

Praktische Laborprojekte zur IT-Systemadministration, Netzwerktechnik und defensiven IT-Sicherheit. Sie entstanden im Rahmen meines TVET/CDACC-Programms in IT und Cybersecurity (Level 5) in Kenia als Vorbereitung auf eine **Ausbildung zur Fachinformatikerin beziehungsweise zum Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

## Projekte
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 01 | [`01-linux-hardening-audit`](01-linux-hardening-audit/) | Schreibgeschützte Linux-Sicherheitsprüfung (SSH, Firewall, `/etc`-Berechtigungen, UID-0-Konten und Ports) | Bash |
| 02 | [`02-small-office-vlan-dmz`](02-small-office-vlan-dmz/) | Aufbau mit vier VLANs und DMZ sowie Default-Deny-Firewall-Matrix | Netzwerk / Dokumentation |
| 03 | [`03-ssh-log-analyzer`](03-ssh-log-analyzer/) | Auswertung von `auth.log`, Zählung von Fehlversuchen und Hervorhebung erfolgreicher Anmeldungen | Python 3 |
| 04 | [`04-backup-integrity-check`](04-backup-integrity-check/) | SHA-256-Ausgangsbestand und Erkennung von Änderungen | Python 3 |
| 05 | [`05-service-health-monitor`](05-service-health-monitor/) | Verfügbarkeitsprüfung für DNS, TCP und HTTP/HTTPS | Python 3 |
| 06 | [`06-toolchain-inventory`](06-toolchain-inventory/) | Prüfung verfügbarer Werkzeuge und lesende Erfassung von Passwort-/SSH-Richtlinien | Python 3, C, Bash |
| 07 | [`07-bsi-grundschutz-check`](07-bsi-grundschutz-check/) | Prüfer nach dem BSI-Konzept für IT-Grundschutz und ORP.4 | Python 3, JSON |

Interview- und Fachbegriffe: [`NOTES.md`](NOTES.md)

> Alle Skripte sind **defensiv und lesend** oder werden ausschließlich mit lokalen Labor- oder Testdaten geprüft.

## Voraussetzungen

- Ubuntu oder WSL mit Bash
- Python 3.12 oder neuer
- GCC und GNU Coreutils für Lab 06
- PowerShell nur für die Windows-/Active-Directory-Erweiterung

Die Skripte werden ohne Drittanbieter-Pakete ausgeführt. Optional können Shellcheck und Ruff für lokale Codeprüfungen installiert werden.

---

## Kurzbeschreibung (Deutsch)

Praktische Laborprojekte aus den Bereichen **Linux-Systemadministration, Netzwerksegmentierung und IT-Sicherheit**, erstellt während meiner IT-/Cybersecurity-Ausbildung (Level 5) in Kenia zur Vorbereitung auf eine **Ausbildung als Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

Alle Projekte nutzen überwiegend Bordmittel (Bash, C-Standardbibliothek und Python-Standardbibliothek), arbeiten **defensiv und lesend** (ohne Systeme zu verändern) und sind auf Deutsch dokumentiert. Lab 07 bietet zusätzlich englische Ausgabebezeichnungen. Die wichtigsten Fachbegriffe und Gesprächsnotizen befinden sich in [`NOTES.md`](NOTES.md).

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
