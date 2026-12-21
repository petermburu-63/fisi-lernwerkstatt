# FiSi-Interviewvorbereitung

| Bereich | Deutsche Fachbegriffe | Kurze Antwort im Interview |
|---|---|---|
| `01-linux-hardening-audit` | *Systemhärtung, SSH, Firewall, Dateiberechtigungen* | „Das Skript prüft lesend, ob SSH-Root-Login gesperrt, die Firewall aktiv und `/etc` sauber geschützt ist – ohne etwas zu verändern.“ |
| `02-small-office-vlan-dmz` | *Netzwerksegmentierung, VLAN, DMZ, Minimalprinzip (Least Privilege)* | „Ich habe Verwaltung, Mitarbeiter, Gäste und DMZ per VLAN getrennt und eine Default-Deny-Firewall-Matrix erstellt.“ |
| `03-ssh-log-analyzer` | *Log-Analyse, Brute-Force-Erkennung, Schwellenwert, Public-Key* | „Es erkennt in `auth.log`, welche IP-Adressen zu viele Fehlversuche verursachen, und markiert unsichere Passwort-Logins.“ |
| `04-backup-integrity-check` | *Prüfsumme (SHA-256), Datenintegrität, Backup-Verifizierung, Exit-Code* | „Ein Backup gilt nur als sicher, wenn man es prüft – per SHA-256 erkennt mein Skript veränderte, fehlende oder neue Dateien.“ |
| `05-service-health-monitor` | *Verfügbarkeit, DNS, TCP-Port, Latenz, Monitoring* | „Es prüft bei jedem Aufruf Erreichbarkeit und Antwortzeit von TCP- und HTTP-Diensten und endet bei Ausfällen mit Exit-Code 1.“ |
| `06-toolchain-inventory` | *Systeminventar, SSH-Konfiguration, Richtlinienprüfung, Werkzeuge* | „Ich prüfe lesend, welche Werkzeuge verfügbar sind und exportiere ausgewählte SSH- und Passwortrichtlinien als JSON-Entwurf, den ich anschließend mit der effektiven Konfiguration abgleiche.“ |
| `07-bsi-grundschutz-check` | *BSI-Grundschutz++, Policy-as-Code, Fail-Closed* | „Der Prüfer vergleicht JSON-Richtlinien mit einer eigenen, am BSI-Grundschutz++ orientierten Lern-Ausgangsbasis und markiert fehlende Nachweise als REVIEW.“ |
| `08-posix-perm-auditor` | *SUID/SGID, Sticky-Bit, TOCTOU, Dateideskriptoren* | „Mein C-Tool prüft per `openat()` und `fstatat()` ohne Symlink-Verfolgung, ob riskante `o+w`-Dateien, Ordner ohne Sticky-Bit oder SUID-Binaries vorliegen.“ |
| `09-go-health-probe` | *Nebenläufigkeit, Worker-Pool, TLS-Laufzeit, statische Binary* | „Die Go-CLI prüft Dienste parallel mit Timeout-Kontexten, warnt vor ablaufenden TLS-Zertifikaten und lässt sich mit `CGO_ENABLED=0` statisch für Linux bauen.“ |
| `10-audit-history-sqlite` | *Normalisierung, Fremdschlüssel, Drift, Fensterfunktionen* | „Statt Einzelberichte zu verlieren, speichere ich Labs 03, 04 und 07 in SQLite und erkenne Datei-Drift per CTE sowie `PASS -> FAIL`-Rückschritte per `LAG()`.“ |
| `11-windows-baseline-ps` | *Active Directory, GPO, SMB-Signierung, NLA, RID -512* | „Das lesende PowerShell-Skript erfasst Windows- und AD-Grundlagen inkl. sprachunabhängiger Admin-Prüfung über RID `-512` im Format für Lab 07.“ |

## Wichtige Hinweise

- **Niemals echte Zugangsdaten, private Heimnetz-Protokolle oder `*.db`-Dateien einchecken.** Vor jedem Push `git status` und `.gitignore` prüfen.
- **Wenn ein Ausbilder oder eine Ausbilderin auf eine Codezeile zeigt:** Zuerst das gelöste Problem erklären und dann die Prüfung der Zeile beschreiben. Ehrlichkeit wirkt besser als Fachbegriffe ohne Verständnis.
- **Warum werden vor allem Standardbibliotheken und Systemwerkzeuge verwendet?** Weniger Abhängigkeiten, einfachere Prüfung und vorhersehbareres Verhalten in sicherheitskritischen Linux- und Windows-Systemen.
