# FiSi-Lernwerkstatt

[![CI](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml/badge.svg)](https://github.com/petermburu-63/fisi-lernwerkstatt/actions/workflows/ci.yml)

Praktische Lern- und Laborprojekte zu IT-Systemadministration, Netzwerktechnik und defensiver IT-Sicherheit. Sie entstanden im Rahmen meines TVET/CDACC-Programms in IT und Cybersecurity (Level 5) in Kenia als Vorbereitung auf eine **Ausbildung zum Fachinformatiker für Systemintegration (FiSi) ab 2028** in Deutschland.

> **Projektstatus und Einordnung:** Diese Sammlung besteht aus Lernprojekten mit lokalen oder erfundenen Testdaten — nicht aus fertigen Sicherheitsprodukten für den Produktivbetrieb. Die automatisierten Tests in der CI laufen zuverlässig; Prüfungen mit Active-Directory-Bezug sind bislang vor allem mit Beispiel- bzw. Demo-Daten getestet (bei Lab 13 ausdrücklich nur im Demo-Modus). Ein Teil der Umsetzung und des Code-Reviews entstand mit Unterstützung von KI-Coding-Werkzeugen.

## Projekte

### Linux und Systemadministration
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 01 | [`01-linux-hardening-audit`](01-linux-hardening-audit/) | Lesende Linux-Sicherheitsprüfung (SSH, Firewall, `/etc`-Berechtigungen, UID-0-Konten und Ports) | Bash |
| 06 | [`06-toolchain-inventory`](06-toolchain-inventory/) | Prüfung verfügbarer Werkzeuge und lesende Erfassung ausgewählter Passwort-/SSH-Richtlinien | Python 3, C, Bash |
| 08 | [`08-posix-perm-auditor`](08-posix-perm-auditor/) | Dateiberechtigungs-Prüfer mit `openat()`/`fstatat()` ohne Symlink-Verfolgung (SUID/SGID, `o+w`, verwaiste UID/GID) | C11 (POSIX) |

### Netzwerk und Betrieb
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 02 | [`02-small-office-vlan-dmz`](02-small-office-vlan-dmz/) | Planung und per Skript validierter Netzentwurf mit vier VLANs, DMZ und Default-Deny-Matrix | Netzwerkplanung, Python |
| 05 | [`05-service-health-monitor`](05-service-health-monitor/) | Verfügbarkeitsprüfung für DNS, TCP und HTTP/HTTPS | Python 3 |
| 09 | [`09-go-health-probe`](09-go-health-probe/) | Parallele DNS-/TCP-/HTTP(S)-Prüfung mit Worker-Pool und TLS-Ablaufwarnung | Go 1.22 (Standardbibliothek) |

### Logs, Backup und Datenbank
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 03 | [`03-ssh-log-analyzer`](03-ssh-log-analyzer/) | Einfache Auswertung von `auth.log` (Fehlversuche je IP) als Datenquelle für Lab 10 | Python 3 |
| 04 | [`04-backup-integrity-check`](04-backup-integrity-check/) | SHA-256-Ausgangsbestand und Erkennung veränderter, fehlender oder neuer Dateien | Python 3 |
| 10 | [`10-audit-history-sqlite`](10-audit-history-sqlite/) | Verlaufsspeicher für Labs 03, 04 und 07 mit Drift- und Regressionsabfragen | Python 3, SQLite, SQL |
| 14 | [`14-logwache`](14-logwache/) | Regelbasierte Erkennung von Brute-Force- und Spraying-Mustern im Zeitfenster (Musterabgleich mit MITRE ATT&CK) | Python 3 |

### Windows und Active Directory
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 11 | [`11-windows-baseline-ps`](11-windows-baseline-ps/) | Lesende Windows-/AD-Basisprüfung (kompatibel mit Lab 07, teils mit Beispieldateien getestet) | PowerShell 5.1/7+ |
| 13 | [`13-ad-attack-surface-mapper`](13-ad-attack-surface-mapper/) | Lesende AD-Prüfung auf inaktive Konten, neue Domänen-Admins und lange gültige Kennwörter (**nur im Demo-Modus getestet**) | PowerShell 5.1/7+ |

### Datenschutz und Gesamtübersicht
| # | Ordner | Schwerpunkt | Technologie |
|---|---|---|---|
| 07 | [`07-bsi-grundschutz-check`](07-bsi-grundschutz-check/) | Lern-Prüfer mit eigenen Regeln in Anlehnung an den BSI-Grundschutz++ (kein offizieller BSI-Test) | Python 3, JSON |
| 12 | [`12-dsgvo-pii-sentinel`](12-dsgvo-pii-sentinel/) | Mustersuche nach IBAN, Steuer-ID und E-Mail-Adressen mit Prüfziffernprüfung und Maskierung | Rust |
| 15 | [`15-leitstand`](15-leitstand/) | Gemeinsamer HTML-Bericht über die Labs 12, 13 und 14 mit klarer Trennung von „sauber“ und „nicht geprüft“ | Python 3 |

> Alle Skripte sind **defensiv und lesend** oder werden ausschließlich mit lokalen Labor- oder Testdaten geprüft.

## Zusammenspiel der Labs

```mermaid
flowchart LR
    L06["06 Linux-Richtlinien"] --> L07["07 Grundschutz-Lerncheck"]
    L11["11 Windows-Baseline"] --> L07
    L07 --> L10[("10 SQLite-Verlauf")]
    L03["03 SSH-Basisauswertung"] --> L10
    L04["04 Datei-Hashes"] --> L10

    L12["12 DSGVO-Musterprüfung"] --> L15["15 Leitstand (HTML)"]
    L13["13 AD-Demo-Audit"] --> L15
    L14["14 SSH-Zeitfenster-Regeln"] --> L15
```

**Warum gibt es zwei SSH-Auswertungen?** Lab 03 ist bewusst einfach gehalten und liefert Zählwerte für den Datenbank-Verlauf in Lab 10. Lab 14 ergänzt gleitende Zeitfenster und Regeln (Password Spraying) für die Übersicht in Lab 15.

Interview- und Fachbegriffe sowie ehrliche Kurzantworten zu jedem Lab: [`NOTES.md`](NOTES.md)

## Schnellstart
```bash
make syntax && make test   # Syntax-Checks, Python-Unit-Tests und Netzentwurfsprüfung
make test-all              # zusätzlich Go, Rust und PowerShell (Pester 5 + Lab-13-Demo)
make demo                  # lokale Linux-Pipeline mit Beispieldaten
python 15-leitstand/leitstand.py   # Demo des HTML-Gesamtberichts (Labs 12–14)
```

## Voraussetzungen

- Ubuntu oder WSL mit Bash und GNU Make für `make`
- Python 3.10+ (CI testet mit Python 3.12) und SQLite >= 3.37 (für `STRICT`-Tabellen in Lab 10)
- GCC für die C-Labs 06 und 08
- Optional für `make test-all` bzw. die Labs 09, 11, 12 und 13:
  - Go 1.22+ für Lab 09
  - Rust-Toolchain (Cargo) für Lab 12
  - PowerShell 7+ (`pwsh`) mit Pester 5 für `make test-all` (unter Windows grundsätzlich PowerShell 5.1 für Lab 11/13; Lab 13 Live-Modus benötigt RSAT-ActiveDirectory)

Die Python-, PowerShell-, Bash- und C-Labs kommen ohne externe Python- oder Systempakete aus. Lab 12 bindet seine Rust-Crates statisch in die ausführbare Datei ein. In der CI werden zusätzlich ShellCheck, Ruff und PSScriptAnalyzer genutzt.

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
