# 03-ssh-log-analyzer

Schreibgeschütztes Python-3-Skript zur Auswertung von Linux-`auth.log`-Dateien. Es zählt fehlgeschlagene SSH-Anmeldungen je IP-Adresse (IPv4 und IPv6 inkl. Zonenkennungen), kennzeichnet mögliche Brute-Force-Quellen ab einem frei wählbaren Schwellenwert und unterscheidet erfolgreiche **Passwort-** von **Public-Key-Anmeldungen**.

## Ausführen

```bash
python3 analyze_ssh.py sample_auth.log --threshold 5
```

Beispielausgabe:

```text
WARNUNG  198.51.100.14    Fehlversuche=5     Benutzer=[admin, root, test]
WARNUNG  192.0.2.77       Fehlversuche=5     Benutzer=[guest, oracle, postgres, root]
```
