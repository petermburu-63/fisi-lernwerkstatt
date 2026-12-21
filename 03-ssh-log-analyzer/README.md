# 03-ssh-log-analyzer

Schreibgeschütztes Python-3-Skript zur Auswertung von Linux-`auth.log`-Dateien. Es zählt fehlgeschlagene SSH-Anmeldungen je IPv4-Adresse, kennzeichnet mögliche Brute-Force-Quellen ab einem frei wählbaren Schwellenwert und unterscheidet erfolgreiche **Passwort-** von **Public-Key-Anmeldungen**.

## Ausführen

```bash
python3 analyze_ssh.py sample_auth.log --threshold 5
```
