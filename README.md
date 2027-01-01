# FiSi-Lernwerkstatt

[![CI](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml/badge.svg)](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml)

Praktische Laborprojekte zur IT-Systemadministration, Netzwerktechnik und defensiven IT-Sicherheit. Sie entstanden im Rahmen meines TVET/CDACC-Programms in IT und Cybersecurity (Level 5) in Kenia als Vorbereitung auf eine **Ausbildung zum Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

## Projekte
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 01 | [`01-linux-hardening-audit`](01-linux-hardening-audit/) | Schreibgeschützte Linux-Sicherheitsprüfung (SSH, Firewall, `/etc`-Berechtigungen, UID-0-Konten und Ports) | Bash |
| 02 | [`02-small-office-vlan-dmz`](02-small-office-vlan-dmz/) | Aufbau mit vier VLANs und DMZ sowie Default-Deny-Firewall-Matrix | Netzwerk / Dokumentation |
| 03 | [`03-ssh-log-analyzer`](03-ssh-log-analyzer/) | Auswertung von `auth.log`, Zählung von Fehlversuchen und Hervorhebung erfolgreicher Anmeldungen | Python 3 |
| 04 | [`04-backup-integrity-check`](04-backup-integrity-check/) | SHA-256-Ausgangsbestand und Erkennung von Änderungen | Python 3 |
| 05 | [`05-service-health-monitor`](05-service-health-monitor/) | Verfügbarkeitsprüfung für DNS, TCP und HTTP/HTTPS | Python 3 |
| 06 | [`06-toolchain-inventory`](06-toolchain-inventory/) | Prüfung verfügbarer Werkzeuge und lesende Erfassung von Passwort-/SSH-Richtlinien | Python 3, C, Bash |
| 07 | [`07-bsi-grundschutz-check`](07-bsi-grundschutz-check/) | Lern-Prüfer mit eigenen Regeln in Anlehnung an den BSI-Grundschutz++ | Python 3, JSON |
| 08 | [`08-posix-perm-auditor`](08-posix-perm-auditor/) | TOCTOU-fester `openat()`/`fstatat()`-Prüfer für SUID/SGID, `o+w` und verwaiste UID/GID | C11 (POSIX) |
| 09 | [`09-go-health-probe`](09-go-health-probe/) | Parallele DNS-/TCP-/HTTP(S)-Prüfung mit Worker-Pool und TLS-Ablaufwarnung | Go 1.22 (stdlib) |
| 10 | [`10-audit-history-sqlite`](10-audit-history-sqlite/) | Verlaufsspeicher für Labs 03, 04 und 07 mit CTE-Drift- und `LAG()`-Regressionsabfragen | Python 3, SQLite, SQL |
| 11 | [`11-windows-baseline-ps`](11-windows-baseline-ps/) | Lesende Windows-/Active-Directory-Basisprüfung (kompatibel mit Lab 07) | PowerShell 5.1/7+ |
| 12 | [`12-dsgvo-pii-sentinel`](12-dsgvo-pii-sentinel/) | Suche nach IBAN, Steuer-ID und E-Mail-Adressen mit Prüfziffernprüfung und Maskierung der Fundwerte | Rust |
| 13 | [`13-ad-attack-surface-mapper`](13-ad-attack-surface-mapper/) | Lesende AD-Prüfung auf inaktive Konten, neue Domänen-Admins und langfristig gültige Kennwörter (mit Demo-Modus) | PowerShell 5.1/7+ |
| 14 | [`14-logwache`](14-logwache/) | SSH-Angriffserkennung (Brute Force, Password Spraying, Login nach Fehlversuchen) mit MITRE-Zuordnung | Python 3 |
| 15 | [`15-leitstand`](15-leitstand/) | Zentrales HTML-Dashboard über die Labs 12, 13 und 14 mit strenger Trennung von „sauber“ und „nicht geprüft“ | Python 3 |

Interview- und Fachbegriffe: [`NOTES.md`](NOTES.md)

> Alle Skripte sind **defensiv und lesend** oder werden ausschließlich mit lokalen Labor- oder Testdaten geprüft.

## Zusammenspiel der Labs

- **Linux-Richtlinien-Pipeline:** `Lab 06` (`export_policy`) → `Lab 07` (`check_orp4.py --json`) → `Lab 10` (`history_store.py`)
- **Windows-/AD-Pipeline:** `Lab 11` (`Get-SecurityBaseline.ps1`) → `Lab 07` (`check_orp4.py --json`) → `Lab 10`
- **Betriebs- und Drift-Monitoring:** `Lab 03` / `Lab 04` → `Lab 10` (`drift`, `top-ssh`)
- **Zentrales Sicherheits-Dashboard:** `Lab 12` (DSGVO) + `Lab 13` (AD) + `Lab 14` (SSH) → `Lab 15` (`leitstand.py`, Demo per `python 15-leitstand/leitstand.py`)
- Direkt lokal ausprobieren: `make syntax && make test && make demo`

## Voraussetzungen

- Ubuntu oder WSL mit Bash
- Python 3.10+ (CI testet mit Python 3.12) und SQLite >= 3.37 (für `STRICT`-Tabellen in Lab 10)
- GCC und GNU Make für Labs 06 und 08
- Go 1.22+ für Lab 09 (statisches Cross-Compile möglich)
- Rust-Toolchain (Cargo) für Lab 12
- PowerShell 5.1/7+ für Lab 11 und 13 (Lab 13 optional RSAT-ActiveDirectory; ohne Domäne mit `-Demo` lauffähig)

Die Labs 01–11 und 13 kommen **ohne Drittanbieter-Laufzeitpakete** aus; Lab 12 bindet Rust-Crates statisch in das Programm ein. Optional können Shellcheck, Ruff, PSScriptAnalyzer und Pester für lokale Codeprüfungen installiert werden.

---

## Kurzbeschreibung (Deutsch)

Praktische Laborprojekte aus den Bereichen **Linux- und Windows-Systemadministration, Netzwerksegmentierung, SQL-Verlaufsanalyse und IT-Sicherheit**, erstellt während meiner IT-/Cybersecurity-Ausbildung (Level 5) in Kenia zur Vorbereitung auf eine **Ausbildung als Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

Die Projekte setzen auf Bash, C11, Go, Rust, Python, SQLite und PowerShell, arbeiten **defensiv und lesend** und sind auf Deutsch dokumentiert.

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
