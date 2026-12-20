# 05-service-health-monitor

Read-only Python 3 health monitor that checks configured TCP endpoints and HTTP/HTTPS targets using only the standard library.

## Run

```bash
python3 health_check.py
```

## Targets

Edit `TCP_TARGETS` and `HTTP_TARGETS` in `health_check.py` to use systems you own or are authorized to test.

## Kurzbeschreibung (Deutsch)

Praktischer Gesundheitscheck für eigene oder autorisierte Dienste. Das Skript prüft TCP-Verbindungen und HTTP-/HTTPS-Antworten und zeigt Status sowie Antwortzeit mit Bordmitteln von Python 3 an.
