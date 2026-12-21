# Manuelle Ergänzungen für ORP.4

Füllen Sie die fünf Felder in `manual_template.json` nur anhand dokumentierter Prüfnachweise aus. Fehlende Nachweise bleiben `null`, damit der Prüfer den Eintrag als `REVIEW` behandelt.

| Feld | Prüfung |
|---|---|
| `breached_password_check` | Passwortschutz gegen kompromittierte oder verbotene Werte dokumentiert |
| `mfa_enabled_privileged` | MFA für privilegierte Konten nachgewiesen |
| `mfa_enabled_remote_access` | MFA für VPN, RDP oder SSH nachgewiesen |
| `shared_admin_accounts` | Gemeinsame Verwaltungskonten geprüft und bewertet |
| `password_manager_approved` | Freigabe und Bereitstellung eines Passwortmanagers geprüft |
