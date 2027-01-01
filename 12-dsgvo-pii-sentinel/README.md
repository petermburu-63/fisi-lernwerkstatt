# DSGVO PII Sentinel

Kommandozeilenwerkzeug in Rust zur Erkennung personenbezogener Daten in Textdateien.
Entwickelt als Lernprojekt für die FiSi-Ausbildung – zeigt sichere Mustererkennung mit **echter Prüfziffernvalidierung**, Memory-Safety (Rust) und sauberer Trennung von Scanner/Reporting.

## Funktionen
- **Deutsche IBANs**: Erkennung per Regex + **echte Modulo-97-Prüfung** (ISO 13616)
- **Deutsche Steuer-IDs**: Erkennung per Regex + **echte ISO 7064 MOD 11,10 Prüfziffer**
- **E-Mail-Adressen**: Mustererkennung (RFC 5322-nahe), keine Prüfziffer
- **Maskierung**: Fundwerte werden im Bericht (JSON/CSV) maskiert (nur Typ + Positionen sichtbar)
- **UTF-16 (LE/BE mit BOM)** und UTF-8 Support; Binärdateien werden erkannt und übersprungen
- **Exit-Codes**: `0` = keine Treffer, `1` = Treffer gefunden, `2` = Fehler

## Validierungsdetails

### IBAN (DE)
- Format: `DE` + 2 Prüfziffern + 8-stellige Bankleitzahl + 10-stellige Kontonummer (gesamt 22 Zeichen)
- Algorithmus: Erste 4 Zeichen ans Ende verschieben, Buchstaben als Ziffern (A=10..Z=35), Modulo 97 → Ergebnis muss 1 sein
- Erlaubte Schreibweisen: kompakt (`DE89370400440532013000`) oder in 4er-Blöcken (`DE89 3704 0044 0532 0130 00`)

### Steuer-ID (DE)
- Format: 11 Ziffern, erste Ziffer 1–9, oft geschrieben als `12 345 678 901`
- Algorithmus: ISO 7064 MOD 11,10 (gewichtete Quersumme)
- Prüfziffer ist die 11. Ziffer

## Nutzung
```bash
# Build
cargo build --release

# Scan (CSV-Report)
./target/release/dsgvo-pii-sentinel ./daten --format csv --output bericht.csv

# Scan (JSON auf stdout)
./target/release/dsgvo-pii-sentinel ./daten --format json

# Tests & Linting
cargo test --locked
cargo clippy --locked -- -D warnings
```

## Ausgabe-Beispiel (JSON)
```json
[
  {
    "file": "./daten/kunden.txt",
    "line": 42,
    "kind": "Iban",
    "masked_value": "DE** **** **** **** **00"
  },
  {
    "file": "./daten/kunden.txt",
    "line": 42,
    "kind": "SteuerId",
    "masked_value": "***********"
  }
]
```

## Synthetisches Testkorpus (True/False Positives)

Die Integrationstests (`tests/integration_test.rs`) prüfen:
- ✅ Gültige IBAN (DE89 3704 0044 0532 0130 00) + gültige Steuer-ID (86095742719)
- ❌ Falsche IBAN-Prüfziffer (DE88...) + falsche Steuer-ID-Prüfziffer (…718)
- ✅ UTF-16-LE mit BOM wird dekodiert und **kein Rohwert im JSON** (Maskierung geprüft)
- ❌ E-Mail ohne TLD, IBAN mit falscher Länderkenner, Steuer-ID mit führender 0
- ✅ Gemischte Zeilen mit mehreren Treffern pro Zeile

## Einschränkungen & Grenzen
- Keine Unterstützung für PDF-, Office- oder Archivdateien (nur Plaintext)
- Binärdateien (NUL-Bytes in den ersten 8 KiB) werden übersprungen und im `skipped`-Array gemeldet
- UTF-16 **nur mit BOM** (`FF FE` / `FE FF`); UTF-16 ohne BOM wird als Binär klassifiziert
- Dateipfade im Bericht können selbst personenbezogene Daten enthalten (Pfad nicht maskiert)
- **Kein Ersatz für eine vollständige Datenschutzprüfung (DSFA, Art. 35 DSGVO)**
- E-Mail-Validierung ist bewusst nur Mustererkennung (kein MX-Lookup, keine RFC-5322-Vollvalidierung)

## Architektur
```
src/
├── main.rs        # CLI (clap), Orchestrierung
├── models.rs      # Finding, Kind (Iban/SteuerId/Email), Report-Formate
├── patterns.rs    # Regex + Prüfziffern (iban_ok, steuer_id_ok, find_in_line)
├── scanner.rs     # WalkDir, UTF-8/16-Dekodierung, Binär-Erkennung
└── report.rs      # JSON/CSV/Console Output mit Maskierung
```

## FiSi-Relevanz
- **Rust Ownership/Borrowing** statt C-Puffer → keine Memory-Safety-Bugs bei Pfad/Datei-Handling
- **Prüfziffernvalidierung** statt bloßem Regex → weniger False Positives, echte Compliance-Relevanz
- **Fail-Safe Defaults**: Binär = skip, UTF-16 ohne BOM = skip, Maskierung = Pflicht
- **Stdlib-nah**: `walkdir`, `regex`, `serde` – keine schweren Frameworks
