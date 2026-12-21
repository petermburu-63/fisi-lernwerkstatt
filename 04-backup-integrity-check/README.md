# 04-backup-integrity-check

Python-3-Werkzeug zur Erstellung eines SHA-256-Ausgangsbestands für ein Verzeichnis. Es erkennt anschließend veränderte, fehlende oder neu hinzugekommene Dateien.

## Ausführen

```bash
python3 backup_verify.py create ./backup --manifest manifest.json
python3 backup_verify.py verify ./backup --manifest manifest.json
```

Die Prüfung endet mit `0`, wenn der Bestand unverändert ist, und mit `1`, wenn Abweichungen festgestellt werden.

Symbolische Links werden beim Erstellen und Prüfen nicht verfolgt. Reguläre Dateien werden gehasht; fehlende oder beschädigte Symlinks werden ausgelassen. Der Prüfbestand muss den Algorithmus `sha256` enthalten und gültiges JSON sein. Bei beschädigten Dateien oder ungültigem JSON endet die Prüfung mit Exit-Code `2`.

## Kurzbeschreibung (Deutsch)

Schlankes Python-3-Werkzeug zur Backup-Verifizierung mit SHA-256. Es erstellt eine Referenzdatei und erkennt veränderte, fehlende oder neu hinzugefügte Dateien.
