# Mitwirken

Änderungen sollen klein, nachvollziehbar und defensiv bleiben. Verwenden Sie beschreibende Commit-Nachrichten, lesen Sie vorhandene Konventionen und ergänzen Sie Tests für neues Verhalten.

Vor einem Push bitte ausführen:

```bash
make syntax
make test
```

Optional für Go (Lab 09), Rust (Lab 12) und PowerShell (Lab 11 und 13) — alternativ als Sammelziel `make test-all` (benötigt Pester 5):

```bash
(cd 09-go-health-probe && go vet ./... && go test -race ./...)
(cd 12-dsgvo-pii-sentinel && cargo test --locked)
pwsh -NoProfile -Command "Invoke-Pester -Path 11-windows-baseline-ps/Get-SecurityBaseline.Tests.ps1"
pwsh -NoProfile -File 13-ad-attack-surface-mapper/Run-ADAudit.ps1 -Demo
```

Keine echten Zugangsdaten, lokalen SQLite-Datenbanken (`*.db`), privaten Heimnetz-Adressbereiche oder persönlichen Logdateien einchecken.
