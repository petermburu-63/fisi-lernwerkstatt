# 05-service-health-monitor

Einfacher Python-Monitor, der ausschließlich die Standardbibliothek verwendet. Er prüft **DNS-Auflösung**, **TCP-Port-Erreichbarkeit** sowie **HTTP-/HTTPS-Status und Antwortzeit** für Labor- und eigene Dienste.

## Ausführen

```bash
python3 health_check.py
```

## Ziele

Passen Sie `TCP_TARGETS` und `HTTP_TARGETS` in `health_check.py` an. Prüfen Sie ausschließlich Systeme, die Ihnen gehören oder für die Sie eine ausdrückliche Genehmigung haben.

Geeignet für einfache Verfügbarkeitstests im Home-Labor und grundlegende Cron-Meldungen.

Das Skript unterstützt `--help`. Ein erreichbares Ergebnis endet mit `0`; sobald mindestens ein TCP- oder HTTP-Ziel nicht erreichbar ist, endet die Prüfung mit `1`.

Beispielausgabe:

```text
=== Dienstüberwachung für das Labor ===
[ERREICHBAR] TCP  Lokales SSH          localhost:22    -> 127.0.0.1 (1 ms)
[NICHT ERREICHBAR] HTTP Beispiel-Webprüfung https://example.com -> DNS-Auflösung fehlgeschlagen
```
