# 09-go-health-probe

Schlanke, parallele Dienstprüfung in reinem Go (nur Standardbibliothek, null externe Abhängigkeiten). Sie erweitert den Ansatz aus Lab 05 um einen begrenzten **Worker-Pool**, strenge JSON-Zielvalidierung (`DisallowUnknownFields`), stabile Ergebnisreihenfolge und **TLS-Zertifikatsablaufwarnungen** (`--tls-warn-days`).

## Funktionen

- **DNS**, **TCP** (IPv4/IPv6 sauber über `net.JoinHostPort`) und **HTTP/HTTPS** (`HEAD` mit `GET`-Fallback bei `403`/`405`)
- **TLS-Überwachung:** Prüft das früheste `NotAfter`-Datum in der Zertifikatskette (`PeerCertificates`), fängt also auch ablaufende Zwischenzertifikate ab
- **Statisches Cross-Compile:** `CGO_ENABLED=0` erzeugt eine einzige ausführbare Datei ohne Laufzeitabhängigkeiten (ideal für Minimal-Container oder Rescue-ISOs)
- **Keine `--insecure`-Option:** TLS-Verifizierung bleibt im Produktiv-CLI aktiv; Unit-Tests nutzen `httptest.NewTLSServer().Client()`

## Ausführen & Bauen

```bash
go vet ./...
go test -race -v ./...
go build -o healthprobe ./cmd/healthprobe
./healthprobe --targets targets.example.json --concurrency 4 --tls-warn-days 14 --json
make static
```

Exit-Codes: `0` (alle Ziele erreichbar und TLS-Frist eingehalten), `1` (mindestens ein Ziel fehlgeschlagen oder Zertifikat läuft bald ab), `2` (Konfigurations- oder CLI-Fehler).
