# 09-go-health-probe

Parallele **DNS-/TCP-/HTTP(S)-Prüfung** mit Worker-Pool, TLS-Ablaufwarnung und statischem Cross-Compile.
Entwickelt als FiSi-Lernprojekt – zeigt Go-Concurrency-Patterns, `context`-Timeouts, TLS-Zertifikatsinspektion und produktionsreife CLI-Struktur.

## Features
- **Nebenläufigkeit**: Konfigurierbarer Worker-Pool (`-concurrency`)
- **Timeouts**: Pro-Target-Timeout via `context.WithTimeout`
- **TLS-Inspektion**: Prüft Zertifikatsablauf, warnt vor Ablauf (`-tls-warn-days`)
- **HTTP-Fallback**: `HEAD` → `GET` bei 403/405
- **DNS**: Parallele Auflösung via `net.Resolver`
- **Statischer Build**: `CGO_ENABLED=0` → läuft auf jedem Linux (scratch/alpine)
- **JSON-Output**: Für SIEM/Monitoring-Integration (`-json`)
- **Exit-Codes**: 0 = alle OK, 1 = Checks fehlgeschlagen, 2 = Usage/Config-Fehler

## Quickstart
```bash
# Build (statisch)
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o healthprobe ./cmd/healthprobe

# Einmalig prüfen
./healthprobe -targets targets.example.json

# JSON für Pipeline-Integration
./healthprobe -targets targets.example.json -json | jq .
```

## Target-Datei (`targets.example.json`)
```json
[
  {"name": "localhost-ssh", "type": "tcp", "host": "127.0.0.1", "port": 22},
  {"name": "cloudflare-dns", "type": "tcp", "host": "1.1.1.1", "port": 53},
  {"name": "example-https", "type": "http", "url": "https://example.com", "expect_status_min": 200, "expect_status_max": 399}
]
```

Typen: `dns` (host), `tcp` (host+port), `http` (url + optionaler status range)

## Deployment-Optionen

### 1. Docker Compose (Empfohlen für Lab/Produktion)
```bash
# Aus Repo-Root
docker compose up -d --build
# Logs verfolgen
docker compose logs -f healthprobe
# History DB inspizieren
docker compose exec history sqlite3 /data/history.db "SELECT * FROM policy_runs LIMIT 5;"
```

Die `docker-compose.yml` im Repo-Root wiret:
- `healthprobe` (09) → läuft alle 30s (konfigurierbar via `INTERVAL`)
- `history-db` (Alpine + SQLite) → persistente `/data/history.db`
- Healthprobe schreibt JSON → `ingest-healthprobe.py` → `history_store.py` (Lab 10)

### 2. systemd Unit + Timer (Bare Metal / VM)
```bash
# Binary installieren
sudo install -m 755 healthprobe /usr/local/bin/fisi-healthprobe

# Target-Datei
sudo mkdir -p /etc/fisi/healthprobe
sudo cp targets.example.json /etc/fisi/healthprobe/targets.json

# Systemd-Dateien
sudo cp fisi-healthprobe.service fisi-healthprobe.timer /etc/systemd/system/

# User für unprivilegierten Lauf
sudo useradd -r -s /usr/sbin/nologin fisi-probe
sudo mkdir -p /var/lib/fisi
sudo touch /var/lib/fisi/history.db
sudo chown fisi-probe:fisi-probe /var/lib/fisi/history.db

# Aktivieren & starten
sudo systemctl daemon-reload
sudo systemctl enable --now fisi-healthprobe.timer

# Status prüfen
systemctl status fisi-healthprobe.timer
journalctl -u fisi-healthprobe -f
```

Der Timer läuft alle 5 Minuten (`OnUnitActiveSec=5min`), der Service piped JSON in `ingest-healthprobe.py` → `history_store.py`.

### 3. Cron (Einfach)
```bash
# /etc/cron.d/fisi-healthprobe
*/5 * * * * fisi-probe /usr/local/bin/fisi-healthprobe -targets /etc/fisi/healthprobe/targets.json -json | /usr/bin/python3 /opt/fisi/09-go-health-probe/ingest-healthprobe.py --db /var/lib/fisi/history.db --host $(hostname)
```

## Tests
```bash
# Unit-Tests mit Race Detector
go test -race -v ./...

# Statischer Build Test
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -ldflags="-s -w" -o /tmp/healthprobe ./cmd/healthprobe
file /tmp/healthprobe  # -> statically linked
```

## Abgrenzung zu `05-service-health-monitor`

| Aspekt | `05-service-health-monitor` (Python) | `09-go-health-probe` (Go) |
|---|---|---|
| **Ziel** | Einfacher, lesbarer Prüfer für Cron/Timer/CI | Produktionsreifer Health-Endpoint-Prober mit Worker-Pool |
| **Nebenläufigkeit** | Sequentielle Prüfung | Parallele Worker-Pools (konfigurierbar) |
| **TLS-Zertifikatsprüfung** | Nein (nur HTTP-Status) | Ja (Ablaufwarnung, `tls.Config`) |
| **Output** | Text/Exit-Code | JSON, Prometheus-Metrics (erweiterbar), Text |
| **Deployment** | Skript-Kopie | Statische Binary (`CGO_ENABLED=0`), systemd/Docker |
| **Abhängigkeiten** | Nur Python stdlib | Go stdlib (kein CGO) |
| **Typischer Use-Case** | Ad-hoc-Checks, Lab-Validation, CI-Smoke-Test | Kontinuierliches Monitoring, SLO-Reporting, Kubernetes-Readiness |

**Warum beide?**
- Lab 05 ist **Lernprojekt**: zeigt, wie man mit stdlib sauber Sockets/HTTP prüft.
- Lab 09 ist **Produktionsmuster**: zeigt Go-Concurrency-Patterns, statische Builds, TLS-Inspektion.
- In der Pipeline (`make demo`) laufen beide – 05 für schnelle Validierung, 09 für Deep-Check.

## FiSi-Relevanz
- **Go Toolchain**: Module, statische Builds, Cross-Compile
- **Concurrency**: Worker-Pool Pattern, `sync.WaitGroup`, Channel-basierte Job-Verteilung
- **Sicherheit**: `context.WithTimeout`, TLS-Zertifikatsvalidierung, Non-Root Container/User
- **Observability**: Strukturiertes JSON-Logging, Metriken (Latency, TLS Days Remaining)
- **Deployment**: systemd, Docker, Kubernetes-ready (Readiness/Liveness Probes)
