# FiSi Interview Notes (DE / EN)

| Repo | German Keywords | 1-Sentence Interview Answer (DE) |
|---|---|---|
| `01-linux-hardening-audit` | *Systemhärtung, SSH, Firewall, Dateiberechtigungen* | „Das Skript prüft lesend, ob SSH-Root-Login gesperrt, die Firewall aktiv und `/etc` sauber geschützt ist – ohne etwas zu verändern.“ |
| `02-small-office-vlan-dmz` | *Netzwerksegmentierung, VLAN, DMZ, Minimalprinzip (Least Privilege)* | „Ich habe Verwaltung, Mitarbeiter, Gäste und DMZ per VLAN getrennt und eine Default-Deny-Firewall-Matrix erstellt.“ |
| `03-ssh-log-analyzer` | *Log-Analyse, Brute-Force-Erkennung, Schwellenwert, Public-Key* | „Es erkennt in `auth.log`, welche IP-Adressen zu viele Fehlversuche verursachen, und markiert unsichere Passwort-Logins.“ |
| `04-backup-integrity-check` | *Prüfsumme (SHA-256), Datenintegrität, Backup-Verifizierung, Exit-Code* | „Ein Backup gilt nur als sicher, wenn man es prüft – per SHA-256 erkennt mein Skript veränderte, fehlende oder neue Dateien.“ |
| `05-service-health-monitor` | *Verfügbarkeit, DNS, TCP-Port, Latenz, Monitoring* | „Es misst regelmäßig Erreichbarkeit und Antwortzeit von DNS-, TCP- und HTTP-Diensten und meldet Ausfälle sofort.“ |
| `06-toolchain-inventory` | *Systeminventar, Werkzeuge, Verfügbarkeit, Python-Standardbibliothek* | „Das Skript prüft, welche ausgewählten Werkzeuge installiert und über den Systempfad erreichbar sind, ohne sie auszuführen oder etwas zu verändern.“ |

## Core Reminders

- **Never commit real secrets or private home logs.** Always verify `git status` and `.gitignore` before pushing.
- **If an *Ausbilder* points at one line of code:** explain the *problem it solves first*, then what the line checks—honesty beats buzzwords.
- **Why Python stdlib only?** Zero dependency breakage, easier to audit in security-sensitive Linux environments.
