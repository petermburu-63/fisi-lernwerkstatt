# Manuelle Ergänzungen für die Grundschutz++-Lernprüfung

Füllen Sie die fünf Felder in `manual_template.json` nur anhand dokumentierter Prüfnachweise aus. Fehlende Nachweise bleiben `null`, damit der Prüfer den Eintrag als `REVIEW` behandelt.

| Feld | Prüfung |
|---|---|
| `breached_password_check` | Passwortschutz gegen kompromittierte oder verbotene Werte dokumentiert |
| `mfa_enabled_privileged` | MFA für privilegierte Konten nachgewiesen |
| `phishing_resistant_mfa_remote` | Phishing-resistente MFA (FIDO2/Passkeys) für externen Zugriff nachgewiesen |
| `shared_admin_accounts` | Gemeinsame Verwaltungskonten geprüft und bewertet |
| `password_manager_approved` | Freigabe und Bereitstellung eines Passwortmanagers geprüft |
