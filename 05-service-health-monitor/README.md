# 05-service-health-monitor

Leichter **DNS-, TCP-Port- und HTTP-/HTTPS-Prüfer** (nur Python-Standardbibliothek).
Er prüft Erreichbarkeit und Antwortzeit definierter Dienste und beendet sich mit Exit-Code 1 bei Fehlern – geeignet für Cron, systemd-Timer oder CI-Pipelines.

## Features
- **DNS**: Auflösung via `socket.getaddrinfo` (IPv4/IPv6, sortiert nach Adresse)
- **TCP**: Verbindungsaufbau mit Timeout, misst Round-Trip-Latenz
- **HTTP/HTTPS**: `HEAD`-Request mit `User-Agent`; Fallback auf `GET` bei 403/405
- **Exit-Codes**: 0 = alle erreichbar, 1 = mindestens ein Dienst down
- **Keine Abhängigkeiten**: Nur `stdlib` (`socket`, `urllib`, `time`, `argparse`)

## Quickstart
```bash
python3 health_check.py
```

## Konfiguration
Ziele am Anfang von `health_check.py` anpassen:

```python
TCP_TARGETS = [
    ("localhost", 22, "Lokales SSH"),
    ("1.1.1.1", 53, "Cloudflare-DNS"),
]

HTTP_TARGETS = [
    ("https://example.com", "Beispiel-Webprüfung"),
]
```

## Ausgabe-Beispiel
```
=== Dienstüberwachung für das Labor ===
[ERREICHBAR] TCP  Lokales SSH               localhost:22    -> 127.0.0.1 (1 ms)
[ERREICHBAR] TCP  Cloudflare-DNS            1.1.1.1:53      -> 1.1.1.1 (12 ms)
[ERREICHBAR] HTTP Beispiel-Webprüfung       https://example.com -> HTTP 200 (45 ms)
```

## Tests
```bash
python3 -m unittest test_health_check.py -v
```

## Abgrenzung zu `09-go-health-probe`

| Aspekt | `05-service-health-monitor` (Python) | `09-go-health-probe` (Go) |
|---|---|---|
| **Ziel** | Einfacher, lesbarer Prüfer für Cron/Timer/CI | Produktionsreifer Health-Endpoint-Prober mit Worker-Pool |
| **Nebenläufigkeit** | Sequentielle Prüfung | Parallele Worker-Pools (konfigurierbar) |
| **TLS-Zertifikatsprüfung** | Nein (nur HTTP-Status) | Ja (Ablaufwarnung, `tls.Config`) |
| **Output** | Text/Exit-Code | JSON, Prometheus-Metrics, Text |
| **Deployment** | Skript-Kopie | Statische Binary (`CGO_ENABLED=0`), systemd/Docker |
| **Abhängigkeiten** | Nur Python stdlib | Go stdlib (kein CGO) |
| **Typischer Use-Case** | Ad-hoc-Checks, Lab-Validation, CI-Smoke-Test | Kontinuierliches Monitoring, SLO-Reporting, Kubernetes-Readiness |

**Warum beide?**
- Lab 05 ist **Lernprojekt**: zeigt, wie man mit stdlib sauber Sockets/HTTP prüft.
- Lab 09 ist **Produktionsmuster**: zeigt Go-Concurrency-Patterns, statische Builds, TLS-Inspektion.
- In der Pipeline (Makefile `demo`) laufen beide – 05 für schnelle Validierung, 09 für Deep-Check.
