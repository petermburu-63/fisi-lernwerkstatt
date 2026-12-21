# Mitwirken

Änderungen sollen klein, nachvollziehbar und defensiv bleiben. Verwenden Sie beschreibende Commit-Nachrichten, lesen Sie vorhandene Konventionen und ergänzen Sie Tests für neues Verhalten.

Vor einem Push bitte ausführen:

```bash
make syntax
make test
```

Optional für Go (Lab 09) und PowerShell (Lab 11):

```bash
(cd 09-go-health-probe && go vet ./... && go test -race ./...)
pwsh -NoProfile -Command "Invoke-Pester -Path 11-windows-baseline-ps/Get-SecurityBaseline.Tests.ps1"
```

Keine echten Zugangsdaten, lokalen SQLite-Datenbanken (`*.db`), privaten Heimnetz-Adressbereiche oder persönlichen Logdateien einchecken.
