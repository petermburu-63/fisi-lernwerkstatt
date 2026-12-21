# 01-linux-hardening-audit

Read-only Bash audit for Ubuntu and WSL environments. It records SSH and firewall status, permissions below `/etc`, accounts with UID `0`, listening TCP/UDP ports, and the available toolchain.

The script does not change configuration or service state. For an authoritative SSH effective configuration, run `sudo sshd -T`; for firewall state, run `sudo ufw status verbose` on systems with UFW.

## Run

```bash
bash audit.sh --out audit_report.md
```

## Kurzbeschreibung (Deutsch)

Schreibgeschütztes Bash-Skript zur Basisprüfung eines Ubuntu- oder WSL-Systems. Es erfasst SSH-Einstellungen, Firewall-Status, ausgewählte Berechtigungen unter `/etc`, Konten mit UID `0`, offene Ports und verfügbare Werkzeuge. Es verändert keine Systemeinstellungen.
