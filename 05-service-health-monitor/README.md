# 05-service-health-monitor

Simple stdlib-only Python health monitor checking **DNS resolution**, **TCP port reachability**, and **HTTP/HTTPS status + latency** for lab services. Safe for home labs and basic cron-based alerting.

## Run

```bash
python3 health_check.py
```

## Targets

Edit `TCP_TARGETS` and `HTTP_TARGETS` in `health_check.py` to use systems you own or are authorized to test.

## Kurzbeschreibung (Deutsch)

Schlankes Monitoring-Skript (nur Python-Standardbibliothek) zur Prüfung von DNS-Auflösung, TCP-Port-Erreichbarkeit und HTTP/HTTPS-Antwortcodes inkl. Latenz. Geeignet für einfache Verfügbarkeitstests im Home-Lab.
