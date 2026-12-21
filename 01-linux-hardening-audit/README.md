# 01-linux-hardening-audit

Schreibgeschütztes Bash-Skript zur Prüfung von Ubuntu- und WSL-Systemen. Es erfasst den SSH- und Firewallstatus, Berechtigungen unter `/etc`, Konten mit UID `0`, offene TCP-/UDP-Ports und verfügbare Werkzeuge.

Das Skript verändert weder Konfiguration noch Dienste. Die maßgebliche effektive SSH-Konfiguration liefert `sudo sshd -T`; den Firewallstatus auf UFW-Systemen zeigt `sudo ufw status verbose`.

## Ausführen

```bash
bash audit.sh --out audit_report.md
```

Beispielabschnitt:

```text
## Konten mit UID 0
root:0:/bin/bash

## Verfügbare Werkzeuge
bash | /usr/bin/bash
gcc | /usr/bin/gcc
```

## Kurzbeschreibung (Deutsch)

Schreibgeschütztes Bash-Skript zur Basisprüfung eines Ubuntu- oder WSL-Systems. Es erfasst SSH-Einstellungen, Firewall-Status, ausgewählte Berechtigungen unter `/etc`, Konten mit UID `0`, offene Ports und verfügbare Werkzeuge. Es verändert keine Systemeinstellungen.
