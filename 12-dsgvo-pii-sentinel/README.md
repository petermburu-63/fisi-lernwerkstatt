# DSGVO PII Sentinel

Kommandozeilenwerkzeug in Rust zur Erkennung personenbezogener Daten in Textdateien.

## Funktionen
- Deutsche IBANs (Prüfung per Modulo 97) und Steuer-IDs (ISO 7064, MOD 11,10)
- E-Mail-Adressen (nur Mustererkennung)
- Gefundene Werte werden im Bericht maskiert.
- Ausgabe in der Konsole oder als JSON bzw. CSV

## Nutzung
```bash
cargo run --release -- <Pfad> --format csv --output bericht.csv
cargo test
```

Exit-Codes: `0` = keine Treffer, `1` = Treffer gefunden, `2` = Fehler.

## Einschränkungen
- Keine Unterstützung für PDF-, Office- oder Archivdateien; Binärdateien werden übersprungen und gemeldet.
- UTF-16 wird nur mit BOM unterstützt.
- Dateipfade im Bericht können selbst personenbezogene Daten enthalten.
- Kein Ersatz für eine Datenschutzprüfung.
