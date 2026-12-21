# Mitwirken

Änderungen sollen klein, nachvollziehbar und defensiv bleiben. Verwenden Sie beschreibende Commit-Nachrichten, lesen Sie vorhandene Konventionen und ergänzen Sie Tests für neues Verhalten.

Vor einem Push bitte ausführen:

```bash
bash -n 01-linux-hardening-audit/audit.sh
bash -n 06-toolchain-inventory/export_policy.sh
python3 -m unittest discover -v
```

Keine echten Zugangsdaten, privaten Heimnetz-Adressbereiche oder persönlichen Logdateien einchecken.
