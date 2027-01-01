# Leitstand

Zentrales Dashboard für die Labs **12 (DSGVO PII Sentinel)**, **13 (AD Attack Surface Mapper)** und **14 (Logwache)**. Ein einziger Befehl führt die ausgewählten Prüfungen aus und fasst alle Befunde nach Schweregrad sortiert in einer lokalen HTML-Datei zusammen.

## Nutzung
```bash
# Komplett-Demo mit erfundenen Daten (Labs 12, 13 im Demo-Modus und 14)
python 15-leitstand/leitstand.py

# Eigene Ziele: nur explizit genannte Prüfungen laufen
python 15-leitstand/leitstand.py --scan C:\Daten --log auth.log --year 2026 --out bericht.html

# Echte, lesende AD-Prüfung (erfordert RSAT und ausdrückliche Genehmigung)
python 15-leitstand/leitstand.py --ad --scan C:\Daten --log auth.log
```

Ohne Optionen läuft die Demo aller drei Module. Sobald mindestens eine Modul-Option (`--scan`, `--log`, `--ad`) gesetzt ist, laufen **nur die ausgewählten Module**; nicht ausgewählte Bereiche werden im Bericht als `NICHT AUSGEWÄHLT` ausgewiesen.

## Exit-Codes
| Code | Bedeutung |
|---|---|
| `0` | Alle ausgewählten Prüfungen durchgeführt, keine Befunde |
| `1` | Alle ausgewählten Prüfungen durchgeführt, mindestens ein Befund |
| `2` | Mindestens ein ausgewähltes Modul konnte nicht geprüft werden (`NICHT GEPRÜFT`) oder Bericht nicht schreibbar |

Ein ausgefallenes Modul lässt die übrigen weiterlaufen, erscheint aber niemals als „sauber“ (`0 Treffer`).

## Voraussetzungen
- Python 3.10+
- Für Lab 12: vorkompilierte Release-Datei (`cargo build --release` in `12-dsgvo-pii-sentinel`) oder `cargo` im `PATH` (Aufruf dann mit `--locked`).
- Für Lab 13: Windows PowerShell 5.1 oder `pwsh` 7+ (Demo ohne Domäne/RSAT).

## Datenschutz und Sicherheit
- Lab 13 schreibt über `-OutputDir` in ein temporäres Verzeichnis, das sofort wieder gelöscht wird; es bleiben keine alten CSV-Berichte zurück.
- DSGVO-Ergebnisse im Dashboard enthalten nur Dateinamen statt vollständiger Pfadangaben.
- Alle dynamischen Inhalte im HTML werden maskiert; eine Content-Security-Policy verhindert das Nachladen externer Ressourcen.
- Der erzeugte Bericht ist lokal und vertraulich (`leitstand.html` wird nicht eingecheckt).
