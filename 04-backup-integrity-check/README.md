# 04-backup-integrity-check

Python 3 tool that creates a SHA-256 baseline manifest for a directory and later detects modified, missing, or added files.

## Run

```bash
python3 backup_verify.py create ./backup --manifest manifest.json
python3 backup_verify.py verify ./backup --manifest manifest.json
```

Verification exits with `0` when the tree matches and `1` when drift is detected.

## Kurzbeschreibung (Deutsch)

Schlankes Python-3-Werkzeug zur Backup-Verifizierung mit SHA-256. Es erstellt eine Referenzdatei und erkennt veränderte, fehlende oder neu hinzugefügte Dateien.
