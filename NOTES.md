# FiSi-Interviewvorbereitung

| Bereich | Deutsche Fachbegriffe | Kurze Antwort im Interview |
|---|---|---|
| `01-linux-hardening-audit` | *Systemhärtung, SSH, Firewall, Dateiberechtigungen* | „Das Skript prüft lesend, ob SSH-Root-Login gesperrt, die Firewall aktiv und `/etc` sauber geschützt ist – ohne etwas zu verändern.“ |
| `02-small-office-vlan-dmz` | *Netzwerksegmentierung, VLAN, DMZ, Minimalprinzip (Least Privilege)* | „Ich habe einen Büro-Netzentwurf mit vier VLANs (Verwaltung, Mitarbeiter, Gäste, DMZ) und einer Default-Deny-Matrix geplant und die Regelmatrix mit einem Python-Skript auf Plausibilität geprüft — umgesetzt ist das als Planungsprojekt, nicht als physischer Netzaufbau.“ |
| `03-ssh-log-analyzer` | *Log-Analyse, Brute-Force-Erkennung, Schwellenwert, Public-Key* | „Es erkennt in `auth.log`, welche IP-Adressen zu viele Fehlversuche verursachen, und markiert unsichere Passwort-Logins.“ |
| `04-backup-integrity-check` | *Prüfsumme (SHA-256), Datenintegrität, Backup-Verifizierung, Exit-Code* | „Ein Backup gilt nur als sicher, wenn man es prüft – per SHA-256 erkennt mein Skript veränderte, fehlende oder neue Dateien.“ |
| `05-service-health-monitor` | *Verfügbarkeit, DNS, TCP-Port, Latenz, Monitoring* | „Es prüft bei jedem Aufruf Erreichbarkeit und Antwortzeit von TCP- und HTTP-Diensten und endet bei Ausfällen mit Exit-Code 1.“ |
| `06-toolchain-inventory` | *Systeminventar, SSH-Konfiguration, Richtlinienprüfung, Werkzeuge* | „Ich prüfe lesend, welche Werkzeuge verfügbar sind und exportiere ausgewählte SSH- und Passwortrichtlinien als JSON-Entwurf, den ich anschließend mit der effektiven Konfiguration abgleiche.“ |
| `07-bsi-grundschutz-check` | *BSI-Grundschutz++, Policy-as-Code, Fail-Closed* | „Der Prüfer vergleicht JSON-Richtlinien mit einer eigenen, am BSI-Grundschutz++ orientierten Lern-Ausgangsbasis und markiert fehlende Nachweise als REVIEW.“ |
| `08-posix-perm-auditor` | *SUID/SGID, Sticky-Bit, TOCTOU, Dateideskriptoren* | „Mein C-Tool prüft per `openat()` und `fstatat()` ohne Symlink-Verfolgung, ob riskante `o+w`-Dateien, Ordner ohne Sticky-Bit oder SUID-Binaries vorliegen.“ |
| `09-go-health-probe` | *Nebenläufigkeit, Worker-Pool, TLS-Laufzeit, statische Binary* | „Die Go-CLI prüft Dienste parallel mit Timeout-Kontexten, warnt vor ablaufenden TLS-Zertifikaten und lässt sich mit `CGO_ENABLED=0` statisch für Linux bauen.“ |
| `10-audit-history-sqlite` | *Normalisierung, Fremdschlüssel, Drift, Fensterfunktionen* | „Statt Einzelberichte zu verlieren, speichere ich Labs 03, 04 und 07 in SQLite und erkenne Datei-Drift per CTE sowie `PASS -> FAIL`-Rückschritte per `LAG()`.“ |
| `11-windows-baseline-ps` | *Active Directory, GPO, SMB-Signierung, NLA, RID -512* | „Das lesende PowerShell-Skript erfasst Windows- und AD-Grundlagen inkl. sprachunabhängiger Admin-Prüfung über RID `-512` im Format für Lab 07.“ |
| `12-dsgvo-pii-sentinel` | *DSGVO, personenbezogene Daten, Prüfziffer, Maskierung* | „Das Rust-Werkzeug sucht per Mustererkennung in Textdateien nach deutschen IBANs, Steuer-IDs und E-Mail-Adressen. Bei IBAN und Steuer-ID prüfe ich die Prüfziffer; Fundwerte werden maskiert. PDF- und Office-Dateien liest es nicht.“ |
| `13-ad-attack-surface-mapper` | *Active Directory, privilegierte Konten, inaktive Konten* | „Das PowerShell-Skript fragt lesend nach inaktiven Konten, neuen Domänen-Admins und Kennwörtern, die nie ablaufen. Bisher habe ich es nur mit erfundenen Demo-Daten getestet, noch nicht gegen eine echte Domäne.“ |
| `14-logwache` | *Log-Analyse, Zeitfenster, Brute Force, Password Spraying* | „Logwache erkennt in auth.log Fehlversuchsmuster in einem 10-Minuten-Fenster. Das ist eine Schwellenwert-Heuristik mit erfundenen Testdaten, keine vollständige Angriffserkennung — verteilte Angriffe über viele IPs erkennt sie nicht.“ |
| `15-leitstand` | *Orchestrierung, Exit-Codes, Reporting, Fehlertoleranz* | „Der Leitstand fasst die Ausgaben der Labs 12 bis 14 in einem HTML-Bericht zusammen. Wichtig war mir, dass ein abgestürztes oder nicht ausgeführtes Modul im Bericht sichtbar als nicht geprüft erscheint und nicht als Null Treffer.“ |

## Wichtige Hinweise

- **Niemals echte Zugangsdaten, private Heimnetz-Protokolle oder `*.db`-Dateien einchecken.** Vor jedem Push `git status` und `.gitignore` prüfen.
- **Wenn ein Ausbilder oder eine Ausbilderin auf eine Codezeile zeigt:** Zuerst das gelöste Problem erklären und dann die Prüfung der Zeile beschreiben. Wenn KI-Tools bei einer Stelle geholfen haben, offen sagen, welche Stelle man selbst angepasst und getestet hat. Ehrlichkeit wirkt besser als Fachbegriffe ohne Verständnis.
- **Warum werden vor allem Standardbibliotheken und Systemwerkzeuge verwendet?** Weniger Abhängigkeiten, einfachere Prüfung und vorhersehbareres Verhalten in sicherheitskritischen Linux- und Windows-Systemen.
